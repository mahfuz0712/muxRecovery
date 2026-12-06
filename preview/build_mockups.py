#!/usr/bin/env python3
"""Generate STATIC design mockups (HTML -> PNG) of the MUX Recovery screens at 1280x800.

THESE ARE NOT OrangeFox-rendered screens. They are a visual specification derived from
assets/reference/Neon_MUX_Recovery_Dashboard.png. Every value on them is illustrative.
Run:  python3 preview/build_mockups.py   (needs playwright + chromium)
Outputs: preview/html/*.html, preview/png/*.png, preview/index.html
"""
import os, sys, html
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HTML, PNG = ROOT / "html", ROOT / "png"
HTML.mkdir(exist_ok=True); PNG.mkdir(exist_ok=True)

CYAN = "#00D9F5"

# ---------- line icons (24x24 viewBox, stroke = currentColor) ----------
I = {
 "cpu": '<rect x="6" y="6" width="12" height="12" rx="1.5"/><rect x="9.5" y="9.5" width="5" height="5"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/>',
 "ram": '<rect x="2" y="7" width="20" height="10" rx="1.5"/><path d="M6 17v3M10 17v3M14 17v3M18 17v3M6 11h2v2H6zM11 11h2v2h-2zM16 11h2v2h-2z"/>',
 "storage": '<ellipse cx="12" cy="6" rx="8" ry="3"/><path d="M4 6v6c0 1.7 3.6 3 8 3s8-1.300 8-3V6M4 12v6c0 1.700 3.600 3 8 3s8-1.300 8-3v-6"/>',
 "sd": '<path d="M7 2h8l4 4v16H7z"/><path d="M10 6v3M13 6v3M16 6v3"/><rect x="10" y="14" width="6" height="5" rx=".7"/>',
 "bathealth": '<rect x="7" y="4" width="10" height="17" rx="2"/><path d="M10 2h4M12 9.500c-1.800-1.800-4 .6-1.800 2.400L12 14l1.800-2.100c2.200-1.800 0-4.200-1.800-2.400z"/>',
 "battery": '<rect x="7" y="4" width="10" height="17" rx="2"/><path d="M10 2h4M12.500 8l-2.500 4h4l-2.500 4"/>',
 "install": '<path d="M12 3v12M7 10l5 5 5-5M4 20h16"/>',
 "backup": '<ellipse cx="10" cy="6" rx="7" ry="3"/><path d="M3 6v6c0 1.700 3.100 3 7 3M3 12v5c0 1.700 3.100 3 7 3"/><circle cx="17" cy="16" r="4.500"/><path d="M17 13.500v3l2 1"/>',
 "wipe": '<path d="M4 16l9-9a2.500 2.500 0 013.500 0l2.500 2.500a2.500 2.500 0 010 3.500L13 19H7zM9 11l5 5M13 19h8"/>',
 "mount": '<rect x="3" y="12" width="18" height="8" rx="2"/><path d="M3 12l3-8h12l3 8M7 16h.01M11 16h6"/>',
 "files": '<path d="M3 6a1.500 1.500 0 011.500-1.500H9l2 2.500h8.500A1.500 1.500 0 0121 8.500V18a1.500 1.500 0 01-1.500 1.500h-15A1.500 1.500 0 013 18z"/>',
 "settings": '<circle cx="12" cy="12" r="3"/><path d="M12 2.500v3M12 18.500v3M2.500 12h3M18.500 12h3M5.300 5.300l2.100 2.100M16.600 16.600l2.100 2.100M5.300 18.700l2.100-2.100M16.600 7.400l2.100-2.100"/>',
 "warn": '<path d="M12 3L2 20h20z"/><path d="M12 9.500v5M12 17.200v.01"/>',
 "x": '<path d="M5 5l14 14M19 5L5 19"/>',
 "check": '<path d="M4 12.500l5 5L20 6.500"/>',
 "back": '<path d="M15 5l-7 7 7 7"/>',
 "home": '<path d="M3 11l9-8 9 8M6 10v10h12V10"/>',
 "folder": '<path d="M3 6a1.500 1.500 0 011.500-1.500H9l2 2.500h8.500A1.500 1.500 0 0121 8.500V18a1.500 1.500 0 01-1.500 1.500h-15A1.500 1.500 0 013 18z"/>',
 "zip": '<path d="M6 2h9l4 4v16H6zM11 2v4M11 8h2M11 11h2M11 14h2"/>',
 "img": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="1.800"/><path d="M4 18l5-5 4 4 3-3 4 4"/>',
 "usb": '<path d="M12 3v14M12 17a2 2 0 100 4 2 2 0 000-4zM12 9l4-2.500V4M12 12l-4-2v-2"/>',
 "term": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 9l3 3-3 3M12 15h5"/>',
 "reboot": '<path d="M20 12a8 8 0 11-3-6.200M20 4v5h-5"/>',
 "power": '<path d="M12 3v9M6.500 6.500a8 8 0 1011 0"/>',
 "adb": '<rect x="4" y="3" width="16" height="12" rx="2"/><path d="M9 20h6M12 15v5M8 8h.01M16 8h.01"/>',
 "log": '<path d="M6 2h9l4 4v16H6zM9 11h7M9 14h7M9 17h5"/>',
 "tune": '<path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/>',
 "mouse": '<rect x="6" y="3" width="12" height="18" rx="6"/><path d="M12 3v7M6 10h12"/>',
 "kbd": '<rect x="2" y="6" width="20" height="12" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M6 14h12"/>',
 "touch": '<path d="M9 11V5a1.500 1.500 0 013 0v5l5 1.500a2 2 0 011.400 2.300L18 19a2 2 0 01-2 1.500H11a3 3 0 01-2.400-1.200L5 14.500"/>',
 "lock": '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 018 0v3"/>',
 "doc": '<path d="M6 2h9l4 4v16H6zM9 12h7M9 16h7M9 8h3"/>',
 "bright": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2.500M12 19.500V22M2 12h2.500M19.500 12H22M5 5l1.800 1.800M17.200 17.200L19 19M5 19l1.800-1.800M17.200 6.800L19 5"/>',
 "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.500 3 14.500 0 18M12 3c-3 3.500-3 14.500 0 18"/>',
 "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
 "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.500v.01"/>',
 "plus": '<path d="M12 5v14M5 12h14"/>',
 "copy": '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 00-2-2H6a2 2 0 00-2 2v8a2 2 0 002 2h2"/>',
 "trash": '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6"/>',
 "edit": '<path d="M4 20h4L19 9l-4-4L4 16zM13 7l4 4"/>',
 "shield": '<path d="M12 3l8 3v6c0 5-3.500 8-8 9-4.500-1-8-4-8-9V6z"/>',
}
def ic(name, size=26, cls=""):
    return (f'<svg class="ic {cls}" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{I[name]}</svg>')

