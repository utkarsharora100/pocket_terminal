"""Select a private IPv4 LAN interface; no routes or Wi-Fi are changed."""
from dataclasses import dataclass
import ipaddress
import json
import re
import socket
import subprocess

PRIVATE = tuple(ipaddress.ip_network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16"))

@dataclass(frozen=True)
class LanTarget:
    address: str
    subnet: ipaddress.IPv4Network
    hostname: str = ""

def choose_target(interfaces, preferred="", hostname=""):
    candidates=[]
    for device in interfaces:
        for info in device.get("addr_info",[]):
            if info.get("family")!="inet":continue
            try:
                addr=ipaddress.IPv4Address(info["local"])
                subnet=ipaddress.IPv4Network((addr,info["prefixlen"]),strict=False)
            except (ValueError,KeyError):continue
            if not any(addr in network for network in PRIVATE):continue
            name=device.get("ifname","")
            physical=name.startswith(("wl","eth","en"))
            if not physical:continue
            candidates.append((str(addr)!=preferred,not name.startswith("wl"),str(addr),subnet))
    if not candidates:raise ValueError("Connect the Pi to a private Wi-Fi or Ethernet LAN first.")
    _,_,address,subnet=min(candidates)
    return LanTarget(address,subnet,hostname)

def discover():
    preferred=""
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
            sock.connect(("192.0.2.1",9));preferred=sock.getsockname()[0]
    except OSError:pass
    try:
        interfaces=json.loads(subprocess.check_output(["ip","-j","-4","addr","show","up","scope","global"],text=True,timeout=4))
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        raise ValueError("Could not read the Pi's LAN interfaces.") from exc
    hostname=""
    try:
        name=socket.gethostname().lower()
        if re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",name):
            if subprocess.run(["systemctl","is-active","--quiet","avahi-daemon"],timeout=3).returncode==0:
                hostname=name+".local"
    except (OSError,subprocess.SubprocessError):pass
    return choose_target(interfaces,preferred,hostname)
