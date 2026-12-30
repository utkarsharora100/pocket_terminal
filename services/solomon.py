"""Solomon's local script workshop. HTTP clients may edit and validate drafts;
only the local device CLI can approve an immutable revision for execution."""
import ctypes
import fcntl
import hashlib
import http.server
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import selectors
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time

ROOT = Path(os.environ.get("SOLOMON_STATE", Path.home()/".local/share/solomon"))
ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
DRAFTS = ROOT/"drafts"
DRAFTS.mkdir(mode=0o700, exist_ok=True)
LIMIT = 12000
PORT = 8766
ID = re.compile(r"[a-f0-9]{64}")
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _.-]{0,31}")
ART_CATALOG = json.loads(Path(__file__).with_name("solomon_art_catalog.json").read_text())
ART = frozenset(item["id"] for item in ART_CATALOG)
MOTION_CATALOG = json.loads(Path(__file__).with_name("solomon_motion_catalog.json").read_text())
MAX_DRAFTS = 64
PRIVATE = [ipaddress.ip_network(s) for s in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16")]
def private(ip):
    try: return any(ipaddress.ip_address(ip) in net for net in PRIVATE)
    except ValueError: return False

def write(path, data):
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(data,f,ensure_ascii=False)
        os.replace(tmp,path)
    finally:
        Path(tmp).unlink(missing_ok=True)

def read(path, default=None):
    try: return json.loads(path.read_text())
    except FileNotFoundError: return default

def get(key):
    if not ID.fullmatch(key): raise ValueError("Invalid revision.")
    doc = read(DRAFTS/(key+".json"))
    if not doc: raise ValueError("Revision not found.")
    if digest(doc["name"],doc["art"],doc["source"])!=key:
        raise ValueError("Revision hash mismatch.")
    return doc

def digest(name, art, source):
    return hashlib.sha256(json.dumps([name,art,source],ensure_ascii=False).encode()).hexdigest()

def compile_script(source, marker):
    """Standalone directives are executable stage markers, not shell arguments.
    Put them at command boundaries, never inside quotes or here-documents."""
    if not isinstance(source,str) or len(source.encode())>LIMIT or "\0" in source:
        raise ValueError("Script must be UTF-8 text under 12 KB.")
    lines = source.replace("\r\n","\n").splitlines()
    if any("\r" in l for l in lines): raise ValueError("Use LF line endings.")
    stages = []
    result = []
    if sum(1 for line in lines if re.match(r"\s*#@",line))>64: raise ValueError("Maximum 64 directives.")
    for num,line in enumerate(lines,1):
        directive = re.fullmatch(r"(\s*)#@(?:solomon\s+)?(stage|progress|message)\s+(.+)",line)
        if not directive:
            if re.match(r"\s*#@",line): raise ValueError(f"Unknown directive at line {num}.")
            result.append(line); continue
        # Prefix must parse as a complete top-level shell program. This prevents
        # replacing apparent directives inside quoted strings or here-documents.
        prefix="\n".join(lines[:num-1])+"\n"
        if num>1 and lines[num-2].endswith("\\"):
            raise ValueError(f"Line {num}: directive after continuation.")
        check=subprocess.run(["/bin/bash","--noprofile","--norc","-n"],input=prefix,text=True,capture_output=True,timeout=3,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
        if check.returncode or check.stderr:
            raise ValueError(f"Line {num}: put directives between complete top-level commands.")
        indent,kind,value = directive.groups()
        if kind == "progress":
            if not re.fullmatch(r"(?:[0-9]|[1-9][0-9]|100)",value):
                raise ValueError(f"Progress must be 0–100 on line {num}.")
            event = ["progress",int(value)]
        else:
            try: words=shlex.split(value)
            except ValueError as e: raise ValueError(f"Line {num}: {e}") from e
            if len(words)!=1 or not words[0] or len(words[0])>100 or any(ord(c)<32 for c in words[0]):
                raise ValueError(f"Line {num}: use a single quoted string (max 100 characters).")
            if kind=="stage":
                stages.append(words[0])
                event=["stage",len(stages),words[0]]
            else: event=["message",words[0]]
        result.append(indent+"printf '%s\\n' "+shlex.quote(marker+json.dumps(event,ensure_ascii=True,separators=(",",":"))))
    return "\n".join(result)+"\n",stages

def validate(source):
    compiled, stages=compile_script(source,"SOLOMON:CHECK:")
    checks=[]
    for label,body in (("Bash source",source),("Compiled Bash",compiled)):
        p=subprocess.run(["/bin/bash","--noprofile","--norc","-n"],input=body,text=True,capture_output=True,timeout=5,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
        checks.append({"check":label,"ok":p.returncode==0,"output":p.stderr[:4000] or "Syntax OK"})
        if p.returncode: return {"ok":False,"checks":checks,"stages":stages}
    if shutil.which("shellcheck"):
        p=subprocess.run(["shellcheck","-s","bash","-"],input=compiled,text=True,capture_output=True,timeout=10)
        checks.append({"check":"ShellCheck","ok":p.returncode==0,"output":(p.stdout+p.stderr)[:4000] or "No findings"})
    else: checks.append({"check":"ShellCheck","ok":None,"output":"Not installed; syntax checks completed."})
    return {"ok":True,"checks":checks,"stages":stages}

def save(name,art,source):
    if not isinstance(name,str) or not NAME.fullmatch(name): raise ValueError("Name: 1–32 letters, numbers, spaces, dots or dashes.")
    if art not in ART: raise ValueError("Choose an instrument.")
    checks=validate(source)
    if not checks["ok"]: raise ValueError("Fix Bash syntax before saving.")
    key=digest(name,art,source)
    path=DRAFTS/(key+".json")
    if not path.exists() and len(list(DRAFTS.glob("*.json")))>=MAX_DRAFTS:
        raise ValueError("Workshop full (64 revisions); remove an old revision.")
    doc={"id":key,"name":name,"art":art,"source":source,"stages":checks["stages"],"created":time.time()}
    write(path,doc)
    return doc

def trusted(key):
    return key in read(ROOT/"approved.json",[])
def approve(key):
    get(key)
    keys=read(ROOT/"approved.json",[])
    if key not in keys: write(ROOT/"approved.json",(keys+[key])[-MAX_DRAFTS:])
    return start(key)
def revoke(key):
    write(ROOT/"approved.json",[k for k in read(ROOT/"approved.json",[]) if k!=key])
    return "Approval revoked"

def listing():
    return sorted((read(p) for p in DRAFTS.glob("*.json")),key=lambda d:d["created"],reverse=True)

def status():
    state=read(ROOT/"run.json",{"state":"idle","id":"","stage":0,"total":0,"progress":-1,"message":"No active script","log":"","exit":None})
    if state["state"]=="running":
        with (ROOT/"run.lock").open("a") as lock:
            try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError: pass
            else:
                state.update(state="failed",message="Runner interrupted",exit=-1)
                write(ROOT/"run.json",state)
    return state

def detached(*args):
    return subprocess.Popen([sys.executable,str(Path(__file__).resolve()),*args],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True,close_fds=True)

def restricted():
    # A local approval does not grant sudo/root, even with a setuid executable.
    if ctypes.CDLL(None,use_errno=True).prctl(38,1,0,0,0)!=0:
        raise OSError(ctypes.get_errno(),"PR_SET_NO_NEW_PRIVS failed")

def worker(key,runid):
    if os.geteuid()==0: raise PermissionError("Run Solomon as an unprivileged user.")
    with (ROOT/"run.lock").open("a") as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: return
        doc=get(key)
        marker="SOLOMON:"+secrets.token_hex(16)+":"
        code,stages=compile_script(doc["source"],marker)
        state={"state":"running","runid":runid,"id":key,"name":doc["name"],"stage":0,"total":len(stages),"progress":-1,"message":"Starting","log":"","exit":None}
        stop=ROOT/"stop"
        stop.unlink(missing_ok=True)
        write(ROOT/"run.json",state)
        script=None
        p=None
        selector=None
        reason=None
        try:
            with tempfile.NamedTemporaryFile(dir=ROOT,suffix=".sh",mode="w",delete=False) as f:
                f.write(code);script=f.name
            p=subprocess.Popen(["/bin/bash","--noprofile","--norc",script],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True,preexec_fn=restricted,env={"PATH":"/usr/local/bin:/usr/bin:/bin","HOME":str(Path.home()),"LANG":"C.UTF-8"},cwd=Path.home())
            selector=selectors.DefaultSelector()
            selector.register(p.stdout,selectors.EVENT_READ)
            buffer=b""
            deadline=time.monotonic()+3600
            last_write=0.0
            dirty=False
            def consume(raw):
                nonlocal dirty
                line=raw.decode("utf-8","replace").rstrip("\r")
                if line.startswith(marker):
                    try:
                        event=json.loads(line[len(marker):])
                        if event[0]=="stage": state.update(stage=event[1],message=event[2])
                        elif event[0]=="progress": state["progress"]=event[1]
                        elif event[0]=="message": state["message"]=event[1]
                    except (ValueError,IndexError,TypeError): pass
                else:
                    state["log"]=(state["log"]+line+"\n")[-8000:]
                dirty=True
            while True:
                if stop.exists() or time.monotonic()>deadline:
                    reason="Stopped" if stop.exists() else "Time limit reached"
                    break
                if selector.select(.25):
                    chunk=os.read(p.stdout.fileno(),4096)
                    if not chunk: break
                    buffer+=chunk
                    while b"\n" in buffer:
                        line,buffer=buffer.split(b"\n",1);consume(line)
                    if len(buffer)>8192: consume(buffer);buffer=b""
                if dirty and time.monotonic()-last_write>=.25:
                    write(ROOT/"run.json",state);last_write=time.monotonic();dirty=False
                if p.poll() is not None and not selector.select(0): break
            if buffer: consume(buffer)
            if reason:
                os.killpg(p.pid,signal.SIGTERM)
                try: p.wait(timeout=2)
                except subprocess.TimeoutExpired: os.killpg(p.pid,signal.SIGKILL)
            code=p.wait(timeout=3)
            state.update(state="stopped" if reason else "done" if code==0 else "failed",exit=code,message=reason or ("Complete" if code==0 else f"Exit {code}"))
            if code==0 and not reason: state["progress"]=100
        except Exception as exc:
            state.update(state="failed",message=str(exc)[:160],exit=-1)
        finally:
            if p is not None:
                try: os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError: pass
                p.wait()
            if selector: selector.close()
            if p is not None and p.stdout: p.stdout.close()
            if script: Path(script).unlink(missing_ok=True)
            stop.unlink(missing_ok=True)
            write(ROOT/"run.json",state)

def start(key):
    get(key)
    if os.geteuid()==0: raise PermissionError("Run Solomon as a normal user.")
    if status()["state"]=="running": raise ValueError("A script is already running.")
    runid=secrets.token_hex(12)
    detached("worker",key,runid)
    for _ in range(30):
        time.sleep(.05)
        s=status()
        if s.get("runid")==runid and s["state"]!="idle": return "Run accepted"
    raise RuntimeError("Runner failed to start.")

def local_ip():
    out=subprocess.check_output(["hostname","-I"],text=True,timeout=3)
    return next((s for s in out.split() if private(s)),None)

def portal():
    ip=local_ip()
    if not ip: raise ValueError("Connect to private Wi-Fi first.")
    info=read(ROOT/"portal.json",{})
    if info.get("ip")==ip and info.get("pid"):
        try:
            with socket.create_connection((ip,PORT),timeout=.3): return f"http://{ip}:{PORT}"
        except OSError: pass
    detached("serve",ip)
    for _ in range(20):
        time.sleep(.1)
        try:
            with socket.create_connection((ip,PORT),timeout=.2): return f"http://{ip}:{PORT}"
        except OSError: pass
    raise RuntimeError("Portal failed to bind.")

class Handler(http.server.BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(5)
        super().setup()
    def log_message(self,*args): pass
    def send(self,status,payload,kind="application/json"):
        raw=json.dumps(payload,ensure_ascii=False).encode() if kind=="application/json" else payload
        self.send_response(status);self.send_header("Content-Type",kind+"; charset=utf-8")
        self.send_header("Content-Length",str(len(raw)));self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff");self.send_header("X-Frame-Options","DENY")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers();self.wfile.write(raw)
    def allowed(self):
        host=f"{self.server.server_address[0]}:{PORT}"
        return private(self.client_address[0]) and self.headers.get("Host")==host
    def do_GET(self):
        if not self.allowed(): return self.send(403,{"error":"Local network only."})
        if self.path=="/": return self.send(200,Path(__file__).with_name("solomon_portal.html").read_bytes(),"text/html")
        if self.path=="/api/list": return self.send(200,listing())
        if self.path=="/api/art": return self.send(200,ART_CATALOG)
        if self.path=="/api/motions": return self.send(200,MOTION_CATALOG)
        if self.path=="/api/status": return self.send(200,status())
        self.send(404,{"error":"Not found."})
    def do_POST(self):
        host=f"http://{self.server.server_address[0]}:{PORT}"
        if not self.allowed() or self.headers.get("Origin")!=host or self.headers.get("Content-Type")!="application/json":
            return self.send(403,{"error":"Same-origin local requests only."})
        try:
            length=int(self.headers.get("Content-Length","0"))
            if not 0<length<=LIMIT*6: raise ValueError("Request too large.")
            data=json.loads(self.rfile.read(length))
            if self.path=="/api/validate": result=validate(data["source"])
            elif self.path=="/api/save": result=save(data["name"],data["art"],data["source"])
            elif self.path=="/api/delete":
                key=data["id"];get(key)
                if status()["state"]=="running" and status()["id"]==key: raise ValueError("Running revision.")
                (DRAFTS/(key+".json")).unlink();result={"ok":True}
            else: return self.send(404,{"error":"Not found."})
            self.send(200,result)
        except (ValueError,KeyError,TypeError,TimeoutError,subprocess.TimeoutExpired) as e:
            self.send(400,{"error":str(e)})

def serve(ip):
    if not private(ip): raise ValueError("Private LAN address required.")
    server=http.server.HTTPServer((ip,PORT),Handler)
    server.timeout=1
    stop=ROOT/"portal-stop";stop.unlink(missing_ok=True)
    write(ROOT/"portal.json",{"ip":ip,"pid":os.getpid()})
    try:
        while not stop.exists(): server.handle_request()
    finally:
        server.server_close();(ROOT/"portal.json").unlink(missing_ok=True);stop.unlink(missing_ok=True)

def clean(s):
    return "".join(c if 32<=ord(c)<127 else " " for c in str(s))

def call(action,key=""):
    if action=="list": return "\n".join(f'{d["id"]}\t{d["name"]}\t{d["art"]}\t{int(trusted(d["id"]))}' for d in listing()) or "Empty workshop"
    if action=="review": return get(key)["source"]
    if action=="approve": return approve(key)
    if action=="revoke": return revoke(key)
    if action=="run":
        if not trusted(key): raise PermissionError("Review this revision on-device first.")
        return start(key)
    if action=="stop": (ROOT/"stop").touch();return "Stop requested"
    if action=="status":
        s=status();return "\t".join(map(str,[s["state"],s["stage"],s["total"],s["progress"],clean(s["message"])]))
    if action=="log": return status()["log"] or "No output yet."
    if action=="portal": return portal()
    if action=="portal-stop": (ROOT/"portal-stop").touch();return "Portal closed"
    raise ValueError("Unknown Solomon action.")

if __name__=="__main__":
    try:
        if sys.argv[1]=="worker": worker(sys.argv[2],sys.argv[3])
        elif sys.argv[1]=="serve": serve(sys.argv[2])
        else: print(call(*sys.argv[1:]))
    except Exception as e:
        print("Error: "+str(e),file=sys.stderr);sys.exit(1)
