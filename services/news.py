"""Read BBC public RSS headlines, preserving attribution and original links."""
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit
from common import request

FEEDS={"world":"https://feeds.bbci.co.uk/news/world/rss.xml",
       "tech":"https://feeds.bbci.co.uk/news/technology/rss.xml",
       "business":"https://feeds.bbci.co.uk/news/business/rss.xml"}

def headlines(category):
    if category not in FEEDS:raise ValueError("Unknown news category.")
    raw,_,_=request(FEEDS[category],timeout=12,limit=250_000)
    # RSS requires no external entities or DTD; reject them before parsing.
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():raise ValueError("Unsupported feed.")
    rows=[]
    for item in ET.fromstring(raw).findall("./channel/item")[:12]:
        title=" ".join((item.findtext("title") or "").split())
        url=(item.findtext("link") or "").strip()
        parts=urlsplit(url)
        if parts.scheme=="https" and parts.hostname in ("www.bbc.com","www.bbc.co.uk","bbc.com","bbc.co.uk") and title and not any(ch.isspace() for ch in url):
            rows.append(url+"\t"+title[:160])
    return "\n".join(rows) or "No headlines available."
