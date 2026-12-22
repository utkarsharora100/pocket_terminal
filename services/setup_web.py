"""Temporary, TLS-protected LAN configuration server; no public listener by default."""
import contextlib
import fcntl
import hashlib
import hmac
import html
import ipaddress
import json
import os
import pathlib
import re
import secrets
import socket
import ssl
import subprocess
import sys
import tempfile
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit
from common import STATE, config, read_json, write_json

PORT=8443
TTL=600
STATUS="setup-web-active.json"
RESULT="setup-web-result.json"
STOP="setup-web.stop"
KEYS=("lm_token","soloist_key","spotify_token","youtube_key")
STYLE="""body{font:16px system-ui;background:#edf0e4;color:#243728;margin:auto;max-width:680px;padding:24px}
main{background:#fff;border:1px solid #a3b19b;border-radius:14px;padding:24px}h1{font-size:26px}label{display:block;margin:14px 0 5px}
input,select{box-sizing:border-box;width:100%;padding:10px;border:1px solid #a3b19b;border-radius:6px;font:inherit}
input[type=checkbox]{width:auto}button{background:#304c38;color:white;padding:12px 20px;border:0;border-radius:7px;font:inherit;margin-top:18px}
small{display:block;color:#4c5e4c}fieldset{border:1px solid #a3b19b;margin:18px 0;padding:14px}legend{font-weight:bold}"""
def page(body):
    return ("<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            "<title>Moss Mayhem setup</title><style>"+STYLE+"</style><main><h1>Moss Mayhem · Setup</h1>"+body+"</main></html>").encode()

def escaped(value):
    return html.escape(str(value),quote=True)

def lan_ip():
    def usable(ip):
        addr=ipaddress.ip_address(ip)
        return addr.version==4 and addr.is_private and not (addr.is_loopback or addr.is_link_local or addr.is_multicast or addr.is_unspecified)
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
            # Route selection only, no packets sent.
            sock.connect(("192.0.2.1",9));ip=sock.getsockname()[0]
            if usable(ip):return ip
    except OSError:pass
    # A Pi connected directly to a PC may have no default internet route.
    try:
        devices=json.loads(subprocess.check_output(["ip","-j","-4","addr","show","up","scope","global"],text=True,timeout=4))
        for dev in devices:
            for info in dev.get("addr_info",[]):
                ip=info.get("local","")
                if ip and usable(ip):return ip
    except (OSError,subprocess.SubprocessError,ValueError):pass
    raise ValueError("Connect the Pi to a private local network first.")

@contextlib.contextmanager
def lock(name,blocking=True):
    with os.fdopen(os.open(STATE/name,os.O_RDWR|os.O_CREAT,0o600),"r+") as fd:
        fcntl.flock(fd,fcntl.LOCK_EX|(0 if blocking else fcntl.LOCK_NB))
        try:yield
        finally:fcntl.flock(fd,fcntl.LOCK_UN)

def active():
    try:
        with lock("setup-web-server.lock",blocking=False):return False
    except BlockingIOError:return True

def status():
    state=read_json(STATUS,{}) if active() else {}
    if state and state["expires"]>time.time():
        return ("Open on PC:\n"+state["url"]+"\nCode: "+state["code"]+
                "\nVerify TLS certificate SHA-256:\n"+state["fingerprint"]+
                "\nCloses after save or 10 minutes.")
    result=read_json(RESULT,{})
    return "Setup website stopped. "+result.get("message","Start to create a temporary pairing code.")

def validate(form):
    """Validate all values before saving. No user-provided URLs are fetched here."""
    def one(key,default=""):return form.get(key,[default])[0].strip()
    current=config()
    endpoint=one("endpoint",current.get("endpoint",""))
    if endpoint:
        parsed=urlsplit(endpoint)
        if parsed.scheme not in ("http","https") or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment or len(endpoint)>300 or any(ord(ch)<32 for ch in endpoint):
            raise ValueError("Enter an HTTP(S) LM Studio URL without embedded credentials.")
        if parsed.port is not None and not 1<=parsed.port<=65535:raise ValueError("Invalid port.")
    model=one("model",current.get("model",""))
    if len(model)>200 or any(ord(ch)<32 for ch in model):raise ValueError("Invalid model ID.")
    theme=one("theme",current.get("theme","Forest"))
    ocr=one("ocr",current.get("ocr","local"))
    engine=one("engine",current.get("browser_engine","chromium"))
    if theme not in ("Forest","Moon","Rain") or ocr not in ("local","online") or engine not in ("chromium","wpe","auto"):
        raise ValueError("Invalid appearance, OCR or browser choice.")
    current.update(endpoint=endpoint,model=model,theme=theme,ocr=ocr,browser_engine=engine)
    credentials=read_json("connection-secrets.json",{})
    youtube=read_json("music-secrets.json",{})
    for key in KEYS:
        value=one(key);clear=one("clear_"+key)=="yes"
        if clear and value:raise ValueError("Clear or replace a credential, not both.")
        target=youtube if key=="youtube_key" else credentials
        if clear:target.pop(key,None)
        elif value:
            if key=="youtube_key":
                if not re.fullmatch(r"[A-Za-z0-9_-]{20,100}",value):raise ValueError("Invalid YouTube key.")
            elif len(value)>4096 or any(ord(ch)<33 or ord(ch)>126 for ch in value):raise ValueError("Invalid credential format.")
            target[key]=value
    return current,credentials,youtube

def settings_form(token):
    c=config()
    def select(name,options,value):
        return f'<select name="{name}">'+''.join(f'<option{" selected" if x==value else ""}>{x}</option>' for x in options)+'</select>'
    def secret(name,label):
        return f'<label>{label}<input type=password name="{name}" autocomplete=new-password maxlength=4096></label><label><input type=checkbox name="clear_{name}" value=yes> Clear stored value</label>'
    return page(f'<p>Connected to your Pi. Changes are stored locally; restart Moss to apply appearance and browser preference.</p>'
        f'<form method=post action=/save><input type=hidden name=session value="{escaped(token)}">'
        f'<fieldset><legend>AI connection</legend><label>LM Studio URL<input name=endpoint placeholder="http://192.168.1.10:1234/v1" value="{escaped(c.get("endpoint",""))}"></label>'
        f'<label>Model ID (blank selects the first model)<input name=model value="{escaped(c.get("model",""))}"></label>'
        +secret("lm_token","Optional LM Studio authentication token")+'<small>HTTP model endpoints do not encrypt prompts or tokens; use a trusted LAN or HTTPS.</small></fieldset><fieldset><legend>Device preferences</legend>'
        +'<label>Theme</label>'+select("theme",("Forest","Moon","Rain"),c.get("theme","Forest"))
        +'<label>Handwriting OCR</label>'+select("ocr",("local","online"),c.get("ocr","local"))
        +'<label>Browser engine</label>'+select("engine",("chromium","auto","wpe"),c.get("browser_engine","chromium"))
        +'</fieldset><fieldset><legend>Optional legacy music API credentials</legend><small>Not needed for the official music websites. Soloist needs its separately supported binary; Spotify access tokens expire. Blank fields keep existing credentials.</small>'
        +secret("soloist_key","Spotify Soloist API key")+secret("spotify_token","Spotify Web API access token")
        +secret("youtube_key","YouTube Data API key")+'</fieldset><button>Save and close setup</button></form>')

class SetupServer(HTTPServer):
    allow_reuse_address=True
    def __init__(self,address,context,code):
        super().__init__(address,Handler);self.context=context;self.code=code
        self.session="";self.attempts=0;self.done=False
        self.origin=f"https://{self.server_address[0]}:{self.server_address[1]}"
        self.timeout=.5
    def get_request(self):
        conn,address=super().get_request();conn.settimeout(5)
        try:return self.context.wrap_socket(conn,server_side=True),address
        except (OSError,ssl.SSLError):conn.close();raise

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass  # Never record request bodies or credentials.
    def reply(self,status,body):
        self.send_response(status)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers()
        try:self.wfile.write(body)
        except OSError:pass
    def valid_host(self):
        return self.headers.get("Host")==self.server.origin.split("://",1)[1]
    def do_GET(self):
        if not self.valid_host() or self.path!="/":self.reply(404,page("<p>Not found.</p>"));return
        self.reply(200,page("<p>Enter the pairing code on your Pi display. This server is temporary.</p>"
            "<form method=post action=/pair><label>Pairing code<input name=code type=password inputmode=numeric maxlength=8 required></label><button>Connect</button></form>"))
    def do_POST(self):
        s=self.server
        if not self.valid_host() or self.headers.get("Origin")!=s.origin:
            self.reply(403,page("<p>Invalid origin. Open the exact address shown on Moss.</p>"));return
        try:n=int(self.headers.get("Content-Length","0"))
        except ValueError:n=0
        if not 0<n<=24000 or self.headers.get_content_type()!="application/x-www-form-urlencoded":
            self.reply(400,page("<p>Invalid request.</p>"));return
        try:form=parse_qs(self.rfile.read(n).decode("utf-8"),keep_blank_values=True,max_num_fields=30)
        except (ValueError,UnicodeError):self.reply(400,page("<p>Invalid form.</p>"));return
        if self.path=="/pair":
            if s.session:
                self.reply(403,page("<p>Already paired. Restart setup on Moss if needed.</p>"));return
            if not hmac.compare_digest(form.get("code",[""])[0].encode(),s.code.encode()):
                s.attempts+=1
                self.reply(403,page("<p>Invalid code. Return to the setup address to try again.</p>"))
                if s.attempts>=5:s.done=True
                return
            s.session=secrets.token_urlsafe(32)
            self.reply(200,settings_form(s.session));return
        if self.path!="/save" or not s.session or not hmac.compare_digest(form.get("session",[""])[0].encode(),s.session.encode()):
            self.reply(403,page("<p>Pair from Moss first.</p>"));return
        try:
            current,credentials,youtube=validate(form)
            write_json("connection-secrets.json",credentials)
            write_json("music-secrets.json",youtube)
            write_json("settings.json",current)
            write_json(RESULT,{"message":"Settings saved. Restart Moss to apply all preferences."})
        except ValueError as exc:
            self.reply(400,page("<p>"+escaped(exc)+"</p><p>Use your browser Back button to edit the form.</p>"));return
        except OSError:
            self.reply(500,page("<p>Could not write settings. Check Pi storage.</p>"));return
        self.reply(200,page("<p>Saved. The configuration server is now closed.</p><p>Restart Moss to apply all preferences.</p>"))
        s.done=True

def serve():
    with lock("setup-web-server.lock",blocking=False):
        (STATE/STOP).unlink(missing_ok=True)
        try:
            ip=lan_ip()
            with tempfile.TemporaryDirectory(prefix="setup-tls-",dir=STATE) as temp:
                cert=pathlib.Path(temp)/"cert.pem";key=pathlib.Path(temp)/"key.pem"
                subprocess.run(["openssl","req","-x509","-nodes","-newkey","rsa:2048","-days","1","-subj","/CN=Moss Mayhem Setup",
                    "-addext","subjectAltName=IP:"+ip,"-keyout",str(key),"-out",str(cert)],check=True,capture_output=True,timeout=25)
                context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);context.minimum_version=ssl.TLSVersion.TLSv1_2
                context.load_cert_chain(cert,key)
                fingerprint=hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert.read_text())).hexdigest().upper()
                code=f"{secrets.randbelow(100000000):08d}"
                with SetupServer((ip,PORT),context,code) as server:
                    deadline=time.monotonic()+TTL
                    write_json(STATUS,{"url":server.origin,"code":code,"fingerprint":":".join(fingerprint[i:i+2] for i in range(0,64,2)),"expires":time.time()+TTL})
                    while not server.done and time.monotonic()<deadline and not (STATE/STOP).exists():
                        server.handle_request()
        finally:
            (STATE/STATUS).unlink(missing_ok=True);(STATE/STOP).unlink(missing_ok=True)

def call(action):
    if action=="status":return status()
    if action=="stop":
        if active():(STATE/STOP).touch(mode=0o600)
        return "Setup website closing."
    if action!="start":raise ValueError("Unknown setup website action.")
    with lock("setup-web-launch.lock"):
        if active():return status()
        (STATE/STATUS).unlink(missing_ok=True);(STATE/RESULT).unlink(missing_ok=True)
        with (STATE/"setup-web.log").open("ab") as log:
            child=subprocess.Popen([sys.executable,__file__,"serve"],stdin=subprocess.DEVNULL,stdout=log,stderr=log,start_new_session=True)
        for _ in range(150):
            if active() and (STATE/STATUS).exists():return status()
            if child.poll() is not None:break
            time.sleep(.2)
        if child.poll() is None:child.terminate()
        raise RuntimeError("Setup website did not start. Check setup-web.log and your Wi-Fi.")
if __name__=="__main__":
    if sys.argv[1:]==["serve"]:serve()
