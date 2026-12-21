import base64
import json
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"services"))

class BrowserAddressTests(unittest.TestCase):
    def test_normalization(self):
        from browser_address import normalize_url
        examples={
            "google.com":"https://www.google.com",
            "  Google.com/search?q=moss  ":"https://www.google.com/search?q=moss",
            "www.google.com":"https://www.google.com",
            "github.com":"https://github.com",
            "docs.python.org":"https://docs.python.org",
            "//example.org/path":"https://example.org/path",
            "http://192.168.1.20:8000":"http://192.168.1.20:8000",
            "https://google.com":"https://google.com",
            "localhost:8080":"https://localhost:8080",
        }
        for value,expected in examples.items():
            with self.subTest(value=value):self.assertEqual(normalize_url(value),expected)
        for value in ("","ftp://example.com","https://user:pass@example.com","two words","javascript:alert(1)","http://"):
            with self.subTest(value=value),self.assertRaises(ValueError):normalize_url(value)
    def test_query(self):
        from browser_address import navigation_target
        self.assertEqual(navigation_target("moss music"),"https://www.google.com/search?q=moss+music")
        self.assertEqual(navigation_target("google.com"),"https://www.google.com")
    def test_local_history(self):
        import browser_address
        with tempfile.TemporaryDirectory() as temp,patch.object(browser_address,"STATE",pathlib.Path(temp)):
            browser_address.remember("https://example.org/private?secret=123")
            browser_address.remember("http://localhost:8000")
            browser_address.remember("https://example.org/other")
            path=pathlib.Path(temp)/"browser-history.txt"
            self.assertEqual(path.read_text().splitlines(),["https://example.org","http://localhost:8000"])
            self.assertEqual(path.stat().st_mode&0o777,0o600)
            for i in range(40):browser_address.remember(f"https://site{i}.example")
            self.assertEqual(len(path.read_text().splitlines()),32)
    def test_both_javascript_modes_normalize_before_request(self):
        import browser_client
        from browser_geometry import PAGE_WIDTH,PAGE_HEIGHT
        for mode in ("smart","full"):
            reply={"text":"Loaded"}
            if mode=="full":reply["image"]=base64.b64encode(b"\xff"*(PAGE_WIDTH*PAGE_HEIGHT*2)).decode()
            with tempfile.TemporaryDirectory() as temp,patch.object(browser_client,"STATE",pathlib.Path(temp)),patch.object(browser_client,"ensure_browser"),patch.object(browser_client,"browser_token",return_value="secret"),patch.object(browser_client,"remember"),patch.object(browser_client,"request",return_value=(json.dumps(reply).encode(),"","")) as request:
                browser_client.browse(mode,"navigate","google.com")
                self.assertEqual(request.call_args.args[1]["value"],"https://www.google.com")
    def test_text_browser_normalizes(self):
        import browser
        with tempfile.TemporaryDirectory() as temp,patch.object(browser,"STATE",pathlib.Path(temp)),patch.object(browser,"remember"),patch.object(browser,"request",return_value=(b"Loaded","https://www.google.com","text/plain")) as request:
            self.assertEqual(browser.page("google.com"),"Loaded")
            self.assertEqual(request.call_args.args[0],"https://www.google.com")
