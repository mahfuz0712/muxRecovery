import os, re, sys, tempfile, unittest
import xml.etree.ElementTree as ET
ROOT = os.path.join(os.path.dirname(__file__), "..")
TH = os.path.join(ROOT, "theme", "mux_landscape")
sys.path.insert(0, os.path.join(ROOT, "theme", "tools"))
try:
    from PIL import Image
    import render_theme, gen_assets
except ImportError:
    Image = None


@unittest.skipIf(Image is None, "Pillow missing")
class MuxTheme(unittest.TestCase):
    def test_xml_wellformed(self):
        for d, _, fs in os.walk(TH):
            for f in fs:
                if f.endswith(".xml"):
                    ET.parse(os.path.join(d, f))

    def test_declared_images_and_fonts_exist(self):
        root = ET.parse(os.path.join(TH, "resources", "images.xml")).getroot()
        for i in root.iter("image"):
            self.assertTrue(os.path.isfile(os.path.join(TH, "images", i.get("filename") + ".png")), i.get("filename"))
        for f in root.iter("font"):
            self.assertTrue(os.path.isfile(os.path.join(TH, "fonts", f.get("filename"))), f.get("filename"))

    def test_asset_sizes_match_names(self):
        with tempfile.TemporaryDirectory() as t:
            for name, fn in gen_assets.ASSETS.items():
                m = re.search(r"_(\d+)x(\d+)", name)
                im = fn()
                if m:
                    self.assertEqual(im.size, (int(m.group(1)), int(m.group(2))), name)

    def test_page_resources_all_resolve(self):
        th = render_theme.Theme(TH)
        self.assertEqual(th.size, (1280, 800))
        page = th.pages["mux_home"]
        for e in page.iter():
            if e.tag in ("image", "resource") and e.get("resource"):
                self.assertIn(e.get("resource"), th.images)
            if e.tag == "font":
                self.assertIn(e.get("resource"), th.fonts)

    def test_home_renders_and_unavailable_is_honest(self):
        th = render_theme.Theme(TH)
        img = render_theme.render(th, "mux_home")
        self.assertEqual(img.size, (1280, 800))
        src = open(os.path.join(TH, "pages", "mux_home.xml")).read()
        self.assertIn("Not Available", src)
        self.assertNotRegex(src, r"(?i)orangefox|twrp")

    def test_no_third_party_tools_on_home(self):
        src = open(os.path.join(TH, "pages", "mux_home.xml")).read().lower()
        for bad in ("magisk", "aroma", "disks"):
            self.assertNotIn(bad, src)


if __name__ == "__main__":
    unittest.main()
