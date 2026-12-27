#!/usr/bin/env python3
"""lk-noorange-v1 validation gates G1-G8 + read-back (host-side, read-only on stock).

G1 output size == 1048576 exactly
G2 stock sha256 re-verified, patched sha256 recorded
G3 reverse-patch (exact inverse edits) reproduces stock sha256 byte-for-byte
G4 byte-diff range report vs stock: every changed offset enumerated, exactly the
   two declared ranges (12 bytes total)
G5 constant census equality (no added watchdog/TOPRGU constants):
   capstone MOVW/MOVT immediate census + raw 32-bit word scan
G6 capstone disassembly of both changed sites, stock vs patched, decode check
G7 structural zones byte-identical & non-overlapping with the diff ranges:
   image header [0x0,0x200) (0x58881688 magic / "lk" @0x8 / loader header
   0x58891689 @0x30 / ARM vectors @0x200), dead-string warning paragraph
   [0x87428,0x87760), dm-verity screen string block [0x8F8E4,0x8F9A0),
   tail zero region [0xD754D,EOF)
G8 read-back: re-read the written artifact from disk, size+sha256 == G2
Exits nonzero on any gate failure.
"""
import hashlib
import struct
import sys
import os
from pathlib import Path

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

ROOT = Path(__file__).resolve().parent.parent
STOCK = os.environ.get("LK_STOCK", "stock/lk.img")
STOCK_SHA = "17598472eddedcd0d4c5d4a926b81b1cf015f928b37b1019c463a4ed20385055"
PATCHED = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "lk-noorange-v1.img")
SIZE = 1048576

EDITS = [
    ("S1", 0x408EA, bytes([0x0B, 0x48, 0x78, 0x44]), bytes([0x00, 0x20, 0x08, 0xBD])),
    ("S2", 0x4097A, bytes([0x19, 0x48, 0x78, 0x44, 0xEF, 0xF7, 0x97, 0xFC]),
     bytes([0x4F, 0xF0, 0xFF, 0x30, 0x09, 0xB0, 0xF0, 0xBD])),
]

PROTECTED = [
    ("image_header_and_vectors", 0x0, 0x200),
    ("warning_dead_string_paragraph", 0x87428, 0x87760),
    ("dmverity_screen_strings", 0x8F8E4, 0x8F9A0),
    ("tail_zero_region", 0xD754D, SIZE),
]

results = []


def gate(name, ok, detail):
    results.append((name, ok))
    print(f"[{name}] {'PASS' if ok else 'FAIL'} -- {detail}")


def census(data):
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    md.skipdata = True
    c = {"movt_1000": 0, "movt_1021": 0, "movw_toprgu_lo": 0, "movw_feedkey": 0}
    for ins in md.disasm(data, 0):
        if ins.mnemonic in ("movw", "movt"):
            try:
                imm = int(ins.op_str.split("#")[-1], 0)
            except (IndexError, ValueError):
                continue
            if ins.mnemonic == "movt" and imm == 0x1000:
                c["movt_1000"] += 1
            if ins.mnemonic == "movt" and imm == 0x1021:
                c["movt_1021"] += 1
            if ins.mnemonic == "movw" and imm in (0x7008, 0x7024):
                c["movw_toprgu_lo"] += 1
            if ins.mnemonic == "movw" and imm == 0x1971:
                c["movw_feedkey"] += 1
    n_toprgu = n_feed = 0
    for i in range(0, len(data) - 3, 4):
        w = struct.unpack_from("<I", data, i)[0]
        if 0x10007000 <= w <= 0x10007FFF:
            n_toprgu += 1
        if w == 0x1971:
            n_feed += 1
    c["word_toprgu_window"] = n_toprgu
    c["word_feedkey_1971"] = n_feed
    return c


