# 01 - Source Audit (Phase 1)

> **SUPERSEDED IN PART (2026-12-06).** This Phase-1 audit recommended TWRP as the base (section 2 recommendation and
> section 11). The owner has **confirmed the final decision: MUX Recovery is OrangeFox-based**, never TWRP-based. Those two
> passages are kept for the record only. Everything else here (device-tree facts, kernel config, storage, USB/HID audit,
> size facts) remains valid input. See `docs/02-ORANGEFOX-AUDIT.md` for the current architecture and `docs/03-INSTALL-AND-MISC.md`.
> Also corrected since: the "TWRP vs OrangeFox" device tree is the same tree for both; `TW_ROTATION` landscape applies to the
> non-OrangeFox branch of `BoardConfig.mk` only (section 2 is accurate on that point and is the main OrangeFox risk).


Status legend used everywhere in this repo:
**CONFIRMED** = read from actual files. **INFERRED** = follows from confirmed facts but not tested.
**UNVERIFIED** = not established; needs a source or a device.

## 1. What was actually inspected

| Source | How | Result |
|---|---|---|
| `TheGamerKing561/recovery_device_lenovo_X505X-12.1-new` (branch `android-12.1`) | uploaded zip, every file read | CONFIRMED |
| `TeamWin/android_device_lenovo_X505X` (branch `android-12.1`) | uploaded zip | CONFIRMED - **byte-identical** to the above (`diff -r` empty) |
| Prebuilt kernel `prebuilt/Image.gz-dtb` | decompressed; embedded `.config` extracted | CONFIRMED |
| twrp.me X505X page | fetched | CONFIRMED (maintainer, install notes, changelog) |
| `mahfuz0712/Keyboard` README | fetched | CONFIRMED (source files not read yet) |
| OrangeFox wiki, orangefox.download page, TheGamerKing `OrangeFox-Action-Builder`, `SystemKitchen` | blocked / not provided | **NOT INSPECTED** |

The zips carry no `.git` directory, so **commit history was not inspected**.

## 2. Key finding: the tree is TWRP-first, and its OrangeFox path is portrait

`BoardConfig.mk` (CONFIRMED):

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

`vendorsetup.sh` sets `BUILDING_ORANGEFOX=true` when `bootable/recovery/orangefox.mk` exists, with the
comment that OrangeFox has no `landscape_hdpi` theme.

Consequences:

* **TWRP path**: display rotation (`TW_ROTATION := 90`) and touch swap/flip are applied in the build
  configuration, i.e. landscape is enforced at the recovery/display level, as the requirements demand.
* **OrangeFox path**: no rotation, no touch swap, portrait theme. A MUX landscape UI on OrangeFox would
  mean building a complete landscape theme for OrangeFox's GUI *and* re-validating rotation/touch, with
  no existing upstream landscape theme to start from.

The official twrp.me page lists this device as **TWRP, "Current", maintainer TheGamerKing**, and the
changelog shows the OrangeFox bits (`FOX_TARGET_DEVICES`, `OF_ALLOW_DISABLE_NAVBAR`) were *added to a
TWRP tree*.

### Version check requested in the brief

* `android-12.1` is the **TWRP** branch name of this tree. It does **not** prove an OrangeFox R12.1
  release exists for this device. UNVERIFIED (the OrangeFox pages could not be read).
* The README build command is `lunch twrp_X505X-eng` + `mka recoveryimage` -> a **TWRP** build that
  produces a separate `recovery.img` (CONFIRMED from README + `BoardConfig.mk`: recovery-as-recovery,
  no `BOARD_USES_RECOVERY_AS_BOOT`).
* There is no `fox_X505X.mk`. Product makefile is `twrp_X505X.mk`. An OrangeFox build would need a
  `fox_` product wrapper that this tree does not ship. UNVERIFIED how upstream OrangeFox handles it.
* `vendorsetup.sh` sets `FOX_VANILLA_BUILD=1`, `OF_DEFAULT_KEYMASTER_VERSION=4.0`,
  `OF_ENABLE_FRP_ADDON=1`, `OF_FLASHLIGHT_ENABLE=0`; no `FOX_VARIANT`/`FOX_VERSION`.

**Recommendation:** use the minimal TWRP 12.1 source as the MUX base. See section 11 for the decision.

## 3. Device-specific dependency list (CONFIRMED from `twrp.dependencies` and tree contents)

| Dependency | Where | Notes |
|---|---|---|
| `android_device_qcom_common` @ `android-12.1` | `device/qcom/common` | remote `TeamWin` |
| `android_device_qcom_twrp-common` @ `android-12.1` | `device/qcom/twrp-common` | remote `TeamWin` (provides `qcom_decrypt`, `qcom_decrypt_fbe`) |
| Prebuilt kernel `prebuilt/Image.gz-dtb` (10,446,179 B) | in tree | Linux **4.9.205-perf+**, built by Longcheer/Lenovo (clang 8.0.12) 2022-10-18; arm64 |
| Prebuilt `prebuilt/dtb.img` (4,218,223 B) | in tree | **not referenced by any `.mk`/`.bp`** - unused; kernel already has DTBs appended (294,209 B) |
| Stock-derived blobs in `recovery/root` (13 MB uncompressed) | in tree | keymaster 3.0/4.0, gatekeeper, `qseecomd`, Qualcomm libs, ICU/xml2 |
| Minimal TWRP manifest `twrp-12.1` | `minimal-manifest-twrp/platform_manifest_twrp_aosp` | **UNVERIFIED** (not fetched here); used by the baseline workflow |

