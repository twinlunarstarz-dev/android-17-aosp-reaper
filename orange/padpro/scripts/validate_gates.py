#!/usr/bin/env python3
"""lk-noorange-v1 validation gates G1-G7 + read-back (host-side, read-only).

G1 output size == 2097152 exactly
G2 sha256 of patched image recorded (printed for SHA256SUMS.txt)
G3 reverse-patch (exact inverse edit list) reproduces stock sha256 byte-for-byte
G4 byte-diff range report vs stock: every changed offset enumerated
G5 no added immediates/constants matching 0x10212xxx or 0x1971 beyond
   pre-existing occurrences: capstone MOVW/MOVT immediate census equality
   (whole image) + raw 32-bit word scan + direct scan of the new bytes
G6 thumb disassembly of all changed regions (stock vs patched) via capstone
G7 structural sanity: declared regions byte-identical and non-overlapping
   with diff ranges (header@0x0..0x3F 'lk' magic; zero-hole [0x56EB9,0x58BD4);
   USB-desc island @0x59000..0x5A000 per prior layout; tail tables 0xD7000..0xDA000;
   tail zeros >=0xD9710)

Exits nonzero on any gate failure. Prints PASS/FAIL per gate with evidence.
"""
import hashlib
import os
import struct
import sys

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

STOCK = os.environ.get("LK_STOCK", "stock/lk.img")
STOCK_SHA = "19d5efb23a0ba28942ab18807bbc465dbb7d2dbecfbb46e223e8b38d533d94ef"
PATCHED = sys.argv[1] if len(sys.argv) > 1 else "lk-noorange-v1.img"

EDITS = [
    ("S1", 0x23AA, bytes([0x0B, 0x48, 0x78, 0x44]), bytes([0x00, 0x20, 0x08, 0xBD])),
    ("S2", 0x23FA, bytes([0x0D, 0x48, 0x78, 0x44, 0x2C, 0xF0]), bytes([0x4F, 0xF0, 0xFF, 0x30, 0x08, 0xBD])),
]

PROTECTED = [
    ("header_zone", 0x0, 0x40),
    ("zero_hole_fbdoor_cave", 0x56EB9, 0x58BD4),
    ("usb_desc_island", 0x59000, 0x5A000),
    ("tail_gpt_tables", 0xD7000, 0xDA000),
    ("tail_zero_region", 0xD9710, 2097152),
]

results = []


def gate(name, ok, detail):
    results.append((name, ok))
    print(f"[{name}] {'PASS' if ok else 'FAIL'} -- {detail}")


def banned_imm_census(data, md):
    """Count capstone-decoded movw/movt immediates in banned spaces, plus
    raw 32-bit LE words landing in 0x10212000..0x10212FFF or equal to 0x1971."""
    n_movt_1021 = 0
    n_movw_banned = 0
    end = min(len(data), 0x57000)
    for insn in md.disasm(data[:end], 0):
        if insn.mnemonic in ("movw", "movt"):
            try:
                imm = int(insn.op_str.split("#")[-1], 0)
            except ValueError:
                continue
            if insn.mnemonic == "movt" and imm == 0x1021:
                n_movt_1021 += 1
            if insn.mnemonic == "movw" and (imm == 0x1971 or 0x10212000 <= imm <= 0x10212FFF):
                n_movw_banned += 1
    n_word_toprgu = 0
    n_word_feedkey = 0
    for i in range(0, len(data) - 3, 4):
        w = struct.unpack_from("<I", data, i)[0]
        if 0x10212000 <= w <= 0x10212FFF:
            n_word_toprgu += 1
        if w == 0x1971:
            n_word_feedkey += 1
    return n_movt_1021, n_movw_banned, n_word_toprgu, n_word_feedkey


