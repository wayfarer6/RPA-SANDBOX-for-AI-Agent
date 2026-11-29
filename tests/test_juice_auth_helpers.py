"""Regression checks for browser UI states observed during macOS VNC QA."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

spec = importlib.util.spec_from_file_location(
    "juice_login", Path(__file__).resolve().parents[1] / "examples/juice-shop/juice_login.py")
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


def row(text, bounds):
    return {"text": text, "xyxy": bounds}


class BrowserFocusTests(unittest.TestCase):
    def test_navigation_uses_page_logo_instead_of_xfce_taskbar(self):
        vnc = Mock(unsafe=True)
        lines = [row("OWASP Juice Shop - M...", [142, 5, 326, 20]),
                 row("OWASP Juice Shop", [11, 66, 161, 81]),
                 row("OWASP Juice Shop", [119, 156, 354, 187])]
        with patch.object(helper, "screen_lines", return_value=lines), \
                patch.object(helper, "base_url", return_value="http://lab.example"), \
                patch.object(helper.time, "sleep"):
            helper.navigate(vnc, {}, "/#/login")
        vnc.mouse_click.assert_called_once_with(236, 171)
        vnc.type_text.assert_called_once_with("http://lab.example/#/login")

    def test_minimized_window_is_restored_only_when_page_is_absent(self):
        vnc = Mock(unsafe=True)
        desktop = [row("OWASP Juice Shop - M...", [142, 5, 326, 20]),
                   row("File System", [20, 160, 110, 180])]
        restored = [row("OWASP Juice Shop - Mozilla Firefox", [803, 27, 1049, 44])]
        with patch.object(helper, "screen_lines", side_effect=[desktop, restored]), \
                patch.object(helper, "base_url", return_value="http://lab.example"), \
                patch.object(helper.time, "sleep"):
            helper.navigate(vnc, {}, "/#/login")
        vnc.mouse_click.assert_called_once_with(234, 12)
        vnc.type_text.assert_called_once_with("http://lab.example/#/login")

    def test_desktop_launch_keeps_runtime_url_out_of_command(self):
        vnc = Mock(unsafe=True)
        desktop = [row("File System", [20, 160, 110, 180])]
        browser = [row("Mozilla Firefox", [803, 27, 1049, 44])]
        with patch.object(helper, "screen_lines", side_effect=[desktop, browser]), \
                patch.object(helper, "base_url", return_value="http://lab.example"), \
                patch.object(helper.time, "sleep"):
            helper.navigate(vnc, {}, "/#/login")
        self.assertEqual([c.args[0] for c in vnc.type_text.call_args_list],
                         ["firefox --new-window", "http://lab.example/#/login"])

    def test_login_does_not_click_password_covered_by_autocomplete(self):
        vnc = Mock(unsafe=True)
        with patch.object(helper, "fields", return_value=([767, 354, 831, 373], [767, 449, 859, 466])), \
                patch.object(helper.time, "sleep"):
            helper.submit_login(vnc, {}, 3)
        # Only the username input is clicked. Password focus must traverse from it.
        vnc.mouse_click.assert_called_once_with(799, 363)
        keys = [c.args[0] for c in vnc.key_press.call_args_list]
        self.assertLess(keys.index(0xff1b), keys.index(0xff09))
        self.assertEqual([c.args[0] for c in vnc.type_credential.call_args_list],
                         ["JUICE_LOGIN_EMAIL", "JUICE_LOGIN_PASSWORD"])

    def test_registration_checks_stable_form_instead_of_expiring_toast(self):
        vnc = Mock(unsafe=True)
        boxes = [[767, 371, 831, 390], [767, 465, 859, 483], [767, 577, 926, 597],
                 [767, 714, 954, 735], [767, 806, 839, 823]]
        with patch.object(helper, "open_registration", return_value=boxes), \
                patch.object(helper, "screen_lines", return_value=[row("+ Register", [904, 909, 1010, 926])]), \
                patch.object(helper, "dismiss_browser_prompts"), \
                patch.object(helper, "fields"), patch.object(helper.time, "sleep"):
            helper.register_user(vnc, {}, 3)
        self.assertEqual(vnc.type_credential.call_args_list[-1].args[0], "JUICE_SIGNUP_EMAIL")
        assertions = [c.args[0] for c in vnc.assert_ocr_text.call_args_list]
        self.assertIn("registration_returns_login", assertions)
        self.assertNotIn("registration_success", assertions)


if __name__ == "__main__":
    unittest.main()
