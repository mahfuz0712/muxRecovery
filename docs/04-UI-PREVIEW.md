# 04 - Pre-flash UI preview workflow

**Approval rule (owner):** the MUX UI is **not final** until the owner has reviewed and approved each screen preview below.
Flashing a physical TB-X505X comes only after source validation, a successful baseline build and appropriate testing.

## 1. What exists today

| Kind | What | Where | What it proves |
|---|---|---|---|
| **Static mockup** (HTML -> PNG, 1280x800) | 12 screens built from the owner's reference image | `preview/png/*.png`, source `preview/html/`, generator `preview/build_mockups.py`, gallery `preview/index.html` | Visual intent only. Every value is illustrative. **Not rendered by OrangeFox. Proves nothing about recovery functionality.** |
| OrangeFox-rendered screen | none yet | - | - |

Each mockup carries an amber strip under the screen: *"STATIC MOCKUP ... NOT rendered by OrangeFox"*. Rebuild with `python3 preview/build_mockups.py`.

### Style revision (2026-12-06, owner request)
Panels, buttons, dialogs, sliders and the outer frame use **cut (chamfered) corners** - top-left and bottom-right - instead of rounded corners, matching the owner's flashlight-app screenshot; checkboxes, toggles, tags and bars are square; the history panel carries a cyan label tab. Source: `preview/build_mockups.py` (CSS `clip-path`). Glow shadows were dropped because clipping removes them. This is still a static mockup, not an OrangeFox render, and every screen needs the owner's approval again.

### Screens for approval
| # | File | Notes |
|---|---|---|
| 1 | `01-home-dashboard.png` | Reference layout: header (XMR logo, title), 3x2 metric cards, battery graph, 3x2 actions, footer |
| 1b | `01b-home-honest-empty-states.png` | What the dashboard shows when real data is missing: `--%`, "Not Available", "No stored history ... live samples since boot" |
| 2 | `02-install.png` | storage tabs, file list, options, slide-to-install |
| 3 | `03-backup.png` | partition list taken from the device tree fstab (`backup=1`) |
| 4 | `04-wipe.png` | Factory Reset, Wipe Cache, Advanced Wipe, Format Data (standard functions only) |
| 5 | `05-wipe-confirmation-dialog.png` | red destructive dialog (Cancel / Continue) from the reference |
| 6 | `06-mount.png` | partitions + MTP |
| 7 | `07-files.png` | file manager |
| 8 | `08-settings.png` | brightness, time zone, language (English only), landscape locked (no switch), input-device status, About, Licenses & attribution |
| 9 | `09-adb-sideload.png` | sideload + ADB + terminal entry |
| 10 | `10-advanced.png` | advanced list (no Disks / partition tools) |
| 11 | `11-terminal-soft-keyboard.png` | English-only landscape soft keyboard |

### Fidelity notes / deviations from the reference (please decide)
* **Aspect ratio:** the reference image shows two tablets at about 1.1:1, not 1.6:1 (1280x800). The layout was kept (header, 3x2 cards, history graph, 3x2 actions, footer, red dialog) and re-proportioned to 1280x800; cards are wider/shorter. **Needs owner confirmation.**
* **Fonts:** the reference's display typeface is not identifiable and not installed here; mockups use *Jura* (OFL). The recovery needs a TTF it can load; final font is an open choice.
* **Logo:** the reference shows a stylised XMR mark; the supplied `XMR_Electronics_Orbital_Logo.png` ("XMR Electronics Ltd", orbit swoosh) is used as the brand mark (`assets/brand/xmr-logo.png`, alpha cropped). Confirm that is the intended mark.
* **Storage:** reference shows "/ 64 GB"; this device is 32 GB eMMC (README of the device tree). Mockup shows 32 GB. All numbers are samples.
* **Battery Usage History:** the reference shows a long history curve. Recovery has no persisted history; only live samples since boot can be real. Variant 1b shows the honest state. **Battery Health** stays "Not Available" unless a real sysfs value exists (unverified for this device).
* **Footer "MUX DARK":** kept from the reference (theme name).

## 2. Can the OrangeFox GUI be previewed on a host without flashing? (investigation)

Evidence will come from the audit run's `inspect/` artifact (graphics backends in `bootable/recovery/minuitwrp`, theme layout). Status:

| Option | Idea | Status |
|---|---|---|
| A. Host graphics backend | If the synced tree contains an SDL/host `graphics_*` backend for `minuitwrp`, build the recovery GUI for the host and render theme XML directly | **RULED OUT** - the synced tree has only overlay/drm/fbdev backends (CI run 47641014521); no host/SDL backend |
| B. qemu-user + framebuffer shim | Run the built `recovery` aarch64 binary under `qemu-aarch64` with a fake `/dev/fb0` and capture frames | **UNVERIFIED**, needs a built baseline image; likely fragile (needs `init`, properties, input) |
| C. qemu-system-aarch64 boot of the ramdisk | Boot the recovery ramdisk with a generic arm64 kernel + simple framebuffer | **UNVERIFIED**, high effort; the real msm8937 kernel will not boot in QEMU |
| D. Theme-XML interpreter | Small host renderer for the theme XML subset we use | Possible, but it would be our *own* interpretation, not OrangeFox's renderer - must never be called "the real UI" |
| E. Screenshots from a real device | Recovery can capture screenshots on-device | Needs hardware; **not available** |

None of A-D is established. Until one is, the only honest preview is the static mockups above, and the real UI is only seen after a baseline build is flashed by the owner.

## 3. What needs theme XML/assets vs C++ (planning map - UNVERIFIED until Phase E reads the synced GUI source)

| Change | Likely mechanism | Why |
|---|---|---|
| Colours, backgrounds, panel images, button styles, icons, logo, footer | theme XML + PNG assets | standard theme resources |
| Layout (cards, positions, 1280x800 geometry), dialog styling | theme XML | XML positions objects |
| User-facing strings (product name, "XMR Electronics Edition") | theme XML string resources | |
| English-only soft keyboard layout | theme XML keyboard definition (+ removal of extra languages) | upstream keyboards are XML-defined |
| Strict landscape lock | **BoardConfig/display config**: `TW_ROTATION`, touch swap/flip flags (they exist only in the non-OrangeFox branch of this tree) **plus** a landscape OrangeFox theme | OrangeFox has no `landscape_hdpi` per the device tree comment - **biggest open risk** |
| Translucent panels, minimal glow | alpha PNG assets (and alpha fills if the XML supports them) | verify support in the engine |
| CPU % / RAM % values and graphs | **C++** data provider reading `/proc/stat`, `/proc/meminfo` + a graph GUI object | no stock chart object known; UNVERIFIED |
| Battery health | only if a real sysfs node exists; else the "Not Available" text | never fabricated |
| USB mouse cursor / scroll | **C++ input/GUI**: verify existing pointer support in `minuitwrp`/`gui` first | kernel HID alone does not prove a cursor |
| USB keyboard keys (Esc/Tab/arrows/Shift) | **C++** input mapping + focus handling | verify existing support first |
| Licenses & attribution screen | XML page + text | legally required |

## 4. Reproducible preview workflow
1. `python3 preview/build_mockups.py` -> PNGs (static, labelled).
2. Owner reviews `preview/png/` (or `preview/index.html`), listing approvals/changes **per screen**.
3. After the baseline build succeeds, a *real* OrangeFox screenshot set can only come from option A/B/C above if proven feasible, otherwise from the owner's device after an approved flash.
4. Phase E starts only after the owner's per-screen approval **and** a validated baseline.
