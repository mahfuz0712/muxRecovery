# Notice - upstream attribution

MUX Recovery by XMR Electronics is derived from third-party open-source work. Removing upstream names
from the user-facing UI does **not** remove these obligations. MUX Recovery must keep a "Licenses & attribution" screen listing them. Keep this file, the license headers in
source files, and publish all modified source.

| Component | Origin | License (as found in files) |
|---|---|---|
| Device tree `device/lenovo/X505X` | Yahoo-Mike (X505F bring-up), Tonyha7 (Android 12+ decryption), TheGamerKing / TheGamerKing561 (X505X + OrangeFox bring-up, maintenance); official copy at `TeamWin/android_device_lenovo_X505X` | Apache-2.0 headers on `*.mk`/`*.bp` |
| `vendorsetup.sh` | The OrangeFox Recovery Project (c) 2021-2026 | GPL-3.0-or-later (header in file): "Please maintain this if you use this script" |
| `init.recovery.qcom.rc`, `init.recovery.usb.rc` | The Linux Foundation (Qualcomm) | BSD-style, redistribution conditions in file headers |
| Recovery source: OrangeFox (`bootable/recovery`, `vendor/recovery`, fetched with the official sync script) | The OrangeFox Recovery Project (GitLab `OrangeFox/`), itself derived from TeamWin's TWRP and AOSP | GPL-3.0-or-later (OrangeFox files, per `vendorsetup.sh` header) plus Apache-2.0 / GPL components from TWRP and AOSP - verify per file in the synced tree; **MUX must publish its modified source** |
| MUX-specific files in this repo (`preview/`, `installer/`, `scripts/`, workflow) | XMR Electronics | licence not yet chosen (see open items) |
| Font `Jura` in `preview/fonts` (mockups only) | Daniel Johnson (Google Fonts) | SIL OFL 1.1, licence file included |
| Prebuilt kernel `Image.gz-dtb` | Lenovo / Longcheer, Linux 4.9.205 | GPL-2.0. Corresponding source must be made available when distributing builds; **source location still to be recorded** |
| Qualcomm/stock blobs in `recovery/root` | Lenovo/Qualcomm stock firmware | proprietary binaries; redistribution terms not established |

Open items before the first public release:
* choose and add the license for MUX's own original files (suggested: Apache-2.0, matching the tree);
* record the Lenovo kernel source location;
* record the license of every blob in `recovery/root/**/*.so`.
