import json, os, pathlib, subprocess, tempfile, urllib.request, urllib.parse
STATE = pathlib.Path(os.environ.get("MOSS_STATE", pathlib.Path.home()/".local/share/moss-mayhem"))
STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
def read_json(name, default):
    try: return json.loads((STATE/name).read_text())
    except FileNotFoundError: return default
def write_json(name, value):
    fd,tmp=tempfile.mkstemp(prefix="."+name+".",dir=STATE)
    try:
        with os.fdopen(fd,"w") as f:
            json.dump(value,f,ensure_ascii=False);f.flush();os.fsync(f.fileno())
        os.replace(tmp,STATE/name)
    finally:
        pathlib.Path(tmp).unlink(missing_ok=True)
def run(args, timeout=12):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=True).stdout.strip()
def request(url, payload=None, token=None, method=None, limit=2_000_000, timeout=15, allow_redirects=True):
    parsed=urllib.parse.urlsplit(url)
    if parsed.scheme not in ("https","http") or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Use a valid HTTP(S) URL without embedded credentials.")
    headers={"User-Agent":"MossMayhem/1.0","Accept":"application/json, text/html, image/*, */*"}
    if payload is not None: headers["Content-Type"]="application/json"
    if token: headers["Authorization"]="Bearer "+token
    req=urllib.request.Request(url,data=json.dumps(payload).encode() if payload is not None else None,headers=headers,method=method)
    if allow_redirects:
        opener=urllib.request.build_opener()
    else:
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                return None
        opener=urllib.request.build_opener(NoRedirect())
    with opener.open(req,timeout=timeout) as response:
        data=response.read(limit+1)
        if len(data)>limit: raise ValueError("Response exceeds device limit.")
        return data,response.geturl(),response.headers.get_content_type()
def config():
    from configuration import snapshot
    return snapshot()
