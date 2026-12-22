import json, os, base64
from common import config, request, read_json, write_json
from configuration import credential

def token_at(endpoint, stored=None):
    # An environment token is scoped to the environment-configured endpoint.
    environment_url=os.environ.get('MOSS_LM_URL','').rstrip('/')
    return (os.environ.get('MOSS_LM_TOKEN') if environment_url and endpoint.rstrip('/')==environment_url else None) or stored

def models_at(endpoint, token=None):
    endpoint=endpoint.rstrip("/")
    if not endpoint:raise ValueError("Set the LM Studio URL in Settings.")
    if not endpoint.endswith("/v1"):endpoint+="/v1"
    raw,_,_=request(endpoint+"/models",token=token,timeout=8,allow_redirects=False)
    models=json.loads(raw)["data"]
    return [str(m["id"]) for m in models]

def complete(messages, maximum=700):
    c=config()
    endpoint=c.get("endpoint","").rstrip("/")
    if not endpoint: raise ValueError("Set LM Studio URL in Settings first (http://PC-IP:1234/v1).")
    if not endpoint.endswith("/v1"): endpoint+="/v1"
    token=token_at(c.get("endpoint",""),credential("lm_token"))
    model=c.get("model","")
    if not model:
        models=models_at(endpoint,token)
        if not models: raise ValueError("Load a model in LM Studio first.")
        model=models[0]
    raw,_,_=request(endpoint+"/chat/completions",{"model":model,"messages":messages,"max_tokens":maximum,"stream":False},token,timeout=70,allow_redirects=False)
    return json.loads(raw)["choices"][0]["message"]["content"]
def chat(text):
    if not text.strip(): raise ValueError("Enter a message.")
    history=read_json("chat.json",[])[-12:]
    history.append({"role":"user","content":text})
    answer=complete(history)
    history.append({"role":"assistant","content":answer})
    write_json("chat.json",history[-20:])
    return answer
def transcribe(path):
    from PIL import Image
    import io
    buf=io.BytesIO()
    with Image.open(path) as im: im.save(buf,format="PNG")
    encoded=base64.b64encode(buf.getvalue()).decode()
    return complete([{"role":"user","content":[{"type":"text","text":"Transcribe the handwritten text exactly. Output only the text, or [unreadable]."},{"type":"image_url","image_url":{"url":"data:image/png;base64,"+encoded}}]}],300)

def check_models():
    endpoint=config().get("endpoint","")
    models=models_at(endpoint,token_at(endpoint,credential("lm_token")))
    return "LM Studio reachable.\n"+"\n".join(models) if models else "LM Studio reachable; no loaded models."
