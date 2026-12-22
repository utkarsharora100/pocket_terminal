"""Real TLS server test: pin the generated certificate and exercise pairing/save."""
import json, pathlib, shutil, ssl, subprocess, sys, tempfile, threading, unittest, urllib.request, urllib.error
from urllib.parse import urlencode
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"services"))
import setup_web,common

@unittest.skipUnless(shutil.which("openssl"),"openssl not installed")
class SetupWebTest(unittest.TestCase):
    def test_tls_pairing_and_private_credentials(self):
        with tempfile.TemporaryDirectory() as temp:
            path=pathlib.Path(temp);cert=path/"cert.pem";key=path/"key.pem"
            subprocess.run(["openssl","req","-x509","-nodes","-newkey","rsa:2048","-days","1","-subj","/CN=Moss test","-addext","subjectAltName=IP:127.0.0.1","-keyout",str(key),"-out",str(cert)],check=True,capture_output=True)
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(cert,key)
            client=ssl.create_default_context(cafile=str(cert))
            with patch.object(common,"STATE",path),patch.object(setup_web,"STATE",path),setup_web.SetupServer(("127.0.0.1",0),ctx,"12345678") as server:
                def loop():
                    while not server.done:server.handle_request()
                worker=threading.Thread(target=loop,daemon=True);worker.start()
                def request(route,fields=None,origin=True):
                    headers={"Origin":server.origin} if origin else {}
                    if fields is not None:headers["Content-Type"]="application/x-www-form-urlencoded"
                    req=urllib.request.Request(server.origin+route,data=urlencode(fields).encode() if fields is not None else None,headers=headers)
                    with urllib.request.urlopen(req,context=client,timeout=4) as r:return r.read().decode()
                try:
                    self.assertIn("Pairing code",request("/"))
                    with self.assertRaises(urllib.error.HTTPError):request("/pair",{"code":"bad"})
                    with self.assertRaises(urllib.error.HTTPError):request("/pair",{"code":"12345678"},False)
                    body=request("/pair",{"code":"12345678"})
                    self.assertIn("LM Studio URL",body)
                    self.assertIn("value=\""+server.session+"\"",body)
                    with self.assertRaises(urllib.error.HTTPError):request("/save",{"session":"bad","theme":"Rain"})
                    self.assertIn("Saved",request("/save",{"session":server.session,"endpoint":"http://192.168.1.2:1234/v1","model":"local","theme":"Rain","ocr":"local","engine":"chromium","lm_token":"example-token","youtube_key":"abcdefghijklmno123456789"}))
                    self.assertEqual(common.config()["theme"],"Rain")
                    self.assertEqual(common.read_json("connection-secrets.json",{})["lm_token"],"example-token")
                    self.assertEqual((path/"connection-secrets.json").stat().st_mode&0o777,0o600)
                finally:
                    server.done=True;worker.join(timeout=2)
    def test_validation(self):
        with tempfile.TemporaryDirectory() as temp,patch.object(common,"STATE",pathlib.Path(temp)):
            for endpoint in ("file:///tmp/a","http://user:pass@localhost","http://localhost:99999"):
                with self.assertRaises(ValueError):setup_web.validate({"endpoint":[endpoint]})
