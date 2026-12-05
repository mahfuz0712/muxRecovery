# MUX Recovery - by XMR Electronics

Custom recovery for the **Lenovo Tab M10 HD (TB-X505X)**. Black / cyan, landscape-only, 1280x800.

> **Project state: Phase 1 (audit + skeleton).** Nothing here has been built or flashed.
> No build has completed, nothing has been tested on a device. See `docs/01-SOURCE-AUDIT.md`.

## Repository layout

```
.github/workflows/baseline-twrp.yml   draft CI: unmodified upstream baseline (never run yet)
docs/01-SOURCE-AUDIT.md               Phase 1 audit: findings, risks, decisions
docs/PHASES.md                        5-phase plan
scripts/size-report.sh                image size report run after every build
theme/  overlay/  patches/            MUX UI theme, file overlays, source patches (empty until Phase 2/3)
assets/reference/                     reference dashboard image and XMR logo
NOTICE.md                             upstream attribution (required, keep)
```

Generated builds, synced source (`twrp/`, `.repo/`), images and secrets are git-ignored.

## Safety rules for this project

* Nothing is flashed by CI or by Claude. Device testing is done by the owner.
* No partition inspection or modification features. The "Disks" idea was cancelled; nothing risky is added.
* Anything not verified is labeled UNVERIFIED. A build is "successful" only if the Actions run really passed.

## Next step

1. Merge the Phase 1 pull request.
2. GitHub -> Actions -> "Baseline build (TWRP 12.1, unmodified)" -> Run workflow. Send the log/summary
   if it fails; that run is the Phase 2 baseline.
