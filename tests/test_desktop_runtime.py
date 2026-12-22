"""Verify launch arguments and temporary transport ownership without hardware."""
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"services"))
from desktop_remote import DesktopRemote
from graphical_browser import GraphicalChromium


class DesktopRuntimeTest(unittest.TestCase):
    def test_chromium_launch_has_no_automation_flags(self):
        with tempfile.TemporaryDirectory() as profile, \
                patch.object(GraphicalChromium,"choose_display",return_value=":99"), \
                patch.object(GraphicalChromium,"spawn",return_value=Mock()) as spawn, \
                patch.object(GraphicalChromium,"wait_for"), \
                patch("graphical_browser.subprocess.run"), \
                patch("graphical_browser.stop_process"), \
                patch.object(GraphicalChromium,"settle"):
            desktop=GraphicalChromium("/usr/bin/chromium-browser",profile)
            try:
                commands=[call.args[0] for call in spawn.call_args_list]
                self.assertIn("-nolisten",commands[0])
                self.assertIn("tcp",commands[0])
                self.assertEqual(commands[1],["openbox"])
                chromium=commands[2]
                self.assertIn("--user-data-dir="+profile,chromium)
                self.assertIn("--start-maximized",chromium)
                self.assertFalse(any(flag.startswith(("--headless","--remote-debugging","--enable-automation","--no-sandbox")) for flag in chromium))
            finally:
                desktop.close()

    def test_temporary_novnc_is_loopback_only_and_password_removed(self):
        with tempfile.TemporaryDirectory() as temp:
            root=pathlib.Path(temp)
            (root/"vnc.html").write_text("test",encoding="utf-8")
            desktop=Mock(directory=root,display=":99",env={"XAUTHORITY":str(root/"auth")})
            desktop.spawn.return_value.poll.return_value=None
            with patch("desktop_remote.WEB_ROOT",root),patch("desktop_remote.is_listening",return_value=False),patch.object(DesktopRemote,"wait"),patch("desktop_remote.stop_process") as stop:
                remote=DesktopRemote(desktop)
                path=root/"vnc-password"
                try:
                    self.assertEqual(path.stat().st_mode&0o777,0o600)
                    self.assertEqual(len(remote.info()["password"]),8)
                    vnc,web=[call.args[0] for call in desktop.spawn.call_args_list]
                    self.assertIn("-localhost",vnc)
                    self.assertIn("127.0.0.1",vnc)
                    self.assertIn("-passwdfile",vnc)
                    self.assertNotIn(remote.password,vnc)
                    self.assertIn("127.0.0.1:6080",web)
                    self.assertIn("127.0.0.1:5900",web)
                finally:remote.close()
                self.assertFalse(path.exists())
                self.assertEqual(stop.call_count,2)
