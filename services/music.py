import os, json, urllib.parse, pathlib, urllib.error
from spotify_auth import token
from common import request
def library():
    folder=pathlib.Path(os.environ.get("MOSS_MUSIC",pathlib.Path.home()/"Music"))
    return "\n".join(str(p) for p in sorted(folder.rglob("*")) if p.suffix.lower() in (".mp3",".flac",".ogg",".wav",".m4a"))[:12000] or "No local audio files."
def spotify(action, value=""):
    access=token()
    base="https://api.spotify.com/v1/me/player"
    if action=="now":
        raw,_,_=request(base,token=access)
        if not raw:return "No active player."
        current=json.loads(raw);item=current.get("item") or {};device=current.get("device") or {}
        return str(item.get("name","No track"))+"\nDevice: "+str(device.get("name","Unknown"))
    if action=="devices":
        raw,_,_=request(base+"/devices",token=access)
        return "\n".join(d["name"]+" | "+str(d["id"]) for d in json.loads(raw)["devices"]) or "No Spotify Connect device."
    if action=="play":
        payload={"uris":[value]} if value else None
        if value and not value.startswith("spotify:track:"): raise ValueError("Enter spotify:track: URI.")
        request(base+"/play",payload,access,"PUT")
    elif action=="pause": request(base+"/pause",token=access,method="PUT")
    elif action=="next": request(base+"/next",token=access,method="POST")
    else: raise ValueError("Unknown Spotify command.")
    return "Spotify accepted "+action+"."

def download(url):
    from common import STATE
    import urllib.request
    u=urllib.parse.urlsplit(url)
    if u.scheme not in ("http","https") or u.username or u.password:raise ValueError("Enter an authorized direct audio URL.")
    directory=pathlib.Path(os.environ.get("MOSS_MUSIC",pathlib.Path.home()/"Music"));directory.mkdir(parents=True,exist_ok=True)
    extensions={"audio/mpeg":".mp3","audio/ogg":".ogg","audio/flac":".flac","audio/wav":".wav","audio/x-wav":".wav","audio/mp4":".m4a"}
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"MossMayhem/1.0"}),timeout=15) as response:
        ext=extensions.get(response.headers.get_content_type())
        if not ext:raise ValueError("Only direct, downloadable audio files are supported.")
        import uuid
        name=directory/("download-"+uuid.uuid4().hex[:12]+ext);tmp=name.with_suffix(".part")
        try:
            size=0
            with tmp.open("xb") as file:
                while True:
                    data=response.read(65536)
                    if not data:break
                    size+=len(data)
                    if size>32_000_000:raise ValueError("Download exceeds the 32 MB limit.")
                    file.write(data)
            tmp.replace(name)
        finally:tmp.unlink(missing_ok=True)
    return "Saved "+str(name)
