#!/usr/bin/env bash
# Size report for a recovery image. Used by CI after every build.
#
# Usage: size-report.sh <recovery.img> [BoardConfig.mk] [out.md]
# Env:   UNPACK_BOOTIMG=/path/to/unpack_bootimg.py   (optional, enables compression + breakdown)
#        TARGET_BYTES=65000000                       (optimization target, default 65 MB decimal)
#
# Honest-reporting rules (from the project requirements):
#  * 65 MB is an optimization TARGET, not a verified partition limit.
#  * BOARD_RECOVERYIMAGE_PARTITION_SIZE in a device tree is a build-time declaration;
#    it is NOT proof of the real partition size. No device is available to read it,
#    so flashing compatibility stays unverified unless the owner supplies the value.
set -euo pipefail

IMG="${1:?usage: size-report.sh <recovery.img> [BoardConfig.mk] [out.md]}"
BOARDCONFIG="${2:-}"
OUT="${3:-size-report.md}"
TARGET_BYTES="${TARGET_BYTES:-65000000}"
VERIFIED_PART_BYTES="${VERIFIED_PART_BYTES:-}"   # set only from real device evidence

bytes=$(stat -c%s "$IMG")
mib=$(awk -v b="$bytes" 'BEGIN{printf "%.2f", b/1048576}')
mb=$(awk -v b="$bytes" 'BEGIN{printf "%.2f", b/1000000}')

# Print "<kB>\t<path-prefix>" (uncompressed) for a ramdisk, grouped to depth N.
# Uses the signature-based helpers of validate-image.py (never assumes a compression format).
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ramdisk_breakdown() {
  python3 -I - "$1" "${2:-3}" "$SCRIPT_DIR/validate-image.py" <<'PY'
import sys, collections, importlib.util
path, depth, vpath = sys.argv[1], int(sys.argv[2]), sys.argv[3]
spec = importlib.util.spec_from_file_location("v", vpath); v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
raw = open(path, 'rb').read()
kind = v.sniff(raw)
data = raw if kind == 'cpio-newc' else v.decompress(raw, kind)[0]
if data is None:
    print(f"0\t(ramdisk format {kind} could not be unpacked here)"); sys.exit(0)
ents, err = v.cpio_list(data)
sizes = collections.Counter()
for name, fsize, mode in ents:
    if name == 'TRAILER!!!': continue
    if (mode & 0o170000) == 0o100000:
        sizes['/'.join(name.strip('./').split('/')[:depth])] += fsize
for k, val in sizes.most_common(15):
    print(f"{val//1024}\t{k}")
PY
}

compression="unknown (UNPACK_BOOTIMG not available)"
breakdown=""
kernel_bytes=""; ramdisk_bytes=""
if [ -n "${UNPACK_BOOTIMG:-}" ] && [ -f "${UNPACK_BOOTIMG}" ]; then
  w="$(mktemp -d)"
  if python3 "$UNPACK_BOOTIMG" --boot_img "$IMG" --out "$w" > "$w/header.txt" 2>&1; then
    [ -f "$w/kernel" ]  && kernel_bytes=$(stat -c%s "$w/kernel")
    if [ -f "$w/ramdisk" ]; then
      ramdisk_bytes=$(stat -c%s "$w/ramdisk")
      compression="$(python3 -I -c "import sys,importlib.util as u;sp=u.spec_from_file_location('v',sys.argv[1]);m=u.module_from_spec(sp);sp.loader.exec_module(m);print(m.sniff(open(sys.argv[2],'rb').read(64)))" "$SCRIPT_DIR/validate-image.py" "$w/ramdisk") (by signature)"
      breakdown="$(ramdisk_breakdown "$w/ramdisk" 3 || true)"
    fi
  fi
fi

{
  echo "# Recovery image size report"
  echo
  echo "| Item | Value |"
  echo "|---|---|"
  echo "| Image | \`$(basename "$IMG")\` |"
  echo "| Size (bytes) | **$bytes** |"
  echo "| Size (MiB, 1048576) | **$mib** |"
  echo "| Size (MB, 1000000) | **$mb** |"
  echo "| Ramdisk compression | $compression |"
  [ -n "$kernel_bytes" ]  && echo "| Kernel (bytes, as stored in image) | $kernel_bytes |"
  [ -n "$ramdisk_bytes" ] && echo "| Ramdisk (bytes, as stored in image) | $ramdisk_bytes |"
  echo
  echo "## Optimization target (NOT a partition limit)"
  if [ "$bytes" -le "$TARGET_BYTES" ]; then
    echo "Image is within the ${TARGET_BYTES}-byte (65 MB decimal) target."
  else
    echo "Image is **over** the ${TARGET_BYTES}-byte (65 MB decimal) target by $((bytes - TARGET_BYTES)) bytes."
  fi
  echo "(65 MiB = 68157440 bytes; the project text says \"65 MB\" without a unit, so both are shown above.)"
  echo
  echo "## Partition capacity"
  if [ -n "$BOARDCONFIG" ] && [ -f "$BOARDCONFIG" ]; then
    decl=$(grep -E '^BOARD_RECOVERYIMAGE_PARTITION_SIZE' "$BOARDCONFIG" | head -1 | sed 's/.*:= *//' || true)
    if [ -n "$decl" ]; then
      declb=$(( decl ))
      echo "* Declared in device tree (\`BOARD_RECOVERYIMAGE_PARTITION_SIZE\`): $decl = $declb bytes ($(awk -v b="$declb" 'BEGIN{printf "%.2f", b/1048576}') MiB)."
      echo "* **This is a build-time declaration, not a verified device value.**"
      if [ "$bytes" -le "$declb" ]; then echo "* Image fits the *declared* size."; else echo "* Image does NOT fit the *declared* size."; fi
    fi
  fi
  if [ -n "$VERIFIED_PART_BYTES" ]; then
    echo "* Verified partition capacity (from device evidence): $VERIFIED_PART_BYTES bytes."
    if [ "$bytes" -le "$VERIFIED_PART_BYTES" ]; then echo "* Fits verified capacity."; else echo "* Does NOT fit verified capacity."; fi
  else
    echo "* Verified recovery partition capacity: **UNKNOWN** (no device available to read it). Flashing compatibility is **UNVERIFIED**."
  fi
  echo
  echo "## Largest ramdisk contributors (uncompressed kB)"
  if [ -n "$breakdown" ]; then echo '```'; echo "$breakdown"; echo '```'; else echo "Not available (ramdisk could not be unpacked)."; fi
} > "$OUT"

cat "$OUT"
