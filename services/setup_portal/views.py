"""Server-rendered templates. All user-controlled text is HTML-escaped."""
from pathlib import Path
from string import Template
from html import escape
import shutil
import platform
import getpass
import configuration
from . import providers

ROOT=Path(__file__).resolve().parent
CSS=(ROOT/"static"/"setup.css").read_bytes()
ART=(ROOT/"static"/"forest.svg").read_bytes()
SECTIONS = {
    "overview": ("Overview", "Welcome and quick access"),
    "accounts": ("Accounts", "Spotify, YouTube Music and Google"),
    "ai": ("AI connection", "LM Studio server and model"),
    "device": ("Device preferences", "Theme, handwriting and browser"),
    "local": ("Local apps", "Weather, news and offline apps"),
    "developer": ("Developer features", "Optional encrypted credentials"),
    "diagnostics": ("Diagnostics", "Installed device components"),
}


def text(value):return escape(str(value),quote=True)
def render(name,**data):return Template((ROOT/"templates"/(name+".html")).read_text(encoding="utf-8")).substitute(data)
def page(body,status="Local connection"):
    return render("base",body=body,status=text(status)).encode()
def notice(message="",error=False):
    return f'<p class="notice{" error" if error else ""}" role="status">{text(message)}</p>' if message else ""
def pairing(pair_nonce,message=""):
    return page(render("pair",pair_nonce=text(pair_nonce),message=notice(message,True)),"Pairing required")
def cookie_required():
    return page('<section class="pair card"><h1>Browser did not retain the pairing session</h1>'
                '<p>Check that cookies are allowed for the setup address and that you are using the same HTTP address shown on Moss.</p>'
                '<a class="primary-link" href="/">Reconnect</a></section>', "Pairing required")
def result(title,message):
    return page(f'<section class="pair card"><h1>{text(title)}</h1><p>{text(message)}</p></section>')
def select(key,value):
    options="".join(f'<option{" selected" if option==value else ""} value="{text(option)}">{text(option)}</option>' for option in configuration.OPTIONS[key])
    return f'<select id="{key}" name="{key}">{options}</select>'
def secret(key,label,stored):
    return (f'<label for="{key}">{text(label)}</label><p class="field-status">{"Stored • not displayed" if stored else "Not configured"}</p>'
            f'<input id="{key}" type="password" name="{key}" autocomplete="new-password" maxlength="4096">'
            f'<label class="clear"><input type="checkbox" name="clear_{key}" value="yes">Remove saved credential</label>')
def diagnostics():
    values=[platform.system()+" "+platform.machine()]
    for label,program in (("Chromium","chromium"),("Wi-Fi tools","nmcli"),("Bluetooth tools","bluetoothctl"),("OCR","tesseract"),("Audio player","mpv")):
        found=shutil.which(program) or (program=="chromium" and shutil.which("chromium-browser"))
        values.append(label+": "+("installed" if found else "not detected"))
    return "".join(f"<li>{text(item)}</li>" for item in values)
def remote_page(csrf, info):
    return page(render("remote",csrf=text(csrf),url=text(info["url"]),password=text(info["password"])), "Paired · SSH tunnel")

def account_cards(csrf,sensitive):
    return "".join(
        f'<div class="account"><div><h3>{text(p.name)}</h3><p>{text(p.guidance)}</p></div>'
        f'<form method="post" action="{"/remote-open" if sensitive else "/launch"}"><input type="hidden" name="csrf" value="{text(csrf)}">'
        f'<button class="secondary" name="provider" value="{text(key)}">'+("Sign in from PC" if sensitive else "Open on Moss")+'</button></form></div>'
        for key,p in providers.ACCOUNTS.items()
    )