def main():
    stock = open(STOCK, "rb").read()
    patched = open(PATCHED, "rb").read()

    # G1
    gate("G1", len(patched) == SIZE, f"patched size {len(patched)} == {SIZE}")

    # G2
    s_sha = hashlib.sha256(stock).hexdigest()
    p_sha = hashlib.sha256(patched).hexdigest()
    gate("G2", s_sha == STOCK_SHA and len(stock) == SIZE,
         f"stock sha256 {s_sha} (re-verified); patched sha256 {p_sha}")

    # G3 reverse patch
    rev = bytearray(patched)
    ok3 = True
    for eid, off, old, new in EDITS:
        if bytes(rev[off:off + len(new)]) != new:
            ok3 = False
            break
        rev[off:off + len(old)] = old
    r_sha = hashlib.sha256(bytes(rev)).hexdigest()
    gate("G3", ok3 and r_sha == STOCK_SHA, f"reverse-patch sha256 {r_sha} == stock {STOCK_SHA}")

    # G4 diff enumeration
    diffs = [i for i in range(len(stock)) if stock[i] != patched[i]]
    allowed = set()
    for eid, off, old, new in EDITS:
        allowed.update(range(off, off + max(len(old), len(new))))
    ok4 = set(diffs) == allowed and len(diffs) == 12
    ranges = [(eid, hex(off), hex(off + max(len(old), len(new)))) for eid, off, old, new in EDITS]
    gate("G4", ok4, f"changed offsets {len(diffs)} == 12; ranges {ranges}; all other bytes identical; changed={[hex(d) for d in sorted(diffs)]}")

    # G5 constant census
    cs = census(stock)
    cp = census(patched)
    ok5 = cs == cp
    gate("G5", ok5, f"stock census {cs} == patched census {cp}")

    # G6 disassembly both sites
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    ok6 = True
    for eid, off, old, new in EDITS:
        dis_s = [(hex(i.address), i.mnemonic, i.op_str) for i in md.disasm(stock[off:off + len(new) + 8], off)]
        dis_p = [(hex(i.address), i.mnemonic, i.op_str) for i in md.disasm(patched[off:off + len(new) + 8], off)]
        print(f"  [{eid}] stock  : {dis_s[:4]}")
        print(f"  [{eid}] patched: {dis_p[:4]}")
    # decode checks: S1 = movs r0,#0 ; pop {r3,pc};  S2 = mov.w r0,#-1; add sp,#0x24; pop {r4,...}
    s1 = [(i.mnemonic, i.op_str) for i in md.disasm(patched[0x408EA:0x408EE], 0x408EA)]
    s2 = [(i.mnemonic, i.op_str) for i in md.disasm(patched[0x4097A:0x40982], 0x4097A)]
    ok6 = (len(s1) == 2 and s1[0][0] == "movs" and s1[0][1] == "r0, #0" and s1[1][0] == "pop" and "r3" in s1[1][1]
           and len(s2) == 3 and s2[0][0] == "mov.w" and s2[0][1] == "r0, #-1" and s2[1][0] == "add" and "sp, #0x24" in s2[1][1]
           and s2[2][0] == "pop" and "r4" in s2[2][1])
    gate("G6", ok6, f"S1 decodes {s1} ; S2 decodes {s2}")

    # G7 structural zones
    ok7 = True
    det = []
    for name, lo, hi in PROTECTED:
        same = stock[lo:hi] == patched[lo:hi]
        overlaps = any(lo <= d < hi for d in diffs)
        det.append(f"{name}[0x{lo:X},0x{hi:X}) identical={same} overlap={overlaps}")
        ok7 = ok7 and same and not overlaps
    gate("G7", ok7, "; ".join(det))

    # G8 read-back
    rb = open(PATCHED, "rb").read()
    rbs = hashlib.sha256(rb).hexdigest()
    gate("G8", len(rb) == SIZE and rbs == p_sha, f"read-back size {len(rb)} sha256 {rbs}")

    bad = [n for n, ok in results if not ok]
    print(f"\nGATES {'ALL PASS' if not bad else 'FAIL: ' + ','.join(bad)}")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())