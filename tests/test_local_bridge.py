import json, os, pathlib, subprocess, sys, tempfile, time, unittest, urllib.request, urllib.error
ROOT=pathlib.Path(__file__).resolve().parents[1]
class LocalBridge(unittest.TestCase):
    def test_health_auth_and_shutdown(self):
        import socket
        with socket.socket() as s:s.bind(("127.0.0.1",0));port=s.getsockname()[1]
        with tempfile.TemporaryDirectory() as temp:
            key="test-only-"+("z"*32)
            env=dict(os.environ,MOSS_STATE=temp,MOSS_BROWSER_TOKEN=key)
            child=subprocess.Popen([sys.executable,str(ROOT/"services/browser_bridge.py"),"--port",str(port)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
            url=f"http://127.0.0.1:{port}"
            def call(path,payload=None,auth=True):
                headers={"Authorization":"Bearer "+key} if auth else {}
                req=urllib.request.Request(url+path,data=json.dumps(payload).encode() if payload is not None else None,headers=headers)
                with urllib.request.urlopen(req,timeout=2) as r:return json.load(r)
            try:
                for _ in range(30):
                    try:health=call("/health");break
                    except OSError:time.sleep(.1)
                else:self.fail("Browser bridge did not start.")
                self.assertFalse(health["active"])
                with self.assertRaises(urllib.error.HTTPError) as cm:call("/health",auth=False)
                self.assertEqual(cm.exception.code,401)
                with self.assertRaises(urllib.error.HTTPError) as cm:call("/v1/browser",{"action":"bogus","mode":"smart"})
                self.assertEqual(cm.exception.code,422)
                self.assertEqual(call("/v1/browser",{"action":"close","mode":"smart"})["text"],"Browser session closed.")
                call("/shutdown",{})
                self.assertEqual(child.wait(timeout=5),0)
            finally:
                if child.poll() is None:child.terminate();child.wait(timeout=5)
                child.stderr.close()
    def test_local_youtube_without_display(self):
        with tempfile.TemporaryDirectory() as temp:
            env=dict(os.environ,MOSS_STATE=temp);env.pop("DISPLAY",None);env.pop("WAYLAND_DISPLAY",None)
            result=subprocess.run([sys.executable,str(ROOT/"services/main.py"),"youtube","start"],env=env,capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0);self.assertIn("visible player",result.stderr)
