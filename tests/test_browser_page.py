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
from browser_geometry import PAGE_WIDTH as W, PAGE_HEIGHT as H, PageGeometry, viewport_for_url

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
        self.assertEqual(geometry,PageGeometry(W,H,W,H,0,0,0))
        self.assertEqual(len(data),W*H*2)
        self.assertEqual(data[:4],b"\x00\x00\xff\xff")
        offset=(10*W+10)*2
        self.assertEqual(data[offset:offset+2],b"\x00\x00")
    def test_pan_and_overview(self):
        frame,g=page_picture(png(320,240),offset=60)
        self.assertEqual(g,PageGeometry(320,240,250,188,0,0,60))
        self.assertEqual(len(base64.b64decode(frame)),W*H*2)
        self.assertAlmostEqual(g.tap(.5,.5)[1],99/188)
        _,g=page_picture(png(200,200),overview=True)
        self.assertEqual(g,PageGeometry(200,200,78,78,86,0,0))
        self.assertEqual(g.tap(.5,.5),(.5,.5))
        with self.assertRaises(ValueError):g.tap(.1,.5)
    def test_media_viewports(self):
        for u in ("https://youtube.com","https://music.youtube.com","https://youtu.be/id","https://open.spotify.com"):
            self.assertEqual(viewport_for_url(u),(200,200))
        self.assertEqual(viewport_for_url("https://spotify.com.example.org"),(320,240))
        s=Session(types.SimpleNamespace(engine="chromium"))
        s.engine=Mock()
        s.engine.current_url.return_value="https://open.spotify.com"
        s.engine.screenshot.return_value=png(200,200)
        s.execute({"action":"navigate","value":"https://open.spotify.com"})
        s.engine.set_viewport.assert_called_once_with(200,200)
        s.engine.current_url.return_value="https://example.org"
        s.engine.screenshot.return_value=png(320,240)
        s.execute({"action":"back"})
        self.assertEqual(s.engine.set_viewport.call_args.args,(320,240))
    def test_full_mode_default_and_tap_transform(self):
        s=Session(types.SimpleNamespace(engine="chromium"))
        s.engine=Mock()
        s.engine.current_url.return_value="https://example.org"
        s.engine.screenshot.return_value=png(320,240)
        s.engine.focus.return_value="search"
        result=s.execute({"action":"view"})
        self.assertEqual(result["mode"],"full")
        s.engine.reader.assert_not_called()
        s.execute({"action":"scroll","value":"60"})
        s.engine.scroll.assert_not_called()
        result=s.execute({"action":"click","value":"0.5,0.5"})
        self.assertEqual(result["focus"],"search")
        x,y=s.engine.click.call_args.args
        self.assertAlmostEqual(x,.5);self.assertAlmostEqual(y,99/188)
        s.execute({"action":"type_submit","value":"moss"})
        s.engine.type.assert_called_once_with("moss")
        s.engine.enter.assert_called_once()
        s.execute({"action":"scroll_x","value":"80"})
        s.engine.scroll_x.assert_called_once_with(80)

    def test_remote_login_exclusively_controls_existing_engine(self):
        s=Session(types.SimpleNamespace(engine="chromium"))
        engine=s.engine=Mock()
        engine.current_url.return_value="https://open.spotify.com/"
        frame=png(720,540)
        engine.screenshot.return_value=frame
        engine.focus.return_value="password"
        owner="remote-setup-session-token-12345"
        def execute(action,value="",key=owner):
            return s.execute({"action":action,"owner":key,"value":value})
        self.assertTrue(execute("remote_open","spotify")["ready"])
        engine.navigate.assert_called_once_with("https://open.spotify.com/")
        engine.set_viewport.assert_called_once_with(720,540)
        with self.assertRaises(RuntimeError):s.execute({"action":"view"})
        with self.assertRaises(RuntimeError):execute("remote_frame",key="different-remote-token-123456")
        self.assertEqual(base64.b64decode(execute("remote_frame")["image"]),frame)
        execute("remote_click","0.25,0.5")
        engine.click.assert_called_once_with(.25,.5)
        execute("remote_text","test-input")
        engine.type.assert_called_once_with("test-input")
        execute("remote_key","Enter")
        engine.key.assert_called_once_with("Enter")
        self.assertFalse(execute("remote_end")["ready"])
        self.assertIs(s.engine,engine)
        engine.close.assert_not_called()
        self.assertEqual(engine.set_viewport.call_args.args,(200,200))
        with self.assertRaises(ValueError):execute("remote_frame")
        self.assertEqual(s.execute({"action":"view"})["mode"],"full")
