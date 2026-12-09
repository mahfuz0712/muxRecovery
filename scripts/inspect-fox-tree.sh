#!/usr/bin/env bash
# Read-only inspection of a synced OrangeFox tree. Writes plain-text evidence files to <out_dir>.
# Usage: inspect-fox-tree.sh <fox_root> <out_dir> [device_path]
# Nothing here modifies the tree. Every statement in docs/02 about the upstream GUI comes from this output.
set -uo pipefail
ROOT="${1:?fox_root}"; OUT="${2:?out_dir}"; DEV="${3:-device/lenovo/X505X}"
mkdir -p "$OUT"; cd "$ROOT" || exit 1

{ echo "# Repository commits (exact)"; echo
  for p in bootable/recovery vendor/recovery "$DEV" device/qcom/common device/qcom/twrp-common; do
    if [ -d "$p/.git" ] || git -C "$p" rev-parse >/dev/null 2>&1; then
      printf '%-28s %s  branch=%s  %s\n' "$p" "$(git -C "$p" rev-parse HEAD)" \
        "$(git -C "$p" rev-parse --abbrev-ref HEAD 2>/dev/null)" "$(git -C "$p" log -1 --format='%cs %s' 2>/dev/null)"
    else printf '%-28s MISSING\n' "$p"; fi
  done; } > "$OUT/commits.txt"

{ echo "# GUI theme directories"; ls -la bootable/recovery/gui/theme 2>&1
  echo; echo "# directories matching landscape/portrait"
  find bootable/recovery -maxdepth 6 -type d \( -iname '*landscape*' -o -iname '*portrait*' \) 2>/dev/null | sort
  echo; echo "# theme file count / size"; du -sh bootable/recovery/gui/theme 2>&1
  echo; echo "# XML files in theme tree (first 200)"; find bootable/recovery/gui/theme -name '*.xml' 2>/dev/null | sort | head -200
} > "$OUT/theme-layout.txt"

{ echo "# TW_THEME handling"; grep -rn "TW_THEME" bootable/recovery vendor/recovery build/make 2>/dev/null | head -60
  echo; echo "# Rotation handling (TW_ROTATION / RECOVERY_TOUCHSCREEN_*)"
  grep -rnE "TW_ROTATION|ROTATION_|RECOVERY_TOUCHSCREEN_(SWAP_XY|FLIP_X|FLIP_Y)|TW_SCREEN_ROTATION" bootable/recovery 2>/dev/null | head -80
  echo; echo "# 'landscape' mentions in recovery build files and GUI sources"
  grep -rniE "landscape" bootable/recovery --include='*.mk' --include='*.cpp' --include='*.hpp' --include='*.h' --include='*.xml' 2>/dev/null | head -80
} > "$OUT/theme-and-rotation.txt"

{ echo "# Pointer / mouse / keyboard support in GUI + input code"
  grep -rniE "mousecursor|EV_REL|REL_X|REL_WHEEL|BTN_LEFT|TW_USE_MOUSE|mouse" bootable/recovery/gui bootable/recovery/minuitwrp 2>/dev/null | head -150
  echo; echo "# on-screen keyboard objects"; grep -rniE "<keyboard|keyboard" bootable/recovery/gui/theme --include='*.xml' -l 2>/dev/null | head -30
  echo; echo "# keyboard source files"; find bootable/recovery/gui -iname '*keyboard*' 2>/dev/null
} > "$OUT/input-support.txt"

{ echo "# orangefox_build_vars.txt (upstream, verbatim)"; cat vendor/recovery/orangefox_build_vars.txt 2>&1
} > "$OUT/orangefox_build_vars.txt"

