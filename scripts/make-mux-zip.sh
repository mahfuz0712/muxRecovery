#!/usr/bin/env bash
# Build the MUX Recovery flashable ZIP from the OrangeFox ZIP produced by the same CI build.
#
# Usage: make-mux-zip.sh <OrangeFox-*.zip> <recovery.img> <out.zip> [report.md] [sign_zip.sh]
#
# What it does (and only this):
#   * keeps the upstream installer logic unchanged (it flashes recovery.img to the recovery
#     partition, disables stock-recovery overwrite scripts, installs the extras);
#   * replaces recovery.img with the image given on the command line;
#   * rewrites USER-VISIBLE messages (ui_print / abort lines) from "OrangeFox" to "MUX Recovery";
#   * removes the bundled Magisk / uninstall.zip / AromaFM extras (owner decision);
#   * keeps OrangeFox attribution (GPL-3.0-or-later notice + "Based on OrangeFox");
#   * drops the old signature files and re-signs when a signer is supplied.
# It never touches property names, paths, or any non-message code, and it FAILS if the diff of the
# installer touches anything other than message lines.
#
# Nothing here has been run on a device. The installer flow is upstream's; its behaviour on a
# TB-X505X is UNVERIFIED.
set -euo pipefail

OFZIP="${1:?usage: make-mux-zip.sh <OrangeFox.zip> <recovery.img> <out.zip> [report.md] [sign_zip.sh]}"
IMG="${2:?recovery.img}"
OUT="${3:?out.zip}"
REPORT="${4:-mux-zip-report.md}"
SIGNER="${5:-}"

OUT="$(cd "$(dirname "$OUT")" && pwd)/$(basename "$OUT")"
W="$(mktemp -d)"; trap 'rm -rf "$W"' EXIT
mkdir "$W/x"
unzip -q "$OFZIP" -d "$W/x"

UB="$W/x/META-INF/com/google/android/update-binary"
[ -f "$UB" ] || { echo "update-binary missing in $OFZIP" >&2; exit 1; }
[ -f "$W/x/recovery.img" ] || { echo "recovery.img missing in $OFZIP" >&2; exit 1; }
cp "$UB" "$W/update-binary.orig"

# 1. image
cp -f "$IMG" "$W/x/recovery.img"

# 1b. owner decision (2026-12-06): MUX does not bundle Magisk, its uninstaller or AromaFM.
#     Users download Magisk themselves and sideload it with MUX. The upstream installer only
#     deletes Fox/FoxFiles on the SD card and copies whatever is in sdcard/, so removing the
#     files needs no installer change.
removed="$(cd "$W/x" && find sdcard/Fox/FoxFiles -type f 2>/dev/null | sort | tr '\n' ' ')"
rm -rf "$W/x/sdcard/Fox/FoxFiles"
mkdir -p "$W/x/sdcard/Fox/FoxFiles"

# 2. installer messages
python3 -I - "$UB" <<'PY'
import re, sys
p = sys.argv[1]
src = open(p, encoding="utf-8", errors="surrogateescape").read().split("\n")
out = []
msg = re.compile(r'^\s*(ui_print|abort)\b|\|\|\s*abort\b')
for i, line in enumerate(src):
    if line.strip() == 'ui_print "*** |OrangeFox Recovery Project|  ***"':
        line = '\tui_print "*** |MUX Recovery - XMR Electronics| ***"'
    elif line.strip() == 'ui_print "***   |By The OrangeFox Team|     ***"':
        line = '\tui_print "***  |Based on OrangeFox (GPL-3.0)|  ***"'
    elif msg.search(line) and "OrangeFox" in line:
        line = line.replace("OrangeFox recovery", "MUX Recovery").replace("OrangeFox Recovery", "MUX Recovery").replace("OrangeFox", "MUX Recovery")
    out.append(line)
    if i == 0 and line.startswith("#!"):
        out.append("# MUX Recovery installer: derived from the OrangeFox installer (GPL-3.0-or-later).")
        out.append("# Only user-visible messages were changed; installer logic is upstream's.")
open(p, "w", encoding="utf-8", errors="surrogateescape").write("\n".join(out))
PY

# 3. safety check: only message lines (and the 2-line notice) may differ
diff "$W/update-binary.orig" "$UB" > "$W/installer.diff" || true
bad=$(grep -E '^[<>]' "$W/installer.diff" | grep -vE 'ui_print|abort|^> # MUX Recovery installer|^> # Only user-visible' || true)
if [ -n "$bad" ]; then echo "installer diff touches non-message lines:" >&2; echo "$bad" >&2; exit 1; fi
if command -v dash >/dev/null 2>&1; then dash -n "$UB" || { echo "update-binary fails sh -n" >&2; exit 1; }; fi
# the code that matters must be byte-identical: compare with message lines removed
norm() { grep -vE 'ui_print|abort|^# MUX Recovery installer|^# Only user-visible' "$1"; }
cmp -s <(norm "$W/update-binary.orig") <(norm "$UB") || { echo "non-message code changed" >&2; exit 1; }

# 4. package
rm -f "$W/x/META-INF/MANIFEST.MF" "$W/x/META-INF/CERT.SF" "$W/x/META-INF/CERT.RSA"
rm -f "$OUT"
( cd "$W/x" && zip -q -X -r9 "$OUT" META-INF recovery.img $(ls -A | grep -vE '^(META-INF|recovery\.img)$') )
signed="NO (unsigned; no signer supplied)"
if [ -n "$SIGNER" ] && [ -x "$SIGNER" ]; then
  "$SIGNER" -z "$OUT" >/dev/null 2>&1 || true
  if unzip -l "$OUT" | grep -q 'META-INF/CERT.RSA'; then signed="yes (via $(basename "$SIGNER"))"; else signed="signer ran but no CERT.RSA found: treat as UNSIGNED"; fi
fi
unzip -tq "$OUT" >/dev/null

# 5. report
img_sha=$(sha256sum "$IMG" | cut -d' ' -f1)
in_sha=$(unzip -p "$OUT" recovery.img | sha256sum | cut -d' ' -f1)
[ "$img_sha" = "$in_sha" ] || { echo "recovery.img inside the zip differs from the given image" >&2; exit 1; }
{
  echo "# MUX zip report"
  echo
  echo "| Item | Value |"; echo "|---|---|"
  echo "| Zip | \`$(basename "$OUT")\` ($(stat -c%s "$OUT") bytes) |"
  echo "| sha256 | \`$(sha256sum "$OUT" | cut -d' ' -f1)\` |"
  echo "| recovery.img inside | sha256 \`$in_sha\` (equals the validated image) |"
  echo "| Signed | $signed |"
  echo "| Source zip | \`$(basename "$OFZIP")\` (upstream installer + extras) |"
  echo "| Extras removed from zip | ${removed:-none found} |"
  echo "| Installer lines changed | $(grep -c '^>' "$W/installer.diff") (messages only; checked) |"
  echo
  echo "**UNVERIFIED on hardware.** Installer logic is upstream's; the flash flow has not been run on a TB-X505X."
  echo
  echo "## Zip contents"; echo '```'; unzip -l "$OUT"; echo '```'
  echo "## Installer diff (all changed lines)"; echo '```diff'; cat "$W/installer.diff"; echo '```'
} > "$REPORT"
echo "wrote $OUT and $REPORT"
