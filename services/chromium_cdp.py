"""Control the installed Chromium using the official DevTools Protocol.
No Playwright bundle, Selenium driver, desktop, or remote PC is required.
"""
import base64
import json
import pathlib
import shutil
import subprocess
import tempfile
import time
import urllib.request

from browser_engine import WIDTH, HEIGHT, READABILITY, READER_SCRIPT, valid_url

class ChromiumCDP:
    def __init__(self, executable=None, profile=None):
        import websocket
        self.proc = self.ws = self.temp = None
        self.sequence = 0
        self.events = []
        try:
            executable = executable or shutil.which("chromium") or shutil.which("chromium-browser")
            if not executable:
                raise RuntimeError("Install system Chromium.")
            if not profile:
                self.temp = tempfile.TemporaryDirectory(prefix="moss-chromium-")
                profile = self.temp.name
            directory = pathlib.Path(profile).resolve()
            directory.mkdir(parents=True, exist_ok=True)
            port_file = directory / "DevToolsActivePort"
            port_file.unlink(missing_ok=True)
            print("Chromium: launching local headless renderer", flush=True)
            self.proc = subprocess.Popen([
                executable, "--headless", "--disable-gpu", "--disable-dev-shm-usage",
                "--disable-extensions", "--no-first-run", "--no-default-browser-check",
                "--remote-debugging-address=127.0.0.1", "--remote-debugging-port=0",
                "--user-data-dir="+str(directory), f"--window-size={WIDTH},{HEIGHT}", "about:blank"
            ])
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                if self.proc.poll() is not None:
                    raise RuntimeError("Chromium exited. Check browser.log.")
                try:
                    port = int(port_file.read_text().splitlines()[0])
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=1) as response:
                        targets = json.load(response)
                    target = next(t for t in targets if t["type"] == "page")
                    self.ws = websocket.create_connection(target["webSocketDebuggerUrl"],
                                                          timeout=8, suppress_origin=True)
                    break
                except (OSError, ValueError, IndexError, StopIteration, websocket.WebSocketException):
                    time.sleep(.2)
            else:
                raise RuntimeError("Chromium DevTools did not become ready within 20 seconds.")
            self.call("Page.enable")
            self.call("Emulation.setDeviceMetricsOverride", width=WIDTH, height=HEIGHT,
                      deviceScaleFactor=1, mobile=False)
            print("Chromium: DevTools connected", flush=True)
        except BaseException:
            self.close()
            raise

    def call(self, method, **params):
        self.sequence += 1
        ident = self.sequence
        self.ws.send(json.dumps({"id": ident, "method": method, "params": params}))
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            self.ws.settimeout(max(.05, deadline-time.monotonic()))
            message = json.loads(self.ws.recv())
            if message.get("id") == ident:
                if "error" in message:
                    raise RuntimeError(method+": "+message["error"]["message"])
                return message.get("result", {})
            if "method" in message:
                self.events.append(message["method"])
                self.events = self.events[-100:]
        raise TimeoutError(method+" timed out")

    def evaluate(self, expression):
        response = self.call("Runtime.evaluate", expression=expression, returnByValue=True)
        if "exceptionDetails" in response:
            raise RuntimeError("JavaScript evaluation failed.")
        return response["result"].get("value")

    def settle(self):
        time.sleep(.65)

    def wait_page(self):
        deadline = time.monotonic()+12
        while time.monotonic() < deadline:
            if "Page.domContentEventFired" in self.events or "Page.loadEventFired" in self.events:
                break
            try:
                if self.evaluate("document.readyState") == "complete":
                    break
            except RuntimeError:
                pass
            time.sleep(.2)
        self.settle()

    def navigate(self, url):
        self.events.clear()
        result = self.call("Page.navigate", url=valid_url(url))
        if result.get("errorText"):
            raise RuntimeError(result["errorText"])
        self.wait_page()

    def reload(self):
        self.events.clear()
        self.call("Page.reload")
        self.wait_page()

    def history(self, offset):
        history = self.call("Page.getNavigationHistory")
        index = history["currentIndex"]+offset
        if 0 <= index < len(history["entries"]):
            self.events.clear()
            self.call("Page.navigateToHistoryEntry", entryId=history["entries"][index]["id"])
            self.wait_page()

    def back(self): self.history(-1)
    def forward(self): self.history(1)
    def click(self, x, y):
        for event in ("mousePressed", "mouseReleased"):
            self.call("Input.dispatchMouseEvent", type=event, x=x*WIDTH, y=y*HEIGHT,
                      button="left", clickCount=1)
        self.settle()

    def scroll(self, amount):
        self.call("Input.dispatchMouseEvent", type="mouseWheel", x=WIDTH/2,
                  y=HEIGHT/2, deltaX=0, deltaY=amount)
        self.settle()

    def scroll_x(self, amount):
        self.call("Input.dispatchMouseEvent", type="mouseWheel", x=WIDTH/2,
                  y=HEIGHT/2, deltaX=amount, deltaY=0)
        self.settle()

    def type(self, text): self.call("Input.insertText", text=text)
    def enter(self):
        for event in ("rawKeyDown", "keyUp"):
            self.call("Input.dispatchKeyEvent", type=event, key="Enter", code="Enter",
                      windowsVirtualKeyCode=13, nativeVirtualKeyCode=13)
        self.settle()

    def reader(self):
        self.evaluate("(()=>{"+READABILITY+"\nwindow.MossReadability=Readability;})()")
        return self.evaluate("("+READER_SCRIPT+")()")

    def screenshot(self):
        return base64.b64decode(self.call("Page.captureScreenshot", format="png")["data"])

    def image(self):
        clip = self.evaluate("""(()=>{for(const i of document.images){
          const r=i.getBoundingClientRect();
          if(i.complete&&i.naturalWidth>30&&r.width>30&&r.height>0&&r.right>0&&r.bottom>0
          &&r.left<innerWidth&&r.top<innerHeight){
            const x=Math.max(0,r.left),y=Math.max(0,r.top);
            return {x:x+scrollX,y:y+scrollY,width:Math.min(innerWidth,r.right)-x,
              height:Math.min(innerHeight,r.bottom)-y,scale:1};
          }}return null;})()""")
        if clip:
            return base64.b64decode(self.call("Page.captureScreenshot",format="png",clip=clip)["data"])
        return None

    def close(self):
        try:
            if self.ws:
                try: self.ws.close()
                finally: self.ws = None
        finally:
            if self.proc:
                if self.proc.poll() is None:
                    self.proc.terminate()
                    try: self.proc.wait(timeout=4)
                    except subprocess.TimeoutExpired:
                        self.proc.kill()
                        self.proc.wait()
                self.proc = None
            if self.temp:
                self.temp.cleanup()
                self.temp = None
