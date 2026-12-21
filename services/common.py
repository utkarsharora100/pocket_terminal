import json, os, pathlib, subprocess, urllib.request, urllib.parse
STATE = pathlib.Path(os.environ.get("MOSS_STATE", pathlib.Path.home()/".local/share/moss-mayhem"))
STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
def read_json(name, default):
    try: return json.loads((STATE/name).read_text())
    except FileNotFoundError: return default
def write_json(name, value):
    tmp=STATE/(name+".tmp")
    with os.fdopen(os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600),"w") as f:
        json.dump(value,f,ensure_ascii=False); f.flush(); os.fsync(f.fileno())
    tmp.replace(STATE/name)
def run(args, timeout=12):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=True).stdout.strip()
def request(url, payload=None, token=None, method=None, limit=2_000_000, timeout=15):
    parsed=urllib.parse.urlsplit(url)
    if parsed.scheme not in ("https","http") or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Use a valid HTTP(S) URL without embedded credentials.")
    headers={"User-Agent":"MossMayhem/1.0","Accept":"application/json, text/html, image/*, */*"}
    if payload is not None: headers["Content-Type"]="application/json"
    if token: headers["Authorization"]="Bearer "+token
    req=urllib.request.Request(url,data=json.dumps(payload).encode() if payload is not None else None,headers=headers,method=method)
    with urllib.request.urlopen(req,timeout=timeout) as response:
        data=response.read(limit+1)
        if len(data)>limit: raise ValueError("Response exceeds device limit.")
        return data,response.geturl(),response.headers.get_content_type()
def config():
    return read_json("settings.json",{"endpoint":os.environ.get("MOSS_LM_URL",""),"model":os.environ.get("MOSS_LM_MODEL",""),"theme":"Forest","ocr":"local"})
