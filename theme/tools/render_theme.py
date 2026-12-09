#!/usr/bin/env python3
"""Static preview renderer for TWRP/OrangeFox-style recovery theme XML.

This is OUR interpretation of the theme format, written from the TWRP GUI source
(gui/pages.cpp, gui/include/gui/placement.h, gui/theme/*). It is NOT the recovery's real
renderer. It exists so landscape layouts can be checked before a 45-minute CI build.

Supported: <include>, <variables>, <resources> (font, image), <styles>, <templates>,
<page>, <fill>, <image>, <text>, <button> (with style image/font/fill), <background>,
simple <condition var1= var2= [op=]>, %var% substitution, {@key=Default} translations,
placement 0-6. Everything else (listbox, slider, keyboard, ...) is drawn as a labelled
outline so its footprint can be checked.

Usage: render_theme.py <theme_dir> <page> <out.png> [--common DIR] [--set var=value ...]
Requires Pillow.
"""
import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

OUTLINE_TAGS = {"listbox", "fileselector", "partitionlist", "checkbox", "slider", "sliderValue",
                "progressbar", "input", "keyboard", "console", "terminal", "scrolllist",
                "textbox", "animation", "patternpassword", "radio", "object", "mousecursor"}


class Theme:
    def __init__(self, theme_dir, common_dir=None):
        self.dirs = [theme_dir] + ([common_dir] if common_dir else [])
        self.vars, self.fonts, self.images, self.styles, self.templates, self.pages = {}, {}, {}, {}, {}, {}
        self.size = (1280, 800)
        self.background = None
        self._load_file("ui.xml", top=True)

    def _find(self, rel):
        for d in self.dirs:
            for sub in ("", "pages", "resources"):
                p = os.path.join(d, sub, rel)
                if os.path.isfile(p):
                    return p
        return None

    def _load_file(self, name, top=False):
        path = self._find(name)
        if not path:
            print(f"warning: include not found: {name}", file=sys.stderr)
            return
        try:
            root = ET.fromstring(re.sub(r'(\s)(\d\w*)=', r'\1n\2=', open(path, encoding="utf-8", errors="replace").read()))
        except ET.ParseError as e:  # the engine's parser is more tolerant than strict XML
            print(f"warning: skipped {name}: {e}", file=sys.stderr)
            return
        if top:
            res = root.find("./details/resolution")
            if res is not None:
                self.size = (int(res.get("width")), int(res.get("height")))
        for inc in root.iter():
            if inc.tag == "xmlfile":
                self._load_file(inc.get("name"))
            elif inc.tag == "xml":  # OrangeFox-style include: name (may be a %var% path) with a default
                target = inc.get("name") or ""
                if not target.startswith("/twres/"):
                    target = inc.get("default") or ""
                if target.startswith("/twres/"):
                    self._load_file(target[len("/twres/"):])
        for v in root.iterfind(".//variables/variable"):
            self.vars[v.get("name")] = self._eval_var(v.get("value", ""))
        for f in root.iterfind(".//resources/font"):
            self.fonts[f.get("name")] = (f.get("filename"), int(f.get("size", "20")))
        for i in root.iterfind(".//resources/image"):
            self.images[i.get("name")] = i.get("filename")
        for s in root.iterfind(".//styles/style"):
            self.styles[s.get("name")] = s
        for t in root.iterfind(".//templates/template"):
            self.templates[t.get("name")] = t
        for p in root.iterfind(".//pages/page"):
            self.pages[p.get("name")] = p
        bg = root.find(".//background")
        if bg is not None and bg.get("color"):
            self.background = bg.get("color")

    def _eval_var(self, val):
        """Engine rule (pages.cpp LoadVariables): substitute, then one binary a+b or a-b."""
        val = re.sub(r"%([A-Za-z0-9_]+)%", lambda m: str(self.vars.get(m.group(1), m.group(0))), val)
        for op in ("+", "-"):
            if op in val[1:] and "%" not in val and not val.startswith("#"):
                a, b = val.split(op, 1) if op == "+" else (val[: val.rindex(op)], val[val.rindex(op) + 1:])
                try:
                    return str(int(a) + int(b) if op == "+" else int(a) - int(b))
                except ValueError:
                    return val
        return val

    # --- value helpers
    def sub(self, s, over):
        if s is None:
            return ""
        for _ in range(6):
            n = re.sub(r"%([A-Za-z0-9_]+)%", lambda m: str(over.get(m.group(1), self.vars.get(m.group(1), ""))), s)
            if n == s:
                break
            s = n
        s = re.sub(r"\{@[^=}]+=([^}]*)\}", r"\1", s)
        return re.sub(r"\{@([^=}]+)\}", r"\1", s)  # untranslated key: show the key

    def num(self, s, over, default=None):
        s = self.sub(s, over)
        try:
            return int(float(s))
        except ValueError:
            return default

    def color(self, s, over, default=(255, 255, 255, 255)):
        s = self.sub(s, over).strip()
        if not s.startswith("#"):
            return default
        h = s[1:]
        if len(h) == 6:
            h += "FF"
        if len(h) != 8:
            return default
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4, 6))

    def font(self, name):
        fn, size = self.fonts.get(name, (None, 24))
        for d in self.dirs:
            p = os.path.join(d, "fonts", fn or "")
            if fn and os.path.isfile(p):
                return ImageFont.truetype(p, size)
        return ImageFont.load_default()

    def image(self, name):
        fn = self.images.get(name, name)
        for d in self.dirs:
            p = os.path.join(d, "images", fn + ".png")
            if os.path.isfile(p):
                return Image.open(p).convert("RGBA")
        return None


