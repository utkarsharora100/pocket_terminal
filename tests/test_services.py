import os, sys, tempfile, threading, unittest, json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"services"))
state=tempfile.TemporaryDirectory();os.environ["MOSS_STATE"]=state.name;os.environ["MOSS_MUSIC"]=str(Path(state.name)/"music")
from common import STATE, write_json, read_json
import ai, browser, notes, music, gadgets, main
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path=="/v1/models": self.reply(b'{"data":[{"id":"test-model"}]}',"application/json")
        elif self.path=="/audio":self.reply(b"ID3test","audio/mpeg")
        elif self.path=="/image":
            import io
            from PIL import Image
            b=io.BytesIO();Image.new("RGB",(12,8),"black").save(b,format="PNG");self.reply(b.getvalue(),"image/png")
        else:self.reply(b'<html><script>ignore-me</script><h1>Forest</h1><p>Readable article</p><img src="/image"><a href="/next">Next</a></html>',"text/html")
    def do_POST(self):
        parsed=json.loads(self.rfile.read(int(self.headers.get("Content-Length",0))))
        assert parsed["model"]=="test-model" and parsed["messages"]
        self.reply(b'{"choices":[{"message":{"content":"Response from test HTTP endpoint"}}]}',"application/json")
    def reply(self,data,mime):
        self.send_response(200);self.send_header("Content-Type",mime);self.end_headers();self.wfile.write(data)
    def log_message(self,*args):pass
class Services(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
        cls.url="http://127.0.0.1:"+str(cls.server.server_port)
    @classmethod
    def tearDownClass(cls):cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def test_settings(self):
        main.settings("theme","Moon");self.assertEqual(main.get("theme"),"Moon")
        with self.assertRaises(ValueError):main.settings("theme","unknown")
    def test_chat_http_and_persistence(self):
        main.settings("endpoint",self.url+"/v1");main.settings("model","")
        self.assertEqual(ai.chat("Hello"),"Response from test HTTP endpoint")
        self.assertEqual(read_json("chat.json",[])[-1]["role"],"assistant")
    def test_reader_image_and_links(self):
        text=browser.page(self.url)
        self.assertIn("Readable article",text);self.assertNotIn("ignore-me",text)
        self.assertIn(self.url+"/next",text);self.assertEqual((STATE/"reader.rgb").stat().st_size,104*64*2)
    def test_save_note(self):
        self.assertIn("Saved",notes.save("Actual note"));self.assertIn("Actual note",notes.list_notes())
    def test_download_and_library(self):
        self.assertIn("Saved",music.download(self.url+"/audio"));self.assertIn(".mp3",music.library())
    def test_hardware_inventory_read(self):
        for bus in ("usb","i2c","spi"):self.assertIsInstance(gadgets.devices(bus),str)
    def test_invalid_url(self):
        with self.assertRaises(ValueError):browser.page("file:///etc/passwd")
if __name__=="__main__":unittest.main()
