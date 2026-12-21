from html.parser import HTMLParser
from urllib.parse import urljoin
from common import request, STATE
from browser_address import navigation_target, remember
class Reader(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts=[]; self.images=[]; self.links=[]; self.ignore=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ("script","style","noscript","svg"): self.ignore+=1
        if self.ignore: return
        if tag in ("p","h1","h2","h3","li","br","article","section","div"): self.parts.append("\n")
        if tag=="img" and a.get("src"): self.images.append(a["src"])
        if tag=="a" and a.get("href"): self.links.append(a["href"])
    def handle_endtag(self,tag):
        if tag in ("script","style","noscript","svg"): self.ignore=max(0,self.ignore-1)
        if not self.ignore and tag in ("p","li","h1","h2","h3"): self.parts.append("\n")
    def handle_data(self,data):
        if not self.ignore: self.parts.append(" ".join(data.split())+" ")
def page(url):
    url=navigation_target(url)
    image_file=STATE/"reader.rgb"
    image_file.unlink(missing_ok=True)
    (STATE/"browser-links.txt").unlink(missing_ok=True)
    raw,final,mime=request(url,limit=1_500_000)
    remember(final)
    if mime.startswith("image/"): image(raw)
    elif mime in ("text/html","application/xhtml+xml"):
        parser=Reader(); parser.feed(raw.decode("utf-8","replace"))
        for candidate in parser.images[:3]:
            try:
                data,_,typ=request(urljoin(final,candidate),limit=500_000,timeout=4)
                if typ.startswith("image/"): image(data); break
            except Exception: continue
        text="\n".join(" ".join(p.split()) for p in "".join(parser.parts).splitlines() if p.strip())
        links="\n".join(dict.fromkeys(urljoin(final,x) for x in parser.links[:15] if not x.startswith(("#","javascript:"))))
        (STATE/"browser-links.txt").write_text(links,encoding="utf-8")
        return (text+"\n\nLinks:\n"+links)[:12000] or "No readable text."
    else: return raw.decode("utf-8","replace")[:12000]
    return "Image loaded."
def image(raw):
    from PIL import Image, ImageOps
    import io
    Image.MAX_IMAGE_PIXELS=8_000_000
    with Image.open(io.BytesIO(raw)) as im:
        im.thumbnail((104,64))
        out=Image.new("L",(104,64),255)
        out.paste(im.convert("L"),((104-im.width)//2,(64-im.height)//2))
        pixels=out.convert("1")
        (STATE/"reader.rgb").write_bytes(bytes(v for p in (pixels.get_flattened_data() if hasattr(pixels,"get_flattened_data") else pixels.getdata()) for v in ((255,255) if p else (0,0))))
