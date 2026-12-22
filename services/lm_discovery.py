"""Explicit, bounded discovery of OpenAI-compatible servers on the local LAN."""
import concurrent.futures
import ipaddress
import json
import subprocess
import urllib.request

def addresses():
    routes=json.loads(subprocess.check_output(["ip","-j","-4","route","show","default"],text=True,timeout=4))
    if not routes:raise ValueError("Connect to Wi-Fi first.")
    dev=routes[0]["dev"]
    devices=json.loads(subprocess.check_output(["ip","-j","-4","addr","show","dev",dev],text=True,timeout=4))
    for device in devices:
        for info in device.get("addr_info",[]):
            if info.get("family")!="inet" or info.get("scope")!="global":continue
            address=ipaddress.IPv4Address(info["local"])
            if not address.is_private:continue
            subnet=ipaddress.IPv4Network((address,max(24,int(info["prefixlen"]))),strict=False)
            return [str(host) for host in subnet.hosts() if host!=address]
    raise ValueError("No private IPv4 LAN found.")

def probe(host):
    url=f"http://{host}:1234/v1"
    # Do not send credentials, use proxies, or follow redirects during discovery.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    try:
        with opener.open(url+"/models",timeout=.5) as response:
            body=response.read(65537)
            if len(body)>65536:return None
            models=json.loads(body).get("data")
            if isinstance(models,list) and all(isinstance(model,dict) and isinstance(model.get("id"),str) for model in models):
                return url
    except (OSError,ValueError,AttributeError):pass
    return None

def discover():
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as pool:
        servers=[server for server in pool.map(probe,addresses()) if server]
    return "\n".join(servers[:12]) or "No compatible server found. Enable LAN access in LM Studio or enter its URL."
