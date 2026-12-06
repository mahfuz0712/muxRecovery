# 03 - Installation, `misc_rebootrecovery.img` and installer ZIP

Status legend: **VERIFIED** (read from a file/page/measurement in this session) · **INFERRED** (follows from verified facts, untested) · **UNVERIFIED** (needs a device or the maintainer).
Nothing in this document has been run on a TB-X505X. No flashing is performed by CI or by Claude.

## 1. What `misc_rebootrecovery.img` actually is

Analysed with `scripts/analyze-misc.py` (output saved in `docs/misc-analysis-output.txt`). File: 1,048,576 B (1.000 MiB), sha256 `3688feb47a255423b6d7e334a590c08f86d3ffc259e3ca4e3f854b4cbd6faa8e`.

| Finding | Status |
|---|---|
| Offset 0 holds `boot-recovery\0` in the `command` field of AOSP `struct bootloader_message`; `status`, `recovery`, `stage`, `reserved` are all zero | VERIFIED (measured) |
| Everything else in the 1 MiB is zero **except 10 bytes** inside the AOSP "system space" (0x8000-0xFFFF): `01 0c 11 b5 6a` at 0x8080 and `01 72 6f 6d 73` (`\x01roms`) at 0x80C0 | VERIFIED (measured) |
| AOSP misc layout: 0-2K bootloader_message, 2K-16K vendor bootloader space, 16K-32K wipe_package, 32K-64K system space | VERIFIED (AOSP `bootloader_message.h`, android16-release) |
| The meaning of those 10 bytes is **not defined by AOSP** and is not documented by the maintainer | UNVERIFIED - do not guess |
| It contains **no recovery code and no reference to any particular recovery image** | VERIFIED |
| Purpose: an ordinary `boot-recovery` BCB, so the bootloader boots the *recovery partition* after a plain `fastboot reboot` instead of booting Android (maintainer page: "lets the tablet reboot into recovery") | VERIFIED (twrp.me + orangefox.download text); that the bootloader honours it is INFERRED |

