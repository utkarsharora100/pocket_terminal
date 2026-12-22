"""Exercise actual HTTPS, certificate verification and persistent settings."""
import http.cookiejar
import http.client
import re
import ipaddress
import pathlib
import shutil
import ssl
import sys
import tempfile
import threading
import time
import unittest
import urllib.request
import urllib.error
from urllib.parse import urlencode
from unittest.mock import patch

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"services"))
import common
import configuration
from setup_portal import network, tls, onboarding, lifecycle
from setup_portal.server import SetupServer
from setup_portal.session import PairingSession, REMOTE_SETUP_SECONDS


@unittest.skipUnless(shutil.which("openssl"),"openssl not installed")
class SetupWebTest(unittest.TestCase):
    def test_tls_pairing_and_private_credentials(self):
        with tempfile.TemporaryDirectory() as temp:
            path=pathlib.Path(temp)
            target=network.LanTarget("127.0.0.1",ipaddress.ip_network("127.0.0.0/8"))
            ctx,fingerprint=tls.create(target,path)
            self.assertEqual(len(fingerprint.split(":")),32)
            client=ssl.create_default_context(cafile=str(path/"cert.pem"))
            cookies=http.cookiejar.CookieJar()
            opener=urllib.request.build_opener(urllib.request.HTTPSHandler(context=client),urllib.request.HTTPCookieProcessor(cookies))
            session=PairingSession(code="12345678")
            with patch.object(common,"STATE",path),SetupServer(target,0,ctx,session) as server:
                def loop():
                    while not session.done:server.handle_request()
                worker=threading.Thread(target=loop,daemon=True)
                worker.start()
                def request(route,fields=None,origin=True,headers=None):
                    hdr={"Origin":server.origin} if origin else {}
                    hdr.update(headers or {})
                    req=urllib.request.Request(server.origin+route,data=urlencode(fields).encode() if fields is not None else None,headers=hdr)
                    with opener.open(req,timeout=10) as r:return r.read().decode()
                try:
                    page=request("/")
                    self.assertIn("Pairing code",page)
                    self.assertIn('name="code" type="text"',page)
                    nonce=re.search(r'name="pair_nonce" value="([^"]+)"',page).group(1)
                    self.assertEqual(nonce,session.pair_nonce)
                    self.assertEqual(opener.open(server.origin).headers["Referrer-Policy"],"same-origin")
                    # HTTP on the same port redirects to HTTPS, but never accepts a form.
                    plain=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
                    try:
                        plain.request("GET","/")
                        response=plain.getresponse()
                        self.assertEqual(response.status,303)
                        self.assertEqual(response.getheader("Location"),server.origin+"/")
                        response.read()
                        plain.request("POST","/pair",urlencode({"code":"12345678","pair_nonce":nonce}),{"Content-Type":"application/x-www-form-urlencoded"})
                        response=plain.getresponse()
                        self.assertEqual(response.status,400)
                        response.read()
                        self.assertFalse(session.cookie)
                    finally:plain.close()
                    self.assertIn("background",request("/static/setup.css"))
                    self.assertIn("Pairing code",request("/settings"))
                    with self.assertRaises(urllib.error.HTTPError):request("/",headers={"Host":"evil.example"})
                    self.assertIn("Pairing code",request("/pair",{"code":"12345678"},False))
                    self.assertFalse(session.cookie)
                    with self.assertRaises(urllib.error.HTTPError):request("/pair",{"code":"12345678","pair_nonce":nonce},headers={"Origin":"https://evil.example"})
                    with self.assertRaises(urllib.error.HTTPError):request("/pair",{"code":"12345678","pair_nonce":nonce},headers={"Origin":"null","Sec-Fetch-Site":"cross-site"})
                    self.assertEqual(session.attempts,0)
                    with self.assertRaises(urllib.error.HTTPError) as wrong:
                        request("/pair",{"code":"bad","pair_nonce":nonce})
                    self.assertIn("4 attempts left",wrong.exception.read().decode())
                    # Browsers with privacy policies may send a null Origin.
                    body=request("/pair",{"code":"12345678","pair_nonce":nonce},headers={"Origin":"null"})
                    self.assertIn("Welcome to Moss",body)
                    self.assertIn("value=\""+session.csrf+"\"",body)
                    self.assertIn("LM Studio URL",request("/settings/ai"))
                    self.assertTrue(next(iter(cookies)).secure)
                    self.assertEqual(next(iter(cookies)).name, "__Host-MossSetupTLS")
                    self.assertLessEqual(next(iter(cookies)).expires, time.time()+600)
                    self.assertIn("Welcome to Moss",request("/save",{"csrf":"bad","theme":"Rain"},False))
                    with self.assertRaises(urllib.error.HTTPError):request("/save",{"csrf":session.csrf,"theme":"Rain"},headers={"Origin":"https://evil.example"})
                    with self.assertRaises(urllib.error.HTTPError):request("/save",{"csrf":session.csrf,"theme":"invalid"})
                    self.assertFalse((path/"settings.json").exists())
                    self.assertTrue(onboarding.pending())
                    # The connection check uses a real local HTTP endpoint;
                    # no internet, provider account or Pi hardware is needed.
                    from http.server import BaseHTTPRequestHandler, HTTPServer
                    class Models(BaseHTTPRequestHandler):
                        def do_GET(self):
                            if self.path!="/v1/models" or self.headers.get("Authorization")!="Bearer example-token":
                                self.send_error(403);return
                            self.send_response(200);self.end_headers()
                            self.wfile.write(b'{"data":[{"id":"test-model"}]}')
                        def log_message(self,*args):pass
                    with HTTPServer(("127.0.0.1",0),Models) as model_server:
                        model_worker=threading.Thread(target=model_server.serve_forever,daemon=True);model_worker.start()
                        endpoint=f"http://127.0.0.1:{model_server.server_port}/v1"
                        try:
                            body=request("/check",{"csrf":session.csrf,"endpoint":endpoint,"lm_token":"example-token"})
                            self.assertIn("test-model",body)
                            self.assertNotIn("example-token",body)
                            self.assertFalse((path/"settings.json").exists())
                        finally:model_server.shutdown();model_worker.join()
                    body=request("/save",{"csrf":session.csrf,"endpoint":endpoint,"model":"local","theme":"Rain","ocr":"local","browser_engine":"chromium","lm_token":"example-token","youtube_key":"abcdefghijklmno123456789"},False)
                    self.assertIn("Settings saved",body)
                    self.assertFalse(onboarding.pending())
                    self.assertIn("already completed",lifecycle.call("first-run"))
                    self.assertEqual(common.config()["theme"],"Rain")
                    self.assertEqual(configuration.credential("lm_token"),"example-token")
                    self.assertNotIn("_credentials",common.config())
                    self.assertEqual((path/"settings.json").stat().st_mode&0o777,0o600)
                finally:
                    session.closed=True
                    worker.join(timeout=3)

    def test_ssh_tunnel_setup_is_loopback_only(self):
        lan=network.LanTarget("192.168.1.2",ipaddress.ip_network("192.168.1.0/24"))
        with self.assertRaises(ValueError):
            SetupServer(lan,0,None,PairingSession())
        with tempfile.TemporaryDirectory() as temp,patch.object(common,"STATE",pathlib.Path(temp)):
            target=network.LanTarget("127.0.0.1",ipaddress.ip_network("127.0.0.0/8"))
            session=PairingSession(code="12345678")
            with SetupServer(target,0,None,session) as server:
                self.assertEqual(server.server_address[0],"127.0.0.1")
                self.assertTrue(server.origin.startswith("http://127.0.0.1:"))
                worker=threading.Thread(target=server.serve_forever,daemon=True)
                worker.start()
                try:
                    cookies=http.cookiejar.CookieJar()
                    opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookies))
                    def post(route,fields):
                        req=urllib.request.Request(server.origin+route,data=urlencode(fields).encode(),
                                                   headers={"Origin":server.origin})
                        with opener.open(req,timeout=5) as response:return response.read().decode()
                    with opener.open(server.origin,timeout=5) as response:
                        page=response.read().decode()
                    nonce=re.search(r'name="pair_nonce" value="([^"]+)"',page).group(1)
                    self.assertIn("Welcome to Moss",post("/pair",{"code":"12345678","pair_nonce":nonce}))
                    with opener.open(server.origin+"/settings/accounts",timeout=5) as response:
                        self.assertIn("Sign in from PC",response.read().decode())
                    with patch("setup_portal.remote_login.execute",side_effect=[{"ready":True},{"password":"test-only","url":"http://127.0.0.1:6080/vnc.html"},{"ready":False}]) as remote:
                        original_expiry=session.expires
                        original_cookie=next(iter(cookies)).value
                        page=post("/remote-open",{"csrf":session.csrf,"provider":"spotify"})
                        self.assertGreater(session.expires,original_expiry)
                        self.assertGreater(session.remaining_seconds(),REMOTE_SETUP_SECONDS-5)
                        self.assertEqual(next(iter(cookies)).value,original_cookie)
                        self.assertGreater(next(iter(cookies)).expires,time.time()+REMOTE_SETUP_SECONDS-5)
                        session.pair_expires=time.monotonic()-1
                        self.assertIsNone(session.pair("12345678"))
                        self.assertFalse(session.done)
                        self.assertIn("Open live desktop",page)
                        self.assertIn("test-only",page)
                        self.assertIn("http://127.0.0.1:6080/vnc.html",page)
                        self.assertEqual(remote.call_args_list[0].args,(session.csrf,"remote_open","spotify"))
                        self.assertEqual(remote.call_args_list[1].args,(session.csrf,"remote_info"))
                        self.assertIn("Sign in from PC",post("/remote-end",{"csrf":session.csrf}))
                        self.assertEqual(remote.call_args_list[2].args,(session.csrf,"remote_end"))
                    self.assertIn("Settings saved",post("/save",{"csrf":session.csrf,"theme":"Rain"}))
                    self.assertEqual(configuration.snapshot()["theme"],"Rain")
                    self.assertFalse(onboarding.pending())
                finally:
                    server.shutdown()
                    worker.join()

    def test_basic_lan_portal_rejects_secrets_and_launches_fixed_providers(self):
        target=network.LanTarget("127.0.0.1",ipaddress.ip_network("127.0.0.0/8"))
        with self.assertRaises(ValueError):
            SetupServer(target,0,None,PairingSession(),"lan")
        # Exercise actual HTTP in an isolated local test; permit loopback as
        # the test network only, without weakening production LAN selection.
        with tempfile.TemporaryDirectory() as temp,patch.object(common,"STATE",pathlib.Path(temp)),patch.object(network,"PRIVATE",(target.subnet,)):
            session=PairingSession(code="12345678")
            with SetupServer(target,0,None,session,"lan") as server:
                worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
                cookies=http.cookiejar.CookieJar()
                opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookies))
                def post(route,fields):
                    req=urllib.request.Request(server.origin+route,data=urlencode(fields).encode(),headers={"Origin":server.origin})
                    with opener.open(req,timeout=5) as r:return r.read().decode()
                try:
                    with opener.open(server.origin,timeout=5) as r:page=r.read().decode()
                    nonce=re.search(r'name="pair_nonce" value="([^"]+)"',page).group(1)
                    body=post("/pair",{"code":"12345678","pair_nonce":nonce})
                    self.assertIn("Local HTTP",body)
                    self.assertIn("YouTube Music",body)
                    def get(route, client=None):
                        with (client or opener).open(server.origin+route,timeout=5) as r:return r.read().decode()
                    self.assertIn("Google Calendar",get("/settings/accounts"))
                    self.assertNotIn("Sign in from PC</button>",get("/settings/accounts"))
                    with patch("setup_portal.remote_login.execute") as remote:
                        with self.assertRaises(urllib.error.HTTPError):
                            post("/remote-open",{"csrf":session.csrf,"provider":"spotify"})
                        with self.assertRaises(urllib.error.HTTPError):
                            post("/remote-end",{"csrf":session.csrf})
                        remote.assert_not_called()
                    original=session.cookie
                    self.assertIn("Welcome to Moss",post("/pair",{"code":"12345678","pair_nonce":"stale"}))
                    self.assertEqual(session.cookie,original)
                    previous=opener
                    new_cookies=http.cookiejar.CookieJar()
                    opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(new_cookies))
                    self.assertIn("Pairing code",get("/settings"))
                    page=get("/")
                    nonce=re.search(r'name="pair_nonce" value="([^"]+)"',page).group(1)
                    with self.assertRaises(urllib.error.HTTPError):post("/pair",{"code":"bad","pair_nonce":nonce})
                    self.assertEqual(session.cookie,original)
                    self.assertIn("Welcome to Moss",post("/pair",{"code":"12345678","pair_nonce":"old-nonce"}))
                    self.assertNotEqual(session.cookie,original)
                    self.assertEqual(next(iter(new_cookies)).name,"MossSetupLAN")
                    self.assertFalse(next(iter(new_cookies)).secure)
                    self.assertEqual(next(iter(new_cookies)).get_nonstandard_attr("SameSite"),"Lax")
                    self.assertIn("Pairing code",get("/settings",previous))
                    self.assertEqual(len(cookies),0)
                    self.assertEqual(len(new_cookies),1)
                    # Stale forms must not replace a working session cookie.
                    self.assertIn("Welcome to Moss",post("/save",{"csrf":"old","section":"device","theme":"Rain"}))
                    self.assertFalse((pathlib.Path(temp)/"settings.json").exists())
                    self.assertEqual(len(new_cookies),1)
                    for section in ("overview","accounts","ai","device","local","developer","diagnostics"):
                        page=get("/settings/"+section)
                        self.assertEqual(page.count('aria-current="page"'),1)
                        self.assertNotIn('name="lm_token"',page)
                        self.assertNotIn('name="youtube_key"',page)
                        self.assertNotIn('name="spotify_token"',page)
                    with opener.open(server.origin+"/static/forest.svg",timeout=5) as art:
                        self.assertEqual(art.headers.get_content_type(),"image/svg+xml")
                        self.assertIn(b"<svg",art.read())
                    with self.assertRaises(urllib.error.HTTPError) as invalid:
                        get("/settings/nonexistent")
                    self.assertEqual(invalid.exception.code,404)
                    self.assertNotIn('name="lm_token"',body)
                    self.assertNotIn('name="youtube_key"',body)
                    self.assertNotIn('name="spotify_token"',body)
                    with self.assertRaises(urllib.error.HTTPError):
                        post("/save",{"csrf":session.csrf,"lm_token":"secret","theme":"Rain"})
                    self.assertFalse((pathlib.Path(temp)/"settings.json").exists())
                    with self.assertRaises(urllib.error.HTTPError):
                        post("/launch",{"csrf":session.csrf,"provider":"https://evil.example"})
                    self.assertIn("Requested YouTube Music",post("/launch",{"csrf":session.csrf,"provider":"youtube"}))
                    self.assertEqual((pathlib.Path(temp)/"account-open.txt").read_text(),"https://music.youtube.com/\n")
                    self.assertIn("Settings saved",post("/save",{"csrf":session.csrf,"section":"device","theme":"Rain"}))
                    self.assertEqual(configuration.snapshot()["theme"],"Rain")
                    self.assertTrue(onboarding.pending())
                    self.assertFalse(session.done)
                    self.assertIn("Google Calendar",get("/settings/accounts"))
                    self.assertIn("Setup complete",post("/finish",{"csrf":session.csrf}))
                    self.assertFalse(onboarding.pending())
                    self.assertEqual(len(new_cookies),0)
                finally:
                    server.shutdown();worker.join()


    def test_restart_clears_stale_cookie_and_ignores_legacy_tls_cookie(self):
        target=network.LanTarget("127.0.0.1",ipaddress.ip_network("127.0.0.0/8"))
        with tempfile.TemporaryDirectory() as temp,patch.object(common,"STATE",pathlib.Path(temp)),patch.object(network,"PRIVATE",(target.subnet,)):
            jar=http.cookiejar.CookieJar()
            jar.set_cookie(http.cookiejar.Cookie(
                version=0,name="MossSetup",value="obsolete-secure-token",
                port=None,port_specified=False,domain="127.0.0.1",
                domain_specified=False,domain_initial_dot=False,path="/",
                path_specified=True,secure=True,expires=None,discard=True,
                comment=None,comment_url=None,rest={"HttpOnly":None}))
            opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
            for code in ("12345678","01234567"):
                session=PairingSession(code=code)
                with SetupServer(target,0,None,session,"lan") as server:
                    worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
                    try:
                        # An old tab submitted after restart gets an actual 303
                        # and a new form, not an error or an authentication bypass.
                        connection=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
                        try:
                            connection.request("POST","/pair",urlencode({"code":code,"pair_nonce":"old-nonce"}),{"Content-Type":"application/x-www-form-urlencoded"})
                            response=connection.getresponse()
                            self.assertEqual(response.status,303)
                            self.assertEqual(response.getheader("Location"),"/")
                            self.assertIn("Max-Age=0",response.getheader("Set-Cookie"))
                            response.read()
                        finally:connection.close()
                        self.assertEqual(session.attempts,0)
                        self.assertFalse(session.cookie)
                        # No cookie from a former server should survive the pairing page.
                        with opener.open(server.origin,timeout=5) as r:page=r.read().decode()
                        self.assertEqual([c.name for c in jar],["MossSetup"])
                        nonce=re.search(r'name="pair_nonce" value="([^"]+)"',page).group(1)
                        data=urlencode({"code":code,"pair_nonce":nonce}).encode()
                        req=urllib.request.Request(server.origin+"/pair",data=data,headers={"Origin":server.origin})
                        with opener.open(req,timeout=5) as r:self.assertIn("Welcome to Moss",r.read().decode())
                        current=next(c for c in jar if c.name=="MossSetupLAN")
                        self.assertEqual(current.value,session.cookie)
                        self.assertNotEqual(current.value,code)
                        # A browser that refuses cookies stops at a clear
                        # diagnostic rather than silently looping to pairing.
                        no_cookies=urllib.request.build_opener()
                        with self.assertRaises(urllib.error.HTTPError) as blocked:
                            no_cookies.open(server.origin+"/settings?paired=1",timeout=5)
                        self.assertIn("Browser did not retain",blocked.exception.read().decode())
                    finally:
                        server.shutdown();worker.join()

    def test_certificate_reused_on_same_address(self):
        with tempfile.TemporaryDirectory() as temp:
            root=pathlib.Path(temp)
            target=network.LanTarget("127.0.0.1",ipaddress.ip_network("127.0.0.0/8"))
            _,first=tls.persistent(target,root)
            _,second=tls.persistent(target,root)
            self.assertEqual(first,second)
            cert=next(root.glob("*/cert.pem"))
            self.assertEqual(cert.with_name("key.pem").stat().st_mode & 0o777,0o600)
            changed=network.LanTarget("127.0.0.2",target.subnet)
            _,third=tls.persistent(changed,root)
            self.assertNotEqual(first,third)

    def test_skip_is_persistent_and_does_not_start_listener(self):
        with tempfile.TemporaryDirectory() as temp,patch.object(common,"STATE",pathlib.Path(temp)):
            self.assertTrue(onboarding.pending())
            self.assertIn("skipped",lifecycle.call("skip"))
            self.assertFalse(onboarding.pending())
            self.assertFalse(lifecycle.active())
            self.assertIn("already completed",lifecycle.call("first-run"))
            self.assertFalse(lifecycle.active())

    def test_validation_and_migration(self):
        with tempfile.TemporaryDirectory() as temp,patch.object(common,"STATE",pathlib.Path(temp)):
            for endpoint in ("file:///tmp/a","http://user:pass@localhost","http://localhost:99999"):
                with self.assertRaises(ValueError):configuration.update({"endpoint":endpoint})
            common.write_json("connection-secrets.json",{"lm_token":"legacy","unrelated":"keep"})
            common.write_json("music-secrets.json",{"youtube_key":"abcdefghijklmno123456789"})
            self.assertEqual(configuration.credential("lm_token"),"legacy")
            with self.assertRaises(ValueError):configuration.update({"endpoint":"http://new:1234"})
            configuration.update({"theme":"Moon"})
            self.assertEqual(common.read_json("connection-secrets.json",{}),{"unrelated":"keep"})
            self.assertEqual(common.read_json("music-secrets.json",{}),{})
            configuration.update({"endpoint":"http://new:1234"},{"lm_token":None})
            self.assertIsNone(configuration.credential("lm_token"))
            self.assertEqual(configuration.snapshot()["theme"],"Moon")

    def test_attempt_limit_and_network_selection(self):
        session=PairingSession(code="12345678")
        for _ in range(5):self.assertIsNone(session.pair("bad"))
        self.assertTrue(session.done)
        self.assertIsNone(session.pair("12345678"))
        self.assertTrue(PairingSession(ttl=0).done)
        devices=[{"ifname":name,"addr_info":[{"family":"inet","local":address,"prefixlen":24}]}
                 for name,address in (("tun0","10.0.0.8"),("wlan0","192.168.1.9"),("eth0","192.168.2.4"))]
        self.assertEqual(network.choose_target(devices,"192.168.2.4").address,"192.168.2.4")
        self.assertEqual(network.choose_target(devices,"10.0.0.8").address,"192.168.1.9")


if __name__=="__main__":
    unittest.main()