CSS = f"""
@font-face{{font-family:'MuxUI';src:url('../fonts/Jura-Light.ttf');font-weight:300}}
@font-face{{font-family:'MuxUI';src:url('../fonts/Jura-Medium.ttf');font-weight:500 700}}
:root{{--k:16px;--ki:14.8px;--c:{CYAN};
--cut:polygon(var(--k) 0,100% 0,100% calc(100% - var(--k)),calc(100% - var(--k)) 100%,0 100%,0 var(--k));
--cuti:polygon(var(--ki) 0,100% 0,100% calc(100% - var(--ki)),calc(100% - var(--ki)) 100%,0 100%,0 var(--ki));
--cut22:polygon(22px 0,100% 0,100% calc(100% - 22px),calc(100% - 22px) 100%,0 100%,0 22px);
--cut22i:polygon(21.4px 0,100% 0,100% calc(100% - 21.4px),calc(100% - 21.4px) 100%,0 100%,0 21.4px);--c-dim:rgba(0,217,245,.55);--c-panel:rgba(0,217,245,.085);--c-line:rgba(0,217,245,.80);--fg:#E8FBFF;--mute:#8FBFC8}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{background:#000;font-family:'MuxUI','Jura',sans-serif;color:var(--fg)}}
.wrap{{width:1280px}}
.screen{{position:relative;width:1280px;height:800px;background:#000;overflow:hidden}}
.caption{{width:1280px;height:44px;background:#14110a;color:#E9B44C;font:500 15px/44px 'MuxUI',sans-serif;padding:0 20px;letter-spacing:.3px;border-top:2px solid #E9B44C}}
.hud{{position:absolute;inset:8px;background:var(--c-dim);clip-path:var(--cut22);pointer-events:none}}
.hud::before{{content:'';position:absolute;inset:1px;background:#000;clip-path:var(--cut22i)}}
.ic{{flex:none}}
/* header */
.hdr{{position:absolute;left:24px;right:24px;top:18px;height:84px;display:flex;align-items:center;gap:20px}}
.hdr img{{height:74px;width:auto;display:block}}
.ttl{{font-weight:700;font-size:44px;letter-spacing:3px;color:var(--c);text-shadow:0 0 10px rgba(0,217,245,.35);line-height:1}}
.sub{{font-weight:500;font-size:17px;letter-spacing:4px;color:#CDEFF6;margin-top:7px}}
.hdr .sp{{flex:1}}
.status{{display:flex;gap:18px;align-items:center;font-weight:500;font-size:20px;align-self:flex-start;margin-top:6px}}
.status .ic{{color:var(--c)}}
.hdr.small{{height:64px;top:16px}}
.hdr.small img{{height:50px}}
.hdr.small .ttl{{font-size:34px}}
.hdr.small .status{{margin-top:0;align-self:center}}
.crumb{{font-weight:500;font-size:18px;letter-spacing:3px;color:var(--mute);margin-left:6px}}
/* panels */
.panel{{--bc:var(--c-line);--fill:linear-gradient(180deg,rgba(0,217,245,.12),rgba(0,217,245,.05));background:var(--bc);clip-path:var(--cut);position:absolute}}
.panel::before,.btn::before,.dlg::before,.slider::before{{content:'';position:absolute;inset:1.5px;background-color:#000;background-image:var(--fill);clip-path:var(--cuti);z-index:-1}}
.panel>*{{position:relative}}
.tab{{position:absolute!important;left:30px;top:0;height:26px;padding:0 14px 0 12px;background:var(--c);color:#001418;font-weight:700;font-size:15px;letter-spacing:2px;line-height:26px;clip-path:polygon(9px 0,100% 0,100% 100%,0 100%,0 9px)}}
.card{{padding:14px 18px;display:flex;gap:14px}}
.card .lab{{font-weight:500;font-size:19px;color:#DDF7FC}}
.card .val{{font-weight:700;font-size:38px;line-height:1.05;margin-top:2px}}
.card .val.sm{{font-size:25px}}
.card .val.ok{{color:var(--c)}}
.card .mut{{font-weight:500;font-size:21px;color:var(--mute);margin-top:6px}}
.card .big-ic{{color:var(--c);margin-top:2px}}
.btn{{--bc:var(--c);--fill:linear-gradient(180deg,rgba(0,217,245,.22),rgba(0,217,245,.07));position:absolute;display:flex;align-items:center;justify-content:center;gap:14px;background:var(--bc);clip-path:var(--cut);
  font-weight:600;font-size:23px;color:#F2FDFF}}
.btn .ic{{color:var(--c)}}
.btn.ghost{{--bc:var(--c-dim);--fill:linear-gradient(rgba(0,217,245,.05),rgba(0,217,245,.05));font-size:20px}}
.btn.primary{{--fill:linear-gradient(180deg,rgba(0,217,245,.45),rgba(0,217,245,.18));color:#fff}}
.btn.danger{{--bc:#FF3B3B;--fill:linear-gradient(180deg,rgba(255,59,59,.28),rgba(255,59,59,.08))}}
.btn.danger .ic{{color:#FF6B6B}}
.btn.disabled{{opacity:.38}}
.foot{{position:absolute;left:30px;right:30px;bottom:22px;height:30px;display:flex;align-items:center;justify-content:space-between;
  font-weight:500;font-size:19px;letter-spacing:4px;color:var(--c)}}
.foot .chev{{display:flex;gap:5px}}
.foot .chev i{{display:block;width:10px;height:18px;background:var(--c);transform:skewX(-30deg)}}
.foot .l{{display:flex;align-items:center;gap:14px}}
.foot .r{{display:flex;align-items:center;gap:14px}}
/* lists */
.row{{display:flex;align-items:center;gap:14px;height:46px;padding:0 16px;border-bottom:1px solid rgba(0,217,245,.18);font-weight:500;font-size:21px}}
.row:last-child{{border-bottom:0}}
.row .meta{{margin-left:auto;color:var(--mute);font-size:18px}}
.row.sel{{background:rgba(0,217,245,.20);box-shadow:inset 3px 0 0 var(--c)}}
.row .ic{{color:var(--c)}}
.chk{{width:24px;height:24px;border:1.5px solid var(--c);border-radius:0;display:flex;align-items:center;justify-content:center;color:var(--c);flex:none}}
.chk.on{{background:rgba(0,217,245,.30)}}
.tog{{width:52px;height:26px;border:1.5px solid var(--c);border-radius:0;position:relative;flex:none;margin-left:auto}}
.tog::after{{content:'';position:absolute;top:3px;left:4px;width:17px;height:17px;border-radius:0;background:var(--mute)}}
.tog.on{{background:rgba(0,217,245,.35)}}.tog.on::after{{left:28px;background:var(--c)}}
.h2{{font-weight:600;font-size:21px;letter-spacing:3px;color:var(--c);padding:12px 16px 6px}}
.path{{display:flex;align-items:center;gap:10px;padding:0 16px;font-weight:500;font-size:19px;color:#CFF3FA;height:44px}}
.tag{{font-size:15px;letter-spacing:2px;border:1px solid var(--c-dim);border-radius:0;padding:2px 8px;color:var(--c)}}
.tag.warn{{color:#FFB020;border-color:#FFB020}}
.slider{{--bc:var(--c);--fill:linear-gradient(rgba(0,217,245,.07),rgba(0,217,245,.07));position:absolute;height:58px;background:var(--bc);clip-path:var(--cut);display:flex;align-items:center;padding:0 6px}}
.slider .knob{{width:96px;height:44px;background:linear-gradient(180deg,rgba(0,217,245,.6),rgba(0,217,245,.25));clip-path:polygon(10px 0,100% 0,100% calc(100% - 10px),calc(100% - 10px) 100%,0 100%,0 10px);display:flex;align-items:center;justify-content:center;position:relative}}
.slider .t{{flex:1;text-align:center;font-weight:600;font-size:20px;letter-spacing:3px;color:var(--mute)}}
.bar{{height:14px;border:1px solid var(--c);border-radius:0;overflow:hidden;background:rgba(0,217,245,.06)}}
.bar i{{display:block;height:100%;background:linear-gradient(90deg,rgba(0,217,245,.9),rgba(0,217,245,.6))}}
.segs{{display:flex;gap:3px;height:24px}}.segs i{{flex:1;background:rgba(0,217,245,.9)}}.segs i.o{{background:rgba(0,217,245,.18)}}
.note{{font-weight:500;font-size:17px;color:var(--mute);line-height:1.35}}
.scrim{{position:absolute;inset:0;background:rgba(0,0,0,.62)}}
.dlg{{--bc:#FF3B3B;--fill:linear-gradient(180deg,rgba(120,10,10,.9),rgba(60,0,0,.94));position:absolute;background:var(--bc);clip-path:polygon(26px 0,100% 0,100% calc(100% - 26px),calc(100% - 26px) 100%,0 100%,0 26px)}}
.dlg::before{{clip-path:polygon(25.4px 0,100% 0,100% calc(100% - 25.4px),calc(100% - 25.4px) 100%,0 100%,0 25.4px);inset:2px}}
.dlg>*{{position:relative}}
"""

