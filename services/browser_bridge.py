#!/usr/bin/env python3
"""A private, single-session HTTP bridge for actual local or remote browser rendering."""
import argparse, base64, errno, hmac, io, json, os, sys, time, signal
from http.server import BaseHTTPRequestHandler, HTTPServer
from PIL import Image
from browser_engine import create
from browser_remote import RemoteControl
from graphical_browser import GraphicalChromium, WIDTH as DESKTOP_WIDTH, HEIGHT as DESKTOP_HEIGHT
from browser_geometry import PAGE_WIDTH, PAGE_HEIGHT, READER_WIDTH, READER_HEIGHT, PageGeometry, viewport_for_url, is_media_url, VIEW_WIDTH, VIEW_HEIGHT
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

def page_picture(raw,offset=0,overview=False,anchor=None):
    """Fit the real browser width and pan vertically, or fit the entire viewport.
    The same geometry transforms touch coordinates back to browser coordinates."""
    if not raw:raise RuntimeError("Browser returned no screenshot.")
    with Image.open(io.BytesIO(raw)) as source:
        source=source.convert("L")
        width,height=source.size
        scale=min(PAGE_WIDTH/width,PAGE_HEIGHT/height) if overview else PAGE_WIDTH/width
        sw,sh=max(1,round(width*scale)),max(1,round(height*scale))
        source=source.resize((sw,sh),getattr(Image,"Resampling",Image).LANCZOS)
        if isinstance(anchor,(float,int)) and 0<anchor<=1 and not overview:
            offset=round(anchor*sh)-PAGE_HEIGHT+5
        offset=min(max(0,offset),max(0,sh-PAGE_HEIGHT))
        left=(PAGE_WIDTH-sw)//2
        top=max(0,(PAGE_HEIGHT-sh)//2)
        page=Image.new("L",(PAGE_WIDTH,PAGE_HEIGHT),255)
        page.paste(source.crop((0,offset,sw,min(sh,offset+PAGE_HEIGHT))),(left,top))
        # Higher threshold preserves the coloured parts of logos on white.
        frame=encode_rgb565(page.point(lambda p: 255 if p>=195 else 0,mode="1"))
        return frame,PageGeometry(width,height,sw,sh,left,top,offset)


def desktop_picture(raw, pan_x=0, pan_y=0):
    """Show native pixels from a real desktop, with two-axis panning."""
    with Image.open(io.BytesIO(raw)) as source:
        source=source.convert("L")
        width,height=source.size
        x=max(0,min(pan_x,max(0,width-PAGE_WIDTH)))
        y=max(0,min(pan_y,max(0,height-PAGE_HEIGHT)))
        page=Image.new("L",(PAGE_WIDTH,PAGE_HEIGHT),255)
        page.paste(source.crop((x,y,min(width,x+PAGE_WIDTH),min(height,y+PAGE_HEIGHT))),(0,0))
        return encode_rgb565(page.point(lambda p: 255 if p>=195 else 0,mode="1")),PageGeometry(width,height,width,height,-x,0,y)

class Session:
    def __init__(self,args):self.args=args;self.engine=None;self.last_used=time.monotonic();self.stop=False;self.page_geometry=None;self.offset=0;self.overview=False;self.viewport=(VIEW_WIDTH,VIEW_HEIGHT);self.keep_alive=False;self.pan_x=0;self.remote=RemoteControl(self)
    def close(self):
        self.remote.release()
        if self.engine:self.engine.close();self.engine=None
        self.page_geometry=None;self.offset=0;self.pan_x=0;self.overview=False;self.viewport=(VIEW_WIDTH,VIEW_HEIGHT);self.keep_alive=False
    def resize_for(self,url):
        if not isinstance(url,str):return
        self.keep_alive=is_media_url(url) or url.startswith("https://accounts.google.com/")
        if getattr(self.engine,"graphical",False) is True:
            self.viewport=(DESKTOP_WIDTH,DESKTOP_HEIGHT)
            return
        viewport=viewport_for_url(url)
        if viewport!=self.viewport:
            self.engine.set_viewport(*viewport)
            self.viewport=viewport;self.offset=0
    def ensure_engine(self):
        if self.engine is None:
            print(f"Starting renderer: {self.args.engine}",flush=True)
            if self.args.engine == "chromium":
                self.engine=GraphicalChromium(self.args.executable,self.args.profile)
            else:
                self.engine=create(self.args.engine,self.args.executable,self.args.profile,self.args.driver_url)
            print(f"Renderer ready: {self.args.engine}",flush=True)
        return self.engine
    def execute(self,request):
        self.last_used=time.monotonic()
        if not isinstance(request,dict):raise ValueError("Expected a JSON object.")
        action=request.get("action");mode=request.get("mode","full")
        self.remote.expire()
        if isinstance(action,str) and action.startswith("remote_"):
            return self.remote.execute(request)
        if self.remote.owner:
            raise RuntimeError("PC account login is active. Return from the PC before using the browser on Moss.")
        if mode not in ("smart","full"):raise ValueError("Unknown browser mode.")
        if action=="close":self.close();return {"text":"Browser session closed."}
        if action not in ("navigate","reload","back","forward","scroll","scroll_x","click","type","type_submit","enter","view","zoom"):raise ValueError("Unknown browser action.")
        e=self.ensure_engine()
        graphical = getattr(e,"graphical",False) is True
        if graphical and mode == "smart":
            raise ValueError("Use Text mode for articles or Page mode for the graphical browser.")
        anchor=None;focus=""
        if action=="navigate":
            url=str(request.get("value",""))[:2048]
            self.resize_for(url);e.navigate(url);self.resize_for(e.current_url());self.offset=0;self.pan_x=0
            if mode=="full":anchor=e.search_anchor()
        elif action=="reload":e.reload();self.offset=0;self.pan_x=0
        elif action=="back":e.back();self.offset=0;self.pan_x=0
        elif action=="forward":e.forward();self.offset=0;self.pan_x=0
        elif action in ("scroll","scroll_x"):
            amount=int(request.get("value",0))
            if abs(amount)>1000:raise ValueError("Scroll out of range.")
            if graphical and action=="scroll_x" and self.page_geometry and not self.overview:
                max_x=max(0,self.page_geometry.width-PAGE_WIDTH)
                new_x=max(0,min(max_x,self.pan_x+amount))
                remaining=amount-(new_x-self.pan_x)
                self.pan_x=new_x
                if remaining:e.scroll_x(remaining)
            elif mode=="full" and action=="scroll" and self.page_geometry and not self.overview:
                geometry=self.page_geometry
                new_offset=max(0,min(geometry.max_offset,self.offset+amount))
                remaining=amount-(new_offset-self.offset)
                self.offset=new_offset
                if remaining:e.scroll(geometry.css_scroll(remaining))
            else:(e.scroll if action=="scroll" else e.scroll_x)(amount)
        elif action=="click":
            x,y=map(float,str(request["value"]).split(","))
            if not 0<=x<1 or not 0<=y<1:raise ValueError("Tap out of range.")
            if mode=="full" and self.page_geometry:x,y=self.page_geometry.tap(x,y)
            e.click(x,y)
            if mode=="full":focus=e.focus()
        elif action in ("type","type_submit"):
            e.type(str(request.get("value",""))[:2000])
            if action=="type_submit":e.enter();self.offset=0
        elif action=="zoom":
            self.overview=not self.overview;self.offset=0;self.pan_x=0
        elif action=="enter":e.enter();self.offset=0
        elif action!="view":raise ValueError("Unknown browser action.")
        if action in ("back","forward","click","enter","type_submit","reload"):
            self.resize_for(e.current_url())
        if mode=="full":
            if graphical and not self.overview:
                frame,self.page_geometry=desktop_picture(e.screenshot(),self.pan_x,self.offset)
            else:
                frame,self.page_geometry=page_picture(e.screenshot(),self.offset,self.overview,anchor)
            self.offset=self.page_geometry.offset
            return {"text":"","image":frame,"mode":"full",
                    "focus":focus if isinstance(focus,str) else ""}

        article=e.reader()
        return {"text":article.get("text",""),"title":article.get("title",""),"url":article.get("url",""),"links":article.get("links",[]),"image":picture(e.image(),READER_WIDTH,READER_HEIGHT),"mode":"smart"}
def handler(session,token):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,fmt,*args):pass
        def do_GET(self):
            if self.path!="/health":self.send_error(404);return
            if not hmac.compare_digest(self.headers.get("Authorization",""),"Bearer "+token):self.send_error(401);return
            raw=json.dumps({"engine":session.args.engine,"active":session.engine is not None,"display":"graphical" if session.args.engine=="chromium" else "headless"}).encode()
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
                if isinstance(locals().get("data"),dict) and str(data.get("action","")).startswith("remote_"):
                    print(f"Remote browser operation failed: {type(exc).__name__}",flush=True)
                    result={"error":"Remote browser operation failed. Check your selected field or reconnect."}
                else:
                    print(f"Browser error: {type(exc).__name__}: {exc}",flush=True)
                    result={"error":str(exc)[:1500]}
                status=422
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
            session.remote.expire()
            if session.engine and not session.keep_alive and time.monotonic()-session.last_used>180:session.close()
    except KeyboardInterrupt:pass
    finally:server.server_close();session.close()
if __name__=="__main__":main()
