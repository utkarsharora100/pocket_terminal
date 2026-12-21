"""Exercise the real loopback bridge and its lifecycle without opening websites."""
import concurrent.futures
import os
import pathlib
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"services"))

class BridgeLifecycle(unittest.TestCase):
    def setUp(self):
        import local_runtime
        self.runtime=local_runtime
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        patcher=patch.object(local_runtime,"STATE",pathlib.Path(self.temp.name))
        patcher.start();self.addCleanup(patcher.stop)
        env=patch.dict(os.environ,{"MOSS_BROWSER_TOKEN":"lifecycle-test-"+"x"*32})
        env.start();self.addCleanup(env.stop)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
        patcher=patch.object(local_runtime,"BRIDGE_PORT",port)
        patcher.start();self.addCleanup(patcher.stop)

    def test_occupied_port_does_not_spawn(self):
        r=self.runtime
        with socket.socket() as listener:
            listener.bind(("127.0.0.1",r.BRIDGE_PORT));listener.listen()
            self.assertTrue(r.port_in_use())
            with patch.object(r,"browser_health",return_value=None),patch.object(r.time,"sleep"),patch.object(r.subprocess,"Popen") as spawn:
                with self.assertRaisesRegex(RuntimeError,"already in use"):r.ensure_browser()
                spawn.assert_not_called()

    def test_concurrent_start_stop_and_restart(self):
        r=self.runtime
        original=r.subprocess.Popen
        children=[]
        def spawn(*args,**kwargs):
            child=original(*args,**kwargs);children.append(child);return child
        try:
            with patch.object(r,"browser_engine",return_value="chromium"),patch.object(r.shutil,"which",return_value="/usr/bin/chromium"),patch.object(r.subprocess,"Popen",side_effect=spawn):
                with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
                    results=list(pool.map(lambda _:r.ensure_browser(),range(3)))
                self.assertEqual(len(children),1)
                self.assertTrue(all(x["engine"]=="chromium" for x in results))
                self.assertTrue(r.port_in_use())
                r.setup_browser("stop")
                self.assertFalse(r.port_in_use())
                children[0].wait(timeout=5)
                self.assertEqual(r.ensure_browser()["engine"],"chromium")
                self.assertEqual(len(children),2)
                with patch.dict(os.environ,{"MOSS_BROWSER_TOKEN":"other-token-"+"y"*32}):
                    with self.assertRaisesRegex(RuntimeError,"different credentials"):r.ensure_browser()
                self.assertEqual(len(children),2)
                r.setup_browser("stop")
                children[1].wait(timeout=5)
        finally:
            for child in children:
                if child.poll() is None:
                    child.terminate()
                    try:child.wait(timeout=5)
                    except Exception:child.kill();child.wait()
