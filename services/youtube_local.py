"""Supported visible YouTube IFrame player, hosted on the Pi's loopback interface."""
import collections, hmac, json, os, re, secrets, shutil, subprocess, sys, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit,parse_qs
from common import STATE,read_json,write_json,request
BASE="http://127.0.0.1:9878"
def token():
    saved=read_json("youtube-secret.json",{})
    if not saved:saved={"token":secrets.token_urlsafe(32)};write_json("youtube-secret.json",saved)
    return saved["token"]
def api(path,payload=None):
    raw,_,_=request(BASE+path,payload,token(),timeout=5)
    return json.loads(raw)
def call(action,value=""):
    if action=="start":
        if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            raise RuntimeError("YouTube needs a visible player at least 200×200. Connect HDMI and run Moss from a local graphical session.")
        browser=shutil.which("chromium") or shutil.which("chromium-browser")
        if not browser:raise RuntimeError("Install Chromium for the supported local YouTube player.")
        try:api("/state")
        except OSError:
            with (STATE/"youtube.log").open("ab") as log:
                child=subprocess.Popen([sys.executable,__file__,"serve"],stdin=subprocess.DEVNULL,stdout=log,stderr=log,start_new_session=True)
            for _ in range(25):
                try:api("/state");break
                except OSError:
                    if child.poll() is not None:raise RuntimeError("YouTube player service failed to start.")
                    time.sleep(.2)
            else:raise RuntimeError("YouTube player service did not start.")
        subprocess.Popen([browser,"--app="+BASE+"/player","--user-data-dir="+str(STATE/"youtube-browser")],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        return "Opened the official YouTube player on this Pi's graphical display. Interact with it once if prompted."
    if action=="status" or action=="now":
        s=api("/state")
        return f"{s.get('title') or 'No active video'}\nPlayer: {'visible and ready' if s.get('visible') else 'not visible / not ready'}\nPosition: {s.get('position',0)} sec"
    if action=="stop":
        api("/command",{"command":"stop"});return "Stop requested."
    args={"command":action}
    if action=="play" and value:
        if "://" in value:
            u=urlsplit(value)
            if u.hostname not in ("www.youtube.com","youtube.com","music.youtube.com","youtu.be"):raise ValueError("Use a YouTube video ID or watch URL.")
            value=u.path.strip("/") if u.hostname=="youtu.be" else parse_qs(u.query).get("v",[""])[0]
        if not re.fullmatch("[A-Za-z0-9_-]{11}",value):raise ValueError("Enter a valid YouTube video ID.")
        args["videoId"]=value
    elif action=="volume":
        n=int(value)
        if not 0<=n<=100:raise ValueError("Volume must be 0-100.")
        args["value"]=n
    elif action not in ("play","pause","stop","next"):raise ValueError("Unsupported YouTube command.")
    try:api("/command",args)
    except __import__("urllib.error",fromlist=["HTTPError"]).HTTPError as e:
        try:detail=json.loads(e.read()).get("error")
        except Exception:detail=None
        raise RuntimeError(detail or "Local YouTube player rejected the command.") from e
    return "Command queued for the visible official YouTube player."
HTML='''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Moss Mayhem YouTube</title></head>
<body style="font:16px system-ui;background:#f5f2df;color:#222;margin:12px"><h1>Moss Mayhem · YouTube</h1>
<p>Keep this player visible. Its normal YouTube controls and ads remain available.</p>
<div id="player"></div><p id="status">Connecting to YouTube…</p>
<script src="https://www.youtube.com/iframe_api"></script><script>
const token=__TOKEN__;let player,ready=false,visible=false;
async function api(path,body){const r=await fetch(path,{method:body===undefined?'GET':'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});if(!r.ok)throw Error(r.status);return r.json();}
function onYouTubeIframeAPIReady(){
 player=new YT.Player('player',{width:Math.max(200,Math.min(640,innerWidth-24)),height:Math.max(200,Math.min(360,innerHeight-170)),playerVars:{origin:location.origin,playsinline:1},events:{onReady:()=>{
 ready=true;new IntersectionObserver(e=>{visible=e[0].intersectionRatio>=0.5;},{threshold:[0,.5,1]}).observe(player.getIframe());
 document.getElementById('status').textContent='Player ready. Select a video using Moss Mayhem.';
 },onError:e=>document.getElementById('status').textContent='YouTube error '+e.data}});
}
let busy=false;
setInterval(async()=>{if(!ready||busy)return;busy=true;try{
 const shown=visible&&document.visibilityState==='visible'&&player.getIframe().getBoundingClientRect().width>=200&&player.getIframe().getBoundingClientRect().height>=200;
 const data=player.getVideoData()||{};
 await api('/report',{visible:shown,title:data.title||'',position:Math.floor(player.getCurrentTime()||0),state:player.getPlayerState()});
 if(!shown){if(player.getPlayerState()===1)player.pauseVideo();return;}
 const {commands}=await api('/poll');
 for(const c of commands){if(c.command==='play'){if(c.videoId)player.loadVideoById(c.videoId);else player.playVideo();}else if(c.command==='pause')player.pauseVideo();else if(c.command==='stop')player.stopVideo();else if(c.command==='next')player.nextVideo();else if(c.command==='volume')player.setVolume(c.value);}
 }catch(e){document.getElementById('status').textContent='Player connection: '+e.message;}finally{busy=false;}
},900);
</script></body></html>'''
def serve():
    key=token();queue=collections.deque(maxlen=20);state={};updated=0
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def answer(self,data,status=200,mime="application/json"):
            raw=data.encode() if isinstance(data,str) else json.dumps(data).encode()
            self.send_response(status);self.send_header("Content-Type",mime);self.send_header("Content-Length",str(len(raw)));self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.end_headers();self.wfile.write(raw)
        def valid_host(self):return self.headers.get("Host")=="127.0.0.1:9878"
        def authenticated(self):return self.valid_host() and hmac.compare_digest(self.headers.get("Authorization",""),"Bearer "+key)
        def do_GET(self):
            nonlocal updated
            if not self.valid_host():self.send_error(403);return
            if self.path=="/player":self.answer(HTML.replace("__TOKEN__",json.dumps(key)),mime="text/html; charset=utf-8");return
            if not self.authenticated():self.send_error(401);return
            if self.path=="/state":self.answer({**state,"visible":bool(state.get("visible") and time.monotonic()-updated<5)})
            elif self.path=="/poll":
                commands=list(queue);queue.clear();self.answer({"commands":commands})
            else:self.send_error(404)
        def do_POST(self):
            nonlocal updated
            if not self.authenticated():self.send_error(401);return
            try:
                n=int(self.headers.get("Content-Length",0))
                if not 0<n<12000:raise ValueError("Invalid request.")
                data=json.loads(self.rfile.read(n))
                if self.path=="/report":
                    state.update({k:data.get(k) for k in ("visible","title","position","state")});updated=time.monotonic()
                elif self.path=="/command":
                    if not state.get("visible") or time.monotonic()-updated>=5:raise ValueError("Open the visible local YouTube player first.")
                    if data.get("command") not in ("play","pause","stop","next","volume"):raise ValueError("Unknown command.")
                    if len(queue)==queue.maxlen:raise ValueError("Player command queue full.")
                    queue.append(data)
                else:self.send_error(404);return
                self.answer({"ok":True})
            except Exception as e:self.answer({"error":str(e)},422)
    HTTPServer(("127.0.0.1",9878),Handler).serve_forever()
if __name__=="__main__" and len(sys.argv)==2 and sys.argv[1]=="serve":serve()
