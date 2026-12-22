import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "services"))
import common
import capture
import capture_config
import radio_tools

class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.patch = patch.object(common, "STATE", pathlib.Path(self.temp.name))
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def config(self, method="pcap"):
        for key, value in {"interface":"mon0", "bssid":"02:11:22:33:44:55", "channel":"6",
                           "duration":"15", "method":method}.items():
            capture_config.set_value(key, value)
        return capture_config.ready()

    def test_explicit_lab_target_and_bounds(self):
        with self.assertRaises(ValueError):
            capture_config.ready()
        for key,value in (("interface","--bad"),("bssid","ff:ff:ff:ff:ff:ff"),("channel","0"),("duration","9999"),("method","inject")):
            with self.assertRaises(ValueError):
                capture_config.set_value(key,value)
        config=self.config()
        cmd=capture.build_command(config, capture.root())
        self.assertEqual(cmd[0],"tcpdump")
        self.assertIn("20000",cmd)
        self.assertIn("02:11:22:33:44:55",cmd[-1])
        config=self.config("survey")
        cmd=capture.build_command(config,capture.root())
        self.assertEqual(cmd[0],"airodump-ng")
        self.assertEqual(cmd[cmd.index("--output-format")+1],"csv")
        self.assertEqual(cmd[cmd.index("--bssid")+1],config["bssid"])

    def test_exclusive_lock(self):
        with capture.idle_lock():
            self.assertTrue(capture.active())
            with self.assertRaises(RuntimeError):
                capture.call("set","duration","15")
        self.assertFalse(capture.active())

    @patch("radio_tools.radio.iw")
    def test_inventory_and_connected_protection(self, iw):
        iw.return_value="phy#0\n Interface wlan0\n type managed\n Interface mon0\n type monitor"
        devices=radio_tools.inventory()
        self.assertEqual(devices["mon0"]["type"],"monitor")
        iw.return_value="Connected to 12:34:56:78:90:ab"
        with self.assertRaisesRegex(RuntimeError,"connected"):
            radio_tools.require_idle_phy("mon0",devices)

    def test_survey_keeps_only_selected_summary(self):
        folder=capture.root()
        source=folder/"survey-01.csv"
        source.write_text("02:11:22:33:44:55, a, b, 6, 54, WPA2, CCMP, PSK, -42, 12, 0, , 4, Lab1\n"
                          "04:12:22:33:44:55, a, b, 1, 54, WPA2, CCMP, PSK, -70, 2, 0, , 4, Other\n")
        capture.save_survey(folder,"02:11:22:33:44:55")
        summary=(folder/"summary.txt").read_text()
        self.assertIn("Lab1",summary)
        self.assertNotIn("Other",summary)
        self.assertFalse(source.exists())
