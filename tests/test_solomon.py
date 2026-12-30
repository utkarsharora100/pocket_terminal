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
