# MUX Recovery — XMR Electronics

**MUX Recovery is a custom recovery for Android, based on TWRP and OrangeFox, for the Lenovo Tab M10 HD (TB-X505X).** It is a personal project by XMR Electronics and is not for sale. It builds on the TWRP and OrangeFox recovery code; it is not a new recovery engine.

The intended interface is a black-and-cyan MUX design with a landscape-first layout at the device's target display geometry. **Landscape operation is not yet implemented or hardware-verified.** The current device tree selects OrangeFox's existing portrait theme; a complete theme/layout and display-input audit is still required.

> **Current status (2026-12-06):** The unmodified OrangeFox baseline **compiles** in CI (recovery.img 39,417,856 bytes). Structural validation **passes** (`STRUCTURE OK`, run 47641934415) after the first validator was fixed. No MUX theme has been applied, no image has been flashed or booted, and nothing is hardware-verified.

Build success, structural validation, bootability and hardware testing are four separate levels; see [docs/02](docs/02-BASELINE-AUDIT.md).

## Project rules

- `main` is the sole active development branch. `phase-2-orangefox-baseline` is retained as historical provenance, not as an active development branch.
- The OrangeFox/AOSP source tree is synchronized at CI build time. The full upstream source tree is **not** vendored into this repository.
- Keep upstream source references and device-tree revisions pinned in build evidence. Review licensing and redistribution terms before copying device-tree files, kernel images, or proprietary blobs into this repository or publishing a build.
- Do not modify the recovery engine, flashing behavior, partition handling, kernel, or other recovery logic as part of the UI/theme phase.
- Do not flash images from CI. A successful compile and image-format check do not prove that the image boots or works on hardware.
- Anything not verified from source or hardware must be labelled **UNVERIFIED**.

## Repository layout

```
.github/workflows/orangefox-baseline.yml   MUX Recovery build workflow (source audit, build, validation, packaging)
docs/                                      source, device-tree and landscape audits, safety notes, UI plan and phase tracking
docs/archive/                              historical TWRP workflow draft (not runnable)
preview/                                   static HTML/PNG UI mockups and generator
assets/                                    reference artwork and MUX brand assets
installer/                                 experimental installer packaging (not used by baseline CI)
scripts/                                   source inspection, image validation and size reporting
theme/ overlay/ patches/                   reserved for the later MUX UI implementation
NOTICE.md                                  upstream attribution and outstanding license checks
```

## Build workflow

The workflow is **Actions → MUX Recovery build - TB-X505X**.

- Pull requests targeting `main` run the source-audit stage, so workflow/script changes are inspected before merge.
- After the PR is merged, the resulting push to `main` automatically runs the full MUX Recovery build.
- Unit tests for the validator run first; the build then validates `recovery.img`, calculates its SHA-256 checksum, creates a size report, and uploads the image plus logs, checksums and device-tree evidence as the `mux-recovery-build-X505X` artifact (30-day retention). The artifact is uploaded even when validation fails, and the validation report is added to the run summary. Concurrent duplicate builds are cancelled.
- To start a build manually, open **Actions → MUX Recovery build - TB-X505X → Run workflow** and choose `stage=build`. Choose `stage=audit` for source inspection only.
- Download: open the successful workflow run, scroll to **Artifacts**, and download `mux-recovery-build-X505X`. Extract it to get `MUX-Recovery-12.0_1-X505X.zip` (flashable installer containing `recovery.img`), `MUX-Recovery-12.0_1-X505X.img`, `SHA256SUMS.txt`, the size/validation reports and evidence logs. No OrangeFox-named files are included. Naming: [docs/08](docs/08-VERSIONING.md).
- Flow (OrangeFox-style): flash the `.img` with fastboot, then `adb sideload` the `.zip`. See [docs/03](docs/03-INSTALL-AND-MISC.md). Neither has been run on a device.
- Release publishing is optional and disabled by default.

The workflow currently defaults to OrangeFox manifest branch `12.1` and device-tree commit `8cc1244beb42c8f678e0232e759ca1d81ca252b0`. These are build inputs, not proof of device compatibility; the Actions artifact records the actual synchronized revisions.

Related docs: [device-tree audit](docs/05-DEVICE-TREE-AUDIT.md), [landscape UI proposal](docs/06-LANDSCAPE-UI-PROPOSAL.md) (proposal only, not implemented).

## UI and landscape plan

1. Complete a successful, reproducible MUX Recovery build.
2. Inspect the synchronized OrangeFox GUI/theme implementation and determine which layout resources can support landscape without changing recovery logic.
3. Build and review the MUX theme in static previews, then apply only supported theme/layout assets.
4. If landscape requires device display rotation or touch-coordinate configuration beyond theme resources, document the exact change and get approval before modifying it.
5. Keep dynamic metrics honest: show unavailable values rather than inventing CPU, RAM, battery-health, or graph data.
6. Validate image structure and size in CI. Hardware behavior remains unverified until the owner can test the tablet.

## Safety

- Nothing in CI flashes a device.
- Do not use `fastboot boot` on this device.
- Do not flash `misc_rebootrecovery.img`; see [docs/03-INSTALL-AND-MISC.md](docs/03-INSTALL-AND-MISC.md) for the existing analysis and cautions.
- The earlier “Disks” / partition-inspection concept is cancelled. Existing upstream wipe, format, mount, backup and restore behavior must remain unchanged.
- Never commit firmware backups, stock `misc`/`persist` dumps, private keys, or stock firmware packages.

## Licensing

Read [NOTICE.md](NOTICE.md) before redistributing anything. The project still needs to settle the license for original MUX files, record the corresponding Lenovo kernel source, and verify redistribution terms for proprietary stock-derived blobs. Do not assume that a public repository means every binary may be redistributed.
