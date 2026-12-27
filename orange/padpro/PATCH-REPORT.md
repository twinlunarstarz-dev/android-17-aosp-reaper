# Cleaned Pad Pro orange/LK patch report

Scope: host-side static patch artifact and reproduction scripts only. No device contact, flash, reboot, or build was performed for this publication.

The sealed image is `lk-noorange-v1.img`, 2097152 bytes, SHA-256 `c3e822f77326b75e38a203c12a5939303c76b6acf7147d65deee6010fa4167e3`. The stock input is not published; its recorded SHA-256 is `19d5efb23a0ba28942ab18807bbc465dbb7d2dbecfbb46e223e8b38d533d94ef` and its size is 2097152 bytes.

The patch changes exactly ten bytes in `[0x23AA,0x23AE)` and `[0x23FA,0x2400)`. The Pad Pro state enum is `0=green, 1=orange, 2=yellow, 3=red`; these values and offsets are not shared with the Lenovo kit.

Included: the sealed image, sanitized patch manifest, host-side Python scripts, and the explicitly allowlisted disassembly/JSON evidence. Excluded: stock backups, all logs, caches, credentials/private dumps, original checksum manifests, and historical reports with external or excluded-log references. See `README.md` in this kit for portable input handling and `VERIFICATION.txt` at the repository root for live checks.
