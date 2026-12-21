"""NetworkManager-backed Wi-Fi settings. Passwords are never command arguments."""
import os
import ipaddress
import re
import subprocess
import uuid

UUID = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")

def nm(*args, timeout=15):
    try:
        p=subprocess.run(["nmcli","--wait",str(min(timeout,90)),*args],capture_output=True,
                         text=True,timeout=timeout+5,env=dict(os.environ,LC_ALL="C"))
    except FileNotFoundError as exc:raise RuntimeError("Install NetworkManager (nmcli).") from exc
    if p.returncode:raise RuntimeError((p.stderr or p.stdout or "NetworkManager rejected the command.").strip()[:600])
    return p.stdout.strip()

def fields(line):
    """Decode nmcli's terse colon/backslash escaping."""
    result=[];value=[];escaped=False
    for c in line:
        if escaped:value.append(c);escaped=False
        elif c=="\\":escaped=True
        elif c==":":result.append("".join(value));value=[]
        else:value.append(c)
    if escaped:value.append("\\")
    result.append("".join(value))
    return result

def safe_field(value):
    return "".join(c if ord(c)>=32 and c not in "\t\r\n" else " " for c in value)

def rows(items):
    return "\n".join("\t".join(safe_field(x) for x in item) for item in items) or "No networks found."

def profiles():
    result=[]
    for line in nm("-t","-f","UUID,NAME,TYPE,AUTOCONNECT,DEVICE","connection","show").splitlines():
        f=fields(line)
        if len(f)==5 and f[2] in ("wifi","802-11-wireless") and UUID.fullmatch(f[0]):
            result.append(f)
    return result

def access_points():
    networks={}
    for line in nm("-t","-f","SSID,SECURITY,SIGNAL,IN-USE","device","wifi","list","--rescan","yes",timeout=25).splitlines():
        f=fields(line)
        if len(f)!=4:continue
        ssid,security,signal,active=f
        if not ssid or not signal.isdigit() or any(ord(c)<32 for c in ssid):continue
        security=security.strip()
        if security in ("","--"):mode="open"
        elif "802.1X" in security or "EAP" in security or "WEP" in security:mode="unsupported"
        elif "WPA3" in security and "WPA2" not in security and "WPA1" not in security:mode="sae"
        elif "WPA" in security:mode="psk"
        else:mode="unsupported"
        candidate=(int(signal),active=="*",mode,security)
        previous=networks.get(ssid)
        if previous is None or candidate[:2]>previous[:2]:networks[ssid]=candidate
    items=[]
    for ssid,(signal,active,mode,security) in sorted(networks.items(),key=lambda x:(not x[1][1],-x[1][0])):
        items.append((mode+"|"+ssid,ssid,("Connected  " if active else "")+f"{signal}%  "+(security or "Open").replace("--","Open")))
    return rows(items[:30])

def status():
    radio=nm("radio","wifi")
    lines=["Wi-Fi: "+radio]
    for line in nm("-t","-f","DEVICE,TYPE,STATE,CONNECTION","device","status").splitlines():
        f=fields(line)
        if len(f)==4 and f[1]=="wifi":
            lines.append(f"{f[0]}: {f[2]}\nNetwork: {f[3] or '-'}")
            if f[2]=="connected":
                lines.append(nm("-f","IP4.ADDRESS,IP4.GATEWAY,IP4.DNS,IP6.ADDRESS","device","show",f[0]))
    return "\n".join(lines)

def require_uuid(value):
    if not UUID.fullmatch(value):raise ValueError("Invalid saved network ID.")
    if not any(p[0]==value for p in profiles()):raise ValueError("Saved Wi-Fi network no longer exists.")
    return value

def create_profile(identifier,name,ssid,mode,password,hidden):
    """NetworkManager's AddConnection stores the PSK in its protected profile."""
    try:import dbus
    except ImportError as exc:raise RuntimeError("Install python3-dbus to add a Wi-Fi network.") from exc
    wireless={"ssid":dbus.ByteArray(ssid.encode("utf-8")),"mode":"infrastructure","hidden":dbus.Boolean(hidden)}
    settings={
        "connection":{"id":name,"uuid":identifier,"type":"802-11-wireless","autoconnect":dbus.Boolean(False)},
        "802-11-wireless":wireless,
        "ipv4":{"method":"auto"},"ipv6":{"method":"auto"}
    }
    if mode!="open":
        settings["802-11-wireless-security"]={
            "key-mgmt":"sae" if mode=="sae" else "wpa-psk","psk":password,
            "psk-flags":dbus.UInt32(0)}
    bus=dbus.SystemBus()
    proxy=bus.get_object("org.freedesktop.NetworkManager","/org/freedesktop/NetworkManager/Settings")
    try:
        dbus.Interface(proxy,"org.freedesktop.NetworkManager.Settings").AddConnection(settings,timeout=15)
    except dbus.DBusException as exc:
        raise RuntimeError("NetworkManager could not save the Wi-Fi profile. Check permissions and security settings.") from exc

