"""Private on-demand browser runtime on the Pi; no remote computer required."""
import importlib.util, json, os, pathlib, secrets, shutil, subprocess, sys, time, urllib.request, urllib.error
import errno, fcntl, socket
from contextlib import contextmanager
from common import STATE,config,read_json,write_json,request
from browser_dependencies import wpe_problem, graphical_problem
ROOT=pathlib.Path(__file__).resolve().parent
BRIDGE_PORT=9877

def bridge_url():return f"http://127.0.0.1:{BRIDGE_PORT}"

@contextmanager
def runtime_lock(name):
    """Serialize bridge lifecycle operations across separate service processes."""
    with os.fdopen(os.open(STATE/name,os.O_CREAT|os.O_RDWR,0o600),"r+") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        try:yield
        finally:fcntl.flock(lock,fcntl.LOCK_UN)

def browser_token():
    env=os.environ.get("MOSS_BROWSER_TOKEN")
    if env:return env
    with runtime_lock("browser-token.lock"):
        stored=read_json("browser-secret.json",{})
        if not stored:
            stored={"token":secrets.token_urlsafe(32)};write_json("browser-secret.json",stored)
        return stored["token"]
def browser_engine():
    preferred=config().get("browser_engine","auto")
    if preferred in ("auto","chromium") and not graphical_problem():return "chromium"
    if preferred in ("auto","wpe") and not wpe_problem():return "wpe"
    return None

def engine_failure():
    preferred=config().get("browser_engine","auto")
    messages=[]
    if preferred in ("auto","wpe"):messages.append("WPE: "+(wpe_problem() or "available"))
    if preferred in ("auto","chromium"):messages.append("Chromium: "+(graphical_problem() or "available"))
    return "\n".join(messages)

def browser_health(strict=False):
    req=urllib.request.Request(bridge_url()+"/health",headers={"Authorization":"Bearer "+browser_token()})
    try:
        with urllib.request.urlopen(req,timeout=1) as r:
            state=json.load(r)
            if not isinstance(state,dict) or state.get("engine") not in ("wpe","chromium"):
                if strict:raise RuntimeError("Port is in use by a different service.")
                return None
            return state
    except urllib.error.HTTPError as exc:
        if strict and exc.code in (401,403):
            raise RuntimeError("Browser bridge is running with different credentials. Stop the old Moss bridge first.") from exc
        if strict and exc.code==404:
            raise RuntimeError("Port is occupied by another service.") from exc
        return None
    except (OSError,ValueError):return None

def port_in_use():
    # A bind probe also works when a listener's accept backlog is full.
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        try:sock.bind(("127.0.0.1",BRIDGE_PORT))
        except OSError as exc:
            if exc.errno==errno.EADDRINUSE:return True
            raise
        return False

def existing_bridge():
    state=browser_health(strict=True)
    if state:return state
    if not port_in_use():return None
    # A bridge processing a page can temporarily fail its health check.
    for _ in range(3):
        time.sleep(.25)
        state=browser_health(strict=True)
        if state:return state
        if not port_in_use():return None
    raise RuntimeError(f"Port {BRIDGE_PORT} is already in use. The browser may be busy or an old bridge may be running. Wait or stop the old bridge; no duplicate was started.")
def browser_failure(message):
    try:
        with (STATE/"browser.log").open("rb") as f:
            f.seek(0,os.SEEK_END);f.seek(max(0,f.tell()-1500));tail=f.read().decode("utf-8","replace").strip()
        last=[line.strip() for line in tail.splitlines() if line.strip()]
        if last:return message+"\n"+last[-1][:350]
    except OSError:pass
    return message

def ensure_browser():
    with runtime_lock("browser-lifecycle.lock"):
        return _ensure_browser()

