# Cleaned Lenovo orange/LK patch report

Scope: host-side static patch artifact and reproduction scripts only. No device contact, flash, reboot, or build was performed for this publication.

The sealed image `lk-noorange-v1.img` (1048576 bytes, SHA-256 `6f1de4be2541bbc7b9fa28262ae241c5c32af27e20a9d5d84e886523e70ba7a4`) and all disassembly/JSON evidence are private inputs, not included in this source-only kit. Restore them only from the complete approved private export (commit `91becca69c0c9cc527c9a3800d529e7610454130`). The stock input is also not published; its recorded SHA-256 is `17598472eddedcd0d4c5d4a926b81b1cf015f928b37b1019c463a4ed20385055` and its size is 1048576 bytes.

The patch changes exactly twelve bytes in `[0x408EA,0x408EE)` and `[0x4097A,0x40982)`. The Lenovo state enum is `0=green, 1=yellow, 2=orange, 3=red`; these values and offsets are not shared with the Pad Pro kit. The gated runbook uses the verified explicit `mmcblk0p26` and `mmcblk0p27` nodes.

Included: the sanitized patch manifest, sanitized gated runbook, host-side scripts, and source-only checksum manifest. Excluded: the sealed image, all `evidence/` payload files, stock backups, all logs, caches, credentials/private dumps, original checksum manifests, and historical reports with external or excluded-log references. See the root `README.md` and `VERIFICATION.txt` for source-only publication details and live checks.
