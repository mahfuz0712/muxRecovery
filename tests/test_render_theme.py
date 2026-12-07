import importlib.util
import os
import tempfile
import unittest

try:
    from PIL import Image  # noqa: F401
    HAVE_PIL = True
except ImportError:  # pragma: no cover
    HAVE_PIL = False

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("rt", os.path.join(ROOT, "theme", "tools", "render_theme.py"))

UI = """<?xml version="1.0"?>
<recovery>
 <details><resolution width="400" height="200"/></details>
 <include><xmlfile name="pages.xml"/></include>
 <variables>
  <variable name="bg" value="#102030"/><variable name="px" value="50"/><variable name="flag" value="0"/>
 </variables>
</recovery>"""
PAGES = """<?xml version="1.0"?>
<recovery>
 <templates><template name="base"><background color="%bg%"/></template></templates>
 <pages>
  <page name="main">
   <template name="base"/>
   <fill color="#FF0000"><placement x="%px%" y="20" w="40" h="30"/></fill>
   <fill color="#00FF00"><condition var1="flag" var2="1"/><placement x="300" y="100" w="20" h="20"/></fill>
  </page>
 </pages>
</recovery>"""


@unittest.skipUnless(HAVE_PIL, "Pillow not installed")
class RenderTheme(unittest.TestCase):
    def setUp(self):
        self.rt = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.rt)
        self.d = tempfile.mkdtemp()
        for n, c in (("ui.xml", UI), ("pages.xml", PAGES)):
            with open(os.path.join(self.d, n), "w") as f:
                f.write(c)

    def render(self, **over):
        th = self.rt.Theme(self.d)
        return th, self.rt.render(th, "main", over)

    def test_size_template_background_and_var_placement(self):
        th, img = self.render()
        self.assertEqual(img.size, (400, 200))
        self.assertEqual(img.getpixel((5, 5))[:3], (0x10, 0x20, 0x30))
        self.assertEqual(img.getpixel((60, 30))[:3], (255, 0, 0))   # x=%px%=50
        self.assertEqual(img.getpixel((45, 30))[:3], (0x10, 0x20, 0x30))

    def test_condition_hides_object_until_true(self):
        _, off = self.render()
        _, on = self.render(flag="1")
        self.assertEqual(off.getpixel((310, 110))[:3], (0x10, 0x20, 0x30))
        self.assertEqual(on.getpixel((310, 110))[:3], (0, 255, 0))

    def test_anchor_placements(self):
        a = self.rt.anchor
        self.assertEqual(a(100, 100, 20, 10, 0), (100, 100))
        self.assertEqual(a(100, 100, 20, 10, 1), (80, 100))
        self.assertEqual(a(100, 100, 20, 10, 4), (90, 95))
        self.assertEqual(a(100, 100, 20, 10, 5), (90, 100))

    def test_translation_markup_uses_default(self):
        th = self.rt.Theme(self.d)
        self.assertEqual(th.sub("{@install_btn=Install}", {}), "Install")

    def test_missing_page_exits(self):
        th = self.rt.Theme(self.d)
        with self.assertRaises(SystemExit):
            self.rt.render(th, "nope")


if __name__ == "__main__":
    unittest.main()
