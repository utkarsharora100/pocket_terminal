import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "services"))
import bluetooth_audit as bt
import wifi_audit as wlan
import common

class AuditTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.state = patch.object(common, "STATE", pathlib.Path(self.tmp.name))
        self.state.start()

    def tearDown(self):
        self.state.stop()
        self.tmp.cleanup()

    def test_wifi_baseline_flags_only_advertised_changes(self):
        raw = ("02\\:11\\:22\\:33\\:44\\:55:Lab:WPA2:74:6\n"
               "04\\:11\\:22\\:33\\:44\\:55:Lab:--:30:6")
        with patch("wifi_audit.capture_config.get", return_value={"bssid":"02:11:22:33:44:55"}), patch("wifi_audit.wifi.nm", return_value=raw) as nm:
            self.assertIn("not proof", wlan.call("ap"))
            self.assertIn("baseline saved", wlan.call("save"))
            nm.return_value = raw.replace(":WPA2:74:6", ":WPA3:74:11")
            self.assertIn("channel, security", wlan.call("compare"))
            self.assertIn("--rescan", nm.call_args.args)
            self.assertEqual(nm.call_args.args[-1], "no")

    def test_gatt_only_on_paired_connected_device_and_no_values(self):
        path = "/org/bluez/hci0/dev_02_11_22_33_44_55"
        entries = {path:{bt.DEVICE:{"Paired":True,"Address":"02:11:22:33:44:55","Connected":True,"ServicesResolved":True}},
                   path+"/service0":{bt.SERVICE:{"UUID":"service"}},
                   path+"/service0/char1":{bt.CHARACTERISTIC:{"UUID":"char","Flags":["write"],"Value":b"private"}},
                   "/org/bluez/hci0/dev_other":{bt.DEVICE:{"Paired":False,"Address":"02:11:22:33:44:56"}}}
        with patch("bluetooth_audit.objects", return_value=entries):
            with self.assertRaises(ValueError):
                bt.call("select","02:11:22:33:44:56")
            bt.call("select","02:11:22:33:44:55")
            result = bt.call("gatt")
            self.assertIn("protection not declared: 1",result)
            self.assertNotIn("private",result)
            entries[path][bt.DEVICE]["Connected"] = False
            with self.assertRaises(ValueError):
                bt.call("gatt")

    def test_controller_policy_and_paired_inventory(self):
        with patch("bluetooth_audit.objects", return_value={"/org/bluez/hci0":{bt.ADAPTER:{"Powered":True,"Pairable":True}}}):
            self.assertIn("Pairable: yes",bt.call("controller"))
            self.assertIn("Paired devices: 0",bt.call("pairing"))
