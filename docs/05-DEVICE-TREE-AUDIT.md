# 05 - Device tree audit (commit 8cc1244)

Tree: `TheGamerKing561/recovery_device_lenovo_X505X-12.1-new` at `8cc1244beb42c8f678e0232e759ca1d81ca252b0` ("Add TW_NO_SCREEN_BLANK and TW_IGNORE_MISC_WIPE_DATA").
Read from a clone of that exact commit plus the CI audit log (PR #4 run 47641014521). Nothing here was tested on a device.

Legend: **VERIFIED** = read directly in the source/CI log. **ASSUMED** = reasonable inference, not proven. **HARDWARE-ONLY** = only a real TB-X505X can answer it.

## 1. What is verified (from source)

| Item | Finding |
|---|---|
| Product wiring | `twrp_X505X.mk` -> `PRODUCT_NAME := twrp_X505X`, device `X505X`; `lunch twrp_X505X-eng` resolved in CI. The `twrp_` prefix is the tree's naming, not proof the engine is TWRP. |
| Arch / platform | arm64 + arm (cortex-a53 2nd arch), `TARGET_BOARD_PLATFORM := msm8937`, Adreno 504 declared. |
| Kernel | Prebuilt `prebuilt/Image.gz-dtb` (10,446,179 bytes) + `prebuilt/dtb.img` (4,218,223 bytes) shipped in the tree. No kernel source is built. |
| Boot header | base 0x80000000, page size 2048, tags 0x100, ramdisk offset 0x01000000 -> boot header v0 style. |
| Cmdline | includes `androidboot.selinux=permissive`, `androidboot.bootdevice=7824900.sdhci`, `androidboot.goodixtp=gtp`, `buildvariant=user`. |
| Declared sizes | `BOARD_RECOVERYIMAGE_PARTITION_SIZE := 0x04000000` (64 MiB = 67,108,864 B); boot declared identically. |
| Theme | `BUILDING_ORANGEFOX=true` -> `TW_THEME := portrait_hdpi`; otherwise `landscape_hdpi`, `TW_ROTATION := 90`, `RECOVERY_TOUCHSCREEN_SWAP_XY/FLIP_Y := true`. |
| Crypto | FBE (`TW_INCLUDE_CRYPTO_FBE`, `BOARD_USES_QCOM_FBE_DECRYPTION`, `fileencryption=ice`), qseecomd/keymaster/gatekeeper blobs under `recovery/root`. |
| Other flags | `TW_NO_SCREEN_BLANK`, `TW_IGNORE_MISC_WIPE_DATA`, `TW_HAS_EDL_MODE`, `TW_INPUT_BLACKLIST="hbtp_vm"`, `TW_INCLUDE_NTFS_3G`, brightness path `/sys/class/leds/lcd-backlight/brightness` (max 255, default 200), custom battery path `/tmp/battery` (bms capacity + battery status symlinks). |
| Variant scope | `TARGET_OTA_ASSERT_DEVICE := X505X,TB-X505X,TB-X505F,TB-X505L`. |
| Dependencies | `twrp.dependencies`: `device/qcom/common` and `device/qcom/twrp-common`, android-12.1. |
| Partitions touched by fstabs | boot, recovery, system, vendor, modem, data, cache, persist, dsp, misc, aboot, config (frp), modemst1/2, fsc, fsg. SD card `/dev/block/mmcblk1p1`, OTG `/dev/block/sda1`. |

## 2. Variant mismatches (F / L / X)

1. The tree README says it is "based on the original X505F device tree" and its own assert list names **X505X, X505F and X505L**, but the product, folder and `TW_OVERRIDE_SYSTEM_PROPS` (`ro.product.name=X505X`) are X505X-only. The F (Wi-Fi) and L (LTE) variants are claimed by the assert but not otherwise distinguished. **ASSUMED** that one image suits all three; **no evidence** in the tree. Treat as X505X-only until a device of another variant is tested.
2. `androidboot.bootdevice=7824900.sdhci` in the cmdline versus SD-card fstab paths using `7864900.sdhci` and OTG `78db000.usb`. The two sdhci instances are different controllers (eMMC vs SD), so this is probably consistent, but the mapping is **ASSUMED**; confirm with `/sys/devices` on hardware.
3. README says Snapdragon 429 / SDM429; the tree uses `msm8937` (Snapdragon 430 family platform name). Naming difference only - **ASSUMED** harmless, kernel DT is authoritative.
4. README says "Android 8.0 -> 10" stock; the tree is built for 12.1 with spoofed `PLATFORM_VERSION 99.87.36` and security patch `2099-12-31`. This is a decryption workaround; its effect across stock firmware versions is **HARDWARE-ONLY**.

## 3. Assumed (not proven by anything we have)

- The recovery partition is large enough for the built image. 0x04000000 is a **declaration**, never read from a device. Baseline image is 39,417,856 bytes, comfortably under it, but the real partition size is **UNVERIFIED**.
- The prebuilt kernel boots with a recovery ramdisk on current stock bootloader/firmware.
- The `misc` partition mapping works with TWRP/OrangeFox `/misc` entries as written (see docs/03).
- Variant coverage (section 2).
- That `TW_IGNORE_MISC_WIPE_DATA` and `TW_NO_SCREEN_BLANK` behave as intended with OrangeFox's GUI (flags are TWRP-origin).
- That the prebuilt kernel/DTB corresponds to Lenovo's published GPL kernel source (not checked; see NOTICE.md).

## 4. Hardware-only questions

- Does the image boot at all, via the stock `recovery` partition path and via the `misc` BCB path?
- Real recovery partition size; bootloader image-size limits; whether AVB/verified-boot rejects the image.
- Panel native orientation, which rotation (90 or 270) is correct, and touch axis mapping (see docs/06).
- Goodix touch, USB OTG mouse/keyboard, hot-plug behaviour.
- FBE decryption on each stock firmware version; MTP; ADB; EDL mode entry.
- Battery and charging readouts through `/tmp/battery` symlinks.
- Backlight path writability.

## 5. Not read this phase

`prebuilt/*` were only sized, not inspected. `init.recovery.qcom.rc` was read (waits for `/dev/block/platform/soc/${ro.boot.bootdevice}`, symlinks to `bootdevice`, battery symlinks, hwservicemanager start gated on `vendor.sys.listeners.registered`); `init.recovery.usb.rc`, `ueventd.rc` and the vintf manifests were not analysed in depth. The `init.recovery.qcom_decrypt.rc` imported by the qcom rc comes from `device/qcom/twrp-common`, not from this tree.

## 6. Policy

No device-level display, touch, partition or kernel setting was changed in this phase. Any future change to the items above needs owner approval and a hardware test plan.
