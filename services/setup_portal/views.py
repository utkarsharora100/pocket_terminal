"""Server-rendered templates. All user-controlled text is HTML-escaped."""
from pathlib import Path
from string import Template
from html import escape
import shutil
import platform
import configuration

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
def settings(csrf,changes=None,message="",error=False):
    config=configuration.snapshot()
    config.update({k:v for k,v in (changes or {}).items() if k in configuration.FIELDS})
    flags=configuration.credential_flags()
    labels={"lm_token":"Optional LM Studio token","soloist_key":"Spotify Soloist API key","spotify_token":"Spotify Web API access token","youtube_key":"YouTube Data API key"}
    body=render("settings",csrf=text(csrf),message=notice(message,error),endpoint=text(config["endpoint"]),model=text(config["model"]),
                diagnostics=diagnostics(),**{k:select(k,config[k]) for k in configuration.OPTIONS},
                **{key:secret(key,label,flags[key]) for key,label in labels.items()})
    return page(body,"Paired · Encrypted connection")