def page(title, body, sample=True, caption=None, small=False, crumb=None, home=False):
    cap = caption or ("STATIC MOCKUP · design specification only · values shown are illustrative samples · NOT rendered by OrangeFox · does not prove recovery functionality")
    logo = '<img src="../../assets/brand/xmr-logo.png" alt="XMR Electronics">'
    if home:
        head = f'''<div class="hdr">{logo}<div><div class="ttl">MUX RECOVERY</div><div class="sub">XMR ELECTRONICS EDITION</div></div><div class="sp"></div>
          <div class="status"><span>12:45 AM</span><span style="display:flex;gap:8px;align-items:center">{ic("battery",24)}87%</span></div></div>'''
    else:
        head = f'''<div class="hdr small">{logo}<div class="ttl">{title}</div><div class="sp"></div>
          <div class="status"><span>12:45 AM</span><span style="display:flex;gap:8px;align-items:center">{ic("battery",22)}87%</span></div></div>'''
    foot = '''<div class="foot"><div class="l"><div class="chev"><i></i><i></i><i></i></div>XMR ELECTRONICS</div>
      <div class="r">MUX DARK<div class="chev"><i></i><i></i><i></i></div></div></div>'''
    return f'''<!doctype html><html><head><meta charset="utf-8"><title>{html.escape(title)}</title><style>{CSS}</style></head>
<body><div class="wrap"><div class="screen"><div class="hud"></div>{head}{body}{foot}</div><div class="caption">{html.escape(cap)}</div></div></body></html>'''

