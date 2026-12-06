# Phase plan

> **Updated 2026-12-06:** OrangeFox is the confirmed base. `main` is the sole active development branch; `phase-2-orangefox-baseline` is retained only as historical provenance. The older 5-phase list maps onto A-F: Phase 1 = A, Phase 2 = B-D, Phase 3-4 = E, Phase 5 = F.
> Phase E (MUX customization) does **not** start until (1) the unmodified baseline build succeeds and validates, and (2) the owner approves the per-screen previews in `docs/04-UI-PREVIEW.md`.

| Phase | Name | State |
|---|---|---|
| A | Repository audit | done (docs/01, docs/02) |
| B | OrangeFox compatibility audit | **done** - GUI/theme/input/rotation audit in docs/02, docs/05 (device tree), docs/06 (landscape) |
| C | Baseline OrangeFox build | **compile confirmed** (run 47635576463, recovery.img 39,417,856 B). Compile success only - not bootability |
| D | Baseline validation | **done (structure only)** - validator v2 reports STRUCTURE OK on the real image (run 47641934415). Bootability still UNVERIFIED |
| E | MUX customization | **blocked** until C/D done and UI previews approved |
| F | Final validation | after E |

# Original 5-phase plan (detail kept)

Each phase ends with a short report that separates: confirmed in source / proposed / built in CI /
tested on device. Device testing is always done by the owner.

## Phase 1 - Foundation (this archive)
Audit of the device tree, kernel and upstream docs; repo skeleton; attribution; draft baseline workflow;
size-report script; read-only storage collector. Decision: TWRP vs OrangeFox base.

## Phase 2 - Verified baseline + UI map
Run the unmodified baseline in Actions until it passes. Sync-based audit of the real GUI files
(theme dir, XML, fonts, icons, dialogs, data variables) -> exact list of files to change. Size report #1.

## Phase 3 - MUX identity
Rebrand every user-facing string/logo (no OrangeFox/TWRP names or artwork in the UI; license notices stay in
source/docs). Black `#000000` / cyan `#00D9F5` theme, glass panels, typography, XMR logo, warning-dialog
style (dark-red translucent, red border, icon, clear Cancel/Continue). Landscape lock kept at config level.

## Phase 4 - Dashboard, input, keyboard
Home dashboard with real metrics only (CPU %, RAM, storage, SD, battery, health = `Not Available` if not
exposed, live graph only from real samples) and the six actions mapped to existing functions.
English-only lightweight soft keyboard styled from `mahfuz0712/Keyboard`. Verify USB keyboard/mouse support
paths in the GUI (cursor, scroll, keyboard navigation) - marked UNVERIFIED until tested on hardware.

## Phase 5 - Size, CI and release
Size optimization toward the 65 MB target without removing features; size report after every build
(bytes/MB/MiB, compression, contributors, declared partition size, fit - real capacity stays unverified without a device). Final workflow with artifacts,
optional Release, caching, runner strategy; build/release docs; validation checklist for the 8 test scenarios
(touch only, mouse only, keyboard only, combined, soft keyboard with/without physical keyboard, hot-plug,
landscape lock) - each marked unverified until run on the device.
