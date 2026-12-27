# FLASH-RUNBOOK — lk-noorange-v1 (Lenovo TB-X606F / MT6765)

**Status: GATED — device write owned by the orchestrator (owner present).**
This card (t_85fcd274) performed **zero device contact**; no flash, BROM, or fastboot operation was performed [V].

**Kit:** `./`
**Patched image:** `lk-noorange-v1.img`, 1,048,576 B, sha256 `6f1de4be2541bbc7b9fa28262ae241c5c32af27e20a9d5d84e886523e70ba7a4` [V].
**Stock base:** `stock/lk.img`, sha256 `17598472eddedcd0d4c5d4a926b81b1cf015f928b37b1019c463a4ed20385055` [V].
`lk2.img` has the same stock sha256 [V].

Evidence labels: **[V]** live host file/hash/disassembly output; **[I]** static reverse-engineering inference; **[U]** requires the orchestrator-owned device window.

**Source-only publication:** `lk-noorange-v1.img`, `stock/lk.img`, and all `evidence/` payload files are private inputs restored only from the complete approved private export (commit `91becca69c0c9cc527c9a3800d529e7610454130`). They are not included in this public tree. The kit `SHA256SUMS.txt` covers public files only; verify restored private inputs against the recorded hashes before any use.

## Target partitions and authorization

The backup records explicitly identify [V]:

| partition | device node | start byte | size |
|---|---|---:|---:|
| `lk` | `/dev/block/mmcblk0p26` | 506462208 | 1048576 |
| `lk2` | `/dev/block/mmcblk0p27` | 507510784 | 1048576 |

Sources: `AndroidBackup/PARTITION_LAYOUT.tsv` and `AndroidBackup/DEVICE_HASH_VERIFICATION.tsv`. Do not substitute an unverified `/dev/block/by-name` alias.

Both stock images are byte-identical [V]. Which partition the preloader selects is **[U]**; the orchestrator must explicitly authorize the write set before F4. The commands below write both `lk` and `lk2` so either selection sees the same patch. If the orchestrator authorizes only one partition, omit the other partition's write, read-back, and rollback commands consistently; do not silently write both.

All file-backed dd/hash steps are exercised by `scripts/runbook_dryrun.sh`; the original host-side dry-run log is not published. F7 is intentionally not simulated [U].

## F1 — Host: verify the sealed kit (abort on any FAIL)

```sh
cd ./
sha256sum -c SHA256SUMS.txt
sha256sum lk-noorange-v1.img stock/lk.img
```

Expected: every public-file line `OK`, followed by the recorded patched and stock image hashes. Any mismatch or missing private input means **STOP**.

## F2 — Stage images and verify staged hashes (abort on mismatch)

```sh
adb shell 'id'
adb push ./lk-noorange-v1.img /tmp/lk-noorange-v1.img
adb push stock/lk.img /tmp/stock-lk.img
adb shell 'sha256sum /tmp/lk-noorange-v1.img /tmp/stock-lk.img'
```

Expected `uid=0(...)` and:

```text
6f1de4be2541bbc7b9fa28262ae241c5c32af27e20a9d5d84e886523e70ba7a4  /tmp/lk-noorange-v1.img
17598472eddedcd0d4c5d4a926b81b1cf015f928b37b1019c463a4ed20385055  /tmp/stock-lk.img
```

The host `AndroidBackup/lk.img` remains the authoritative rollback source. The `/tmp` copy is only a convenience; its persistence is **[U]**. Re-push and re-verify it before any write if necessary.

## F3 — Pre-write gate: root, sizes, and live stock hashes (abort on mismatch)

```sh
adb shell 'blockdev --getsize64 /dev/block/mmcblk0p26; blockdev --getsize64 /dev/block/mmcblk0p27'
adb shell 'dd if=/dev/block/mmcblk0p26 bs=4096 count=256 2>/dev/null | sha256sum'
adb shell 'dd if=/dev/block/mmcblk0p27 bs=4096 count=256 2>/dev/null | sha256sum'
```

Expected: `1048576` twice, and both hashes equal `17598472eddedcd0d4c5d4a926b81b1cf015f928b37b1019c463a4ed20385055`. Also require the F2 root check. If either partition is not the known stock hash, or the write set was not explicitly authorized, **STOP; do not write**.

## F4 — Write (only after F1–F3 pass)

```sh
adb shell 'dd if=/tmp/lk-noorange-v1.img of=/dev/block/mmcblk0p26 bs=4096 count=256 conv=fsync 2>&1'
adb shell 'dd if=/tmp/lk-noorange-v1.img of=/dev/block/mmcblk0p27 bs=4096 count=256 conv=fsync 2>&1'
adb shell 'sync'
```

Expected: `256+0 records in`, `256+0 records out`, and `1048576 bytes ... copied` for each authorized write. Do **not** reboot before F5. Device compatibility of the exact dd invocation is **[U]** until the orchestrator window.

## F5 — Read-back gate (mismatch → F6 rollback)

```sh
adb shell 'dd if=/dev/block/mmcblk0p26 bs=4096 count=256 2>/dev/null | sha256sum'
adb shell 'dd if=/dev/block/mmcblk0p27 bs=4096 count=256 2>/dev/null | sha256sum'
```

Expected for each authorized partition: `6f1de4be2541bbc7b9fa28262ae241c5c32af27e20a9d5d84e886523e70ba7a4`. Any mismatch or failed read means **STOP and roll back**.

## F6 — Rollback (any gate failure, boot failure, or operator abort)

```sh
adb shell 'dd if=/tmp/stock-lk.img of=/dev/block/mmcblk0p26 bs=4096 count=256 conv=fsync 2>&1'
adb shell 'dd if=/tmp/stock-lk.img of=/dev/block/mmcblk0p27 bs=4096 count=256 conv=fsync 2>&1'
adb shell 'sync'
adb shell 'dd if=/dev/block/mmcblk0p26 bs=4096 count=256 2>/dev/null | sha256sum'
adb shell 'dd if=/dev/block/mmcblk0p27 bs=4096 count=256 2>/dev/null | sha256sum'
```

Expected: both read-back hashes equal `17598472eddedcd0d4c5d4a926b81b1cf015f928b37b1019c463a4ed20385055`. Only after both pass, run `adb shell 'reboot'`. If adb is unavailable, stop and use the host `AndroidBackup/lk.img` through a separately authorized orchestrator recovery procedure; no BROM/fastboot command is included or authorized here.

## F7 — Reboot and acceptance (behavioural, [U])

```sh
adb shell 'reboot'
```

Observe:

1. No `Orange State`, unlocked-device warning, or 5-second countdown; boot proceeds to Android.
2. If the red-state path is triggered, no red-screen/countdown and the same boot decision as stock.
3. Once Android is up, `adb shell 'getprop ro.boot.verifiedbootstate'` must still print `orange`, and `adb shell 'getprop sys.boot_completed'` must print `1`.

These observations are not host-verifiable and remain **[U]** until the orchestrator records them.
