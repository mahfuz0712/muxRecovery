# theme/

Tooling and (later) the MUX landscape theme. Nothing here is wired into the build yet.

## tools/render_theme.py

Static preview renderer for TWRP/OrangeFox theme XML (`python3 theme/tools/render_theme.py <theme_dir> <page> out.png --common <common_dir>`; needs Pillow). It follows the format as read from TWRP's GUI source (pages.cpp, placement.h): includes, variables, styles, templates, pages, fill/image/text/button, simple conditions, `%var%`, placement 0-6. Other objects (lists, sliders, keyboard...) are drawn as labelled outlines.

**It is our interpretation, not the recovery's renderer.** Checked so far only against TWRP's own `landscape_hdpi` main page (layout, header, 2x4 buttons, colours come out as the XML says). It has not been compared with a real device screenshot, so fonts, anti-aliasing and text offsets can differ on the tablet.

Findings from the TWRP source that matter for MUX:
- TWRP's `landscape_hdpi` theme declares 1920x1200 (16:10, the same ratio as 1280x800); the engine scales theme coordinates to the real screen.
- The engine draws `<shape>` resources (rounded only) and alpha PNGs as-is, so cut-corner panels with glow/shadow can be generated PNG assets; no C++ is required for the look.

## mux_landscape/ (stage 3, work in progress, NOT wired into the build)

1280x800 landscape theme in the TWRP/OrangeFox theme format; black `#000000`, cyan `#00D9F5`, Jura font (OFL, `fonts/Jura-OFL.txt`).

- `tools/gen_assets.py` regenerates all cut-corner PNGs (chamfered panels, buttons, frame, bars) at exact sizes: `python3 theme/tools/gen_assets.py`.
- `pages/mux_home.xml`: the home dashboard. Real values only: time, battery %, free storage use engine variables that already exist (`tw_time`, `tw_battery`, `tw_storage_free_size`). CPU, RAM, SD state, battery health and the history graph have **no engine source yet**; their variables (`mux_cpu_pct`, ...) default to `NA` and the page shows "Not Available". A small read-only provider can fill them later.
- `preview/mux_home.render.png`: output of our renderer with sample variable values. Our interpretation, not the device GUI.
- Not done yet: the other pages (install, backup, wipe, mount, files, settings, advanced, dialogs, keyboard, navbar), routing the existing start page to `mux_home`, and removing the Magisk-module and AromaFM pages. Until every page exists the theme must not be selected by the build, because the engine expects all of the upstream page names.
- Finding: in the upstream theme the `main` page is only a router (first-start, password, ADB/MTP actions) that ends by opening the file manager through `navbar`. MUX must keep that logic and change only its final destination to `mux_home`.

### Reflow pipeline (stage 3b)

The remaining pages are produced by reflowing the upstream theme rather than rewriting it: see `docs/09-THEME-REFLOW.md`. Tools: `scripts/gen-mux-vars.py`, `scripts/assemble-mux-theme.py`, `theme/mux_landscape/overlay/`. First-pass only; not wired into the build.