No separate kernel-source or vendor repository is declared. **GPL note:** the kernel is a prebuilt binary
whose source is not in this tree; Lenovo's kernel source is the corresponding source. MUX releases that
ship this kernel must point to it (see `NOTICE.md`).

## 4. Build configuration facts (CONFIRMED)

* SoC/platform: `msm8937` (SDM429), arm64 + armv7 2nd arch, A-only (no `_a/_b`).
* `BOARD_SUPPORTS_DYNAMIC_PARTITIONS := false` -> no logical/dynamic partitions in this tree.
* Boot device `androidboot.bootdevice=7824900.sdhci` (eMMC). SD slot `7864900.sdhci`. USB `78db000.usb`.
* Kernel cmdline includes `androidboot.selinux=permissive`, `androidboot.goodixtp=gtp`.
* Decryption: FBE v1 (`TW_INCLUDE_CRYPTO_FBE`, `BOARD_USES_QCOM_FBE_DECRYPTION`, `TW_USE_FSCRYPT_POLICY := 1`).
  Fake `PLATFORM_VERSION := 99.87.36` and 2099 patch levels are intentional upstream workarounds.
* `TW_INCLUDE_NTFS_3G`, `TW_EXTRA_LANGUAGES := true`, `TW_NO_SCREEN_BLANK`, `TW_HAS_EDL_MODE`,
  `TW_CUSTOM_BATTERY_PATH := /tmp/battery` (symlinks created in `init.recovery.qcom.rc`: capacity from `bms`, status from `battery`).
* Touch: Goodix GT9xx (kernel `CONFIG_TOUCHSCREEN_GT9XX=y`, cmdline flag above). Panel is natively
  portrait; landscape comes from `TW_ROTATION := 90` + touch swap/flip.

## 5. UI / theme files (what we know vs. what must be confirmed)

CONFIRMED in the device tree: only `TW_THEME` selects the theme (`landscape_hdpi` for TWRP).
UNVERIFIED until the TWRP 12.1 source is synced in Phase 2: the actual GUI resource files. Expected
locations under `bootable/recovery/gui/theme/` (theme directory for `landscape_hdpi`, shared XML under
`common/`, images, `fonts`, language strings). **Phase 2 must list the real files from the synced tree
before anything is modified.** MUX changes will go in `theme/` + `patches/` and be applied by the workflow.

Whether the dashboard metrics (CPU/RAM/storage/battery) can be drawn with existing GUI objects
(progress bars, text variables, `%tw_...%` data) or need a small C++ data provider is UNVERIFIED - to be
decided from the synced `gui/` and `variables.cpp`. Any C++ addition will be kept isolated.

## 6. Storage facts (from tree only)

CONFIRMED from `recovery.fstab` / `twrp.fstab`:

* Internal storage is **eMMC** (`7824900.sdhci`, expected `/dev/block/mmcblk0`), 32 GB per README.
* microSD: `7864900.sdhci` -> `/dev/block/mmcblk1p1`. USB OTG: `78db000.usb` -> `/dev/block/sda1`.
* Partition names referenced (by-name): `boot, recovery, system, vendor, userdata, cache, persist, modem,
  dsp, config, misc, aboot, modemst1, modemst2, fsc, fsg` and (commented out) `lenovocust, lenovoraw, splash`.
* Filesystems per fstab: system/vendor/userdata/cache/persist/dsp **ext4**, modem **vfat**, SD/USB **vfat/auto**.
* Kernel supports GPT (`CONFIG_EFI_PARTITION=y`) and MBR.

**UNVERIFIED:** actual partition table, sectors and real partition sizes. No device is available and the
project deliberately does **not** inspect or modify partitions (the earlier "Disks" idea was cancelled by
the owner as too risky). The recovery's existing mount/backup/wipe behavior comes from stock upstream code.

## 7. USB OTG / input audit of the prebuilt kernel (CONFIRMED config, behaviour UNTESTED)

