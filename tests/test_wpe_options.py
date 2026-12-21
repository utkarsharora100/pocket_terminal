"""Capability and cleanup checks; no live browser or network required."""
import importlib.util
import pathlib
import sys
import types
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "services"))
from browser_engine import WPE, wpe_options

class GenericOptions:
    def __init__(self):
        self.capabilities = dict(self.default_capabilities, pageLoadStrategy="normal")
    def set_capability(self, name, value):
        self.capabilities[name] = value

class WPEOptionsTest(unittest.TestCase):
    def test_old_selenium_without_wpe_class(self):
        options_module = types.ModuleType("selenium.webdriver.common.options")
        options_module.BaseOptions = GenericOptions
        remote = Mock()
        selenium = types.ModuleType("selenium")
        selenium.webdriver = types.SimpleNamespace(Remote=remote)
        with patch("browser_engine.wpe_connection",return_value="mock executor"),patch.dict(sys.modules, {"selenium": selenium,
                        "selenium.webdriver.common.options": options_module}):
            browser = WPE(driver_url="http://127.0.0.1:4444", cog="/usr/bin/cog")
            options = remote.call_args.kwargs["options"]
            self.assertEqual(options.to_capabilities(), {
                "wpe:browserOptions": {"binary":"/usr/bin/cog",
                                     "args":["--automation","--platform=headless"]}
            })
            browser.close()
            remote.return_value.quit.assert_called_once()
            remote.return_value.set_page_load_timeout.assert_called_once_with(25)

    @unittest.skipUnless(importlib.util.find_spec("selenium"), "Selenium not installed")
    def test_installed_selenium_options(self):
        options = wpe_options("/usr/bin/cog")
        self.assertEqual(options.to_capabilities(), {
            "wpe:browserOptions":{"binary":"/usr/bin/cog",
                                  "args":["--automation","--platform=headless"]}
        })
