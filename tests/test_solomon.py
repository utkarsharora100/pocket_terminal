import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
import sys

os.environ["SOLOMON_STATE"]=tempfile.mkdtemp(prefix="solomon-test-")
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"services"))
import solomon as s

class CompilerTests(unittest.TestCase):
    def test_runtime_events(self):
        code,stages=s.compile_script('#!/bin/bash\n#@stage "Read files"\nprintf "hi\\n"\n#@progress 45\n#@message "Almost done"\n',"EVENT:")
        self.assertEqual(stages,["Read files"])
        p=subprocess.run(["bash","-c",code],capture_output=True,text=True,check=True)
        self.assertEqual(p.stdout.splitlines(),['EVENT:["stage",1,"Read files"]','hi','EVENT:["progress",45]','EVENT:["message","Almost done"]'])
    def test_stage_is_literal_not_shell(self):
        code,_=s.compile_script('#@stage "$(echo danger)"\n',"EVENT:")
        self.assertIn("$(echo danger)",subprocess.check_output(["bash","-c",code],text=True))
    def test_invalid_progress(self):
        with self.assertRaises(ValueError): s.compile_script("#@progress 101","x")
    def test_unknown_directive(self):
        with self.assertRaises(ValueError): s.compile_script("#@other data","x")
    def test_invalid_bash(self):
        self.assertFalse(s.validate("if true; then\n")["ok"])
    def test_heredoc(self):
        with self.assertRaises(ValueError): s.compile_script("cat <<END\n#@stage \"Not a directive\"\nEND","x")
    def test_multiline_string(self):
        with self.assertRaises(ValueError): s.compile_script("echo 'a\n#@stage \"Not a directive\"\nb'","x")
    def test_revision_immutable(self):
        a=s.save("Test A","tape","echo a\n");b=s.save("Test A","tape","echo b\n")
        self.assertNotEqual(a["id"],b["id"]);self.assertEqual(s.get(a["id"])["source"],"echo a\n")
        with self.assertRaises(PermissionError):s.call("run",a["id"])
    def test_private_addresses(self):
        self.assertTrue(s.private("192.168.1.1"))
        for addr in ("127.0.0.1","8.8.8.8","169.254.1.1","100.64.0.1","::1","invalid"):
            self.assertFalse(s.private(addr))
    @unittest.skipIf(os.geteuid()==0,"Runner requires non-root")
    def test_worker_success_and_failure(self):
        a=s.save("Test run","scope",'#@stage "First"\necho hello\n#@progress 50\n')
        s.worker(a["id"],"test")
        result=s.status()
        self.assertEqual(result["state"],"done");self.assertEqual(result["stage"],1)
        self.assertEqual(result["progress"],100);self.assertIn("hello",result["log"])
        b=s.save("Test failure","scope","exit 7\n")
        s.worker(b["id"],"test2");self.assertEqual(s.status()["exit"],7)
    @unittest.skipIf(os.geteuid()==0,"Runner requires non-root")
    def test_cancel(self):
        a=s.save("Stop test","scope","sleep 30\n")
        proc=s.detached("worker",a["id"],"cancel-test")
        for _ in range(40):
            if s.status().get("runid")=="cancel-test" and s.status()["state"]=="running":break
            time.sleep(.05)
        (s.ROOT/"stop").touch()
        for _ in range(80):
            if s.status().get("runid")=="cancel-test" and s.status()["state"]=="stopped":break
            time.sleep(.05)
        self.assertEqual(s.status()["state"],"stopped");proc.wait(timeout=4)
    def test_runtime_measurement(self):
        state={"progress":-1,"message":"Starting"}
        self.assertTrue(s.consume_event(state,'M:["work",7,23]',"M:"))
        self.assertEqual(state["progress"],30);self.assertEqual(state["work_done"],7)
        self.assertEqual(state["work_total"],23);self.assertEqual(state["progress_kind"],"measured")
        self.assertTrue(s.consume_event(state,'M:["stage",2,"Next"]',"M:"))
        self.assertEqual(state["progress"],30)
        self.assertFalse(s.consume_event(state,'M:["work",24,23]',"M:"))
        self.assertFalse(s.consume_event(state,'M:["work",1,0]',"M:"))
        self.assertFalse(s.consume_event(state,'Completed 90%',"M:"))
        self.assertEqual(state["progress"],30)
    def test_unknown_and_checkpoint(self):
        state={"progress":-1}
        s.consume_event(state,'M:["stage",1,"Processing"]',"M:")
        self.assertEqual(s.progress_label(state),"Progress unknown")
        s.consume_event(state,'M:["progress",10]',"M:")
        self.assertEqual(s.progress_label(state),"Checkpoint 10%")
        s.consume_event(state,'M:["stage",2,"Next"]',"M:")
        self.assertEqual(state["progress"],-1)
        s.consume_event(state,'M:["work",1,4]',"M:")
        s.consume_event(state,'M:["unknown"]',"M:")
        self.assertEqual(s.progress_label(state),"Progress unknown")
    def test_native_apt_phase(self):
        state={"progress":-1}
        self.assertTrue(s.consume_event(state,"dlstatus:1:31.75:Downloading index","M:"))
        self.assertEqual(s.progress_label(state),"APT download 31%")
        self.assertTrue(s.consume_event(state,"pmstatus:package:62.5:Installing packages","M:"))
        self.assertEqual(s.progress_label(state),"APT install 62%")
        self.assertFalse(s.consume_event(state,"dlstatus:1:130:Bad","M:"))
    def test_runtime_shell_api_validation(self):
        code,_=s.compile_script("solomon_progress 2 7\nsolomon_progress 8 7\n","M:")
        p=subprocess.run(["bash","-c",code],capture_output=True,text=True)
        self.assertEqual(p.stdout.strip(),'M:["work",2,7]')
        self.assertEqual(p.returncode,2)
    @unittest.skipIf(os.geteuid()==0,"Runner requires non-root")
    def test_live_progress_separate_pipe(self):
        a=s.save("Measured progress","scope",'#@stage "Checking files"\nprintf ordinary; printf "log 99%%\\n"; solomon_progress 2 7 >/dev/null\nsleep 2\nsolomon_progress 7 7\n')
        proc=s.detached("worker",a["id"],"measured-test")
        try:
            for _ in range(60):
                state=s.status()
                if state.get("runid")=="measured-test" and state.get("progress_kind")=="measured" and "log 99%" in state["log"]:break
                time.sleep(.05)
            self.assertEqual(state["progress"],28)
            self.assertEqual(state["work_done"],2)
            self.assertEqual(state["work_total"],7)
            self.assertIn("log 99%",state["log"])
            self.assertEqual(proc.wait(timeout=5),0)
            self.assertEqual(s.status()["progress_kind"],"complete")
        finally:
            if proc.poll() is None:proc.terminate();proc.wait(timeout=5)
    def test_art_catalog(self):
        import base64, hashlib, struct
        catalog=s.ART_CATALOG
        self.assertEqual(len(catalog),103)
        self.assertEqual(len({a["id"] for a in catalog}),len(catalog))
        hashes=set()
        for a in catalog:
            data=base64.b64decode(a["preview"])
            self.assertEqual(data[:8],b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">II",data[16:24]),(88,72))
            hashes.add(hashlib.sha256(data).digest())
            self.assertIn(a["animation"],s.MOTION_CATALOG)
            self.assertLessEqual(len(a["id"]),15)
        self.assertEqual(len(hashes),len(catalog))
    def test_motion_catalog(self):
        import base64, hashlib, struct
        self.assertEqual(len(s.MOTION_CATALOG),14)
        hashes=set()
        for name,frames in s.MOTION_CATALOG.items():
            self.assertEqual(len(frames),3)
            for f in frames:
                data=base64.b64decode(f)
                self.assertEqual(struct.unpack(">II",data[16:24]),(24,24))
                hashes.add(hashlib.sha256(data).digest())
        self.assertEqual(len(hashes),42)
    def test_extended_art_selection(self):
        a=s.save("Art test","loc_observatory","echo test\n")
        self.assertEqual(s.get(a["id"])["art"],"loc_observatory")
        with self.assertRaises(ValueError):s.save("Invalid","no_such_asset","echo test\n")
    def test_native_art_registry(self):
        root=Path(__file__).resolve().parents[1]
        # Every browser selection maps to a compiled illustration and thumbnail.
        index=(root/"src/assets/sol_atlas_index.c").read_text()
        for a in s.ART_CATALOG:
            self.assertIn('{"'+a["id"]+'","'+a["animation"]+'"',index)
        for name in s.MOTION_CATALOG:
            self.assertIn('{"'+name+'",{',index)
        fonts=(root/"src/assets/solomon_fonts.c").read_text()
        for name in ("label","console","sign"):
            self.assertIn("const lv_font_t sol_font_"+name,fonts)
        self.assertEqual(fonts.count(".range_length=95"),3)
    def test_no_network_run_route(self):
        self.assertNotIn("/api/run",Path(s.__file__).read_text())
        self.assertNotIn("/api/approve",Path(s.__file__).read_text())
if __name__=="__main__":unittest.main()
