"""Logical browser and physical e-paper geometry are deliberately separate."""
from dataclasses import dataclass
from urllib.parse import urlsplit

PAGE_WIDTH = 250
PAGE_HEIGHT = 78
VIEW_WIDTH = 320
VIEW_HEIGHT = 240
MEDIA_WIDTH = MEDIA_HEIGHT = 200

def is_media_url(url):
    host = (urlsplit(url).hostname or "").lower().rstrip(".")
    return any(host == domain or host.endswith("."+domain) for domain in ("youtube.com","youtu.be","spotify.com"))

def viewport_for_url(url):
    if is_media_url(url):
        return MEDIA_WIDTH,MEDIA_HEIGHT
    return VIEW_WIDTH,VIEW_HEIGHT

READER_WIDTH = 104
READER_HEIGHT = 64

@dataclass(frozen=True)
class PageGeometry:
    width: int
    height: int
    scaled_w: int
    scaled_h: int
    left: int
    top: int
    offset: int

    @property
    def max_offset(self):
        return max(0,self.scaled_h-PAGE_HEIGHT)

    def tap(self,x,y):
        px=x*PAGE_WIDTH-self.left
        py=y*PAGE_HEIGHT-self.top+self.offset
        if not 0<=px<self.scaled_w or not 0<=py<self.scaled_h:
            raise ValueError("Tap is outside the rendered page.")
        return px/self.scaled_w,py/self.scaled_h

    def css_scroll(self,amount):
        return round(amount*self.height/self.scaled_h)
