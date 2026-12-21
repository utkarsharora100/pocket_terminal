import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"services"))

class WirelessTests(unittest.TestCase):
    def test_wifi_scan_and_escaping(self):
        import wifi
        raw="Cafe\\:Net:WPA2:83:*\nCafe\\:Net:WPA2:20:\nGuest:--:45:\nHidden enterprise:WPA2 802.1X:60:"
        with patch.object(wifi,"nm",return_value=raw):
            lines=wifi.call("scan").splitlines()
        self.assertEqual(len(lines),3)
        self.assertIn("psk|Cafe:Net\tCafe:Net\tConnected",lines[0])
        self.assertIn("open|Guest\tGuest\t45%  Open",lines[2])
        self.assertTrue(lines[1].startswith("unsupported|"))
    def test_join_password_not_in_argv(self):
        import wifi
        with patch.object(wifi,"profiles",return_value=[]),patch.object(wifi,"create_profile") as create,patch.object(wifi,"nm",return_value="") as nm:
            self.assertEqual(wifi.call("hidden","psk|My Network","longpassword"),"Connected to My Network")
            self.assertEqual(create.call_args.args[2:],("My Network","psk","longpassword",True))
            self.assertNotIn("longpassword",str(nm.call_args_list))
            self.assertIn("connection.autoconnect",nm.call_args.args)
        with self.assertRaises(ValueError):wifi.join("psk|My Network","short")
    def test_failed_join_cleans_only_new_profile(self):
        import wifi
        with patch.object(wifi,"profiles",return_value=[]),patch.object(wifi,"create_profile"),patch.object(wifi,"nm",side_effect=[RuntimeError("no network"),""]) as nm:
            with self.assertRaisesRegex(RuntimeError,"no network"):wifi.join("open|Test","")
            self.assertEqual(nm.call_args.args[:3],("connection","delete","uuid"))
    def test_saved_network_actions(self):
        import wifi
        identifier="12345678-abcd-1234-abcd-123456789abc"
        with patch.object(wifi,"profiles",return_value=[[identifier,"Moss","wifi","yes","wlan0"]]),patch.object(wifi,"nm",return_value="") as nm:
            self.assertIn("Connected",wifi.call("saved"))
            wifi.call("auto-off",identifier)
            self.assertEqual(nm.call_args.args[-2:],("connection.autoconnect","no"))
            wifi.call("static",identifier,"192.168.1.20/24|192.168.1.1")
            self.assertIn("192.168.1.20/24",nm.call_args.args)
            wifi.call("dns",identifier,"1.1.1.1,8.8.8.8")
            self.assertIn("1.1.1.1,8.8.8.8",nm.call_args.args)
            with self.assertRaises(ValueError):wifi.call("static",identifier,"192.168.1.20/24|10.0.0.1")
            with self.assertRaises(ValueError):wifi.call("forget","not-a-uuid")
    def test_bluetooth_actions(self):
        import bluetooth
        mac="01:23:45:67:89:AB"
        with patch.object(bluetooth,"bt",side_effect=["Device "+mac+" Headphones","Paired: yes","Paired: yes"]) as bt:
            self.assertIn("Headphones",bluetooth.call("paired"))
            self.assertIn("Paired: yes",bluetooth.call("pair",mac))
            self.assertEqual(bt.call_args_list[1].args,("--agent","NoInputNoOutput","pair",mac))
        with patch.object(bluetooth,"bt",return_value="") as bt:
            bluetooth.call("visible")
            self.assertEqual(bt.call_args_list[0].args,("discoverable-timeout","120"))
        with self.assertRaises(ValueError):bluetooth.call("remove","invalid")
    def test_bridge_failure_log(self):
        import local_runtime
        with tempfile.TemporaryDirectory() as temp,patch.object(local_runtime,"STATE",pathlib.Path(temp)):
            (pathlib.Path(temp)/"browser.log").write_text("Traceback:\nModuleNotFoundError: No module named 'PIL'\n")
            self.assertIn("No module named 'PIL'",local_runtime.browser_failure("Bridge exited"))
