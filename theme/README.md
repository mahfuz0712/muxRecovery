# theme/

Tooling and (later) the MUX landscape theme. Nothing here is wired into the build yet.

## tools/render_theme.py

Static preview renderer for TWRP/OrangeFox theme XML (`python3 theme/tools/render_theme.py <theme_dir> <page> out.png --common <common_dir>`; needs Pillow). It follows the format as read from TWRP's GUI source (pages.cpp, placement.h): includes, variables, styles, templates, pages, fill/image/text/button, simple conditions, `%var%`, placement 0-6. Other objects (lists, sliders, keyboard...) are drawn as labelled outlines.

**It is our interpretation, not the recovery's renderer.** Checked so far only against TWRP's own `landscape_hdpi` main page (layout, header, 2x4 buttons, colours come out as the XML says). It has not been compared with a real device screenshot, so fonts, anti-aliasing and text offsets can differ on the tablet.

Findings from the TWRP source that matter for MUX:
- TWRP's `landscape_hdpi` theme declares 1920x1200 (16:10, the same ratio as 1280x800); the engine scales theme coordinates to the real screen.
- The engine draws `<shape>` resources (rounded only) and alpha PNGs as-is, so cut-corner panels with glow/shadow can be generated PNG assets; no C++ is required for the look.
