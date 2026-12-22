"""Generate an ephemeral certificate with the actual LAN addresses in its SAN."""
import hashlib
import pathlib
import ssl
import subprocess

def create(target,directory):
    directory=pathlib.Path(directory)
    cert,key=directory/"cert.pem",directory/"key.pem"
    names="IP:"+target.address+(",DNS:"+target.hostname if target.hostname else "")
    subprocess.run(["openssl","req","-x509","-nodes","-newkey","rsa:2048","-days","1",
                    "-subj","/CN=Moss Mayhem Setup","-addext","subjectAltName="+names,
                    "-keyout",str(key),"-out",str(cert)],check=True,capture_output=True,timeout=25)
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(cert,key)
    digest=hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert.read_text())).hexdigest().upper()
    return ctx,":".join(digest[i:i+2] for i in range(0,64,2))
