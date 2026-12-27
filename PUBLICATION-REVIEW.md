# Android 17 master publication review

## Scope and provenance

- Upstream baseline: `https://android.googlesource.com/platform/manifest`, tag `android-17.0.0_r2`.
- Live `git ls-remote` verification returned tag object `d40c0472bd677a097185b4a934b80b604fbd0055` and peeled commit `8946a827cad2f74782fc4aa96ce9196e56a40d15`.
- The upstream tag contains only `default.xml` and `GLOBAL-PREUPLOAD.cfg`; both are retained unchanged at the repository root.
- Approved cleaned export: commit `91becca69c0c9cc527c9a3800d529e7610454130`, 56 tracked files, copied without source `.git` metadata.
- The export `aosp/default.xml` and `aosp/GLOBAL-PREUPLOAD.cfg` are byte-identical to the corresponding upstream root files.

## Checksum review

- The two sealed images are retained as host-side artifacts: Pad Pro `orange/padpro/lk-noorange-v1.img` (2,097,152 bytes, SHA-256 `c3e822f77326b75e38a203c12a5939303c76b6acf7147d65deee6010fa4167e3`) and Lenovo `orange/lenovo/lk-noorange-v1.img` (1,048,576 bytes, SHA-256 `6f1de4be2541bbc7b9fa28262ae241c5c32af27e20a9d5d84e886523e70ba7a4`).
- Per-kit `SHA256SUMS.txt` files are retained unchanged. Root `INVENTORY.tsv`, `SHA256SUMS.txt`, and `VERIFICATION.txt` are regenerated for the final master tree; `DIFF-INVENTORY.tsv` records source and content provenance.

## Secret and sensitive-content review

- Automated scans covered private-key and certificate markers, cloud/GitHub/Slack token forms, credential assignments, host absolute paths, and serial-like markers.
- The only initial serial-like regex hits were the upstream project names `external/mobly-snippet-lib` and `external/python/snippet-uiautomator`; both were manually inspected and are not device serials.
- No credentials, private keys, tokens, stock backups, local absolute path dumps, or private dumps were found.
- Publication-sensitive scripts, manifests, runbooks, reports, and evidence text were manually reviewed. Device nodes, partition offsets, image hashes, and patch descriptions are intentional host-side documentation; no device-contacting command was executed during this review.

## License and redistribution review

- No license, notice, copying, SPDX, or copyright file was present in the 56-file export. The upstream tag also contains no license file.
- The sealed LK images and the disassembly/JSON evidence are binary-derived artifacts from proprietary stock/patched LK material. No explicit external redistribution approval was found in the export or the canonical Obsidian notes.
- External public redistribution of those artifacts is therefore **not cleared**. Keep this repository local with no remotes and no push until owner approval is recorded or a source-only variant is prepared.
- The local retention of the complete approved export is for review and reproduction only; it does not authorize flashing, writing, rebooting, or contacting either device.
