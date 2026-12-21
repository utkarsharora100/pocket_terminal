#!/usr/bin/env python3
"""A private, single-session HTTP bridge for actual local or remote browser rendering."""
import argparse, base64, errno, hmac, io, json, os, sys, time, signal
from http.server import BaseHTTPRequestHandler, HTTPServer
from PIL import Image
from browser_engine import create
from browser_geometry import PAGE_WIDTH, PAGE_HEIGHT, READER_WIDTH, READER_HEIGHT
def encode_rgb565(pixels):
    data=pixels.get_flattened_data() if hasattr(pixels,"get_flattened_data") else pixels.getdata()
    return base64.b64encode(bytes(v for p in data for v in ((255,255) if p else (0,0)))).decode()

def picture(raw,width,height):
    if not raw:return None
    with Image.open(io.BytesIO(raw)) as im:
        im=im.convert("L")
        im.thumbnail((width,height));canvas=Image.new("L",(width,height),255)
        canvas.paste(im,((width-im.width)//2,(height-im.height)//2))
        return encode_rgb565(canvas.convert("1"))

def page_picture(raw):
    """Keep real page pixels at 1:1 scale. Crop or pad only if a renderer
    cannot honor the requested viewport; keep the tap coordinate transform."""
    if not raw:raise RuntimeError("Browser returned no screenshot.")
    with Image.open(io.BytesIO(raw)) as source:
        source=source.convert("L")
        width,height=source.size
        visible_w,visible_h=min(width,PAGE_WIDTH),min(height,PAGE_HEIGHT)
        page=Image.new("L",(PAGE_WIDTH,PAGE_HEIGHT),255)
        page.paste(source.crop((0,0,visible_w,visible_h)),(0,0))
        # Hard monochrome threshold avoids dithering noise on text and UI.
        frame=encode_rgb565(page.point(lambda p: 255 if p>=160 else 0,mode="1"))
        return frame,(width,height,visible_w,visible_h)

class Session:
    def __init__(self,args):self.args=args;self.engine=None;self.last_used=time.monotonic();self.stop=False;self.page_geometry=None
    def close(self):
        if self.engine:self.engine.close();self.engine=None
        self.page_geometry=None
    def execute(self,request):
        self.last_used=time.monotonic()
        if not isinstance(request,dict):raise ValueError("Expected a JSON object.")
        action=request.get("action");mode=request.get("mode","full")
        if mode not in ("smart","full"):raise ValueError("Unknown browser mode.")
        if action=="close":self.close();return {"text":"Browser session closed."}
        if action not in ("navigate","reload","back","forward","scroll","scroll_x","click","type","enter","view"):raise ValueError("Unknown browser action.")
        if self.engine is None:
            print(f"Starting renderer: {self.args.engine}",flush=True)
            self.engine=create(self.args.engine,self.args.executable,self.args.profile,self.args.driver_url)
            print(f"Renderer ready: {self.args.engine}",flush=True)
        e=self.engine
        if action=="navigate":e.navigate(str(request.get("value",""))[:2048])
        elif action=="reload":e.reload()
        elif action=="back":e.back()
        elif action=="forward":e.forward()
        elif action in ("scroll","scroll_x"):
            amount=int(request.get("value",0))
            if abs(amount)>1000:raise ValueError("Scroll out of range.")
            (e.scroll if action=="scroll" else e.scroll_x)(amount)
        elif action=="click":
            x,y=map(float,str(request["value"]).split(","))
            if not 0<=x<1 or not 0<=y<1:raise ValueError("Tap out of range.")
            if mode=="full" and self.page_geometry:
                w,h,vw,vh=self.page_geometry
                px,py=x*PAGE_WIDTH,y*PAGE_HEIGHT
                if px>=vw or py>=vh:raise ValueError("Tap is outside the rendered page.")
                x,y=px/w,py/h
            e.click(x,y)
        elif action=="type":e.type(str(request.get("value",""))[:2000])
        elif action=="enter":e.enter()
        elif action!="view":raise ValueError("Unknown browser action.")
        if mode=="full":
            frame,self.page_geometry=page_picture(e.screenshot())
            return {"text":"","image":frame,"mode":"full"}

        article=e.reader()
        return {"text":article.get("text",""),"title":article.get("title",""),"url":article.get("url",""),"links":article.get("links",[]),"image":picture(e.image(),READER_WIDTH,READER_HEIGHT),"mode":"smart"}
def handler(session,token):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,fmt,*args):pass
        def do_GET(self):
            if self.path!="/health":self.send_error(404);return
            if not hmac.compare_digest(self.headers.get("Authorization",""),"Bearer "+token):self.send_error(401);return
            raw=json.dumps({"engine":session.args.engine,"active":session.engine is not None}).encode()
            try:
                self.send_response(200);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
            except (BrokenPipeError,ConnectionResetError):pass
        def do_POST(self):
            if self.path not in ("/v1/browser","/shutdown"):self.send_error(404);return
            if not hmac.compare_digest(self.headers.get("Authorization",""),"Bearer "+token):
                self.send_error(401);return
            try:
                n=int(self.headers.get("Content-Length",0))
                if n<=0 or n>16000:raise ValueError("Invalid request length.")
                data=json.loads(self.rfile.read(n))
                if self.path=="/shutdown":session.stop=True;result={"text":"Stopping."}
                else:result=session.execute(data)
                status=200
            except Exception as exc:
                print(f"Browser error: {type(exc).__name__}: {exc}",flush=True)
                result={"error":str(exc)[:1500]};status=422
            raw=json.dumps(result,ensure_ascii=False).encode()
            self.send_response(status);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(raw)));self.end_headers()
            try:self.wfile.write(raw)
            except (BrokenPipeError,ConnectionResetError):pass
    return Handler
def main():
    p=argparse.ArgumentParser();p.add_argument("--engine",choices=["chromium","wpe"],default="chromium")
    p.add_argument("--executable");p.add_argument("--profile");p.add_argument("--driver-url")
    p.add_argument("--host",default="127.0.0.1");p.add_argument("--port",type=int,default=9877)
    args=p.parse_args();token=os.environ.get("MOSS_BROWSER_TOKEN","")
    if len(token)<24:sys.exit("Set MOSS_BROWSER_TOKEN to a random secret of at least 24 characters.")
    if args.host not in ("127.0.0.1","localhost"):sys.exit("Bind on loopback; use an SSH tunnel for remote access.")
    session=Session(args)
    try:server=HTTPServer((args.host,args.port),handler(session,token))
    except OSError as exc:
        if exc.errno==errno.EADDRINUSE:sys.exit(f"Browser bridge port {args.port} is already in use.")
        raise
    # TERM from the operating system should close the engine and its driver.
    def stop(signum,frame):session.stop=True
    signal.signal(signal.SIGTERM,stop)
    try:
        print(f"Browser bridge: {args.engine} on {args.host}:{server.server_port}",flush=True);server.timeout=1
        while not session.stop:
            server.handle_request()
            if session.engine and time.monotonic()-session.last_used>180:session.close()
    except KeyboardInterrupt:pass
    finally:server.server_close();session.close()
if __name__=="__main__":main()
