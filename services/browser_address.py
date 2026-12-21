"""Shared address normalization and bounded, local-only origin history."""
import os
from urllib.parse import urlsplit, urlunsplit, urlencode
from common import STATE

MAX_HISTORY = 32
# Common canonical host aliases; do not invent a www host for other sites.
ALIASES = {"google.com": "www.google.com", "youtube.com": "www.youtube.com",
           "wikipedia.org": "www.wikipedia.org"}

def normalize_url(address):
    address = address.strip()
    if not address or any(c.isspace() or ord(c) < 32 for c in address):
        raise ValueError("Enter a valid web address, for example google.com.")
    if "\\" in address:
        raise ValueError("Use forward slashes in web addresses.")
    implicit = "://" not in address
    if address.startswith("//"):
        address = "https:" + address
        implicit = True
    elif implicit:
        address = "https://" + address
    try:
        parts = urlsplit(address)
        host = parts.hostname
        port = parts.port
    except ValueError as exc:
        raise ValueError("Invalid web address.") from exc
    if parts.scheme not in ("http", "https") or not host or parts.username is not None or parts.password is not None:
        raise ValueError("Only HTTP(S) addresses without embedded credentials are supported.")
    if implicit and port is None and host.lower() in ALIASES:
        parts = parts._replace(netloc=ALIASES[host.lower()])
    return urlunsplit(parts)

def navigation_target(value):
    """A URL or a normal search query, without sending autocomplete keystrokes."""
    value=value.strip()
    if not value or len(value)>2048:raise ValueError("Enter a URL or search query.")
    head=value.split("/",1)[0]
    if "://" in value or value.startswith("//") or head.startswith("localhost") or (
        "." in head and not any(ch.isspace() for ch in value)):
        return normalize_url(value)
    return "https://www.google.com/search?"+urlencode({"q":value})

def remember(address):
    """Store only successful origins, never page paths, query strings or fragments."""
    try:
        parts = urlsplit(normalize_url(address))
        origin = urlunsplit((parts.scheme, parts.netloc, "", "", ""))
        if len(origin.encode("utf-8")) > 255:
            return
        path = STATE / "browser-history.txt"
        try:
            existing = path.read_text(encoding="utf-8").splitlines()
        except FileNotFoundError:
            existing = []
        entries = [origin] + [entry for entry in existing[:MAX_HISTORY] if entry != origin]
        tmp = path.with_suffix(".tmp")
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            f.write("\n".join(entries[:MAX_HISTORY]) + "\n")
        tmp.replace(path)
    except (OSError, ValueError):
        # Failure to persist history must not prevent browsing.
        pass
