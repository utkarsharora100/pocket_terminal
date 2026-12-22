"""Own the launch, status, timeout and explicit shutdown of the LAN portal."""
import contextlib
import fcntl
import ipaddress
import os
from pathlib import Path
import subprocess
import sys
import time

import common
from . import network, tls, onboarding
from .server import SetupServer
from .session import PairingSession

PORT, TUNNEL_PORT, LAN_PORT, TTL = 8443, 8444, 8080, 600
STATUS, RESULT, STOP = "setup-web-active.json", "setup-web-result.json", "setup-web.stop"


@contextlib.contextmanager
def lock(name, blocking=True):
    with os.fdopen(os.open(common.STATE/name, os.O_RDWR|os.O_CREAT, 0o600), "r+") as fd:
        fcntl.flock(fd, fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB))
        try:
            yield
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)


def active():
    try:
        with lock("setup-web-server.lock", blocking=False):
            return False
    except BlockingIOError:
        return True


def status():
    if active():
        state = common.read_json(STATUS, {})
        if state and state["expires"] > time.time():
            if state.get("mode") == "lan":
                return "Open on PC (10 min):\n"+state["url"]+"\nCode: "+state["code"]+"\nTrusted LAN only; no credentials."
            if state.get("mode") == "tunnel":
                return ("SSH tunnel setup ("+str(max(1, int((state["expires"]-time.time()+59)//60)))+" min left):\n"+state["url"]+
                        "\nCode: "+state["code"]+"\nRequires SSH port forwarding to Pi port 8444.")
            return ("Open on PC (10 min):\n"+state["url"]+
                    "\nCode: "+state["code"]+
                    ("\n"+state["hostname_url"] if state.get("hostname_url") else "")+
                    "\nVerify TLS SHA-256:\n"+state["fingerprint"]+
                    "\nCloses after Finish setup or 10 minutes.")
        return "Setup website starting or closing."
    result = common.read_json(RESULT, {})
    return "Setup website stopped. "+result.get("message", "Start to create a temporary pairing code.")


def serve(mode="lan"):
    if mode not in ("https", "tunnel", "lan"):
        raise ValueError("Unknown setup transport.")
    with lock("setup-web-server.lock", blocking=False):
        (common.STATE/STOP).unlink(missing_ok=True)
        try:
            if mode == "tunnel":
                target = network.LanTarget("127.0.0.1", ipaddress.ip_network("127.0.0.0/8"))
                context, fingerprint, port = None, "", TUNNEL_PORT
            elif mode == "lan":
                target = network.discover()
                context, fingerprint, port = None, "", LAN_PORT
            else:
                target = network.discover()
                context, fingerprint = tls.persistent(target, common.STATE/"setup-tls")
                port = PORT
            session = PairingSession(TTL)
            with SetupServer(target, port, context, session, mode) as server:
                state = {"url":server.origin, "code":session.code, "fingerprint":fingerprint, "mode":mode,
                    "hostname_url":f"{server.scheme}://{target.hostname}:{port}" if target.hostname else "", "expires":time.time()+TTL}
                common.write_json(STATUS, state)
                published_expiry=session.expires
                while not session.done and not (common.STATE/STOP).exists():
                    server.handle_request()
                    with session.lock:
                        if session.expires != published_expiry:
                            published_expiry=session.expires
                            state["expires"]=time.time()+max(0, published_expiry-time.monotonic())
                            common.write_json(STATUS,state)
                session.closed = True
        except ValueError as exc:
            common.write_json(RESULT, {"message":str(exc)})
        except (OSError, subprocess.SubprocessError):
            common.write_json(RESULT, {"message":"Could not start setup. Check port 8444." if mode == "tunnel" else ("Could not start LAN setup. Check LAN and port 8080." if mode == "lan" else "Could not start HTTPS setup. Check OpenSSL, LAN and port 8443.")})
        finally:
            (common.STATE/STATUS).unlink(missing_ok=True)
            (common.STATE/STOP).unlink(missing_ok=True)


def call(action):
    if action == "first-run":
        if not onboarding.pending():
            return "Initial setup already completed. Open Settings → PC setup to change configuration."
        return call("start")
    if action == "skip":
        onboarding.complete()
        call("stop")
        return "Setup skipped. Open Settings → PC setup whenever you are ready."
    if action in ("restart","tunnel","secure"):
        call("stop")
        for _ in range(30):
            if not active():
                return _start({"tunnel":"tunnel","secure":"https","restart":"lan"}[action])
            time.sleep(.2)
        raise RuntimeError("Setup website is still closing. Try again in a moment.")
    if action == "status":
        return status()
    if action == "stop":
        if active():
            (common.STATE/STOP).touch(mode=0o600)
        return "Setup website closing."
    if action != "start":
        raise ValueError("Unknown setup website action.")
    return _start("lan")


def _start(mode):
    with lock("setup-web-launch.lock"):
        if active():
            return status()
        (common.STATE/STATUS).unlink(missing_ok=True)
        (common.STATE/RESULT).unlink(missing_ok=True)
        script = Path(__file__).resolve().parents[1]/"setup_web.py"
        with (common.STATE/"setup-web.log").open("ab") as log:
            child = subprocess.Popen([sys.executable, str(script), "serve", mode], stdin=subprocess.DEVNULL,
                                     stdout=log, stderr=log, start_new_session=True)
        for _ in range(175):
            if active() and (common.STATE/STATUS).exists():
                return status()
            if child.poll() is not None:
                break
            time.sleep(.2)
        if child.poll() is None:
            child.terminate()
        raise RuntimeError(common.read_json(RESULT, {}).get("message", "Setup website did not start. Check setup-web.log and Wi-Fi."))
