"""Actual browser engines with a common navigation/DOM/screenshot interface."""
import os, pathlib, shutil, subprocess, time, base64, socket, urllib.request, importlib.util, tempfile
from browser_address import normalize_url
READABILITY=(pathlib.Path(__file__).parent/"vendor"/"Readability.js").read_text(encoding="utf-8")
from browser_geometry import VIEW_WIDTH as WIDTH, VIEW_HEIGHT as HEIGHT
READER_SCRIPT="""() => {
    const copy=document.cloneNode(true);
    const article=new window.MossReadability(copy).parse();
    const links=Array.from(document.querySelectorAll('a[href]'))
      .filter(a=>a.href.startsWith('http://')||a.href.startsWith('https://'))
      .slice(0,40).map(a=>({label:(a.innerText||a.title||a.href).trim().slice(0,100),url:a.href}));
    return {title:article?.title||document.title,text:(article?.textContent||document.body?.innerText||'').slice(0,14000),links, url:location.href};
}"""
# Inspect the real DOM, rather than guessing which pixels are input widgets.
FOCUS_SCRIPT="""() => {
    const el=document.activeElement;
    if(!el||el.disabled||el.readOnly)return '';
    const t=(el.type||'').toLowerCase();
    if(t==='password')return 'password';
    if(t==='search'||el.getAttribute('role')==='searchbox'||
       el.name==='q'||(el.form&&el.form.getAttribute('role')==='search'))return 'search';
    if(el.isContentEditable||el.tagName==='TEXTAREA')return 'text';
    if(el.tagName==='INPUT'&&['text','email','url','tel','number'].includes(t))return 'text';
    return '';
}"""
SEARCH_SCRIPT="""() => {
    for(const el of document.querySelectorAll('input[type=search],input[name=q],textarea[name=q],[role=searchbox]')){
        let r=el.getBoundingClientRect();
        if(r.height<=0||r.width<=0||getComputedStyle(el).visibility!=='visible')continue;
        if(r.top>=0&&r.bottom<=innerHeight)return r.bottom/innerHeight;
        if(r.top>=0&&r.top<innerHeight){
            el.scrollIntoView({block:'center',inline:'nearest'});
            r=el.getBoundingClientRect();
            if(r.top>=0&&r.bottom<=innerHeight)return r.bottom/innerHeight;
        }
    }
    return null;
}"""
def valid_url(url):
    return normalize_url(url)
class Chromium:
    def __init__(self, executable=None, profile=None):
        from playwright.sync_api import sync_playwright
        self.p=sync_playwright().start()
        kw={"headless":True,"chromium_sandbox":True,"args":["--disable-dev-shm-usage","--disable-extensions"],"timeout":20000}
        if executable:kw["executable_path"]=executable
        try:
            if profile:
                self.context=self.p.chromium.launch_persistent_context(profile,viewport={"width":WIDTH,"height":HEIGHT},accept_downloads=False,**kw);self.browser=None
            else:
                self.browser=self.p.chromium.launch(**kw)
                self.context=self.browser.new_context(viewport={"width":WIDTH,"height":HEIGHT},accept_downloads=False)
            self.page=self.context.pages[0] if self.context.pages else self.context.new_page()
            self.page.set_default_timeout(8000)
            # The actual browser viewport remains 320x240 CSS pixels.
        except BaseException:
            self.p.stop();raise
    def set_viewport(self,width,height):
        self.page.set_viewport_size({"width":width,"height":height})
    def current_url(self):return self.page.url
    def navigate(self,url): self.page.goto(valid_url(url),wait_until="domcontentloaded",timeout=25000);self.settle()
    def settle(self):
        # JS applications may populate after DOMContentLoaded; bound waits on the Pi.
        try:self.page.wait_for_load_state("networkidle",timeout=2200)
        except Exception:pass
        self.page.wait_for_timeout(250)
    def reload(self):self.page.reload(wait_until="domcontentloaded",timeout=25000);self.settle()
    def back(self):self.page.go_back(wait_until="domcontentloaded",timeout=25000);self.settle()
    def forward(self):self.page.go_forward(wait_until="domcontentloaded",timeout=25000);self.settle()
    def click(self,x,y):
        w,h=self.page.evaluate("() => [innerWidth,innerHeight]")
        self.page.mouse.click(x*w,y*h);self.settle()
    def scroll(self,amount):self.page.mouse.wheel(0,amount);self.page.wait_for_timeout(350)
    def scroll_x(self,amount):self.page.mouse.wheel(amount,0);self.page.wait_for_timeout(350)
    def focus(self):return self.page.evaluate(FOCUS_SCRIPT)
    def search_anchor(self):return self.page.evaluate(SEARCH_SCRIPT)
    def type(self,text):
        if not self.focus():raise ValueError("Tap a text field first, or use URL to search.")
        self.page.keyboard.press("Control+a");self.page.keyboard.insert_text(text)
    def key(self,key):self.page.keyboard.press(key);self.settle()
    def enter(self):self.key("Enter")
    def reader(self):
        self.page.evaluate("() => {"+READABILITY+"\nwindow.MossReadability=Readability;}")
        return self.page.evaluate(READER_SCRIPT)
    def screenshot(self):return self.page.screenshot(type="png",animations="disabled",timeout=8000)
    def image(self):
        for im in self.page.locator("img").all()[:20]:
            try:
                if im.is_visible() and im.evaluate("(i)=>i.complete&&i.naturalWidth>30"):
                    return im.screenshot(type="png",timeout=1500)
            except Exception:pass
        return None
    def close(self):
        try:self.context.close()
        finally:
            if self.browser:self.browser.close()
            self.p.stop()
