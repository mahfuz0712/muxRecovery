# 07 - MUX implementation plan (owner-approved UI direction)

Owner approved the 12 cut-corner previews on 2026-12-06 (PR #6) and asked for MUX Recovery to be a **full rebrand of OrangeFox** (own name, own UI/UX, landscape-only), with the **same install flow as OrangeFox**: flash the image with fastboot, then `adb sideload` a MUX zip. Base stays OrangeFox; no engine, kernel, partition or flashing-logic changes.

Nothing below is built or hardware-tested unless stated.

## What the evidence says about the work

- `portrait_hdpi` declares 1080x1920 and drives layout with ~509 position variables in `resources/vars.xml`; pages (main, install, wipe, backup, restore, mount, files, settings, advanced, reboot, dialogs, keyboard templates, navbar/statusbar templates, fox/customization/rmmanager) use them. Rotating or rescaling this theme does not give a usable landscape UI. A landscape theme means re-laying-out each page against 1280x800 while keeping every `<action>`, page name and variable the engine and other pages rely on (theme-dump evidence: CI run 47670266576, PR #7).
- No host renderer exists for the OrangeFox GUI. Layout mistakes would only show up on a device or in a 45-minute CI build.
- The TWRP branch of the device tree already holds landscape settings for this tablet (`TW_ROTATION := 90`, `RECOVERY_TOUCHSCREEN_SWAP_XY/FLIP_Y`), a better starting point than guessing. Correctness is still hardware-only.

## Stages (each is its own PR; none is merged by Claude)

| Stage | Content | Verification |
|---|---|---|
| 0 | Evidence: theme dump + installer/branding dump in CI log (PR #7) | CI log |
| 1 | **(in progress, PR for stage 1)** **Install flow + identity**: MUX-named image and zip, MUX zip that works like the OrangeFox one (fastboot flash, then sideload), product/string rename outside the GUI, GPL/legal notices kept | CI build; zip structure checks |
| 2 | **Preview renderer**: small host tool that renders the *real* theme XML subset (variables, conditions, fill/image/text/button/list) to PNG so landscape pages can be checked before a build; clearly labelled as our interpretation, not OrangeFox's renderer | compared against known portrait output |
| 3 | **Landscape theme `mux_landscape`** (copied into the tree at build time, upstream tree untouched): colours, cut-corner assets, 1280x800 layouts page by page, home dashboard, English-only soft keyboard, branding removed from the GUI | renderer + CI build + structural validator |
| 4 | **Rotation/touch** build variables for landscape lock (TW_ROTATION 90 + touch swap/flip as in the TWRP branch), as a separate, explicitly approved change | HARDWARE-ONLY |
| 5 | Size pass (extra-languages font 5 MB, unused fonts/themes), docs, final CI | size report |

Stage order may change: 1 can ship early since it needs no layout work.

## Owner decisions that change the approach (2026-12-06)

- **Engine-level changes are allowed where the design needs them**, and code from TWRP, OrangeFox and other recoveries may be studied and reused as reference, subject to licence compatibility (GPL-3.0 / Apache-2.0 notices kept; every reused file recorded in NOTICE.md). This is limited to the **UI/rendering and read-only data layer** (GUI objects, drawing, dashboard data providers reading /proc and /sys). The standing safety boundary is unchanged: flashing, wipe/format, backup/restore, partition handling, kernel and misc logic are not modified.
- Correction to an earlier statement: glow and soft shadows are **not** blocked by the engine. Alpha PNG assets are drawn as-is, so glow, shadow and cut-corner shapes can be baked into generated assets (a build-time asset generator at exact panel sizes). C++ is needed mainly for live CPU/RAM figures and graphs, and possibly for scalable gradients.
- No Magisk, Magisk uninstaller or AromaFM bundled.

## Rules kept

- No flashing from CI; never `fastboot boot`.
- No claims of bootability or hardware compatibility without a device test.
- Dashboard shows only real values; unavailable ones read "Not Available".
- No Disks / partition tools.
- Upstream licence notices stay (NOTICE.md, an About / Licenses page).
- Anything bundled in the OrangeFox zip (Magisk.zip, uninstall.zip, AromaFM.zip, fox.bashrc) is third-party/upstream content; whether MUX ships it is a decision for stage 1 and a licence check.

## Open questions for the owner

1. ~~Magisk/AromaFM in the zip?~~ Decided: **no** (owner, 2026-12-06). MUX pages must also drop the Magisk-module manager and AromaFM entries.
2. Final product string: "MUX Recovery" with "XMR Electronics Edition" under it, as in the previews?

## Status log

- 2026-12-06: stage 0 merged (PR #7). Stage 1 started: `scripts/make-mux-zip.sh` + CI step build `MUX-Recovery-X505X-<date>-<sha>.zip` and `.img` from the unmodified image. The image itself is still the unmodified OrangeFox baseline; the GUI is still OrangeFox's.
- 2026-12-07: stage 1 build (run 47674222772) succeeded and produced `MUX-Recovery-X505X-20261206-9b51f74.img/.zip`; the zip report (signing, extras removed) was not printed to the log, so it is unconfirmed until the next build (fixed in the stage 2a PR). Stage 2a: `theme/tools/render_theme.py` added and checked on TWRP's landscape theme; TWRP `android-12.1` is cloned as a read-only reference.
- 2026-12-07: PR #9 build (run 47798133635) confirmed the MUX zip report: signed (SignApk), Magisk/uninstall/AromaFM removed, 31 message lines changed, recovery.img inside equals the validated image; zip is 38.8 MB. Naming/artifact change: download contains MUX-named files only (docs/08).
- 2026-12-08: workflow/docs renamed to MUX (PR #11). Stage 3 started: `theme/tools/gen_assets.py` (cut-corner asset generator) and `theme/mux_landscape` with the home dashboard page; render checked against the approved mockup. Not wired into the build; remaining pages pending. Version evidence read: no R12.0_1 tag exists upstream; build uses branch heads newer than the 2026-11-07 release (pin is an open owner decision).
- 2026-12-09: stage 3b started (PR for reflow): owner chose to keep upstream page logic and reflow variables (docs/09). Added generator, assembler, overlay palette/fonts, engine-variable audit. First-pass layout only; not wired into the build.
