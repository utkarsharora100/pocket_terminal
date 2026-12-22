"""Hardware/OS smoke test for the real desktop and local noVNC transport."""
import io
import pathlib
import sys
import tempfile
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"services"))
from graphical_browser import GraphicalChromium, WIDTH, HEIGHT
from desktop_remote import DesktopRemote, is_listening

ready=threading.Event()
class Site(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/ready":
            ready.set()
            self.send_response(204);self.end_headers();return
        body=b"<html><title>Moss desktop check</title><h1>Live graphical browser</h1><script>fetch('/ready')</script></html>"
        self.send_response(200)
        self.send_header("Content-Type","text/html")
        self.end_headers()
        self.wfile.write(body)
    def log_message(self,*args):pass

with tempfile.TemporaryDirectory() as profile, ThreadingHTTPServer(("127.0.0.1",0),Site) as server:
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    browser=remote=None
    try:
        browser=GraphicalChromium(None,profile)
        browser.navigate(f"http://127.0.0.1:{server.server_port}/")
        assert ready.wait(20), "Chromium did not execute the fixture JavaScript."
        assert Image.open(io.BytesIO(browser.screenshot())).size == (WIDTH,HEIGHT)
        remote=DesktopRemote(browser)
        with urllib.request.urlopen(remote.info()["url"],timeout=5) as response:
            assert response.status == 200
        remote.close();remote=None
        assert not is_listening(5900) and not is_listening(6080)
        assert Image.open(io.BytesIO(browser.screenshot())).size == (WIDTH,HEIGHT)
        print("PASS: normal Chromium, real JavaScript, graphical screenshot and temporary noVNC server.")
    finally:
        if remote:remote.close()
        if browser:browser.close()
        server.shutdown();thread.join()
