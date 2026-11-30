import unittest
from nextcloud_gui_demo import VNC, validate_root


def row(text,x,y,confidence=.96):
    return dict(text=text,xyxy=[x,y,x+110,y+19],confidence=confidence)


class Screen:
    def __init__(self, *rows):
        self._rows=rows
        self.actions=[]
    def frame(self):
        return {"lines":self._rows}
    def do(self,*a,**k):
        self.actions.append((a,k))


class SceneGuards(unittest.TestCase):
    def test_https_no_credential_or_query(self):
        self.assertEqual(validate_root("https://demo.example/nextcloud/"),"https://demo.example/nextcloud")
        for url in ("http://demo.example","https://user@demo.example","https://demo.example/?q=x",
                    "https://demo.example/#fragment","https://demo.example/../other"):
            with self.assertRaises(ValueError):
                validate_root(url)

    def test_reject_file_url_and_other_origin(self):
        for origin in ("file:///demo.example/apps/files/", "other.example/apps/files"):
            screen=Screen(row(origin,270,106),row("New",354,195))
            v=VNC(screen,"https://demo.example")
            with self.assertRaisesRegex(RuntimeError,"No verified"):
                v.click(("New",),timeout=0)
            self.assertEqual(screen.actions,[])

    def test_fail_on_ambiguous_control(self):
        screen=Screen(row("demo.example/apps/files/",270,106),row("New",354,195),row("New",551,450))
        with self.assertRaisesRegex(RuntimeError,"Ambiguous"):
            VNC(screen,"https://demo.example").click(("New",))
        self.assertEqual(screen.actions,[])

    def test_respect_captcha_and_login_interstitial(self):
        screen=Screen(row("demo.example/apps/files/",270,106),row("Log in to Nextcloud",820,332),
                      row("New",354,195))
        with self.assertRaisesRegex(RuntimeError,"challenge"):
            VNC(screen,"https://demo.example").click(("New",),timeout=0)

    def test_unique_label_gets_real_vnc_coordinate(self):
        screen=Screen(row("demo.example/apps/files/",270,106),row("New",355,197))
        VNC(screen,"https://demo.example").click(("New",),(330,178,480,235),timeout=0)
        self.assertEqual(screen.actions,[ (("click",),{"x":410,"y":206,"button":1}) ])


if __name__=="__main__":
    unittest.main()