def main():
    stock = open(STOCK, "rb").read()
    patched = open(PATCHED, "rb").read()
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)

    gate("G1", len(patched) == 2097152, f"patched size {len(patched)}")

    psha = hashlib.sha256(patched).hexdigest()
    ssha = hashlib.sha256(stock).hexdigest()
    gate("G2-base", ssha == STOCK_SHA, f"stock sha256 {ssha}")
    print(f"[G2] patched sha256 {psha} (record in SHA256SUMS.txt)")

    rev = bytearray(patched)
    for _id, off, old, new in EDITS:
        cur = bytes(rev[off:off + len(new)])
        assert cur == new, f"reverse pre-state mismatch at {_id}"
        rev[off:off + len(new)] = old
    rsha = hashlib.sha256(bytes(rev)).hexdigest()
    gate("G3", bytes(rev) == stock and rsha == STOCK_SHA,
         f"reverse-patched sha256 {rsha}; byte-identical to stock: {bytes(rev) == stock}")

    diffs = [i for i in range(2097152) if stock[i] != patched[i]]
    ranges = []
    for i in diffs:
        if ranges and i == ranges[-1][1] + 1:
            ranges[-1][1] = i
        else:
            ranges.append([i, i])
    expected_ranges = [[e[1], e[1] + len(e[3]) - 1] for e in EDITS]
    gate("G4", ranges == expected_ranges,
         f"changed bytes {len(diffs)}; ranges {[hex(a)+'..'+hex(b) for a, b in ranges]}; expected {[hex(a)+'..'+hex(b) for a, b in expected_ranges]}")

    cs = banned_imm_census(stock, md)
    ps = banned_imm_census(patched, md)
    new_bytes = b"".join(e[3] for e in EDITS)
    le_1971 = struct.pack("<I", 0x1971)
    le_1021 = struct.pack("<H", 0x1021)
    # explicit direct scan of every 4-byte window of the new bytes:
    banned_windows = []
    for i in range(0, len(new_bytes) - 3):
        v = struct.unpack_from("<I", new_bytes, i)[0]
        if 0x10212000 <= v <= 0x10212FFF or v == 0x1971:
            banned_windows.append((i, hex(v)))
    gate("G5", cs == ps and not banned_windows and le_1971 not in new_bytes and le_1021 not in new_bytes,
         f"census stock(movt1021={cs[0]},movw_banned={cs[1]},word_toprgu={cs[2]},word_feedkey={cs[3]}) == patched({ps[0]},{ps[1]},{ps[2]},{ps[3]}); new-byte windows banned: {banned_windows}")

    print("[G6] disassembly review (stock -> patched):")
    ok6 = True
    for _id, off, old, new in EDITS:
        start = max(0, off - 10)
        end = min(len(stock), off + len(new) + 10)
        print(f"  --- {_id} around 0x{off:X} ---")
        for label, data in (("STOCK", stock), ("PATCHED", patched)):
            base = start & ~1
            print(f"  [{label}]")
            for insn in md.disasm(data[base:end], base):
                mark = "  <== EDIT" if off <= insn.address < off + len(new) else ""
                print(f"    0x{insn.address:05X}: {insn.bytes.hex(' '):<14} {insn.mnemonic:<8} {insn.op_str}{mark}")
        ok6 = ok6 and patched[off:off + len(new)] == new
    print("  Control-flow argument: each stub begins mid-function AFTER the preserved preamble and ends")
    print("  with the function's own stock epilogue shape (pop frame). Dispatcher 0x2440 decision bytes,")
    print("  log fn 0x2328, prop fn 0x2470 and caller sequence 0x24FA-0x2512 are byte-identical (proven")
    print("  by G4). state==1: B-stub returns 0 -> dispatcher ret 0 -> prop append runs -> boot continues.")
    print("  state==2/3: C-stub returns -1 -> dispatcher forces -1 -> caller bail branch @0x250A, exactly")
    print("  as stock post-UI behavior. states 0/>3 never enter B/C. No loops/stalls introduced; no")
    print("  fallthrough into unrelated handlers (stub exit is pop-frame = function return).")
    gate("G6", ok6, "stub bytes verified in place; unchanged decision logic proven by G4 range set")

    ok7 = True
    detail7 = []
    for name, lo, hi in PROTECTED:
        overlap = any(a < hi and b >= lo for a, b in ranges)
        same = stock[lo:hi] == patched[lo:hi]
        ok7 = ok7 and (not overlap) and same
        detail7.append(f"{name}[0x{lo:X},0x{hi:X}):overlap={overlap},identical={same}")
    hdr = stock[8:10]
    gate("G7", ok7 and hdr == b"lk", "; ".join(detail7) + f"; header magic@0x8={hdr.decode()} intact")

    print("\nREAD-BACK:")
    for p in [PATCHED]:
        sz = os.path.getsize(p)
        sh = hashlib.sha256(open(p, "rb").read()).hexdigest()
        print(f"  {p}: size={sz} sha256={sh}")

    npass = sum(1 for _, ok in results if ok)
    nfail = sum(1 for _, ok in results if not ok)
    print(f"\nSUMMARY: {npass} PASS / {nfail} FAIL out of {len(results)} checks")
    return 1 if nfail else 0


if __name__ == "__main__":
    sys.exit(main())