| Item | Kernel config | Meaning |
|---|---|---|
| USB core | `CONFIG_USB=y` | present |
| Host controller | `CONFIG_USB_EHCI_HCD=y`, `USB_EHCI_HCD_PLATFORM=y`, `USB_EHCI_MSM=y`, `USB_EHCI_ROOT_HUB_TT=y` | EHCI host (USB 2.0) present; `msm_hsusb_host` string in kernel |
| OTG | `CONFIG_USB_MSM_OTG=y`, `USB_PHY=y`; `USB_OTG` unset; `MSM_HSUSB_PHY`, `USB_DWC3`, `USB_XHCI_HCD` unset | MSM OTG driver, no xHCI/DWC3 -> USB 2.0 only |
| HID | `CONFIG_HID=y`, `HID_GENERIC=y`, `USB_HID=y`, `USB_HIDDEV=y`, `UHID=y` | generic keyboards/mice via `usbhid` |
| Input | `CONFIG_INPUT_EVDEV=y`, `INPUT_KEYBOARD=y`, `INPUT_MOUSEDEV=y`; **`INPUT_MOUSE` unset** | see note |
| Mass storage | `CONFIG_USB_STORAGE=y`, `BLK_DEV_SD=y`, `SCSI=y` | USB flash / card readers |
| Quirk drivers | `HID_APPLE/MICROSOFT/MAGICMOUSE/ELECOM=y`; `HID_LOGITECH/CHERRY/CHICONY/A4TECH/LENOVO...` unset | standard devices use hid-generic; odd vendor keyboards/mice may misbehave |
| Filesystems | `EXT4, F2FS, VFAT, FAT, EXFAT, NTFS_FS` = y; **EROFS not present** | |
| Ramdisk decompression | `CONFIG_RD_GZIP=y` only (LZMA/XZ/LZ4/BZIP2 unset) | ramdisk must stay gzip |

Note: `INPUT_MOUSE` only governs legacy mouse drivers (PS/2 etc.); HID mice report through `hid-input`,
so a USB mouse should still appear as an input device. This is INFERRED, not tested.

Recovery-side points still to verify in Phase 2 (they are GUI/userspace, not kernel):
`TW_INPUT_BLACKLIST := "hbtp_vm"` exists; `ueventd.rc` gives `/dev/input/*` 0660 root:input. Whether TWRP's
GUI draws a **mouse cursor** (needs the pointer/`EV_REL` handling in `bootable/recovery/gui` / `minuitwrp`)
and keyboard navigation is UNVERIFIED and may need source changes. OTG power: the kernel has OTG vbus
regulator code (`vbus_otg` strings) but whether the board can source enough current is a hardware fact
UNVERIFIED. **No USB behaviour is claimed as working.**

## 8. Image size facts (65 MB target)

* `BOARD_RECOVERYIMAGE_PARTITION_SIZE := 0x04000000` = **67,108,864 B (64 MiB)** - *declared in the tree*,
  not verified. `BOARD_BOOTIMAGE_PARTITION_SIZE` is the same 64 MiB, which looks like a template value.
* "65 MB" is ambiguous: **65,000,000 B (decimal MB) < 64 MiB**, but **65 MiB = 68,157,440 B > 64 MiB**.
  The workflow reports both. Without the real partition size, fitting is UNVERIFIED.
* Fixed contributors: kernel 10,446,179 B (compressed, includes DTBs), `recovery/root` 13 MB uncompressed.
  The rest (TWRP binaries, fonts, themes, languages) appears at build time -> measured by
  `scripts/size-report.sh`; no final size is claimed yet.
* Kernel only supports a **gzip** ramdisk, so better ramdisk compression (LZMA/LZ4) is not an option
  without a kernel change - not planned.
* Cheap, safe size items found: `prebuilt/dtb.img` (4.2 MB) is unused by the image build.
  Others (unused languages via `TW_EXTRA_LANGUAGES`, fonts, unused binaries) are Phase 5.

## 9. GitHub Actions feasibility

* Baseline path (minimal TWRP 12.1): the minimal manifest is much smaller than full AOSP or the OrangeFox
  manifest. Exact download/disk/RAM/time numbers are **UNVERIFIED** here; the workflow prints `df`/`free`
  first and frees disk space by removing unused runner toolchains. Standard hosted runner is the first
  attempt; if it runs out of disk or time, options are a larger GitHub runner or a self-hosted runner.
* OrangeFox `fox_12.1` path: the brief says the OrangeFox docs describe a substantial disk requirement;
  the page could not be read, so **no figure is claimed**. Treated as unproven on a standard runner.
* `.github/workflows/baseline-twrp.yml` is a **draft that has never run**.

## 10. Risks / unresolved

1. OrangeFox vs TWRP base (section 11).
2. OrangeFox manifest branch/version unverified; orangefox.download page not read.
3. Minimal manifest URL/branch (`twrp-12.1`) not fetched in this session.
4. Real recovery partition capacity unknown (no device).
5. USB mouse cursor / keyboard navigation in the GUI unverified; OTG power limits unknown.
6. Kernel is prebuilt GPL binary without source in-tree.
7. Tree sets SELinux permissive (cmdline); keep unless a reason to change appears.
8. Landscape lock: TWRP path has it by config; any UI patch must keep `TW_ROTATION`/touch flags.
9. Wipe/format flows are upstream TWRP behavior and are only restyled (warning dialogs), never altered.

## 11. Decision needed from the owner

Base the MUX Recovery on **TWRP 12.1 (landscape_hdpi, rotation already configured)** instead of
OrangeFox? Recommended. With TWRP there is no OrangeFox branding to strip (only TWRP strings to rebrand)
and the verified landscape configuration is reused. OrangeFox is only viable if you accept building a
landscape theme from scratch and the OrangeFox source can be verified.