def cond_ok(el, th, over):
    for c in el.findall("condition"):
        a = th.sub("%" + c.get("var1") + "%", over) if c.get("var1") else ""
        b = th.sub(c.get("var2", ""), over)
        op = c.get("op", "=")
        ok = {"=": a == b, "!=": a != b, "<": a < b, ">": a > b}.get(op, a == b)
        if not ok:
            return False
    return True


def place(el, th, over, w=None, h=None):
    p = el.find("placement")
    x = y = 0
    pw, ph, pl = w, h, 0
    if p is not None:
        x = th.num(p.get("x"), over, 0)
        y = th.num(p.get("y"), over, 0)
        pw = th.num(p.get("w"), over, w)
        ph = th.num(p.get("h"), over, h)
        pl = th.num(p.get("placement"), over, 0)
    return x, y, pw, ph, pl


def anchor(x, y, w, h, pl):
    """top-left of a w x h box for the given Placement."""
    w, h = w or 0, h or 0
    if pl == 1:
        return x - w, y
    if pl == 2:
        return x, y - h
    if pl == 3:
        return x - w, y - h
    if pl == 4:
        return x - w // 2, y - h // 2
    if pl == 5:
        return x - w // 2, y
    return x, y


def draw_text(img, th, over, text, style, x, y, pl, box=None):
    st = th.styles.get(style) if isinstance(style, str) or style is None else style
    fnt_el = st.find("font") if st is not None else None
    fname = fnt_el.get("resource") if fnt_el is not None else None
    color = th.color(fnt_el.get("color"), over) if fnt_el is not None and fnt_el.get("color") else (255, 255, 255, 255)
    font = th.font(fname)
    d = ImageDraw.Draw(img)
    text = th.sub(text, over)
    tw = d.textlength(text, font=font)
    th_ = font.size
    if box:  # centre inside a box (button)
        bx, by, bw, bh = box
        d.text((bx + (bw - tw) / 2, by + (bh - th_) / 2 - 2), text, font=font, fill=color)
        return
    if pl in (1, 6):
        x -= tw
    elif pl in (4, 5):
        x -= tw / 2
    if pl == 4:
        y -= th_ / 2
    d.text((x, y), text, font=font, fill=color)


