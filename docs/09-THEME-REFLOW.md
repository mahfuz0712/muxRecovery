# 09 - Landscape theme: how MUX reflows the upstream theme

Status: **tooling and first-pass layout variables only. Not wired into the build. No page has been checked on a device.**

Owner decision (2026-12-09): keep the upstream page logic and reflow the layout, rather than rewriting every page by hand.

## Facts from the engine source and the CI theme dump (VERIFIED)

| Fact | Consequence |
|---|---|
| Almost every `<placement>` in the upstream theme uses `%variables%`; only a few dozen are hard-coded numbers. | Changing the variables moves most of the UI. Pages, actions and page names stay upstream's. |
| Variables are evaluated **once, in file order** (`pages.cpp LoadVariables`), with only a single `a+b` or `a-b`. A later file does not recompute derived values. | Overriding a base value (`cutout_w`, `screen_w`) in a later file leaves derived values wrong. `scripts/assemble-mux-theme.py` patches the upstream definitions in place instead. |
| A template name found in two `<templates>` blocks is **drawn twice** (the lookup loop does not stop at the first block). | Template overrides must replace the upstream file, never be added as a second definition. |
| `screen_h` comes from `themes/navbar.xml` (`%screen_original_h%+96` or a build-time `#SCREEN_H#`). `screen_original_h`, `status_h`, `center_y`, `status_info_y` are **not defined in the theme files**; they come from the OrangeFox engine. | MUX defines them itself, first. Whether the engine overwrites them after the theme loads is **UNVERIFIED**; the audit now prints the engine source for them (`engine-theme-vars.txt`). |
| Colours live in `themes/style.xml` and `accent.xml`, fonts in `themes/font.xml` (font sizes 36-64 px for a 1080-wide screen). | Replaced by values in the MUX table (black `#000000`, cyan `#00D9F5`) and by a generated `font.xml` (Jura, sizes x0.45, min 12 px). |
| The upstream XML uses attribute names starting with a digit (`100="..."`), which the engine's parser accepts but strict XML does not. | `render_theme.py` tolerates them. |

## Pipeline

1. `scripts/gen-mux-vars.py` converts upstream `resources/vars.xml` into `overlay/resources/mux_vars_generated.xml`: horizontal values x1.185 (1080 -> 1280), vertical and size values x0.4 (1920 -> 800), list heights get 32 px slack, thin lines are kept. Rules are in the script and unit-tested.
2. `overlay/resources/mux_vars.xml` holds manual overrides and the palette; it wins over the generated file.
3. `scripts/assemble-mux-theme.py <upstream portrait_hdpi> <out>` copies the upstream theme, patches variables in place, defines names without an upstream definition in `resources/mux_vars_extra.xml` (included first), sets the resolution to 1280x800 and copies the other overlay files (fonts, `themes/font.xml`).
4. `theme/tools/render_theme.py <out> <page> out.png` previews a page.

## What is not done

- Pages not yet reviewed after the reflow: all of them except the home dashboard (which is still a standalone page in `theme/mux_landscape/pages`, not part of the overlay).
- Hard-coded placements, per-page fixes, MUX images (buttons, icons, navigation) replacing the upstream PNGs.
- Removing the Magisk-module manager and AromaFM pages, the English-only keyboard, branding removal.
- The generated numbers are an automatic first pass: x/y/size ratios will need per-page correction after looking at renders.
- Rendering in `render_theme.py` lacks upstream images and list objects (drawn as outlines), so it shows footprints and text only.
