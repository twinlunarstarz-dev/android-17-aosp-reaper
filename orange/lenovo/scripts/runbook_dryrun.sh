#!/usr/bin/env bash
set -euo pipefail
KIT="$(cd "$(dirname "$0")/.." && pwd)"
STOCK="${LK_STOCK:-stock/lk.img}"
STOCK_SHA="17598472eddedcd0d4c5d4a926b81b1cf015f928b37b1019c463a4ed20385055"
PATCHED_SHA="6f1de4be2541bbc7b9fa28262ae241c5c32af27e20a9d5d84e886523e70ba7a4"
SCRATCH="${TMPDIR:-$KIT}"
if [ ! -d "$SCRATCH" ]; then
    printf 'scratch directory missing: %s\n' "$SCRATCH" >&2
    exit 1
fi
W="$(mktemp -d "$SCRATCH/lk-noorange-dryrun.XXXXXX")"
trap 'rm -rf -- "$W"' EXIT
sha() { cut -d' ' -f1; }
fail() { printf 'FAIL: %s\n' "$1" >&2; exit 1; }

echo "== F1 kit checksum verify =="
(cd "$KIT" && sha256sum -c SHA256SUMS.txt)

echo "== F2 staged-hash check (simulated device /tmp) =="
cp "$KIT/lk-noorange-v1.img" "$W/stage-patched.img"
cp "$STOCK" "$W/stock-lk.img"
S1=$(sha256sum < "$W/stage-patched.img" | sha)
S2=$(sha256sum < "$W/stock-lk.img" | sha)
if [ "$S1" != "$PATCHED_SHA" ] || [ "$S2" != "$STOCK_SHA" ]; then
    fail "staged hashes differ"
fi
echo "F2 PASS ($S1 / $S2)"

echo "== F3 pre-write gate (simulated partitions = stock) =="
cp "$STOCK" "$W/lk"
cp "$STOCK" "$W/lk2"
if [ "$(stat -c %s "$W/lk")" != "1048576" ] || [ "$(stat -c %s "$W/lk2")" != "1048576" ]; then
    fail "partition sizes differ"
fi
PRE1=$(dd if="$W/lk" bs=4096 count=256 2>/dev/null | sha256sum | sha)
PRE2=$(dd if="$W/lk2" bs=4096 count=256 2>/dev/null | sha256sum | sha)
if [ "$PRE1" != "$STOCK_SHA" ] || [ "$PRE2" != "$STOCK_SHA" ]; then
    fail "pre-write hashes differ"
fi
echo "size PASS (1048576 x2)"
echo "F3 PASS (both == stock sha)"

echo "== F4 write =="
dd if="$W/stage-patched.img" of="$W/lk" bs=4096 count=256 conv=fsync 2>&1
dd if="$W/stage-patched.img" of="$W/lk2" bs=4096 count=256 conv=fsync 2>&1

echo "== F5 read-back gate =="
POST1=$(dd if="$W/lk" bs=4096 count=256 2>/dev/null | sha256sum | sha)
POST2=$(dd if="$W/lk2" bs=4096 count=256 2>/dev/null | sha256sum | sha)
if [ "$POST1" != "$PATCHED_SHA" ] || [ "$POST2" != "$PATCHED_SHA" ]; then
    fail "post-write hashes differ"
fi
echo "F5 PASS ($POST1)"

echo "== F6 rollback =="
dd if="$W/stock-lk.img" of="$W/lk" bs=4096 count=256 conv=fsync 2>&1
dd if="$W/stock-lk.img" of="$W/lk2" bs=4096 count=256 conv=fsync 2>&1
RB1=$(dd if="$W/lk" bs=4096 count=256 2>/dev/null | sha256sum | sha)
RB2=$(dd if="$W/lk2" bs=4096 count=256 2>/dev/null | sha256sum | sha)
if [ "$RB1" != "$STOCK_SHA" ] || [ "$RB2" != "$STOCK_SHA" ]; then
    fail "rollback hashes differ"
fi
echo "F6 PASS (both back to stock sha)"
echo "RUNBOOK DRY-RUN PASS (file-backed simulation, F1-F6; F7 is on-device observation only)"