{ echo "# Product / lunch wiring"; ls -la "$DEV" 2>&1
  echo; grep -n "PRODUCT_NAME\|PRODUCT_DEVICE\|inherit-product" "$DEV"/*.mk 2>/dev/null
  echo; echo "# fox-related make files"; ls vendor/recovery 2>&1 | head -50; ls bootable/recovery/*.mk 2>&1
  echo; echo "# dependencies declared by device tree"; cat "$DEV/twrp.dependencies" 2>&1
} > "$OUT/product-wiring.txt"

{ echo "# Brand strings that reach the user (candidates for MUX rebranding)"
  grep -rnoiE "orangefox|orange fox|fox logo|twrp|teamwin" bootable/recovery/gui/theme --include='*.xml' 2>/dev/null | sort | uniq -c | sort -rn | head -60
  echo; echo "# logo / splash image assets"; find bootable/recovery/gui/theme -iname '*logo*' -o -iname '*splash*' 2>/dev/null | head -40
} > "$OUT/branding-surface.txt"

{ echo "# Disk used by synced tree"; du -sh . 2>/dev/null; echo; df -h / | tail -2; } > "$OUT/tree-size.txt"
echo "inspection written to $OUT"

# ---- landscape / theme-system research evidence (read-only) ----
{ echo "# OF_LANDSCAPE_MODE and related switches (with context)"
  grep -rn -B2 -A6 "OF_LANDSCAPE_MODE" bootable/recovery vendor/recovery "$DEV" build 2>/dev/null | head -160
  echo; echo "# bootable/recovery/orangefox_soong.mk (first 140 lines)"; sed -n 1,140p bootable/recovery/orangefox_soong.mk 2>&1
  echo; echo "# minuitwrp/graphics.cpp 340-410"; sed -n 340,410p bootable/recovery/minuitwrp/graphics.cpp 2>&1
  echo; echo "# gui/libguitwrp_defaults.go 150-235 (theme selection)"; sed -n 150,235p bootable/recovery/gui/libguitwrp_defaults.go 2>&1
  echo; echo "# build vars mentioning screen/rotation/theme/landscape in orangefox_build_vars.txt"
  grep -niE "screen|rotat|theme|landscape|portrait|density|dpi|height|width" vendor/recovery/orangefox_build_vars.txt 2>&1 | head -60
  echo; echo "# all OF_* / FOX_* screen-ish variables read by the build (names only)"
  grep -rhoE "\b(OF|FOX)_[A-Z_]*(SCREEN|ROTAT|LANDSCAPE|PORTRAIT|DPI|THEME|STATUS|NAVBAR|CUTOUT|HEIGHT|WIDTH)[A-Z_]*" bootable/recovery vendor/recovery 2>/dev/null | sort | uniq -c | sort -rn | head -60
  echo; echo "# theme dir"; ls bootable/recovery/gui/theme/portrait_hdpi bootable/recovery/gui/theme/portrait_hdpi/resources 2>&1 | head -40
  echo; echo "# portrait_hdpi/resources/vars.xml (first 60 lines)"; sed -n 1,60p bootable/recovery/gui/theme/portrait_hdpi/resources/vars.xml 2>&1
  echo; echo "# portrait_hdpi/ui.xml (first 40 lines)"; sed -n 1,40p bootable/recovery/gui/theme/portrait_hdpi/ui.xml 2>&1
  echo; echo "# portrait_hdpi/pages/main.xml (first 80 lines)"; sed -n 1,80p bootable/recovery/gui/theme/portrait_hdpi/pages/main.xml 2>&1
  echo; echo "# gui <resolution>/<placement>/<keyboard> usage in theme (count + first hits)"
  grep -rnoE "<(resolution|keyboard|mousecursor|slider|console|terminal|progressbar)[^>]*>" bootable/recovery/gui/theme/portrait_hdpi 2>/dev/null | head -30
  echo; echo "# hardware keyboard handling (hardwarekeyboard.cpp head) and key mapping"; sed -n 1,60p bootable/recovery/gui/hardwarekeyboard.cpp 2>&1
  echo; echo "# fonts shipped in theme (names/sizes)"; find bootable/recovery/gui/theme -iname '*.ttf' -o -iname '*.otf' | xargs -r ls -l 2>/dev/null | head -20
} > "$OUT/landscape-research.txt" 2>&1

# ---- full portrait_hdpi theme dump (read-only evidence for the MUX landscape theme) ----
# Printed to the job log by the workflow because Actions artifacts are not always retrievable by tooling.
T=bootable/recovery/gui/theme
{ echo "# theme directory tree (type, bytes, path)"
  (cd "$T" && find . -type f -printf '%s\t%p\n' | sort -k2 | awk -F'\t' '{printf "%8d  %s\n",$1,$2}') 2>&1 | head -1500
  echo; echo "# image dimensions (png) in portrait_hdpi and common"
  (cd "$T" && find portrait_hdpi common -name '*.png' | sort | while read -r f; do printf '%s\t' "$f"; file -b "$f" | sed -E 's/PNG image data, //; s/, (8|16)-bit.*//'; done) 2>&1 | head -800
  echo; echo "# portrait_hdpi XML files (full)"
  (cd "$T" && find portrait_hdpi -name '*.xml' | sort | while read -r f; do echo; echo "=== FILE $f ($(wc -l < "$f") lines) ==="; cat "$f"; done) 2>&1
  echo; echo "# gui theme-related C++ headers (object tag/attribute parsing lives in the .cpp files; headers listed for orientation)"
  ls -l bootable/recovery/gui/*.cpp bootable/recovery/gui/*.hpp 2>&1 | awk '{print $5"\t"$9}'
} > "$OUT/theme-dump.txt" 2>&1

# ---- installer / zip packaging evidence (what the OrangeFox ZIP does after a fastboot flash) ----
{ echo "# vendor/recovery installer tree"
  find vendor/recovery/installer -type f -printf '%s\t%p\n' 2>/dev/null | sort -k2 | head -80
  for f in vendor/recovery/installer/META-INF/com/google/android/update-binary vendor/recovery/installer/META-INF/com/google/android/updater-script vendor/recovery/installer/INSTALL.txt; do
    echo; echo "=== FILE $f ($(wc -l < "$f" 2>/dev/null) lines) ==="; cat "$f" 2>&1
  done
  echo; echo "# user-visible OrangeFox/Fox/TWRP strings in gui and strings resources (counts per file)"
  grep -rciE "orangefox|orange fox|twrp|teamwin" bootable/recovery/gui/theme/portrait_hdpi bootable/recovery/gui/theme/common 2>/dev/null | grep -v ':0$' | sort -t: -k2 -nr | head -40
} > "$OUT/installer-evidence.txt" 2>&1

# ---- how the OrangeFox version/label ("R12.0", "Unofficial", "_1") is derived, and release-window history ----
{ echo "# FOX_VERSION / FOX_BUILD_TYPE / FOX_VARIANT definitions in vendor/recovery"
  grep -rnE "FOX_VERSION|FOX_BUILD_TYPE|FOX_VARIANT|FOX_BASE_VERSION|Unofficial" vendor/recovery --include=*.sh --include=*.mk --include=*.bp --include=*.go --include=*.txt 2>/dev/null | cut -c1-200 | head -80
  for r in bootable/recovery vendor/recovery; do
    echo; echo "# $r: shallow? $(git -C "$r" rev-parse --is-shallow-repository 2>&1)   HEAD: $(git -C "$r" log -1 --format='%h %ad %s' --date=short 2>&1)"
    echo "## tags (last 15, by date)"; git -C "$r" tag --sort=-creatordate 2>&1 | head -15
    echo "## commits 2026-10-25..2026-11-15 (owner quoted official R12.0_1 release on 2026-11-07)"
    git -C "$r" log --since=2026-10-25 --until=2026-11-15 --format='%h %ad %s' --date=short 2>&1 | head -40
  done
} > "$OUT/version-evidence.txt" 2>&1

# ---- engine-provided theme variables and theme-loading rules (stage 3: reflow needs these facts) ----
{ echo "# where the engine sets screen_original_h / status_h / center_y / status_info_y / cutout (gui C++)"
  grep -rnE "screen_original_h|\"status_h\"|status_h|center_y|status_info_y|cutout|screen_h|SCREEN_H|\"screen_w\"|navbar_h" bootable/recovery/gui bootable/recovery/data.cpp bootable/recovery/twrp.cpp --include=*.cpp --include=*.hpp --include=*.h --include=*.go 2>/dev/null | cut -c1-220 | head -120
  echo; echo "# <xml name=... default=...> include handling (OrangeFox extension) and sed-based theme switching"
  grep -rnE "\"default\"|first_attribute\(\"default\"\)|fox_theme_path|fox_navbar_path|SCREEN_H" bootable/recovery/gui bootable/recovery/data.cpp --include=*.cpp 2>/dev/null | cut -c1-220 | head -60
  echo; echo "# how the gui theme is copied/selected at build (sed on #SCREEN_H# etc.)"
  grep -rnE "SCREEN_H|sed -i|navbar\.xml|themes/sed" vendor/recovery/*.sh vendor/recovery/*.mk bootable/recovery/gui/*.go bootable/recovery/gui/Android.* 2>/dev/null | cut -c1-220 | head -60
} > "$OUT/engine-theme-vars.txt" 2>&1
