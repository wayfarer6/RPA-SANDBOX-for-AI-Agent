import unittest
from duckduckgo_rpa import Desktop, search


def frame(*rows, id="frame", width=1920):
    return dict(width=width, height=1080, frame_id=id, bbox=[0, 0, width, 1080],
                lines=[dict(text=text, xyxy=box, confidence=confidence)
                       for text, box, confidence in rows])


ADDRESS = ("duckduckgo.com", (170, 45, 290, 66), .99)
HINT = ("Search without being tracked", (748, 451, 1020, 478), .98)
BRAND = ("DuckDuckGo", (842, 345, 1020, 374), .98)
QUERY = ("LibreOffice Writer", (235, 113, 425, 141), .98)
RESULT = ("https://www.libreoffice.org › discover › writer", (174, 218, 590, 243), .97)


class FakeMCP:
    def __init__(self, frames):
        self.frames = iter(frames)
        self.calls = []
        self.current = None

    def call(self, name, /, **kwargs):
        self.calls.append((name, kwargs))
        assert kwargs["session_id"] == "test"
        if name == "rpa_record_screen":
            self.current = next(self.frames)
            return self.current
        if name == "rpa_record_save_region":
            assert kwargs["frame_id"] == self.current["frame_id"]
            self.current = None
        return {}


class GuiTests(unittest.TestCase):
    def run_search(self, mcp, manual=None):
        search(Desktop(mcp, "test"), "LibreOffice Writer", "libreoffice.org", manual, timeout=0)

    def test_input_is_vnc_only_and_result_is_checked_twice(self):
        m = FakeMCP([frame(), frame(ADDRESS, HINT), frame(ADDRESS, QUERY, RESULT, id="a"),
                     frame(ADDRESS, QUERY, RESULT, id="b")])
        self.run_search(m)
        inputs = [args for name, args in m.calls if name == "rpa_record_input"]
        self.assertEqual([a["action"] for a in inputs], ["key", "text", "key", "click", "text", "key"])
        self.assertEqual((inputs[3]["x"], inputs[3]["y"]), (884, 464))
        self.assertEqual(inputs[4]["text"], "LibreOffice Writer")
        checks = [a for t, a in m.calls if t == "rpa_record_save_region"]
        self.assertEqual([(a["frame_id"], a["expected_text"]) for a in checks],
                         [("a", "LibreOffice Writer"), ("b", "libreoffice.org")])

    def test_challenge_stops_before_click(self):
        m = FakeMCP([frame(), frame(ADDRESS, HINT,
                   ("Please verify that you are human", (700, 500, 1150, 550), .98))])
        with self.assertRaisesRegex(RuntimeError, "CAPTCHA"):
            self.run_search(m)
        self.assertFalse(any(a.get("action") == "click" for _, a in m.calls))

    def test_ambiguous_search_hints_do_not_click(self):
        m = FakeMCP([frame(), frame(ADDRESS, HINT, ("Search", (810, 515, 910, 545), .9))])
        with self.assertRaisesRegex(RuntimeError, "not recognized"):
            self.run_search(m)
        self.assertFalse(any(a.get("action") == "click" for _, a in m.calls))

    def test_blank_input_fallback_requires_homepage(self):
        m = FakeMCP([frame(), frame(ADDRESS)])
        with self.assertRaisesRegex(RuntimeError, "not recognized"):
            self.run_search(m, (950, 520))
        m = FakeMCP([frame(), frame(ADDRESS, BRAND), frame(ADDRESS, QUERY, RESULT),
                     frame(ADDRESS, QUERY, RESULT, id="second")])
        self.run_search(m, (950, 520))
        self.assertTrue(any(a.get("x") == 950 and a.get("y") == 520 for _, a in m.calls))

    def test_mismatched_resolution_prevents_input(self):
        m = FakeMCP([frame(width=1366)])
        with self.assertRaisesRegex(RuntimeError, "1920x1080"):
            self.run_search(m)
        self.assertFalse(any(t == "rpa_record_input" for t, _ in m.calls))

    def test_hostname_suffix_is_not_a_valid_result(self):
        result = ("https://libreoffice.org.invalid", (174, 300, 590, 327), .99)
        m = FakeMCP([frame(), frame(ADDRESS, HINT), frame(ADDRESS, QUERY, result)])
        with self.assertRaisesRegex(RuntimeError, "result was not verified"):
            self.run_search(m)
        self.assertFalse(any(t == "rpa_record_save_region" for t, _ in m.calls))

    def test_address_suffix_is_not_the_search_site(self):
        address = ("example.invalid/?q=duckduckgo.com", (174, 48, 590, 66), .99)
        m = FakeMCP([frame(), frame(address, HINT)])
        with self.assertRaisesRegex(RuntimeError, "not recognized"):
            self.run_search(m)


if __name__ == "__main__":
    unittest.main()
