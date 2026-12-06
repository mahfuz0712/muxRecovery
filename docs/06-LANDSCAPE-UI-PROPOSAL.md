# 06 - Landscape UI feasibility and technical proposal

**Research and proposal only. Nothing in this document is implemented.** Per the project rules, MUX UI implementation waits for the owner's approval of the per-screen previews (docs/04-UI-PREVIEW.md).

Evidence: CI audit log of PR #4, run 47641014521 (`landscape-research.txt`), synced OrangeFox `fox_12.1` tree, device tree 8cc1244.

## 1. What the synced source shows (VERIFIED)

| Fact | Source |
|---|---|
| Only one GUI theme directory exists: `bootable/recovery/gui/theme/portrait_hdpi`. | tree listing |
| Its `ui.xml` declares `<resolution width="1080" height="1920"/>` (portrait). | `portrait_hdpi/ui.xml` |
| Theme auto-selection would pick `landscape_hdpi` (width > 1280) or `landscape_mdpi` (width <= 1280) for a landscape screen, but **neither directory exists** in this tree. The device tree therefore pins `TW_THEME := portrait_hdpi`. | `gui/libguitwrp_defaults.go` `determineTheme()` |
| `TW_CUSTOM_THEME` and `TW_THEME` are honoured before auto-selection, so a MUX theme directory can be supplied without touching engine code. | same function, `copyCustomTheme()` |
| `OF_LANDSCAPE_MODE=1` exists as a build variable. It only (a) defines `-DOF_LANDSCAPE_MODE` and `-DTW_ROTATION=270` in `libminuitwrp_defaults.go` (when `TW_ROTATION` is not otherwise set) and (b) makes `gr_init()` default the graphics rotation to **270**. `persist.twrp.rotation` can override at runtime. It does **not** switch the theme and does not touch touch-coordinate mapping. | `libminuitwrp_defaults.go:95`, `graphics.cpp:369` |
| Graphics rotation values accepted: 90, 180, 270 (else 0). | `graphics.cpp` `gr_init()` |
| Graphics backends in tree: overlay (MSM_BSP), drm, fbdev. No SDL/host backend. | `graphics.cpp` |
| Touch swap/flip flags (`RECOVERY_TOUCHSCREEN_SWAP_XY/FLIP_Y`) are device-tree build flags handled in the engine, separate from theme. | device tree + engine |
| Theme XML is data-driven: `ui.xml` includes `resources/{vars,images,styles}.xml`, `pages/templates/{base,keyboard,navbar,statusbar,templates}.xml` and 15 page files (main, install, wipe, backup, restore, mount, files, rmmanager, advanced, reboot, settings, ...). Keyboard layouts live in `templates/keyboard.xml`. | `ui.xml` |
| Mouse cursor, EV_REL and BTN_LEFT handling and `gui/hardwarekeyboard.cpp` exist in source. | earlier audit + this log |
| Fonts bundled: Roboto, GoogleSans, Exo2, InterDisplay, FiraCode, EuclidFlex, RobotoSlab, Chococooky (+ wqy-microhei for extra languages, 5.2 MB). | theme/common/fonts |

## 2. Feasibility conclusion

A 1280x800 landscape MUX interface is **feasible without modifying recovery logic**, by adding a new theme directory (pure XML/images/fonts) selected through `TW_CUSTOM_THEME`/`TW_THEME`. Two parts are not theme-only:

1. **Display rotation.** The panel is a 800x1280-native portrait panel as far as the tree suggests (**ASSUMED**; the TWRP path rotates 90). Landscape needs the framebuffer rotated. Two conflicting values exist in source: the device tree's TWRP branch uses `TW_ROTATION := 90`, `OF_LANDSCAPE_MODE` uses 270. Which is correct (and whether the image is upside down) is **HARDWARE-ONLY**.
2. **Touch mapping.** The tree's `SWAP_XY`/`FLIP_Y` flags were written for the TWRP/90 path. They interact with the rotation value; with a different rotation the flip flags would likely differ. **HARDWARE-ONLY.** Wrong values give mirrored or swapped touch - annoying but not data-destroying; still, they need owner sign-off per "do not silently change display or touch configuration".

Reusing the portrait theme with `OF_LANDSCAPE_MODE` alone is **not** recommended: `ui.xml` is authored for 1080x1920, so the GUI would be scaled non-uniformly into 1280x800 (distorted, **ASSUMED** from the declared resolution; not rendered).

## 3. Proposed approach (for approval, not started)

1. New theme dir `theme/mux_landscape/` (copied into the OrangeFox tree by CI at build time; the upstream source stays unmodified). Resolution declared `1280x800`.
2. Start from the structure of `portrait_hdpi` (same page names and variables, so every action keeps its existing function) and re-lay out each page for 1280x800: left cyan-accent navigation rail, dashboard main area. Black `#000000` background, accent `#00D9F5`.
3. Remove OrangeFox/TWRP marks from user-facing strings and images; keep license text in `NOTICE.md` and in an "About / Legal" page.
4. Dashboard shows only values the GUI already exposes (battery, storage, clock, ADB/MTP state); fields without a source display `Not Available`. No fabricated graph.
5. English-only keyboard: strip the other layouts from `templates/keyboard.xml`; keep functions identical.
6. Remove the Disks concept entirely (not present in OrangeFox; do not add).
7. Rotation/touch: a **separate, explicitly approved** device-config change (`TW_ROTATION` + touch flags, or `OF_LANDSCAPE_MODE`) gated behind owner testing. Candidate combos to test: (rotation 90, SWAP_XY+FLIP_Y as in tree) and (OF_LANDSCAPE_MODE -> 270, flags to be found). The runtime property `persist.twrp.rotation` allows trying a rotation without rebuilding once an image boots.
8. Size: the extra-languages font (5.2 MB) and unused fonts/images are the clear shrink targets toward the 65 MB goal; baseline is 39.4 MB so size is not currently the constraint.

## 4. Risks and unknowns

- GUI behaviour at 1280x800 for dialogs, slideouts and the keyboard needs on-screen verification; theme XML errors fail at boot (recovery shows the error or falls back) - validated only on hardware.
- No host renderer exists (no SDL backend), so a real-GUI screenshot needs the device or an emulator-style fbdev capture; static `preview/` mockups remain mockups.
- Mouse and hardware keyboard support is present in source, **untested**.
- Whether a landscape-correct rotation also needs `TW_ROTATION` to be set at build (not only the property) is unknown.

## 5. Approval gate

No theme work begins until the owner approves the 12 screen previews. After approval, the first deliverable is a theme-only PR, with rotation/touch as a separate PR flagged for hardware testing.
