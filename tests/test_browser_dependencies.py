import pathlib
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"services"))
from browser_dependencies import wpe_problem, chromium_problem
from chromium_cdp import ChromiumCDP

class BrowserDependenciesTest(unittest.TestCase):
    def test_cog_old_version(self):
        with patch("browser_dependencies.shutil.which",return_value="/usr/bin/cog"),patch("browser_dependencies.importlib.util.find_spec",return_value=True),patch("browser_dependencies.subprocess.run",return_value=subprocess.CompletedProcess([],0,"Cog 0.8.1","")):
            self.assertIn("lacks stable WebDriver",wpe_problem())
    def test_cog_new_version(self):
        with patch("browser_dependencies.shutil.which",return_value="/usr/bin/cog"),patch("browser_dependencies.importlib.util.find_spec",return_value=True),patch("browser_dependencies.subprocess.run",return_value=subprocess.CompletedProcess([],0,"Cog 0.16.1","")):
            self.assertIsNone(wpe_problem())
    def test_chromium_without_playwright(self):
        with patch("browser_dependencies.shutil.which",return_value="/usr/bin/chromium"),patch("browser_dependencies.importlib.util.find_spec",side_effect=lambda name: name=="websocket"):
            self.assertIsNone(chromium_problem())
    def test_cdp_event_and_reply(self):
        import json
        from unittest.mock import Mock
        c=ChromiumCDP.__new__(ChromiumCDP);c.sequence=0;c.events=[];c.ws=Mock()
        c.ws.recv.side_effect=[json.dumps({"method":"Page.loadEventFired"}),json.dumps({"id":1,"result":{"data":"abc"}})]
        self.assertEqual(c.call("Page.captureScreenshot",format="png"),{"data":"abc"})
        self.assertEqual(c.events,["Page.loadEventFired"])
