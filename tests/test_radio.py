import pathlib
import sys
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "services"))
import radio

class RadioTest(unittest.TestCase):
    @patch("radio.shutil.which", return_value="/usr/sbin/iw")
    @patch("radio.subprocess.run")
    def test_read_only_commands(self, run, _which):
        run.return_value = Mock(returncode=0, stdout="Interface wlan0\n", stderr="")
        self.assertIn("wlan0", radio.call("interfaces"))
        self.assertEqual(run.call_args.args[0], ["iw", "dev"])
        run.return_value.stdout = "Wiphy phy0\n  Supported interface modes:\n    * managed\n    * monitor\n  Supported commands:\n    * start_ap\n"
        self.assertIn("* monitor", radio.call("capabilities"))
        self.assertNotIn("start_ap", radio.call("capabilities"))
        self.assertEqual(run.call_args.args[0], ["iw", "list"])
        with self.assertRaises(ValueError):
            radio.call("inject")

    @patch("radio.shutil.which", return_value=None)
    def test_missing_iw(self, _which):
        with self.assertRaisesRegex(RuntimeError, "Install iw"):
            radio.call("interfaces")
