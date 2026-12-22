"""Supported playback adapters; no provider credentials in the repository."""
import json, os, re, shutil, subprocess

def soloist(action, value=""):
    executable=os.environ.get("MOSS_SOLOIST") or shutil.which("soloist")
    if not executable:
        raise RuntimeError("Install Spotify Soloist from developer.spotify.com/personal/documentation/soloist and start it with --ws 127.0.0.1:9090.")
    if action not in ("status","now","queue","play","pause","next","prev","seek","volume","activate"):
        raise ValueError("Unsupported Soloist command.")
    args=[executable,"ctl","-w","127.0.0.1:"+os.environ.get("MOSS_SOLOIST_PORT","9090"),action]
    if action=="play" and value:
        if not re.fullmatch(r"spotify:(?:track|album|playlist|episode|show):[A-Za-z0-9]+",value):
            raise ValueError("Enter a Spotify track, album, playlist, episode or show URI.")
        args.append(value)
    elif action in ("seek","volume"):
        n=int(value)
        if n<0 or (action=="volume" and n>100):raise ValueError("Invalid playback value.")
        args.append(str(n))
    elif value:raise ValueError("This command takes no value.")
    if action in ("now","queue"):args.append("--json")
    result=subprocess.run(args,capture_output=True,text=True,timeout=12)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or "Soloist unavailable. Check its daemon and pairing.").strip()[:1000])
    body=result.stdout.strip()
    if action in ("now","queue") and body:
        try:return json.dumps(json.loads(body),ensure_ascii=False,indent=2)[:12000]
        except json.JSONDecodeError:return body[:12000]
    return body or "Soloist accepted "+action+"."

def soloist_setup(action,value=""):
    from common import STATE, read_json, write_json
    exe=os.environ.get("MOSS_SOLOIST") or shutil.which("soloist")
    if not exe:raise RuntimeError("Download Soloist for your Pi from Spotify's official downloads page.")
    if action=="key":
        if not value or len(value)>4096 or any(ord(c)<33 or ord(c)>126 for c in value):raise ValueError("Invalid API key format.")
        result=subprocess.run([exe,"setup-api-key"],input=value+"\n",capture_output=True,text=True,timeout=15)
        if result.returncode:raise RuntimeError("Soloist could not store the key. Stop the daemon and check its data directory.")
        return "API key stored by Soloist. Start the local receiver next."
    if action=="start":
        try:return soloist("status")
        except RuntimeError:pass
        stored=read_json("connection-secrets.json",{})
        if stored.get("soloist_key"):
            soloist_setup("key",stored["soloist_key"])
            stored.pop("soloist_key");write_json("connection-secrets.json",stored)
        with (STATE/"soloist.log").open("ab") as log:
            proc=subprocess.Popen([exe,"--device-name","Moss Mayhem","--ws","127.0.0.1:"+os.environ.get("MOSS_SOLOIST_PORT","9090")],stdin=subprocess.DEVNULL,stdout=log,stderr=log,start_new_session=True)
        import time
        time.sleep(2)
        if proc.poll() is not None:raise RuntimeError("Soloist exited. Check soloist.log; the build or key may need updating.")
        return "Receiver running. Pair once from Spotify on your phone. Audio plays on the Pi."
    if action=="status":return soloist("status")
    raise ValueError("Unknown Spotify setup action.")