def render_objects(img, th, el, over, depth=0):
    d = ImageDraw.Draw(img)
    for ch in list(el):
        tag = ch.tag
        if tag == "template" and depth < 8:
            t = th.templates.get(ch.get("name"))
            if t is not None:
                render_objects(img, th, t, over, depth + 1)
            continue
        if tag in ("condition", "placement", "action", "actions", "touch", "data", "event"):
            continue
        if not cond_ok(ch, th, over):
            continue
        if tag == "background":
            if ch.get("color"):
                ImageDraw.Draw(img).rectangle([0, 0, img.width, img.height], fill=th.color(ch.get("color"), over))
        elif tag == "fill":
            x, y, w, h, pl = place(ch, th, over, 0, 0)
            x, y = anchor(x, y, w, h, pl)
            ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(ov).rectangle([x, y, x + (w or 0) - 1, y + (h or 0) - 1], fill=th.color(ch.get("color"), over))
            img.alpha_composite(ov)
        elif tag == "image":
            inner = ch.find("image")  # real themes nest <image><image resource=.../></image>
            src = th.image((inner if inner is not None else ch).get("resource", ""))
            if src is not None:
                x, y, w, h, pl = place(ch, th, over, src.width, src.height)
                x, y = anchor(x, y, src.width, src.height, pl)
                img.alpha_composite(src, (int(x), int(y))) if 0 <= x < img.width and 0 <= y < img.height else None
        elif tag == "text":
            t = ch.find("text")
            x, y, w, h, pl = place(ch, th, over)
            draw_text(img, th, over, t.text if t is not None else "", ch.get("style"), x, y, pl)
        elif tag == "button":
            sty = th.styles.get(ch.get("style"))
            imgres = sty.find("image") if sty is not None else None
            if imgres is None:
                imgres = ch.find("image")  # image given inline on the button
            src = th.image(imgres.get("resource", "")) if imgres is not None else None
            fill = sty.find("fill") if sty is not None else None
            x, y, w, h, pl = place(ch, th, over, src.width if src else 0, src.height if src else 0)
            w, h = w or (src.width if src else 0), h or (src.height if src else 0)
            x, y = anchor(x, y, w, h, pl)
            if fill is not None and fill.get("color"):
                ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
                ImageDraw.Draw(ov).rectangle([x, y, x + w - 1, y + h - 1], fill=th.color(fill.get("color"), over))
                img.alpha_composite(ov)
            if src is not None:
                img.alpha_composite(src, (int(x), int(y)))
            t = ch.find("text")
            if t is not None and t.text:
                inline = ch if (ch.get("style") is None and ch.find("font") is not None) else None
                draw_text(img, th, over, t.text, inline if inline is not None else ch.get("style"), x, y, 0, box=(x, y, w, h))
        elif tag in OUTLINE_TAGS:
            x, y, w, h, pl = place(ch, th, over, 0, 0)
            x, y = anchor(x, y, w, h, pl)
            if w and h:
                d.rectangle([x, y, x + w - 1, y + h - 1], outline=(255, 0, 255, 255))
                d.text((x + 4, y + 2), ch.get("type", tag), fill=(255, 0, 255, 255), font=ImageFont.load_default())


def render(theme, page, over=None):
    over = dict(over or {})
    p = theme.pages.get(page)
    if p is None:
        raise SystemExit(f"page {page!r} not found; have {sorted(theme.pages)[:20]}...")
    img = Image.new("RGBA", theme.size, (0, 0, 0, 255))
    render_objects(img, theme, p, over)
    return img


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("theme_dir")
    ap.add_argument("page")
    ap.add_argument("out")
    ap.add_argument("--common")
    ap.add_argument("--set", action="append", default=[])
    a = ap.parse_args(argv)
    over = dict(s.split("=", 1) for s in a.set)
    th = Theme(a.theme_dir, a.common)
    render(th, a.page, over).convert("RGB").save(a.out)
    print(f"{a.page}: {th.size[0]}x{th.size[1]} -> {a.out}")


if __name__ == "__main__":
    main()
