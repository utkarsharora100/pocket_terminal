import json, base64, os, urllib.error
from common import STATE,config,request
from local_runtime import browser_token,ensure_browser,bridge_url,browser_failure
from browser_address import navigation_target,remember
from browser_geometry import PAGE_WIDTH,PAGE_HEIGHT,READER_WIDTH,READER_HEIGHT
def browse(mode,action,value=""):
    if mode not in ("smart","full"):raise ValueError("Invalid browser mode.")
    if action=="navigate":value=navigation_target(value)
    url=bridge_url()
    token=browser_token()
    if action=="close":
        from local_runtime import existing_bridge
        if not existing_bridge():return "Browser already closed."
    else:ensure_browser()
    try:raw,_,_=request(url.rstrip("/")+"/v1/browser",{"mode":mode,"action":action,"value":value},token=token,timeout=55)
    except urllib.error.HTTPError as error:
        try:detail=json.loads(error.read(10000)).get("error")
        except Exception:detail=None
        raise RuntimeError(detail or f"Browser bridge HTTP {error.code}") from error
    except (TimeoutError,urllib.error.URLError) as error:
        raise RuntimeError(browser_failure("Browser renderer timed out. Check browser.log.")) from error
    data=json.loads(raw)
    if action=="navigate":remember(data.get("url") or value)
    name="page.rgb" if mode=="full" else "reader.rgb";path=STATE/name;path.unlink(missing_ok=True)
    if data.get("image"):
        image=base64.b64decode(data["image"],validate=True)
        expected=PAGE_WIDTH*PAGE_HEIGHT*2 if mode=="full" else READER_WIDTH*READER_HEIGHT*2
        if len(image)!=expected:raise ValueError("Invalid image size.")
        path.write_bytes(image)
    elif mode=="full" and action!="close":raise RuntimeError("Browser returned no rendered page.")
    if mode=="full" and action=="click" and data.get("focus") in ("search","text","password"):
        return "MOSS_FOCUS:"+data["focus"]
    links=data.get("links",[])
    if mode=="smart":
        (STATE/"browser-links.txt").write_text("\n".join(x["url"] for x in links if x.get("url"))[:16000],encoding="utf-8")
    return "\n".join(part for part in (data.get("title",""),data.get("url",""),data.get("text",""),"\n".join(f"{i+1}. {x.get('label','')} | {x.get('url','')}" for i,x in enumerate(links))) if part)[:15000]
