# 08 - Versioning and naming

## What the numbers on OrangeFox mean (from our CI logs)

- Our baseline built `OrangeFox-R12.0-Unofficial-X505X.zip`. **12.0 is not Android 12.0**: it is OrangeFox's own release series ("R12.0"). The Android base of the source is **12.1** (`twrp-12.1` manifest, `fox_12.1` branches). The two numbers are unrelated.
- "Unofficial" is the build type OrangeFox gives a build that is not an official maintainer release. The official release the owner quoted is "R12.0_1 Stable" (released 2026-11-07); the `_1` marks a revision of the R12.0 release.
- Our CI syncs the **head of the `fox_12.1` branches**, not a release tag: `bootable/recovery` was at `0a2a5b4` dated 2026-12-05 (about four weeks after the 2026-11-07 release). So our source is newer than R12.0_1 and is not guaranteed identical to it.

## Naming rule for MUX

- Files: `MUX-Recovery-12.0_1-X505X.zip` (flashable installer that contains `recovery.img`) and `MUX-Recovery-12.0_1-X505X.img`, plus `SHA256SUMS.txt`. No OrangeFox-named file is shipped.
- `12.0_1` is the owner's chosen MUX label and means "based on the OrangeFox R12.0_1 series". It is a label, not proof that the source commit equals the official R12.0_1 release.
- The exact commits used (manifest, `bootable/recovery`, `vendor/recovery`, device tree) are always recorded in the CI log, so the label can be checked.
- OrangeFox attribution and GPL notices stay (NOTICE.md, installer banner "Based on OrangeFox").

## Open item: pinning the source to the R12.0_1 release

Version evidence (how `FOX_VERSION`/`FOX_BUILD_TYPE` are set, tags, commits around 2026-11-07) is now printed by the CI audit (`version-evidence.txt`). Pinning the sync to the release commits is a separate change that needs that evidence and the owner's go-ahead, because it changes what source is built. Until then the label is the owner's, not a verified match.
