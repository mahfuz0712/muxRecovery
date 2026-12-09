import importlib.util, os, re, tempfile, unittest
ROOT = os.path.join(os.path.dirname(__file__), "..")


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, rel))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


asm = load("asm", "scripts/assemble-mux-theme.py")
gen = load("gen", "scripts/gen-mux-vars.py")

UI = '''<?xml version="1.0"?>
<recovery><details><resolution width="1080" height="1920" /></details>
<include>
\t<xml name="/twres/resources/vars.xml"/>
</include></recovery>'''
VARS = '''<recovery><variables>
<variable name="screen_w" value="1080"/>
<variable name="cutout_w" value="%status_h%-72"/>
<variable name="ab_y" value="72+%cutout_w%"/>
<variable name="user_pref" value="1" persist="1"/>
</variables></recovery>'''


class Assemble(unittest.TestCase):
    def make(self, d):
        up = os.path.join(d, "up"); ov = os.path.join(d, "ov")
        os.makedirs(os.path.join(up, "resources")); os.makedirs(os.path.join(ov, "resources"))
        open(os.path.join(up, "ui.xml"), "w").write(UI)
        open(os.path.join(up, "resources", "vars.xml"), "w").write(VARS)
        open(os.path.join(ov, "resources", "mux_vars.xml"), "w").write(
            '<recovery><variables><variable name="screen_w" value="1280"/>'
            '<variable name="cutout_w" value="0"/><variable name="status_h" value="0"/></variables></recovery>')
        return up, ov

    def test_patch_in_place_and_extra_first(self):
        with tempfile.TemporaryDirectory() as d:
            up, ov = self.make(d)
            out = os.path.join(d, "out")
            asm.assemble(up, out, ov)
            v = open(os.path.join(out, "resources", "vars.xml")).read()
            self.assertIn('name="screen_w" value="1280"', v)
            self.assertIn('name="cutout_w" value="0"', v)
            self.assertIn('name="ab_y" value="72+%cutout_w%"', v)  # derived left alone, now computed with 0
            extra = open(os.path.join(out, "resources", "mux_vars_extra.xml")).read()
            self.assertIn('name="status_h" value="0"', extra)      # no upstream definition -> defined first
            ui = open(os.path.join(out, "ui.xml")).read()
            self.assertIn('width="1280" height="800"', ui)
            self.assertLess(ui.index("mux_vars_extra"), ui.index("vars.xml"))

    def test_upstream_untouched(self):
        with tempfile.TemporaryDirectory() as d:
            up, ov = self.make(d)
            before = open(os.path.join(up, "resources", "vars.xml")).read()
            asm.assemble(up, os.path.join(d, "out"), ov)
            self.assertEqual(before, open(os.path.join(up, "resources", "vars.xml")).read())


class Generator(unittest.TestCase):
    def test_rules(self):
        c = gen.convert
        self.assertEqual(c("col1_x", "48"), str(round(48 * gen.FX)))
        self.assertEqual(c("btn_h", "108"), str(round(108 * gen.FY)))
        self.assertEqual(c("content_w", "984"), str(round(984 * gen.FX)))
        self.assertEqual(c("nav_panel_w", "%screen_w%-96"), f"%screen_w%-{round(96 * gen.FX)}")
        self.assertEqual(c("row_btn1_y", "%screen_h%-300"), f"%screen_h%-{round(300 * gen.FY)}")
        self.assertEqual(c("fullscreen_list_h", "%screen_min_cut%-504"), f"%screen_min_cut%-{round(504 * gen.FY) + gen.LIST_SLACK}")
        self.assertEqual(c("ab0_y", "84+%cutout_w%"), f"{round(84 * gen.FY)}+%cutout_w%")
        self.assertIsNone(c("background", "#101010"))
        self.assertIsNone(c("fileselector_separatorheight", "2"))
        self.assertIsNone(c("book_1", "/sdcard/Fox"))


if __name__ == "__main__":
    unittest.main()