def _ensure_browser():
    state=existing_bridge()
    if state:
        preferred=config().get("browser_engine","auto")
        if (preferred=="auto" or state["engine"]==preferred) and (state["engine"]!="chromium" or state.get("display")=="graphical"):return state
        _stop_browser()
    if not importlib.util.find_spec("PIL"):raise RuntimeError("Browser needs Pillow. Install python3-pil in the Pi environment running Moss.")
    engine=browser_engine()
    if not engine:raise RuntimeError(engine_failure())
    args=[sys.executable,str(ROOT/"browser_bridge.py"),"--engine",engine,"--port",str(BRIDGE_PORT)]
    if engine=="chromium":
        profile=STATE/"chromium-profile"
        profile.mkdir(mode=0o700,exist_ok=True)
        args+=["--executable",shutil.which("chromium") or shutil.which("chromium-browser"),"--profile",str(profile)]
    env=dict(os.environ,MOSS_BROWSER_TOKEN=browser_token())
    with (STATE/"browser.log").open("ab") as log:
        proc=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=log,stderr=log,env=env,start_new_session=True)
    try:
        for _ in range(30):
            health=browser_health(strict=True)
            if health:return health
            if proc.poll() is not None:
                if port_in_use():
                    state=existing_bridge()
                    if state:return state
                raise RuntimeError(browser_failure("Browser bridge exited. Check browser.log in Moss state."))
            time.sleep(.2)
        raise RuntimeError(browser_failure("Local browser bridge did not start."))
    except BaseException:
        if proc.poll() is None:
            proc.terminate()
            try:proc.wait(timeout=3)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
        raise
def _stop_browser():
    # Never send a shutdown request to an unverified listener.
    if not existing_bridge():return
    # The authenticated shutdown can wait behind an in-flight navigation.
    req=urllib.request.Request(bridge_url()+"/shutdown",data=b"{}",headers={"Authorization":"Bearer "+browser_token(),"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=45) as response:
            result=json.load(response)
        if result.get("text")!="Stopping.":raise RuntimeError("Port is occupied by a different service.")
    except (OSError,ValueError) as exc:
        raise RuntimeError("Could not stop the existing browser bridge. Check the browser port and browser.log.") from exc
    deadline=time.monotonic()+8
    while port_in_use():
        if time.monotonic()>=deadline:raise RuntimeError("Browser bridge is still shutting down. Try again shortly.")
        time.sleep(.2)

def setup_browser(action,value=""):
    if action=="status":
        installed=browser_engine();health=browser_health()
        state=health.get("engine") if health else ("busy / port occupied" if port_in_use() else "stopped")
        return f"Engine: {installed or 'missing'}\nBridge: {state}\nRendering: on demand, local Pi." + ("\n"+engine_failure() if not installed else "")
    if action=="start":
        health=ensure_browser()
        try:
            raw,_,_=request(bridge_url()+"/v1/browser",{"action":"view","mode":"full"},token=browser_token(),timeout=55)
        except urllib.error.HTTPError as exc:
            try:detail=json.loads(exc.read(10000)).get("error")
            except (ValueError,OSError):detail=None
            raise RuntimeError(detail or f"Browser HTTP {exc.code}") from exc
        except (TimeoutError,urllib.error.URLError) as exc:
            raise RuntimeError(browser_failure("Browser renderer startup timed out. Check browser.log.")) from exc
        if not json.loads(raw).get("image"):raise RuntimeError("Browser returned no rendered frame.")
        return "Real browser renderer ready: "+health["engine"]
    if action=="stop":
        with runtime_lock("browser-lifecycle.lock"):_stop_browser()
        return "Browser bridge stopped."
    if action=="engine":
        if value not in ("auto","chromium","wpe"):raise ValueError("Invalid engine.")
        with runtime_lock("browser-lifecycle.lock"):
            _stop_browser()
            from configuration import update
            update({"browser_engine":value})
        return "Browser preference: "+value+". Next page starts the selected engine."
    raise ValueError("Unknown setup action.")

def status():
    import platform
    parts=[platform.system()+" "+platform.machine(),"Browser engine: "+(browser_engine() or "not installed")]
    for label,cmd in (("Audio","mpv"),("Wi-Fi","nmcli"),("Bluetooth","bluetoothctl"),("OCR","tesseract")):
        parts.append(label+": "+("installed" if shutil.which(cmd) else "missing"))
    import math_ink
    try:math_ink.installation();parts.append("Math handwriting: ready")
    except RuntimeError:parts.append("Math handwriting: missing")
    parts.append("Symbolic math: "+("ready" if importlib.util.find_spec("sympy") else "missing"))
    return "\n".join(parts)
