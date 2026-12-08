#!/usr/bin/env python3
"""Generate the MUX landscape theme's cut-corner image assets (exact-size RGBA PNGs).

Design (owner-approved previews, docs/04): pure black #000000, cyan #00D9F5, boxy panels with
two chamfered corners (top-left, bottom-right), thin cyan border, dark-teal fill.
The recovery engine blits alpha PNGs as-is, so shape, border and glow are baked here.
Requires Pillow. Usage: gen_assets.py [out_dir]   (default theme/mux_landscape/images)
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

CYAN = (0, 217, 245)
SS = 4  # supersampling for clean diagonal edges


def poly(w, h, k):
    return [(k, 0), (w, 0), (w, h - k), (w - k, h), (0, h), (0, k)]


def panel(w, h, k=16, border=2, fill_top=(2, 26, 32), fill_bot=(0, 14, 18), border_a=230, glow=False, tab=False):
    """Chamfered panel. glow=True = highlighted (pressed/active) variant."""
    W, H, K = w * SS, h * SS, k * SS
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon(poly(W - 1, H - 1, K), fill=255)
    inner = Image.new("L", (W, H), 0)
    b = border * SS
    ImageDraw.Draw(inner).polygon(poly(W - 1 - 2 * b, H - 1 - 2 * b, max(K - int(b * 0.414), 0)), fill=255)
    shifted = Image.new("L", (W, H), 0)
    shifted.paste(inner, (b, b))
    ring = Image.eval(Image.composite(Image.new("L", (W, H), 0), mask, shifted), lambda v: v)
    # fill: vertical gradient inside the inner polygon
    ft, fb = (fill_top, fill_bot) if not glow else ((0, 70, 84), (0, 36, 44))
    grad = Image.new("RGBA", (W, H))
    gd = ImageDraw.Draw(grad)
    for y in range(H):
        t = y / max(H - 1, 1)
        gd.line([(0, y), (W, y)], fill=tuple(int(ft[i] + (fb[i] - ft[i]) * t) for i in range(3)) + (255,))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(grad, (0, 0), shifted)
    edge = Image.new("RGBA", (W, H), CYAN + (border_a if not glow else 255,))
    out.paste(edge, (0, 0), ring)
    return out.resize((w, h), Image.LANCZOS)


def with_glow(img, radius=6, alpha=90):
    pad = radius * 3
    big = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
    a = img.split()[3].point(lambda v: 255 if v else 0)
    halo = Image.new("RGBA", big.size, CYAN + (0,))
    m = Image.new("L", big.size, 0)
    m.paste(a, (pad, pad))
    m = m.filter(ImageFilter.GaussianBlur(radius)).point(lambda v: v * alpha // 255)
    halo.putalpha(m)
    big.alpha_composite(halo)
    big.alpha_composite(img, (pad, pad))
    return big


def bar(w, h, full):
    """Segmented-free progress bar images: empty = outline box, full = solid cyan."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if full:
        d.rectangle([0, 0, w - 1, h - 1], fill=CYAN + (255,))
    else:
        d.rectangle([0, 0, w - 1, h - 1], fill=(0, 20, 26, 255), outline=CYAN + (200,), width=1)
    return img


def frame(w, h, k=22):
    """Full-screen outer frame: 1px cyan line, chamfered corners, transparent inside."""
    W, H = w * SS, h * SS
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(img).polygon(poly(W - 1, H - 1, k * SS), outline=CYAN + (170,), width=SS)
    return img.resize((w, h), Image.LANCZOS)


def slashes(w=52, h=18):
    """The //// mark used in the footer, drawn as 3 parallelograms."""
    S = SS
    img = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i in range(3):
        x = i * 17 * S
        d.polygon([(x + 8 * S, 0), (x + 16 * S, 0), (x + 8 * S, h * S), (x, h * S)], fill=CYAN + (255,))
    return img.resize((w, h), Image.LANCZOS)


# name -> (builder). Sizes are the exact on-screen sizes used by pages/mux_home.xml.
ASSETS = {
    "card_404x132": lambda: panel(404, 132),
    "card_404x112": lambda: panel(404, 112),
    "history_1240x170": lambda: panel(1240, 170),
    "btn_404x62": lambda: panel(404, 62),
    "btn_404x62_hl": lambda: panel(404, 62, glow=True),
    "frame_1280x800": lambda: frame(1280, 800),
    "bar_empty_388x14": lambda: bar(388, 14, False),
    "bar_full_388x14": lambda: bar(388, 14, True),
    "bar_empty_310x12": lambda: bar(310, 12, False),
    "bar_full_310x12": lambda: bar(310, 12, True),
    "mark_slashes": slashes,
}


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "mux_landscape", "images")
    os.makedirs(out, exist_ok=True)
    for name, fn in ASSETS.items():
        img = fn()
        img.save(os.path.join(out, name + ".png"))
        print(f"{name}.png {img.width}x{img.height}")


if __name__ == "__main__":
    main()
