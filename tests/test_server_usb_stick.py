"""Tests for the clean-PC and USB stick check (decision 0253): reading forms like a browser, and the 20 items through a real server."""
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "src"))
import smoke_test_usb  # noqa: E402
from dashboard import server  # noqa: E402

PAGE = """
<form method="post" action="/save" id="f">
  <input type="hidden" name="_csrf" value="abc">
  <input type="text" name="name" value="old">
  <input type="checkbox" name="mods" value="a" checked>
  <input type="checkbox" name="mods" value="b">
  <input type="radio" name="drink" value="yes">
  <select name="kind"><option value="">Choose</option><option value="tin" selected>Tin</option></select>
  <select name="size"><option value="s">S</option><option value="m">M</option></select>
  <textarea name="notes">kept</textarea>
  <input type="text" name="off" value="x" disabled>
  <button type="submit" name="then" value="another">Save and add another</button>
</form>
<form method="post" action="/other"><input name="elsewhere" value="1"></form>
<input form="f" name="outside" value="no">
"""


class FormReadingTests(unittest.TestCase):
    def test_defaults_are_what_a_browser_sends(self):
        forms = smoke_test_usb.read_forms(PAGE)
        self.assertEqual(len(forms), 2)
        fields = [tuple(f) for f in forms[0]["fields"]]
        self.assertEqual(fields, [("_csrf", "abc"), ("name", "old"), ("mods", "a"), ("kind", "tin"),
                                  ("size", "s"), ("notes", "kept")])
        self.assertEqual(forms[0]["buttons"], [("then", "another")])

    def test_typed_values_replace_defaults_and_the_pressed_button_is_sent(self):
        form = smoke_test_usb.read_forms(PAGE)[0]
        pairs = smoke_test_usb.form_pairs(form, {"name": "Rice", "mods": ["b", "c"]}, ("then", "another"))
        self.assertIn(("name", "Rice"), pairs)
        self.assertNotIn(("name", "old"), pairs)
        self.assertEqual([v for n, v in pairs if n == "mods"], ["b", "c"])
        self.assertEqual(pairs[-1], ("then", "another"))
        self.assertIn(("_csrf", "abc"), pairs)

    def test_a_row_must_show_the_amount_and_unit(self):
        row = "<tr><td>Tea &amp; biscuits</td>\n<td>Pantry</td>\n<td>2</td>\n<td>boxes</td></tr>"
        self.assertTrue(smoke_test_usb.listed(row, "Tea & biscuits", "2", "boxes"))
        self.assertFalse(smoke_test_usb.listed(row, "Tea & biscuits", "3", "boxes"))
        self.assertFalse(smoke_test_usb.listed(row, "Tea", "2", "boxes"))

    def test_twenty_different_made_up_items(self):
        self.assertEqual(len(smoke_test_usb.PANTRY), 20)
        self.assertEqual(len({name for name, *_ in smoke_test_usb.PANTRY}), 20)

    def test_the_task_wrapper_keeps_output_and_exit_code(self):
        text = smoke_test_usb.wrapper_script('call "U:\\Dashboard Plus\\Open Dashboard.bat"', Path("C:/l.log"),
                                        Path("C:/l.done"))
        self.assertIn("Open Dashboard.bat\" > \"", text)
        self.assertIn("echo %errorlevel% >", text)
        self.assertTrue(text.endswith("\r\n"))

    def test_refuses_to_run_off_windows(self):
        if sys.platform == "win32":
            self.skipTest("only the refusal is checked here; CI runs the real thing on Windows")
        self.assertEqual(smoke_test_usb.main(["prepare", "--work", "x"]), 2)


class TwentyItemsThroughTheServerTests(unittest.TestCase):
    """The same steps the Windows check takes from the stick, against a server in this process."""

    def test_questions_twenty_items_and_save_and_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "data"
            ready = threading.Event()
            thread = threading.Thread(target=server.serve, args=(data, False, ready), daemon=True)
            thread.start()
            try:
                # 120 s, as the other tests that start a server allow: a first start on a slow, busy Windows drive (every commit
                # waits for the disk) can pass 30 s. The seconds it took are in the message if it still fails.
                started = time.monotonic()
                self.assertTrue(ready.wait(120), f"server did not start in {time.monotonic() - started:.0f} seconds")
                state = server.read_state(data)
                browser = smoke_test_usb.Browser(f"http://127.0.0.1:{state.port}")
                _, page, _ = browser.open(f"/?key={state.session}")
                self.assertIn("Welcome to Dashboard Plus", page)
                self.assertEqual(smoke_test_usb.set_up_household(browser), [])
                failures, _ = smoke_test_usb.add_pantry(browser)
                self.assertEqual(failures, [])
                self.assertEqual(smoke_test_usb.check_pantry(browser), [])
                self.assertEqual(smoke_test_usb.save_and_exit(browser), [])
                thread.join(30)
                self.assertFalse(thread.is_alive(), "Save and exit did not stop the program")
            finally:
                if thread.is_alive():
                    server.close_running(data)
                    thread.join(30)


if __name__ == "__main__":
    unittest.main()
