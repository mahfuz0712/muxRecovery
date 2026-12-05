# Phase plan (5 phases)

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