def developer_panel(flags,sensitive):
    if not sensitive:
        return ('<section class="card" id="advanced"><h2>Optional developer features</h2>'
                '<p>Not needed for ordinary account login. Credentials are accepted only through encrypted setup '
                '(SSH tunnel or HTTPS). Use the Pi terminal command <code>python3 services/main.py setup-web tunnel</code> '
                'or <code>python3 services/main.py setup-web secure</code>.</p></section>')
    return ('<section class="card" id="advanced"><h2>Optional developer features</h2>'
            '<p>These are separate from the normal music websites. Configure only features you intend to use.</p>'
            '<h3>YouTube Data API · public video metadata only</h3>'
            '<p>Create a Google Cloud project and enable YouTube Data API v3. This key does not authenticate your Music account, stream audio or download protected songs.</p>'
            +secret("youtube_key","YouTube Data API project key",flags["youtube_key"])+
            '<h3>Spotify Soloist · local receiver</h3><p>Requires the official architecture-compatible Soloist binary, a personal Soloist key and pairing from Spotify. Builds expire; availability is not guaranteed on every Pi OS. Not bundled.</p>'
            +secret("soloist_key","Soloist receiver key",flags["soloist_key"])+
            '<h3>Spotify Web API · developer access</h3><p>Requires a registered app and OAuth authorization for the relevant scopes. Playback controls an existing Spotify Connect device, not local audio. A manually supplied access token expires; the separate spotify_auth.py CLI supports PKCE.</p>'
            +secret("spotify_token","Existing Web API access token (advanced)",flags["spotify_token"])+'</section>')

def section_link(section):
    return "/settings" if section == "overview" else "/settings/"+section

def navigation(active):
    links=[]
    for key,(label,_) in SECTIONS.items():
        current=' aria-current="page"' if active==key else ""
        links.append(f'<a href="{section_link(key)}"{current}>{text(label)}</a>')
    return "".join(links)

def tiles():
    return "".join(f'<a class="quick-tile" href="{section_link(key)}"><strong>{text(label)}</strong><span>{text(description)}</span><span class="tile-arrow" aria-hidden="true">→</span></a>'
                   for key,(label,description) in SECTIONS.items() if key!="overview")

def settings(csrf,changes=None,message="",error=False,sensitive=True,section="overview",setup_address="",remote_available=False):
    if section not in SECTIONS:
        section="overview"
    config=configuration.snapshot()
    config.update({k:v for k,v in (changes or {}).items() if k in configuration.FIELDS})
    flags=configuration.credential_flags()
    lm_token=(secret("lm_token","LM Studio token (only if Require Authentication is enabled)",flags["lm_token"])
              if sensitive else '<p class="hint">Authentication optional. Tokens can only be entered in encrypted setup.</p>')
    transport_notice=('<p class="connection-note">Encrypted connection to your Raspberry Pi.</p>' if sensitive else
        '<p class="notice connection-note">Private LAN setup is not encrypted. Use only a trusted network. No passwords, tokens or API keys are accepted here.</p>')
    account_info = "Sign in from this computer to the actual browser on Moss, using this encrypted connection."
    account_help = ""
    if not remote_available:
        account_info = ("To sign in from your computer, use encrypted setup via SSH. "
                        "Normal LAN setup can only open services on Moss.")
        if setup_address:
            command = "ssh -L 127.0.0.1:8444:127.0.0.1:8444 -L 127.0.0.1:6080:127.0.0.1:6080 " + getpass.getuser() + "@" + setup_address
            account_help = ("<p>Run in PC PowerShell: <code>"+text(command)+"</code></p>"
                             '<p>Then in SSH: <code>cd ~/moss-mayhem &amp;&amp; python3 services/main.py setup-web tunnel</code></p>'
                             '<p>Keep SSH open and <a href="http://127.0.0.1:8444/">open encrypted setup</a>.</p>')
    content=render(section,csrf=text(csrf),endpoint=text(config["endpoint"]),model=text(config["model"]),
                diagnostics=diagnostics(),accounts=account_cards(csrf,remote_available),lm_token=lm_token,tiles=tiles(),
                account_info=text(account_info),account_help=account_help,
                advanced=developer_panel(flags,sensitive),
                save_button='<button>Save developer settings</button>' if sensitive else '',
                **{k:select(k,config[k]) for k in configuration.OPTIONS})
    body=render("settings",csrf=text(csrf),message=notice(message,error),
                navigation=navigation(section),transport_notice=transport_notice,section_content=content)
    return page(body,"Paired · Encrypted connection" if sensitive else "Paired · Local HTTP")
