"""Private on-demand browser runtime on the Pi; no remote computer required."""
import importlib.util, json, os, pathlib, secrets, shutil, subprocess, sys, time, urllib.request, urllib.error
from common import STATE,config,read_json,write_json,request
ROOT=pathlib.Path(__file__).resolve().parent
def browser_token():
    env=os.environ.get("MOSS_BROWSER_TOKEN")
    if env:return env
    stored=read_json("browser-secret.json",{})
    if not stored:
        stored={"token":secrets.token_urlsafe(32)};write_json("browser-secret.json",stored)
    return stored["token"]
def browser_engine():
    preferred=config().get("browser_engine","auto")
    wpe=bool(shutil.which("cog") and shutil.which("WPEWebDriver") and importlib.util.find_spec("selenium"))
    chrome=bool(importlib.util.find_spec("playwright") and (shutil.which("chromium") or shutil.which("chromium-browser")))
    if preferred=="auto":return "wpe" if wpe else "chromium" if chrome else None
    if preferred=="wpe" and wpe:return "wpe"
    if preferred=="chromium" and chrome:return "chromium"
    return None
def browser_health():
    try:
        req=urllib.request.Request("http://127.0.0.1:9877/health",headers={"Authorization":"Bearer "+browser_token()})
        with urllib.request.urlopen(req,timeout=1) as r:return json.load(r)
    except (OSError,ValueError):return None
def browser_failure(message):
    try:
        with (STATE/"browser.log").open("rb") as f:
            f.seek(0,os.SEEK_END);f.seek(max(0,f.tell()-1500));tail=f.read().decode("utf-8","replace").strip()
        last=[line.strip() for line in tail.splitlines() if line.strip()]
        if last:return message+"\n"+last[-1][:350]
    except OSError:pass
    return message

def ensure_browser():
    state=browser_health()
    if state:return state
    if not importlib.util.find_spec("PIL"):raise RuntimeError("Browser needs Pillow. Install python3-pil in the Pi environment running Moss.")
    engine=browser_engine()
    if not engine:raise RuntimeError("Install Cog + WPEWebDriver + Selenium, or Chromium + Playwright. See the setup guide.")
    args=[sys.executable,str(ROOT/"browser_bridge.py"),"--engine",engine]
    if engine=="chromium":args+=["--executable",shutil.which("chromium") or shutil.which("chromium-browser")]
    env=dict(os.environ,MOSS_BROWSER_TOKEN=browser_token())
    with (STATE/"browser.log").open("ab") as log:
        proc=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=log,stderr=log,env=env,start_new_session=True)
    for _ in range(30):
        health=browser_health()
        if health:return health
        if proc.poll() is not None:raise RuntimeError(browser_failure("Browser bridge exited. Check browser.log in Moss state."))
        time.sleep(.2)
    if proc.poll() is None:
        proc.terminate()
        try:proc.wait(timeout=3)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
    raise RuntimeError(browser_failure("Local browser bridge did not start."))
def setup_browser(action,value=""):
    if action=="status":
        installed=browser_engine();health=browser_health()
        return f"Engine: {installed or 'missing'}\nBridge: {health.get('engine') if health else 'stopped'}\nRendering: on demand, local Pi."
    if action=="start":
        health=ensure_browser()
        raw,_,_=request("http://127.0.0.1:9877/v1/browser",{"action":"view","mode":"full"},token=browser_token(),timeout=45)
        if not json.loads(raw).get("image"):raise RuntimeError("Browser returned no rendered frame.")
        return "Real browser renderer ready: "+health["engine"]
    if action=="engine":
        if value not in ("auto","chromium","wpe"):raise ValueError("Invalid engine.")
        current=config();current["browser_engine"]=value;write_json("settings.json",current)
        # Existing bridge must stop before switching; the next navigation automatically starts the replacement.
        if browser_health():
            req=urllib.request.Request("http://127.0.0.1:9877/shutdown",data=b"{}",headers={"Authorization":"Bearer "+browser_token(),"Content-Type":"application/json"})
            try:urllib.request.urlopen(req,timeout=3).close()
            except OSError:pass
        return "Browser preference: "+value+". Next page starts the selected engine."
    raise ValueError("Unknown setup action.")

def status():
    import platform
    parts=[platform.system()+" "+platform.machine(),"Browser engine: "+(browser_engine() or "not installed")]
    for label,cmd in (("Audio","mpv"),("Spotify","soloist"),("Wi-Fi","nmcli"),("Bluetooth","bluetoothctl"),("OCR","tesseract")):
        parts.append(label+": "+("installed" if shutil.which(cmd) else "missing"))
    parts.append("YouTube display: "+("graphical session" if os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY") else "external display / graphical session needed"))
    return "\n".join(parts)
