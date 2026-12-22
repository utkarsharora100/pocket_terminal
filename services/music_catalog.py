"""Search public provider catalogs and persist local track references, not audio."""
import html
import json
import os
import re
from urllib.parse import urlencode
from common import read_json, write_json, request
from spotify_auth import token
from configuration import credential,update

MAX_RESULTS=10
TRACK=re.compile(r"spotify:track:[A-Za-z0-9]+")
VIDEO=re.compile(r"[A-Za-z0-9_-]{11}")

def clean(value, limit=160):
    return " ".join(html.unescape(str(value or "")).split())[:limit].encode("utf-8")[:240].decode("utf-8","ignore")

def valid_id(provider, identifier):
    return bool((TRACK if provider=="soloist" else VIDEO).fullmatch(identifier))

def encode(items):
    return "\n".join("\t".join((item["id"],clean(item["title"]),clean(item["artist"])))
                     for item in items) or "No tracks found."

def search(provider, query):
    query=query.strip()
    if not query or len(query)>200:raise ValueError("Enter a song or artist name (up to 200 characters).")
    if provider=="soloist":
        params=urlencode({"q":query,"type":"track","limit":MAX_RESULTS})
        raw,_,_=request("https://api.spotify.com/v1/search?"+params,token=token())
        items=[
            {"id":track.get("uri",""),"title":track.get("name",""),
             "artist":", ".join(a.get("name","") for a in track.get("artists",[]))}
            for track in json.loads(raw).get("tracks",{}).get("items",[])
        ]
    else:
        key=os.environ.get("MOSS_YOUTUBE_API_KEY") or credential("youtube_key")
        if not key:raise ValueError("Public video metadata requires a YouTube Data API project key in encrypted setup → Developer features. Normal YouTube Music sign-in needs no key.")
        params=urlencode({"part":"snippet","type":"video","videoCategoryId":"10",
                          "videoEmbeddable":"true","q":query,"maxResults":MAX_RESULTS,"key":key})
        try:raw,_,_=request("https://www.googleapis.com/youtube/v3/search?"+params)
        except OSError as exc:raise RuntimeError("YouTube search failed. Check API key, quota and connection.") from exc
        items=[
            {"id":item.get("id",{}).get("videoId",""),"title":item.get("snippet",{}).get("title",""),
             "artist":item.get("snippet",{}).get("channelTitle","")}
            for item in json.loads(raw).get("items",[])
        ]
    return encode(item for item in items if valid_id(provider,item["id"]))

def catalog(action,provider,value=""):
    if provider not in ("soloist","youtube"):raise ValueError("Unknown music provider.")
    if action=="key" and provider=="youtube":
        key=value.strip()
        if not re.fullmatch(r"[A-Za-z0-9_-]{20,100}",key):raise ValueError("Invalid YouTube API key.")
        update(replacements={"youtube_key":key})
        return "YouTube search key saved."
    if action=="search":return search(provider,value)
    entries=read_json("music-saved.json",[])
    if action=="saved":return encode(item for item in entries if item["provider"]==provider)
    if action=="remove":
        if not valid_id(provider,value):raise ValueError("Invalid track.")
        write_json("music-saved.json",[x for x in entries if not(x["provider"]==provider and x["id"]==value)])
        return "Removed from your list."
    if action=="save":
        parts=value.split("\t")
        if len(parts)!=3 or not valid_id(provider,parts[0]):raise ValueError("Invalid track.")
        item={"provider":provider,"id":parts[0],"title":clean(parts[1]),"artist":clean(parts[2])}
        if any(x["provider"]==provider and x["id"]==parts[0] for x in entries):return "Already saved."
        if sum(x["provider"]==provider for x in entries)>=20:raise ValueError("Saved music limit reached for this provider.")
        entries.insert(0,item);write_json("music-saved.json",entries)
        return "Saved to your music list."
    raise ValueError("Unknown music catalog action.")
