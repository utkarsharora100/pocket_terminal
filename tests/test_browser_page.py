"""Test the real image conversion and geometry protocol with fixed PNG inputs."""
import base64
import io
import pathlib
import sys
import types
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"services"))
from PIL import Image
from browser_bridge import page_picture, Session
from browser_geometry import PAGE_WIDTH as W, PAGE_HEIGHT as H

def png(width,height):
    image=Image.new("L",(width,height),255)
    image.putpixel((0,0),0)
    image.putpixel((min(10,width-1),min(10,height-1)),100)
    data=io.BytesIO();image.save(data,format="PNG")
    return data.getvalue()

class PageTest(unittest.TestCase):
    def test_native_pixels(self):
        frame,geometry=page_picture(png(W,H))
        data=base64.b64decode(frame)
        self.assertEqual(geometry,(W,H,W,H))
        self.assertEqual(len(data),W*H*2)
        self.assertEqual(data[:4],b"\x00\x00\xff\xff")
        offset=(10*W+10)*2
        self.assertEqual(data[offset:offset+2],b"\x00\x00")
    def test_crop_and_pad(self):
        frame,geometry=page_picture(png(320,120))
        self.assertEqual(geometry,(320,120,W,H))
        self.assertEqual(len(base64.b64decode(frame)),W*H*2)
        frame,geometry=page_picture(png(100,40))
        self.assertEqual(geometry,(100,40,100,40))
        self.assertEqual(base64.b64decode(frame)[-2:],b"\xff\xff")
    def test_full_mode_default_and_tap_transform(self):
        # Engine test double supplies a PNG; no live browser claim.
        s=Session(types.SimpleNamespace(engine="chromium"))
        s.engine=Mock()
        s.engine.screenshot.return_value=png(320,120)
        result=s.execute({"action":"view"})
        self.assertEqual(result["mode"],"full")
        self.assertEqual(result["text"],"")
        s.engine.reader.assert_not_called()
        s.execute({"action":"click","value":"0.5,0.5"})
        x,y=s.engine.click.call_args.args
        self.assertAlmostEqual(x,W*.5/320);self.assertAlmostEqual(y,H*.5/120)
        s.execute({"action":"scroll_x","value":"80"})
        s.engine.scroll_x.assert_called_once_with(80)