Why this matters for this device (VERIFIED from the maintainer's pages and the X505F XDA thread): `fastboot boot` must not be used; and if the tablet boots Android once after the recovery partition is flashed, stock Android can **overwrite the custom recovery with stock recovery**. A BCB that forces the first boot into recovery avoids that first Android boot.

### Compatibility with a MUX image
Because the BCB only says "boot the recovery partition", it is independent of which recovery image is in that partition. **INFERRED compatible with a MUX (OrangeFox-based) image** - same bootloader path, same partition. Not tested.

### Risks that remain, and are the reason the answer is "not yet recommended"
1. Flashing writes the **whole 1 MiB** over `misc`, replacing whatever stock `misc` holds, including the 10 unexplained bytes above if the stock device has its own values there. UNVERIFIED whether anything depends on them.
2. The real size of the `misc` partition is unknown (no device). If it is smaller than 1 MiB `fastboot flash` fails safely; if larger, only the first 1 MiB is replaced. UNVERIFIED.
3. The device tree sets `TW_IGNORE_MISC_WIPE_DATA := true` and lists `/misc` as `backup=1`. Whether MUX/OrangeFox clears the BCB command on start (so you would have to re-flash the misc image each time you want to enter recovery from fastboot) is **UNVERIFIED**; the maintainer page's second method, "reboot to recovery from Android", suggests the BCB is a first-install convenience. INFERRED, not tested.

### Recommendation (until the owner confirms with the maintainer)
**Do not flash `misc_rebootrecovery.img` yet.** First: (a) take a backup of the stock `misc` partition from an existing working recovery/rooted shell (`dd if=/dev/block/bootdevice/by-name/misc of=misc-stock.img`) and keep it **off** the public repo; (b) ask TheGamerKing what the bytes at 0x8080/0x80C0 are and whether the image must be re-flashed; (c) only then use it, once, per the sequence in section 3. The image itself is a third-party maintainer file; it is **not** committed to this repo (re-distribution terms unknown).

## 2. Is a MUX installer ZIP required?

| Install path | Needs ZIP? |
|---|---|
| First install from fastboot (the maintainer's documented path) | **No.** `fastboot flash recovery recovery.img` only. |
| Updating MUX from inside MUX | **Optional but recommended.** A MUX ZIP gives device check, checksum check and a **real-capacity** size check before writing. |
| Original OrangeFox ZIP over MUX | **Never.** It would install OrangeFox-branded recovery and replace MUX. |

So: recovery image only is sufficient for the first install; a MUX-specific installer ZIP is provided for updates. The orangefox.download page for this device mentions no installer ZIP (VERIFIED) - its "extract recovery.img from the ZIP" step only means the release archive contains the image.

### MUX zip built by CI (`scripts/make-mux-zip.sh`) - the OrangeFox-style flow requested by the owner

Owner's intended flow, same as OrangeFox: **(1)** `fastboot flash recovery <image>`, **(2)** boot into the recovery, **(3)** `adb sideload MUX-Recovery-X505X-<date>-<sha>.zip` to finish the install.

What the upstream installer does (VERIFIED from its source, printed by CI run 47671077380): checks the device codename, checks the zip's image fits the recovery partition, flashes `recovery.img` to the recovery partition (`flash_image`, else `dd`), renames the stock `install-recovery.sh` / `recovery-from-boot.p` style files so Android cannot overwrite the recovery on boot, resets old settings, and copies the extras to the internal SD (`Fox/`, including Magisk, uninstall.zip and AromaFM). A/B and vendor_boot branches exist in the script but are not used by this non-A/B device.

The CI zip is that same installer with **only the user-visible messages rewritten** to "MUX Recovery" (attribution "Based on OrangeFox (GPL-3.0)" kept) and the MUX `recovery.img` inside; the script fails if anything but message lines changed. The zip is re-signed with upstream's `sign_zip.sh` when it runs in CI (the report states whether signing worked). **Owner decision (2026-12-06): no Magisk, no Magisk uninstaller and no AromaFM in the MUX zip or image distribution.** The script strips `sdcard/Fox/FoxFiles/*` from the upstream zip. Users who want Magisk download it from the official Magisk GitHub releases and sideload/flash it with MUX. Note: the recovery image itself still contains `magiskboot` (about 1.2 MB, used by upstream features and the A/B installer path); removing it is an engine/build-variable change that is not made yet.

**UNVERIFIED on hardware**: neither the fastboot step nor the sideload step has been run on a TB-X505X. The two zips differ: the CI zip follows the OrangeFox flow; `installer/` (below) is a stricter, smaller alternative that also verifies SHA-256 and the real partition size.

### MUX installer ZIP (`installer/`, `scripts/make-installer-zip.py`)
* Flashes `recovery.img` to `/dev/block/bootdevice/by-name/recovery` **only**; never touches boot, misc, aboot, partition tables or data; never reboots by itself.
* Aborts before writing if: device is not X505X/TB-X505X, image is not an Android boot image, SHA-256 does not match `sha256sum.txt`, or the image is larger than the **real partition size read from the running device**. After writing it reads the partition back and compares SHA-256.
* Tested **on a host only** (file standing in for the partition): success path, too-small partition and corrupted-zip cases behave as described (partition untouched on both failures). **Not tested on the tablet - UNVERIFIED.** `getprop`, `blockdev` and `unzip` availability inside MUX Recovery is also unverified.
* Build: `python3 scripts/make-installer-zip.py out/recovery.img MUX-Recovery-X505X-<date>.zip`

## 3. Installation and reboot sequence (draft - UNVERIFIED on hardware)

**Prerequisite (maintainer notes, VERIFIED):** bootloader already unlocked (unlocking wipes the tablet); if stock ROM is installed, the maintainer's stock-ROM rooting guide may be needed or stock can replace the recovery.

1. Boot the tablet to fastboot (bootloader).
2. `fastboot flash recovery recovery.img`   (the MUX image; verify its SHA-256 first)
3. `fastboot flash misc misc_rebootrecovery.img`   *(only after the checks in section 1 and the owner's go-ahead)*
4. `fastboot reboot`   - the tablet should start in recovery.
5. **Never** use `fastboot boot` on this device. **Do not** let it boot Android before the first recovery start unless the stock-ROM guide has been followed.
6. Later entry: from Android use "Reboot to recovery"; the XDA thread also documents Vol Up + Vol Down + Power for TB-X505F (INFERRED same for X505X). Update MUX from within MUX using the MUX installer ZIP, never the original OrangeFox ZIP.
