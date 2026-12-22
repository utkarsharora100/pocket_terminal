"""Server-rendered templates. All user-controlled text is HTML-escaped."""
from pathlib import Path
from string import Template
from html import escape
import shutil
import platform
import configuration
from . import providers

ROOT=Path(__file__).resolve().parent
CSS=(ROOT/"static"/"setup.css").read_bytes()

def text(value):return escape(str(value),quote=True)
def render(name,**data):return Template((ROOT/"templates"/(name+".html")).read_text(encoding="utf-8")).substitute(data)
def page(body,status="Local connection"):
    return render("base",body=body,status=text(status)).encode()
def notice(message="",error=False):
    return f'<p class="notice{" error" if error else ""}" role="status">{text(message)}</p>' if message else ""
def pairing(pair_nonce,message=""):
    return page(render("pair",pair_nonce=text(pair_nonce),message=notice(message,True)),"Pairing required")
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
def account_cards(csrf):
    return "".join(
        f'<div class="account"><div><h3>{text(p.name)}</h3><p>{text(p.guidance)}</p></div>'
        f'<form method="post" action="/launch"><input type="hidden" name="csrf" value="{text(csrf)}">'
        f'<button class="secondary" name="provider" value="{text(key)}">Open on Moss</button></form></div>'
        for key,p in providers.ACCOUNTS.items()
    )

def developer_panel(flags,sensitive):
    if not sensitive:
        return ('<section class="card" id="advanced"><h2>Optional developer features</h2>'
                '<p>Not needed for ordinary account login. Credentials are accepted only through encrypted setup '
                '(SSH tunnel or HTTPS). Use the Pi terminal command <code>python3 services/main.py setup-web tunnel</code> '
                'or <code>python3 services/main.py setup-web secure</code>.</p></section>')
    return ('<details class="card" id="advanced"><summary>Optional developer features</summary>'
            '<p>These are separate from the normal music websites. Configure only features you intend to use.</p>'
            '<h3>YouTube Data API · public video metadata only</h3>'
            '<p>Create a Google Cloud project and enable YouTube Data API v3. This key does not authenticate your Music account, stream audio or download protected songs.</p>'
            +secret("youtube_key","YouTube Data API project key",flags["youtube_key"])+
            '<h3>Spotify Soloist · local receiver</h3><p>Requires the official architecture-compatible Soloist binary, a personal Soloist key and pairing from Spotify. Builds expire; availability is not guaranteed on every Pi OS. Not bundled.</p>'
            +secret("soloist_key","Soloist receiver key",flags["soloist_key"])+
            '<h3>Spotify Web API · developer access</h3><p>Requires a registered app and OAuth authorization for the relevant scopes. Playback controls an existing Spotify Connect device, not local audio. A manually supplied access token expires; the separate spotify_auth.py CLI supports PKCE.</p>'
            +secret("spotify_token","Existing Web API access token (advanced)",flags["spotify_token"])+'</details>')

def settings(csrf,changes=None,message="",error=False,sensitive=True):
    config=configuration.snapshot()
    config.update({k:v for k,v in (changes or {}).items() if k in configuration.FIELDS})
    flags=configuration.credential_flags()
    lm_token=(secret("lm_token","LM Studio token (only if Require Authentication is enabled)",flags["lm_token"])
              if sensitive else '<p class="hint">Authentication optional. Tokens can only be entered in encrypted setup.</p>')
    transport_notice=('<p>Configuration is applied to the Raspberry Pi, not this computer.</p>' if sensitive else
        '<p class="notice">Private LAN setup is not encrypted. Use only a trusted network. No passwords, tokens or API keys are accepted here.</p>')
    body=render("settings",csrf=text(csrf),message=notice(message,error),endpoint=text(config["endpoint"]),model=text(config["model"]),
                diagnostics=diagnostics(),accounts=account_cards(csrf),transport_notice=transport_notice,lm_token=lm_token,
                advanced=developer_panel(flags,sensitive),**{k:select(k,config[k]) for k in configuration.OPTIONS})
    return page(body,"Paired · Encrypted connection" if sensitive else "Paired · Local HTTP")