def abs_(cls, x, y, w, h, inner="", style=""):
    return f'<div class="{cls}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;{style}">{inner}</div>'

def nav(back=True, extra=None):
    """bottom nav bar for sub-screens: Back + Home on the left, up to 2 actions right."""
    s = abs_("btn ghost", 30, 684, 150, 54, f'{ic("back",22)}Back') + abs_("btn ghost", 194, 684, 150, 54, f'{ic("home",22)}Home')
    for i, (label, icon, kind) in enumerate(extra or []):
        w = 270
        x = 1250 - w - i * (w + 14)
        s += abs_(f"btn {kind}", x, 684, w, 54, f'{ic(icon,22)}{label}')
    return s

def spark(w, h, pts, fill=True):
    n = len(pts); xs = [i * w / (n - 1) for i in range(n)]
    p = " ".join(f"{x:.1f},{h - y * h:.1f}" for x, y in zip(xs, pts))
    area = f'<polygon points="0,{h} {p} {w},{h}" fill="rgba(0,217,245,.18)"/>' if fill else ""
    return f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">{area}<polyline points="{p}" fill="none" stroke="{CYAN}" stroke-width="2"/></svg>'

CPU = [.35,.5,.42,.6,.38,.45,.3,.4,.55,.35,.3,.42,.28,.38,.33,.45,.36,.3,.4,.34]
BAT = [.1,.12,.15,.14,.2,.22,.3,.28,.35,.42,.4,.5,.55,.6,.58,.66,.7,.74,.8,.87]
HIST = [.78,.8,.79,.82,.8,.76,.74,.78,.8,.83,.8,.78,.79,.77,.8,.82,.8,.78,.79,.77,.76,.8,.82,.79,.78,.8,.79,.77,.78,.8,.79]

