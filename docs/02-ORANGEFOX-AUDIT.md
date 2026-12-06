# 02 - OrangeFox compatibility audit

**Status: IN PROGRESS.** This document separates facts already established from the live CI inspection that is currently running. It must be updated from the audit artifact before Phase B is marked complete.

## 1. Selected source architecture

- Recovery base: official OrangeFox source synchronized with the OrangeFox sync script, manifest branch `12.1`.
- Device: Lenovo Tab M10 HD, codename `X505X`.
- Device tree: `TheGamerKing561/recovery_device_lenovo_X505X-12.1-new`, pinned in the workflow to `8cc1244beb42c8f678e0232e759ca1d81ca252b0`.
- Device-tree destination in the synced tree: `device/lenovo/X505X`.
- Build product selected by the device tree: `twrp_X505X-eng`. This is the device tree's internal product name; by itself it does not mean the synchronized recovery source is TWRP.
- The workflow syncs upstream source at build time. The full OrangeFox/AOSP source tree is intentionally not committed here.

## 2. Known device-tree and landscape constraint

The existing source audit records the device tree's conditional theme configuration:

```make
ifeq ($(BUILDING_ORANGEFOX),true)
TW_THEME := portrait_hdpi
else
TW_THEME := landscape_hdpi
TW_ROTATION := 90
RECOVERY_TOUCHSCREEN_SWAP_XY := true
RECOVERY_TOUCHSCREEN_FLIP_Y := true
endif
```

This means the known TWRP configuration has landscape rotation and touch transforms, while the OrangeFox path selects `portrait_hdpi` and does not apply those flags. The device-tree comment says OrangeFox has no `landscape_hdpi` theme.

**Decision:** do not change recovery engine or device configuration as a shortcut. First inspect the real OrangeFox GUI/theme implementation in the synchronized source. A complete MUX landscape theme may be possible through theme/layout assets, but a strict landscape lock and correct touch mapping may require a separately reviewed device-level configuration change. That part is not yet verified.

## 3. Workflow inputs and safeguards

The active workflow is `.github/workflows/orangefox-baseline.yml`.

- OrangeFox manifest branch defaults to `12.1`.
- Device-tree repository and full commit SHA are explicit workflow inputs.
- Device-tree dependencies are read from `twrp.dependencies`; already populated directories from the OrangeFox sync are retained instead of being overwritten.
- The workflow records the sync-script revision, environment-script revision, device-tree revision, and a pinned repo manifest in its CI output.
- Pull requests targeting `main` run `stage=audit` and synchronize/inspect source only.
- A push to `main` after merge defaults to `stage=build`: it builds the unmodified baseline, validates the image, records SHA-256 and size, and uploads `recovery.img` plus evidence as the `orangefox-build-X505X` artifact.
- Manual workflow dispatch can explicitly choose either `audit` or `build`.
- CI never flashes a device. A successful build is not proof of bootability.

The OrangeFox sync script and environment scripts are currently cloned from their upstream default branches; their actual revisions are recorded per run. A future reproducibility improvement is to pin those script revisions as explicit workflow inputs after the first successful audit identifies the intended revisions.

## 4. Dependency handling

The device tree declares dependencies in `twrp.dependencies`. The workflow checks each target path after OrangeFox sync and keeps a non-empty/synced directory rather than blindly cloning over it. Only missing dependencies are cloned at the declared revision.

This avoids overwriting projects already supplied by the selected OrangeFox manifest. The audit artifact must still be reviewed to confirm the resolved project revisions and paths.

## 5. GUI/theme inspection required before MUX implementation

The current CI audit is expected to report:

- synchronized manifest project revisions;
- actual recovery GUI and graphics backend source locations;
- theme directories, XML resources, fonts, icons and keyboard definitions;
- display rotation and touch-coordinate handling;
- USB HID, pointer and keyboard input handling;
- source tree size and key project commits.

No OrangeFox-rendered screenshot or hardware test has been produced yet. Static files in `preview/` remain design mockups only; see [04-UI-PREVIEW.md](04-UI-PREVIEW.md).

## 6. Build status

| Evidence | Status |
|---|---|
| OrangeFox baseline source selected | CONFIRMED |
| Device-tree commit pinned in workflow | CONFIRMED |
| Main-branch audit workflow activated | CONFIRMED |
| Current source audit run | IN PROGRESS; inspect Actions run and artifact |
| Successful unmodified OrangeFox image build | NOT YET CONFIRMED |
| Image validation and size report | PENDING successful build |
| Landscape OrangeFox theme rendered by the real GUI | NOT YET IMPLEMENTED |
| Boot and input behavior on TB-X505X | UNVERIFIED; no device test |

Do not mark Phases B-D complete until the corresponding CI evidence is reviewed. Do not start Phase E until the baseline build/validation gates and the owner's per-screen preview approval are satisfied.

## 7. Licensing and redistribution

See [NOTICE.md](../NOTICE.md). The device tree, OrangeFox/TWRP/AOSP source, kernel and stock-derived blobs have different license and redistribution conditions. Do not vendor or publish proprietary binaries until their redistribution rights are established. Preserve upstream license headers and provide corresponding source where required.
