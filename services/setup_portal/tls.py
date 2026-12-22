"""Create and reuse an IP/hostname-specific private LAN certificate."""
import hashlib
from pathlib import Path
import ssl
import subprocess
import tempfile
import os


def _load(cert, key):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(cert, key)
    digest = hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert.read_text())).hexdigest().upper()
    return ctx, ":".join(digest[i:i+2] for i in range(0, 64, 2))


def create(target, directory):
    """Generate a server-only leaf certificate; used by isolated tests too."""
    directory = Path(directory)
    cert, key = directory/"cert.pem", directory/"key.pem"
    names = "IP:" + target.address + (",DNS:" + target.hostname if target.hostname else "")
    # Do not inherit Raspberry Pi OS's OpenSSL req/v3_ca defaults.
    # Explicit SHA-256, server-only EKU and key usage for strict Chromium verifiers.
    profile = directory/"server.cnf"
    profile.write_text("[req]\ndistinguished_name=dn\nprompt=no\nx509_extensions=server\n"
                       "[dn]\nCN=Moss Mayhem Setup\n[server]\n"
                       "basicConstraints=critical,CA:FALSE\n"
                       "keyUsage=critical,digitalSignature,keyEncipherment\n"
                       "extendedKeyUsage=serverAuth\nsubjectKeyIdentifier=hash\n"
                       "authorityKeyIdentifier=keyid\nsubjectAltName="+names+"\n")
    try:
        subprocess.run(["openssl", "req", "-x509", "-nodes", "-newkey", "rsa:2048",
                        "-sha256", "-days", "365", "-config", str(profile),
                        "-keyout", str(key), "-out", str(cert)],
                       check=True, capture_output=True, timeout=25)
    finally:
        profile.unlink(missing_ok=True)
    key.chmod(0o600)
    return _load(cert, key)


def persistent(target, root):
    """Keep the same trusted certificate across retries on the same LAN address."""
    root = Path(root)
    identity = hashlib.sha256(("server-v2\n"+target.address+"\n"+target.hostname).encode()).hexdigest()[:24]
    directory = root/identity
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    cert, key = directory/"cert.pem", directory/"key.pem"
    try:
        subprocess.run(["openssl", "x509", "-in", str(cert), "-noout", "-checkend", "86400"],
                       check=True, capture_output=True, timeout=5)
        subprocess.run(["openssl", "verify", "-CAfile", str(cert), "-purpose", "sslserver",
                        "-verify_ip", target.address, str(cert)], check=True, capture_output=True, timeout=5)
        key.chmod(0o600)
        return _load(cert, key)
    except (OSError, ssl.SSLError, subprocess.SubprocessError, ValueError):
        pass
    with tempfile.TemporaryDirectory(prefix="new-", dir=directory) as temp:
        ctx, fingerprint = create(target, temp)
        os.replace(Path(temp)/"key.pem", key)
        os.replace(Path(temp)/"cert.pem", cert)
    return ctx, fingerprint