# ------------------------------------------------------------------ screens
def home(empty=False):
    c, r, s = 404, 14, 20
    X = [s, s + c + r, s + 2 * (c + r)]
    if not empty:
        cpu = f'<div style="flex:1"><div class="lab">CPU Usage</div><div class="val">18%</div><div style="margin-top:6px">{spark(330,34,CPU)}</div></div>'
        ram = f'<div style="flex:1"><div class="lab">RAM Usage</div><div class="val">42%</div><div class="segs" style="margin-top:8px">' + "".join('<i></i>' if i < 17 else '<i class="o"></i>' for i in range(40)) + '</div></div>'
        sto = f'<div style="flex:1"><div class="lab">Storage</div><div class="val sm" style="margin-top:8px">12.8 GB <span style="font-size:19px;color:var(--mute)">/ 32 GB</span></div><div class="bar" style="margin-top:14px"><i style="width:40%"></i></div></div>'
        sd = f'<div style="flex:1"><div class="lab">SD Card</div><div class="val sm ok" style="margin-top:4px">Mounted</div><div class="mut" style="margin-top:2px">29.7 GB / 63.9 GB</div></div>'
        bh = f'<div style="flex:1"><div class="lab">Battery Health</div><div class="mut" style="font-size:23px;margin-top:10px">Not Available</div></div>'
        bt = f'<div style="flex:1"><div class="lab">Battery</div><div class="val sm" style="margin-top:4px">87%</div><div style="margin-top:2px">{spark(300,30,BAT)}</div></div>'
        hist = spark(1160, 120, HIST)
        hist_t = "Battery Usage History"
    else:
        cpu = '<div style="flex:1"><div class="lab">CPU Usage</div><div class="val" style="color:var(--mute)">--%</div><div class="note" style="margin-top:8px">Collecting live samples…</div></div>'
        ram = '<div style="flex:1"><div class="lab">RAM Usage</div><div class="val" style="color:var(--mute)">--%</div><div class="segs" style="margin-top:8px">' + '<i class="o"></i>' * 40 + '</div></div>'
        sto = '<div style="flex:1"><div class="lab">Storage</div><div class="mut" style="font-size:23px;margin-top:10px">Data not mounted</div><div class="bar" style="margin-top:14px"><i style="width:0"></i></div></div>'
        sd = '<div style="flex:1"><div class="lab">SD Card</div><div class="mut" style="font-size:23px;margin-top:10px">Not inserted</div></div>'
        bh = '<div style="flex:1"><div class="lab">Battery Health</div><div class="mut" style="font-size:23px;margin-top:10px">Not Available</div></div>'
        bt = '<div style="flex:1"><div class="lab">Battery</div><div class="val sm" style="margin-top:4px">87%</div><div class="note">Live level only</div></div>'
        hist = '<div class="note" style="height:120px;display:flex;align-items:center;justify-content:center;font-size:20px">No stored history exists in recovery. Live samples appear here from this boot onward.</div>'
        hist_t = "Battery Usage History · live samples since boot"
    def card(x, y, w, h, icon, inner): return abs_("panel card", x, y, w, h, f'<div class="big-ic">{ic(icon,40)}</div>{inner}')
    body = card(X[0], 118, c, 132, "cpu", cpu) + card(X[1], 118, c, 132, "ram", ram) + card(X[2], 118, c, 132, "storage", sto)
    body += card(X[0], 264, c, 112, "sd", sd) + card(X[1], 264, c, 112, "bathealth", bh) + card(X[2], 264, c, 112, "battery", bt)
    body += abs_("panel", 20, 390, 1240, 170, f'<div class="tab">{hist_t.upper()}</div><div style="padding:34px 20px 10px">'
        f'<div style="display:flex;gap:14px;margin-top:4px"><div style="display:flex;flex-direction:column;justify-content:space-between;height:120px;font-size:17px;color:#CFF3FA"><span>100%</span><span>50%</span><span>0%</span></div><div style="flex:1;border-left:1px solid var(--c-dim);border-bottom:1px solid var(--c-dim)">{hist}</div></div></div>')
    acts = [("install", "Install"), ("backup", "Backup"), ("wipe", "Wipe"), ("mount", "Mount"), ("files", "Files"), ("settings", "Settings")]
    for i, (icon, lab) in enumerate(acts):
        x = X[i % 3]; y = 574 + (i // 3) * 72
        body += abs_("btn", x, y, c, 62, f'{ic(icon,30)}{lab}')
    cap = ("STATIC MOCKUP · HONEST EMPTY-STATE VARIANT · shows what the dashboard displays when real data is unavailable · NOT rendered by OrangeFox" if empty else None)
    return page("MUX Recovery · Home", body, caption=cap, home=True)

def sidebar_list(x, y, w, h, rows, title=None):
    inner = (f'<div class="h2">{title}</div>' if title else "") + "".join(rows)
    return abs_("panel", x, y, w, h, inner, "overflow:hidden")

def storage_tabs(active=0):
    names = [("storage", "Internal Storage", "12.8 GB used"), ("sd", "microSD", "29.7 GB / 63.9 GB"), ("usb", "USB OTG", "Not connected")]
    out = ""
    for i, (icon, n, m) in enumerate(names):
        out += abs_("panel card", 24 + i * 306, 96, 292, 70, f'<div class="big-ic" style="margin-top:6px">{ic(icon,30)}</div><div><div class="lab" style="font-size:19px">{n}</div><div class="note">{m}</div></div>',
                    "align-items:center;" + ("--bc:#00D9F5;--fill:linear-gradient(rgba(0,217,245,.22),rgba(0,217,245,.22))" if i == active else ""))
    return out

def install():
    rows = [
        f'<div class="path">{ic("folder",22)}/storage/ <span style="color:var(--mute)">›</span> downloads</div>',
        f'<div class="row">{ic("back",20)}..<span class="meta">up one level</span></div>',
        f'<div class="row">{ic("folder",22)}packages<span class="meta">folder</span></div>',
        f'<div class="row sel">{ic("zip",22)}sample-package.zip<span class="meta">412 MB</span></div>',
        f'<div class="row">{ic("zip",22)}sample-update.zip<span class="meta">86 MB</span></div>',
        f'<div class="row">{ic("img",22)}sample-boot.img<span class="meta">64 MB</span></div>',
        f'<div class="row">{ic("zip",22)}another-sample.zip<span class="meta">12 MB</span></div>',
    ]
    body = storage_tabs(0) + sidebar_list(24, 182, 780, 400, rows)
    body += abs_("panel", 820, 182, 436, 400, f'<div class="h2">SELECTED</div><div style="padding:0 16px"><div class="lab" style="font-size:22px;font-weight:600">sample-package.zip</div><div class="note" style="margin-top:4px">412 MB · /storage/downloads</div></div>'
        f'<div class="h2" style="margin-top:14px">OPTIONS</div><div class="row">Zip signature verification<div class="tog"></div></div><div class="row">Reboot when finished<div class="tog on"></div></div>'
        f'<div class="row">Add more zips (queue)<div class="tog"></div></div><div style="padding:14px 16px" class="note">Flashing runs only after you confirm. Flash an .img to a chosen partition with “Install Image”.</div>')
    body += abs_("slider", 24, 600, 1232, 58, f'<div class="knob">{ic("install",24)}</div><div class="t">SLIDE TO INSTALL</div>')
    return page("Install", body + nav(extra=[("Install Image", "img", "ghost")]))

def backup():
    parts = [("Boot", "boot", 1), ("Recovery", "recovery", 0), ("System Image", "system_image", 1), ("Vendor Image", "vendor_image", 1), ("Data", "userdata (excl. internal storage)", 1),
             ("Cache", "cache", 0), ("Persist Image", "persist (dd)", 1), ("EFS", "modemst1/2, fsc, fsg", 1), ("Firmware Image", "modem", 0)]
    rows = "".join(f'<div class="row" style="height:42px"><div class="chk {"on" if on else ""}">{ic("check",16) if on else ""}</div>{n}<span class="meta">{d}</span></div>' for n, d, on in parts)
    body = sidebar_list(24, 96, 760, 520, [rows], "SELECT PARTITIONS")
    body += abs_("panel", 800, 96, 456, 250, f'<div class="h2">BACKUP TO</div><div class="row">{ic("storage",22)}Internal Storage<span class="meta">19 GB free</span></div><div class="row sel">{ic("sd",22)}microSD<span class="meta">34 GB free</span></div><div class="row">{ic("usb",22)}USB OTG<span class="meta">not connected</span></div>')
    body += abs_("panel", 800, 360, 456, 256, f'<div class="h2">OPTIONS</div><div class="row">Compress backup<div class="tog on"></div></div><div class="row">Skip MD5 generation<div class="tog"></div></div><div class="row">Name<span class="meta" style="color:var(--fg)">auto (date-time)</span></div><div style="padding:10px 16px" class="note">Partition list comes from the device-tree fstab (backup=1). Size is computed at runtime.</div>')
    body += abs_("slider", 24, 628, 1232, 52, f'<div class="knob" style="height:38px">{ic("backup",22)}</div><div class="t" style="font-size:18px">SLIDE TO START BACKUP</div>')
    return page("Backup", body + nav(extra=[("Restore", "reboot", "ghost")]))

def wipe_cards():
    cards = [("wipe", "Factory Reset", "Wipes Data (excluding internal storage), Cache and ART/Dalvik", True),
             ("wipe", "Wipe Cache", "Clears /cache and ART/Dalvik cache", False),
             ("settings", "Advanced Wipe", "Choose specific partitions to wipe", False),
             ("storage", "Format Data", "Removes ALL user data including internal storage and encryption", True)]
    out = ""
    for i, (icon, t, d, danger) in enumerate(cards):
        x = 24 + (i % 2) * 626; y = 100 + (i // 2) * 200
        out += abs_("panel card", x, y, 606, 180, f'<div class="big-ic" style="color:{"#FF6B6B" if danger else "var(--c)"}">{ic(icon,48)}</div><div><div class="lab" style="font-size:28px;font-weight:600">{t}</div><div class="note" style="margin-top:8px;font-size:19px">{d}</div></div>',
                    "align-items:center;gap:22px;" + ("--bc:#FF6B6B;--fill:linear-gradient(180deg,rgba(255,59,59,.16),rgba(255,59,59,.05))" if danger else ""))
    out += abs_("panel", 24, 506, 1232, 150, f'<div class="h2">ADVANCED WIPE · selectable partitions</div><div style="display:flex;flex-wrap:wrap;gap:12px 28px;padding:6px 16px;font-weight:500;font-size:20px">'
        + "".join(f'<span style="display:flex;gap:10px;align-items:center"><span class="chk {"on" if on else ""}">{ic("check",16) if on else ""}</span>{n}</span>' for n, on in
                  [("Cache", 1), ("Dalvik / ART", 1), ("Data", 0), ("System", 0), ("Vendor", 0), ("microSD", 0), ("USB OTG", 0), ("Internal Storage", 0)])
        + '</div><div style="padding:0 16px" class="note">Standard recovery wipe functions only. No partition table tools, resizing or disk manager exist in MUX Recovery.</div>')
    return out

def wipe():
    return page("Wipe", wipe_cards() + nav(extra=[("Continue", "check", "danger")]))

def confirm():
    base = wipe_cards() + nav(extra=[("Continue", "check", "danger")])
    dlg = ('<div class="scrim"></div>' + abs_("dlg", 330, 250, 620, 290,
        f'<div style="text-align:center;margin-top:26px;color:#FF4B4B">{ic("warn",84)}</div>'
        f'<div style="text-align:center;font-weight:600;font-size:30px;color:#FF5A5A;margin-top:6px">This operation may erase selected data</div>'
        f'<div style="text-align:center" class="note"><span style="color:#FFB3B3">Factory Reset · Data, Cache, ART/Dalvik</span></div>')
        + abs_("btn", 356, 456, 270, 62, f'<span style="color:#fff">{ic("x",26)}</span>Cancel', "--bc:#CFE;--fill:linear-gradient(rgba(255,255,255,.08),rgba(255,255,255,.08))")
        + abs_("btn danger", 654, 456, 270, 62, f'{ic("check",26)}Continue'))
    return page("Wipe", base + dlg, caption="STATIC MOCKUP · destructive-operation confirmation (red dialog from the reference design) · NOT rendered by OrangeFox")

def mount():
    items = [("System", "/system", 0), ("Vendor", "/vendor", 0), ("Data", "/data", 1), ("Cache", "/cache", 1), ("Persist", "/persist", 0), ("Firmware", "/firmware (modem, read-only)", 0), ("microSD", "/sdcard1", 1), ("USB OTG", "/usb_otg", 0)]
    rows = "".join(f'<div class="row" style="height:46px"><div class="chk {"on" if on else ""}">{ic("check",16) if on else ""}</div>{n}<span class="meta">{p}</span><span class="tag {"" if on else "warn"}" style="margin-left:14px">{"MOUNTED" if on else "UNMOUNTED"}</span></div>' for n, p, on in items)
    body = sidebar_list(24, 96, 800, 520, [rows], "PARTITIONS · tap to mount / unmount")
    body += abs_("panel", 840, 96, 416, 250, f'<div class="h2">OPTIONS</div><div class="row" style="height:56px">Mount System read-only<div class="tog on"></div></div><div class="row" style="height:56px">Enable MTP (USB file transfer)<div class="tog"></div></div>')
    body += abs_("panel", 840, 360, 416, 256, f'<div class="h2">NOTE</div><div style="padding:0 16px" class="note">Mounted / unmounted states are read from the live device at runtime. Shown states here are illustrative. MTP needs a USB cable to a computer; OTG storage needs a USB OTG adapter.</div>')
    return page("Mount", body + nav())

def files():
    rows = [f'<div class="path">{ic("folder",22)}/storage <span style="color:var(--mute)">›</span> downloads</div>',
        f'<div class="row">{ic("back",20)}..</div>', f'<div class="row">{ic("folder",22)}packages<span class="meta">drwxrwx---</span></div>',
        f'<div class="row sel">{ic("zip",22)}sample-package.zip<span class="meta">412 MB</span></div>', f'<div class="row">{ic("doc",22)}notes.txt<span class="meta">2 KB</span></div>',
        f'<div class="row">{ic("img",22)}sample-boot.img<span class="meta">64 MB</span></div>', f'<div class="row">{ic("log",22)}recovery.log<span class="meta">118 KB</span></div>']
    body = storage_tabs(0) + sidebar_list(24, 182, 800, 400, rows)
    body += abs_("panel", 840, 182, 416, 400, f'<div class="h2">ACTIONS</div>' + "".join(
        f'<div class="row" style="height:48px">{ic(i,22)}{t}</div>' for i, t in [("copy", "Copy"), ("files", "Move"), ("edit", "Rename"), ("plus", "New Folder"), ("shield", "Permissions (chmod)"), ("trash", "Delete")]))
    return page("Files", body + nav(extra=[("Open Terminal", "term", "ghost")]))

def settings():
    left = [f'<div class="row" style="height:54px">{ic("bright",22)}Brightness<span class="meta">78%</span></div>',
            f'<div style="padding:0 16px 8px"><div class="bar"><i style="width:78%"></i></div></div>',
            f'<div class="row" style="height:54px">{ic("clock",22)}Time zone<span class="meta">UTC+06:00</span></div>',
            f'<div class="row" style="height:54px">{ic("globe",22)}Language<span class="meta">English (only)</span></div>',
            f'<div class="row" style="height:54px">{ic("lock",22)}Orientation<span class="meta">Landscape · locked</span></div>',
            f'<div class="row" style="height:54px">{ic("tune",22)}Reboot options<span class="meta">System · Recovery · Bootloader · Power off</span></div>']
    inp = [f'<div class="row" style="height:54px">{ic("touch",22)}Touchscreen<span class="meta">always active</span></div>',
           f'<div class="row" style="height:54px">{ic("mouse",22)}USB mouse<span class="tag warn meta">NOT CONNECTED</span></div>',
           f'<div class="row" style="height:54px">{ic("kbd",22)}USB keyboard<span class="tag warn meta">NOT CONNECTED</span></div>',
           f'<div class="row" style="height:54px">{ic("kbd",22)}On-screen keyboard<span class="meta">always available</span></div>']
    about = [f'<div class="row" style="height:54px">{ic("info",22)}About MUX Recovery<span class="meta">version · build · device</span></div>',
             f'<div class="row" style="height:54px">{ic("doc",22)}Licenses &amp; attribution<span class="meta">open-source notices</span></div>']
    body = sidebar_list(24, 96, 640, 400, left, "GENERAL") + sidebar_list(680, 96, 576, 292, inp, "INPUT DEVICES") + sidebar_list(680, 400, 576, 170, about, "ABOUT")
    body += abs_("panel", 24, 508, 640, 100, '<div style="padding:14px 16px" class="note">Landscape is fixed at the display/touch configuration level; there is no rotation or orientation switch. Input-device status is detected at runtime; states shown are examples.</div>')
    return page("Settings", body + nav())

def adb():
    body = abs_("panel", 24, 96, 612, 520, f'<div class="h2">ADB SIDELOAD</div><div style="padding:6px 18px">'
        f'<div class="note" style="font-size:19px">1. Press <b style="color:var(--c)">Start Sideload</b><br>2. On your computer run<br><span style="color:var(--c);font-size:21px">adb sideload &lt;package.zip&gt;</span></div>'
        f'<div style="margin-top:18px" class="lab">Status</div><div class="val sm ok" style="font-weight:700;font-size:26px">Waiting for host…</div>'
        f'<div class="bar" style="margin-top:14px"><i style="width:0"></i></div>'
        f'<div style="margin-top:16px;display:flex;gap:10px;flex-wrap:wrap"><span class="tag">WIPE DALVIK AFTER</span><span class="tag">WIPE CACHE AFTER</span></div></div>')
    body += abs_("panel", 652, 96, 604, 250, f'<div class="h2">ADB</div><div class="row">ADB / USB debugging<span class="tag meta">ENABLED IN RECOVERY</span></div><div class="row">USB connection<span class="meta">cable required</span></div><div class="row">Device<span class="meta">TB-X505X</span></div>')
    body += abs_("panel", 652, 360, 604, 256, f'<div class="h2">TERMINAL</div><div style="padding:0 18px" class="note">Open a shell inside recovery. Works with the on-screen keyboard or a physical USB keyboard.</div>')
    body += abs_("btn", 680, 480, 548, 58, f'{ic("term",26)}Open Terminal')
    return page("ADB &amp; Sideload", body + nav(extra=[("Start Sideload", "adb", "primary"), ]))

def advanced():
    items = [("adb", "ADB &amp; Sideload", "sideload packages from a computer"), ("term", "Terminal", "shell inside recovery"), ("files", "File Manager", "copy · move · rename · chmod"),
             ("log", "Copy Log", "save recovery.log to storage"), ("reboot", "Reboot", "System · Recovery · Bootloader"), ("power", "Power Off", "shut the tablet down"),
             ("shield", "Fix Contexts", "restore file security contexts"), ("settings", "Screen / Input", "brightness · input devices")]
    body = ""
    for i, (icon, t, d) in enumerate(items):
        x = 24 + (i % 2) * 626; y = 100 + (i // 2) * 120
        body += abs_("panel card", x, y, 606, 104, f'<div class="big-ic" style="margin-top:0">{ic(icon,42)}</div><div><div class="lab" style="font-size:26px;font-weight:600">{t}</div><div class="note" style="font-size:18px;margin-top:4px">{d}</div></div>', "align-items:center;gap:20px")
    body += abs_("panel", 24, 590, 1232, 70, '<div style="padding:10px 16px" class="note">Only functions that already exist in the recovery are listed. There is no Disks, partition inspector or partition-table tool in MUX Recovery.</div>')
    return page("Advanced", body + nav())

def keyboard():
    term = abs_("panel", 24, 96, 1232, 230, '<div style="padding:14px 18px;font-family:\'DejaVu Sans Mono\',monospace;font-size:19px;color:#BFF6FF;line-height:1.5">'
        'MUX Recovery · terminal<br>~ # ls /sdcard1<br>backups&nbsp;&nbsp;downloads<br>~ # echo hello<br>hello<br>~ # <span style="background:var(--c);color:#000">&nbsp;</span></div>')
    rows = [
        [(k, 1) for k in "1234567890-="] + [("⌫", 1.6)],
        [("Tab", 1.5)] + [(k, 1) for k in "qwertyuiop[]"],
        [("Caps", 1.8)] + [(k, 1) for k in "asdfghjkl;'"] + [("Enter", 1.9)],
        [("Shift", 2.3)] + [(k, 1) for k in "zxcvbnm,./"] + [("Shift", 2.3)],
        [("?123", 1.5), ("Ctrl", 1.3), ("Esc", 1.3), ("Space", 6), ("◀", 1.2), ("▲▼", 1.2), ("▶", 1.2)],
    ]
    out = '<div style="position:absolute;left:24px;top:342px;width:1232px;display:flex;flex-direction:column;gap:8px">'
    for r in rows:
        out += '<div style="display:flex;gap:8px">'
        for lab, w in r:
            mod = lab in ("Caps", "Shift", "Tab", "Ctrl", "Esc", "Enter", "⌫", "?123")
            out += (f'<div class="btn ghost" style="position:relative;flex:{w};height:62px;font-size:22px;gap:0;'
                    f'{"font-size:19px;color:var(--c)" if mod else ""}">{lab}</div>')
        out += '</div>'
    out += '</div>'
    return page("Terminal · On-screen keyboard", term + out, caption="STATIC MOCKUP · English-only landscape soft keyboard layout (design only; styled from the mahfuz0712/Keyboard repo) · NOT rendered by OrangeFox")

SCREENS = [
 ("01-home-dashboard", "Home Dashboard", lambda: home(False)),
 ("01b-home-honest-empty-states", "Home Dashboard (honest empty states)", lambda: home(True)),
 ("02-install", "Install", install),
 ("03-backup", "Backup", backup),
 ("04-wipe", "Wipe", wipe),
 ("05-wipe-confirmation-dialog", "Destructive-operation confirmation", confirm),
 ("06-mount", "Mount", mount),
 ("07-files", "Files / File Manager", files),
 ("08-settings", "Settings", settings),
 ("09-adb-sideload", "ADB & Sideload", adb),
 ("10-advanced", "Advanced options", advanced),
 ("11-terminal-soft-keyboard", "Terminal + English soft keyboard", keyboard),
]

def main():
    for slug, title, fn in SCREENS:
        (HTML / f"{slug}.html").write_text(fn(), encoding="utf-8")
    idx = ['<!doctype html><meta charset="utf-8"><title>MUX Recovery – static UI previews</title><body style="background:#000;color:#E8FBFF;font-family:sans-serif;padding:24px">'
           '<h1 style="color:#00D9F5">MUX Recovery – static UI previews (1280×800)</h1><p style="color:#E9B44C">Static mockups only. Not rendered by OrangeFox. Illustrative values.</p>']
    for slug, title, _ in SCREENS:
        idx.append(f'<h3 style="color:#00D9F5;margin-top:28px">{html.escape(title)}</h3><a href="png/{slug}.png"><img src="png/{slug}.png" style="width:100%;max-width:1280px;border:1px solid #0a4"></a>')
    (ROOT / "index.html").write_text("\n".join(idx), encoding="utf-8")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1280, "height": 844}, device_scale_factor=1)
        for slug, _, _ in SCREENS:
            pg.goto((HTML / f"{slug}.html").as_uri()); pg.wait_for_timeout(300)
            pg.screenshot(path=str(PNG / f"{slug}.png"), clip={"x": 0, "y": 0, "width": 1280, "height": 844})
            print("wrote", slug)
        b.close()
main()
