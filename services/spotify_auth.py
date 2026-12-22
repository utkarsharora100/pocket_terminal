"""Spotify OAuth Authorization Code with PKCE; no client secret on the Pi."""
import base64, hashlib, json, os, secrets, time, urllib.parse, urllib.request
from common import STATE, read_json, write_json
from configuration import credential
TOKEN_URL="https://accounts.spotify.com/api/token"
SCOPES="user-read-playback-state user-modify-playback-state user-read-currently-playing"
def exchange(data):
    req=urllib.request.Request(TOKEN_URL,data=urllib.parse.urlencode(data).encode(),headers={"Content-Type":"application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req,timeout=15) as response: return json.load(response)
def token(force=False):
    supplied=os.getenv("MOSS_SPOTIFY_TOKEN") or credential("spotify_token")
    if supplied: return supplied
    stored=read_json("spotify.json",{})
    if not stored: raise ValueError("Run python3 services/spotify_auth.py CLIENT_ID REDIRECT_URI first.")
    if not force and stored["expires"]>time.time()+60:return stored["access_token"]
    result=exchange({"grant_type":"refresh_token","refresh_token":stored["refresh_token"],"client_id":stored["client_id"]})
    stored.update(result);stored["expires"]=time.time()+result["expires_in"];write_json("spotify.json",stored)
    return stored["access_token"]
def authorize(client_id,redirect_uri):
    verifier=secrets.token_urlsafe(64);state=secrets.token_urlsafe(24)
    challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    params={"response_type":"code","client_id":client_id,"scope":SCOPES,"redirect_uri":redirect_uri,"state":state,"code_challenge_method":"S256","code_challenge":challenge}
    print("Open this URL in a browser on your Pi or phone, approve access, then copy the complete redirect URL:")
    print("https://accounts.spotify.com/authorize?"+urllib.parse.urlencode(params))
    redirected=urllib.parse.urlsplit(input("Redirect URL: ").strip())
    expected=urllib.parse.urlsplit(redirect_uri)
    if (redirected.scheme,redirected.netloc,redirected.path)!=(expected.scheme,expected.netloc,expected.path):raise ValueError("Redirect URI mismatch.")
    params=urllib.parse.parse_qs(redirected.query)
    if params.get("state")!=[state] or "code" not in params:raise ValueError("Authorization denied or state mismatch.")
    result=exchange({"grant_type":"authorization_code","code":params["code"][0],"redirect_uri":redirect_uri,"client_id":client_id,"code_verifier":verifier})
    result["client_id"]=client_id;result["expires"]=time.time()+result["expires_in"];write_json("spotify.json",result)
    print("Spotify connected. Credentials stored in the private Moss state directory.")
if __name__=="__main__":
    import sys
    if len(sys.argv)!=3:sys.exit("Usage: python3 services/spotify_auth.py CLIENT_ID REDIRECT_URI")
    authorize(*sys.argv[1:])
