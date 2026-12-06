# MUX Recovery - by XMR Electronics

**MUX Recovery = OrangeFox Recovery, rebranded and customized, for the Lenovo Tab M10 HD (TB-X505X).**
It is not a new recovery engine and it is **not TWRP-based**. Black / cyan, landscape-only, 1280x800.

> **Project state: Phase 2 - OrangeFox baseline + UI preview.** No MUX customization exists in the recovery yet.
> No build has been flashed or tested on a device. A compiled image is *not* proof of hardware compatibility.

## Repository layout

```
.github/workflows/orangefox-baseline.yml   audit (sync+inspect) and unmodified OrangeFox baseline build
docs/01-SOURCE-AUDIT.md                    Phase-1 audit (device tree / kernel / storage / USB facts) - partly superseded
docs/02-ORANGEFOX-AUDIT.md                 Phase-2 audit: failed-run root cause, OrangeFox source, compatibility findings
docs/03-INSTALL-AND-MISC.md                install sequence, misc_rebootrecovery.img analysis, installer ZIP decision
docs/04-UI-PREVIEW.md                      pre-flash UI preview workflow, XML-vs-C++ change map, approval rule
docs/PHASES.md                             phase plan
docs/archive/baseline-twrp.yml.txt         old TWRP draft workflow (never succeeded; kept for the audit trail, NOT runnable)
preview/                                   static mockups (HTML+PNG) of every screen + generator
installer/  scripts/make-installer-zip.py  MUX-specific installer ZIP (never the OrangeFox ZIP)
scripts/                                   size-report.sh, validate-image.py, inspect-fox-tree.sh, analyze-misc.py
assets/reference/  assets/brand/           owner's reference design and XMR logo
theme/  overlay/  patches/                 reserved for Phase E (MUX customization) - empty on purpose
NOTICE.md                                  upstream attribution (required, keep)
```

## Safety rules
* Nothing is flashed by CI or by Claude. Device testing is done by the owner.
* **Never `fastboot boot` on this device.** Do not flash `misc_rebootrecovery.img` before reading `docs/03`.
* No partition inspection/modification features (the "Disks" idea is cancelled). Standard Wipe / Format Data stay, with warnings.
* Anything not verified is labelled UNVERIFIED. A build is "successful" only if the Actions run really passed.
* Do not upload firmware backups, stock misc/persist dumps, keys or stock firmware to this public repo.

## Running the workflow
Actions -> "OrangeFox baseline (unmodified) - TB-X505X" -> Run workflow. `stage=audit` syncs and inspects only; `stage=build` does the full baseline build.
(The workflow currently also has a temporary `push` trigger for the Phase-2 branch; remove it after merging to `main`.)