def join(target,password,hidden=False):
    mode,sep,ssid=target.partition("|")
    if not sep or not ssid or len(ssid.encode("utf-8"))>32 or any(ord(c)<32 for c in ssid):
        raise ValueError("Enter a valid Wi-Fi network name (up to 32 bytes).")
    if mode not in ("open","psk","sae"):raise ValueError("Enterprise, WEP and unsupported security need a preconfigured NetworkManager profile.")
    if mode!="open" and (not password or any(c in password for c in "\r\n\x00")):
        raise ValueError("Enter the network password.")
    if mode=="psk" and not (8<=len(password)<=63 or re.fullmatch(r"[0-9A-Fa-f]{64}",password)):
        raise ValueError("WPA password must be 8–63 characters or a 64-digit hexadecimal key.")
    profile_name="Moss: "+ssid
    if any(p[1]==profile_name for p in profiles()):
        raise ValueError("This network is already saved. Open Saved to reconnect or forget it first.")
    identifier=str(uuid.uuid4())
    # The password travels over D-Bus, not through process arguments or a temporary file.
    create_profile(identifier,profile_name,ssid,mode,password,hidden)
    try:
        nm("connection","up","uuid",identifier,timeout=45)
    except Exception:
        try:nm("connection","delete","uuid",identifier)
        except Exception:pass
        raise
    nm("connection","modify","uuid",identifier,"connection.autoconnect","yes")
    return "Connected to "+ssid

def call(action,target="",value=""):
    if action=="status":return status()
    if action=="scan":return access_points()
    if action=="saved":
        return rows((p[0],p[1],("Connected  " if p[4] else "")+"Auto-join: "+p[3]) for p in profiles()[:30])
    if action in ("on","off"):
        nm("radio","wifi",action);return status()
    if action in ("join","hidden"):return join(target,value,action=="hidden")
    target=require_uuid(target)
    if action=="up":return nm("connection","up","uuid",target,timeout=45) or "Connected."
    if action=="down":return nm("connection","down","uuid",target) or "Disconnected."
    if action=="forget":return nm("connection","delete","uuid",target) or "Network forgotten."
    if action in ("auto-on","auto-off"):
        nm("connection","modify","uuid",target,"connection.autoconnect","yes" if action=="auto-on" else "no")
        return "Auto-join "+("enabled." if action=="auto-on" else "disabled.")
    if action=="dhcp":
        nm("connection","modify","uuid",target,"ipv4.method","auto","ipv4.addresses","","ipv4.gateway","")
        return "DHCP saved. Reconnect to apply."
    if action=="static":
        address,sep,gateway=value.partition("|")
        if not sep:raise ValueError("Enter IPv4 address/prefix and gateway.")
        interface=ipaddress.IPv4Interface(address)
        router=ipaddress.IPv4Address(gateway) if gateway else None
        if router and router not in interface.network:raise ValueError("Gateway must be in the local subnet.")
        nm("connection","modify","uuid",target,"ipv4.method","manual","ipv4.addresses",str(interface),"ipv4.gateway",str(router or ""))
        return "Static IPv4 saved. Reconnect to apply."
    if action=="dns":
        servers=[str(ipaddress.IPv4Address(x.strip())) for x in value.split(",") if x.strip()]
        if not 1<=len(servers)<=3:raise ValueError("Enter one to three IPv4 DNS addresses separated by commas.")
        nm("connection","modify","uuid",target,"ipv4.dns",",".join(servers),"ipv4.ignore-auto-dns","yes")
        return "DNS servers saved. Reconnect to apply."
    if action=="auto-dns":
        nm("connection","modify","uuid",target,"ipv4.dns","","ipv4.ignore-auto-dns","no")
        return "Automatic DNS saved. Reconnect to apply."
    if action=="detail":
        return nm("-f","connection.id,connection.autoconnect,802-11-wireless.ssid,ipv4.method,ipv4.addresses,ipv4.dns,ipv6.method","connection","show","uuid",target)
    raise ValueError("Unknown Wi-Fi action.")