def wpe_options(cog):
    """Build the WPE WebDriver capability without the newer WPE-specific class."""
    from selenium.webdriver.common.options import BaseOptions
    class Options(BaseOptions):
        @property
        def default_capabilities(self):
            return {}
        def to_capabilities(self):
            return self.capabilities
    options=Options()
    # Cog is a different browser from the driver's default MiniBrowser.
    options.capabilities.clear()
    options.set_capability("wpe:browserOptions",{
        "binary":cog,"args":["--automation","--platform=headless"]
    })
    return options

def wpe_connection(url):
    from selenium.webdriver.remote.remote_connection import RemoteConnection
    try:
        from selenium.webdriver.remote.client_config import ClientConfig
    except ImportError:
        RemoteConnection.set_timeout(15)
        return RemoteConnection(url,keep_alive=True)
    return RemoteConnection(client_config=ClientConfig(remote_server_addr=url,timeout=15))

class WPE:
    """Cog headless controlled through standard Selenium 4 remote WebDriver."""
    def __init__(self, driver_url=None, cog="/usr/bin/cog"):
        from selenium import webdriver
        self.process=None
        self.driver=None
        self.runtime=None
        options=wpe_options(cog)
        try:
            if not driver_url:
                with socket.socket() as sock:
                    sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
                driver_url=f"http://127.0.0.1:{port}"
                from browser_dependencies import wpe_problem
                problem=wpe_problem()
                if problem:raise RuntimeError(problem)
                env=dict(os.environ)
                if not env.get("XDG_RUNTIME_DIR"):
                    self.runtime=tempfile.TemporaryDirectory(prefix="moss-wpe-")
                    env["XDG_RUNTIME_DIR"]=self.runtime.name
                print("WPE: starting WebDriver",flush=True)
                self.process=subprocess.Popen(["WPEWebDriver",f"--port={port}"],env=env)
                for _ in range(30):
                    try:
                        urllib.request.urlopen(driver_url+"/status",timeout=.5).close();break
                    except OSError:
                        if self.process.poll() is not None:raise RuntimeError("WPEWebDriver exited.")
                        time.sleep(.2)
                else:raise RuntimeError("WPEWebDriver did not start.")
            print("WPE: opening Cog headless session",flush=True)
            self.driver=webdriver.Remote(command_executor=wpe_connection(driver_url),options=options)
            print("WPE: session created",flush=True)
            self.driver.set_page_load_timeout(25);self.driver.set_script_timeout(8)
            try:self.driver.set_window_size(WIDTH,HEIGHT)
            except Exception:pass
        except BaseException:
            try:self.close()
            except Exception:pass
            raise
    def set_viewport(self,width,height):
        self.driver.set_window_size(width,height)
    def current_url(self):return self.driver.current_url
    def settle(self):time.sleep(.6)
    def navigate(self,url):self.driver.get(valid_url(url));self.settle()
    def reload(self):self.driver.refresh();self.settle()
    def back(self):self.driver.back();self.settle()
    def forward(self):self.driver.forward();self.settle()
    def click(self,x,y):
        from selenium.webdriver.common.actions.action_builder import ActionBuilder
        w,h=self.driver.execute_script("return [innerWidth,innerHeight]")
        a=ActionBuilder(self.driver);a.pointer_action.move_to_location(min(w-1,int(x*w)),min(h-1,int(y*h)));a.pointer_action.click();a.perform();self.settle()
    def scroll(self,amount):self.driver.execute_script("window.scrollBy(0,arguments[0])",amount);self.settle()
    def scroll_x(self,amount):self.driver.execute_script("window.scrollBy(arguments[0],0)",amount);self.settle()
    def focus(self):return self.driver.execute_script("return ("+FOCUS_SCRIPT+")()")
    def search_anchor(self):return self.driver.execute_script("return ("+SEARCH_SCRIPT+")()")
    def type(self,text):
        if not self.focus():raise ValueError("Tap a text field first, or use URL to search.")
        from selenium.webdriver.common.keys import Keys
        self.driver.switch_to.active_element.send_keys(Keys.CONTROL+"a",text)
    def enter(self):
        from selenium.webdriver.common.keys import Keys
        self.driver.switch_to.active_element.send_keys(Keys.ENTER);self.settle()
    def reader(self):self.driver.execute_script(READABILITY+"\nwindow.MossReadability=Readability;return true;");return self.driver.execute_script("return ("+READER_SCRIPT+")()")
    def screenshot(self):return self.driver.get_screenshot_as_png()
    def image(self):
        from selenium.webdriver.common.by import By
        for im in self.driver.find_elements(By.TAG_NAME,"img")[:20]:
            try:
                if im.is_displayed() and im.size["width"]>30: return im.screenshot_as_png
            except Exception:pass
        return None
    def close(self):
        try:
            if self.driver:self.driver.quit()
        finally:
            if self.process:
                if self.process.poll() is None:self.process.terminate()
                try:self.process.wait(timeout=5)
                except subprocess.TimeoutExpired:self.process.kill();self.process.wait()
            if self.runtime:self.runtime.cleanup();self.runtime=None
def create(name,executable=None,profile=None,driver_url=None):
    if name=="wpe":return WPE(driver_url,executable or "/usr/bin/cog")
    if name=="chromium":
        if importlib.util.find_spec("websocket"):
            from chromium_cdp import ChromiumCDP
            return ChromiumCDP(executable,profile)
        return Chromium(executable,profile)
    raise ValueError("Unknown browser engine.")
