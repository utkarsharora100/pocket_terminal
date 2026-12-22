"""One transactional settings store shared by device controls and LAN setup.

The first write imports the legacy music/connection secrets into the existing
private settings document. Readers always use this module thereafter.
"""
import contextlib
import fcntl
import os
import re
from urllib.parse import urlsplit
import common

OPTIONS = {
    "theme": ("Forest", "Moon", "Rain"),
    "ocr": ("local", "online"),
    "browser_engine": ("chromium", "auto", "wpe"),
}
KEYS = ("lm_token", "soloist_key", "spotify_token", "youtube_key")
FIELDS = ("endpoint", "model", *OPTIONS)
SECRET_FIELD = "_credentials"

def _defaults():
    return {"endpoint": os.environ.get("MOSS_LM_URL", ""),
            "model": os.environ.get("MOSS_LM_MODEL", ""),
            "theme": "Forest", "ocr": "local", "browser_engine": "auto"}

def _read():
    raw = common.read_json("settings.json", {})
    if not isinstance(raw, dict):
        raise ValueError("Invalid settings file.")
    if SECRET_FIELD in raw:
        secrets = raw[SECRET_FIELD]
    else:
        secrets = {**common.read_json("connection-secrets.json", {}),
                   **common.read_json("music-secrets.json", {})}
    if not isinstance(secrets, dict):raise ValueError("Invalid credential store.")
    settings = {**_defaults(), **{k:v for k,v in raw.items() if k != SECRET_FIELD}}
    return settings, {k:v for k,v in secrets.items() if k in KEYS}

def snapshot():
    """No credentials are returned to ordinary settings consumers."""
    settings, _ = _read()
    return settings

def credential(key):
    if key not in KEYS:raise ValueError("Unknown credential.")
    return _read()[1].get(key)

def credential_flags():
    secrets = _read()[1]
    return {key:bool(secrets.get(key)) for key in KEYS}

def normalize_endpoint(value):
    value = value.strip().rstrip("/")
    if not value:return ""
    if len(value)>300 or any(ord(ch)<33 for ch in value):
        raise ValueError("Enter a valid LM Studio URL.")
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError as exc:
        raise ValueError("Invalid LM Studio URL or port.") from exc
    if (parsed.scheme not in ("http","https") or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or parsed.query or parsed.fragment or (port is not None and not 1<=port<=65535)):
        raise ValueError("Use an HTTP(S) LM Studio URL without embedded credentials, query or fragment.")
    return value

def validate(settings, secrets, changes, replacements):
    settings, secrets = dict(settings), dict(secrets)
    endpoint_before = settings.get("endpoint","")
    for key, value in changes.items():
        if key not in FIELDS or not isinstance(value,str):raise ValueError("Unknown setting.")
        value=value.strip()
        if key in OPTIONS and value not in OPTIONS[key]:raise ValueError("Invalid "+key.replace("_"," ")+".")
        if key=="endpoint":value=normalize_endpoint(value)
        if key=="model" and (len(value)>200 or any(ord(ch)<32 for ch in value)):raise ValueError("Invalid model ID.")
        settings[key]=value
    for key,value in replacements.items():
        if key not in KEYS:raise ValueError("Unknown credential.")
        if value is None:
            secrets.pop(key,None);continue
        if not isinstance(value,str) or not value or len(value)>4096 or any(ord(ch)<33 or ord(ch)>126 for ch in value):
            raise ValueError("Invalid credential format.")
        if key=="youtube_key" and not re.fullmatch(r"[A-Za-z0-9_-]{20,100}",value):
            raise ValueError("Invalid YouTube key.")
        secrets[key]=value
    if settings.get("endpoint")!=endpoint_before and settings.get("endpoint") and secrets.get("lm_token") and "lm_token" not in replacements:
        raise ValueError("When changing the LM Studio URL, replace or explicitly clear the stored LM token.")
    return settings,secrets

@contextlib.contextmanager
def _locked():
    with os.fdopen(os.open(common.STATE/"configuration.lock",os.O_CREAT|os.O_RDWR,0o600),"r+") as fd:
        fcntl.flock(fd,fcntl.LOCK_EX)
        try:yield
        finally:fcntl.flock(fd,fcntl.LOCK_UN)

def _write(settings,secrets):
    common.write_json("settings.json",{**settings,SECRET_FIELD:secrets})
    # Legacy values are no longer consulted. Remove migrated keys only after
    # the new document was committed; preserve unrelated legacy entries.
    for filename in ("connection-secrets.json","music-secrets.json"):
        old=common.read_json(filename,{})
        if any(key in old for key in KEYS):
            try:common.write_json(filename,{k:v for k,v in old.items() if k not in KEYS})
            except OSError:pass  # Canonical commit already succeeded; retry on next write.

def update(changes=None,replacements=None):
    with _locked():
        settings,secrets=validate(*_read(),changes or {},replacements or {})
        _write(settings,secrets)
        return settings

def preview(changes,replacements):
    """Validate without making any change; used for explicit connection tests."""
    return validate(*_read(),changes,replacements)

def remove_if_unchanged(key,expected):
    with _locked():
        settings,secrets=_read()
        if secrets.get(key)==expected:
            secrets.pop(key,None);_write(settings,secrets)

def set_setting(key,value):
    update({key:value})
    return "Saved "+key+"."

def get_setting(key):
    if key not in FIELDS:raise ValueError("Unknown setting.")
    return str(snapshot().get(key,""))
