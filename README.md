# Shared Android 17 AOSP multi-device snapshot

This is a cleaned, self-contained **AOSP manifest/project snapshot**, not the full AOSP checkout. It contains manifest files, two product snapshots, and source-only device-specific orange/LK patch kits. It does not contain the full AOSP source tree, sealed LK images, binary-derived evidence payloads, build outputs, stock backups, logs, caches, credentials, private dumps, or unrelated evidence.

## Provenance

- AOSP manifest upstream: `https://android.googlesource.com/platform/manifest`
- AOSP manifest tag: `android-17.0.0_r2`
- Tag commit: `8946a827cad2f74782fc4aa96ce9196e56a40d15`
- GitHub mirror: `aosp-mirror/platform_manifest`
- `aosp/` contains only files exported from that tag. The device snapshots are not upstream repo projects and no unverified repo-project overlay is invented here.
- `device/padpro/` and `device/lenovo/achilles6_row_wifi/` are separate product snapshots; source Git metadata is excluded.
- `orange/padpro/` and `orange/lenovo/` are separate LK kits. The Lenovo kit is the canonical workspace copy with explicit `mmcblk0p26`/`mmcblk0p27` references, not the older alias-based copy.

## Private device-specific LK input metadata

| Kit | Image size | Patched SHA-256 | State enum | Edit ranges |
|---|---:|---|---|---|
| Pad Pro MT6735 | 2097152 bytes | `c3e822f77326b75e38a203c12a5939303c76b6acf7147d65deee6010fa4167e3` | `0=green, 1=orange, 2=yellow, 3=red` | `[0x23AA,0x23AE)` and `[0x23FA,0x2400)` |
| Lenovo TB-X606F MT6765 | 1048576 bytes | `6f1de4be2541bbc7b9fa28262ae241c5c32af27e20a9d5d84e886523e70ba7a4` | `0=green, 1=yellow, 2=orange, 3=red` | `[0x408EA,0x408EE)` and `[0x4097A,0x40982)` |

The image metadata above describes private inputs only; the images themselves are not included in this source-only tree.

Do not mix images, enums, offsets, partition maps, or runbooks between devices.

## Retention and safety

The sealed patched images and all `orange/*/evidence/` payload files are excluded from this public source-only tree. Restore them only from the complete approved private export (commit `91becca69c0c9cc527c9a3800d529e7610454130`) when host-side review or reproduction is authorized. This does **not** authorize flashing, writing, rebooting, or contacting either device. No device operation was performed while preparing this export. The Lenovo runbook remains gated and is documentation only. The Pad Pro kit has no device-write runbook in this publication; none is inferred.

Stock LK images are required inputs for the analysis scripts but are deliberately not included. Supply one through `LK_STOCK` as a relative or user-chosen path. The analysis scripts require Python and Capstone where indicated; no dependency installation or build is performed by this export.

## Verification and layout

- `PUBLISH-ALLOWLIST.txt` is the explicit publication allowlist and exclusion record.
- `INVENTORY.tsv` records relative path, byte size, and SHA-256 for the source-only published payload.
- `SHA256SUMS.txt` covers the published payload, including `INVENTORY.tsv`, but excludes itself and the generated `VERIFICATION.txt` report to avoid a self-referential hash.
- Each orange kit has its own `SHA256SUMS.txt` covering that kit's published files except itself.
- `VERIFICATION.txt` records the actual local checks and their output. It is generated verification evidence, not a device test.
- From the repository root, run `sha256sum -c SHA256SUMS.txt`. Run `sha256sum -c SHA256SUMS.txt` separately in each orange kit directory for kit-local checks.
- The Lenovo file-backed dry run is `bash scripts/runbook_dryrun.sh` from `orange/lenovo/` with `LK_STOCK` set and the private patched image restored from the complete approved export. It simulates file writes only; F7 remains on-device observation.
- `.gitignore` excludes repository metadata, AOSP output/repo metadata, logs, caches, stock input directories, and Python scratch files. The sealed LK images and `orange/*/evidence/` payloads are not tracked in this source-only master.

Local Linux, U-Boot, bootshim, and kernel trees are outside this export and were not migrated or deleted. No GitHub mutation or push is part of this artifact.


## Local master repository overlay (2026-12-27)

- The repository baseline is `platform/manifest` tag `android-17.0.0_r2`, commit `8946a827cad2f74782fc4aa96ce9196e56a40d15`. The upstream root `default.xml` and `GLOBAL-PREUPLOAD.cfg` are retained unchanged.
- The complete cleaned export at commit `91becca69c0c9cc527c9a3800d529e7610454130` remains private. This source-only master applies its 42 non-excluded export paths under the paths recorded in `PUBLISH-ALLOWLIST.txt`; generated root documentation is regenerated for this variant. Its `aosp/` copies are byte-identical to the upstream root files.
- `DIFF-INVENTORY.tsv` records source diff provenance and the 14 private exclusions, and `PUBLICATION-REVIEW.md` records the checksum, secret, and license/redistribution review.
- The sealed LK images and disassembly/JSON evidence are private inputs restored only from the complete approved private export. External license/redistribution approval for those payloads is not verified and is not needed for this source-only tree. No remote is configured and no push is part of this artifact.
