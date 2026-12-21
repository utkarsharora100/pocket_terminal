"""Run on the actual installed browser engine (no browser mock)."""
import argparse, pathlib, threading, sys
from urllib.parse import urlsplit, parse_qs
from PIL import Image
import io, html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"services"))
from browser_engine import create
from browser_geometry import PAGE_WIDTH,PAGE_HEIGHT
from browser_bridge import page_picture
import base64
class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        query=parse_qs(urlsplit(self.path).query).get("q",[""])[0]
        body=b"""<!doctype html><title>Actual JS test</title><form style="margin:0"><input type="search" name="q" style="width:140px;height:30px" aria-label="Search"></form><article id="a"><h1>Real browser engine</h1><p>Readability article content initialized using JavaScript.</p></article><script>
        setTimeout(()=>{document.getElementById('a').innerHTML+='<p>JAVASCRIPT_EXECUTED_MOSS</p>'+('<p>Native browser content generated for a real reader test.</p>'.repeat(20));},150);
        </script>"""
        self.send_response(200);self.send_header("Content-Type","text/html");self.end_headers();self.wfile.write(body+b"<p>"+html.escape(query).encode()+b"</p>")
    def log_message(self,*args):pass
p=argparse.ArgumentParser();p.add_argument("--engine",choices=("wpe","chromium"),default="chromium");p.add_argument("--executable");args=p.parse_args()
server=ThreadingHTTPServer(("127.0.0.1",0),Page);threading.Thread(target=server.serve_forever,daemon=True).start()
engine=None
try:
    engine=create(args.engine,args.executable)
    engine.navigate("http://127.0.0.1:"+str(server.server_port))
    article=engine.reader();assert "JAVASCRIPT_EXECUTED_MOSS" in article["text"],article
    raw=engine.screenshot();assert raw.startswith(b"\x89PNG")
    frame,geometry=page_picture(raw)
    assert len(base64.b64decode(frame))==PAGE_WIDTH*PAGE_HEIGHT*2
    print("Renderer screenshot geometry:",geometry)
    if args.engine=="chromium":
        engine.set_viewport(200,200)
        assert Image.open(io.BytesIO(engine.screenshot())).size==(200,200)
        engine.click(.25,.12)
        assert engine.focus()=="search",engine.focus()
        engine.type("moss test query")
        engine.enter()
        assert "q=moss+test+query" in engine.current_url(),engine.current_url()
    print("PASS: actual JavaScript execution, Readability, real screenshot and Chromium search submission.")
finally:
    if engine:engine.close()
    server.shutdown();server.server_close()
