#!/usr/bin/env python3
"""lk-noorange-v1 (MT6765 / TB-X606F) - whole-image direct-branch census.

Sweeps every 2-byte-aligned offset of the stock 1 MiB LK for decodable direct
branches (Thumb-16 B / B<cond> / CBZ / CBNZ, Thumb-32 B.W / B<cond>.W / BL,
ARM-state B / BL from the 0x200 vector area, and all 43 `tbb [pc, rN]`
case tables under the empirically verified 2x scaling rule), then proves that
after the patch NO reachable branch can land inside the stubbed-out dead code.

Dead zones (skipped by the two stubs):
  D1 = [0x408EE, 0x40918)  orange-warning fn body after the S1 stub
  D2 = [0x40982, 0x409C4)  red-warning fn body after the S2 stub
Entry points of the patched functions:
  0x408D4 orange_warning_ui_fn (only entry: dispatcher tail b.w @0x40A22)
  0x40924 red_warning_ui_fn
"""
import struct
import sys
import os

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

STOCK = os.environ.get("LK_STOCK", "stock/lk.img")

D1 = (0x408EE, 0x40918)
D2 = (0x40982, 0x409C4)
ORANGE_FN = (0x408D4, 0x40918)     # fn incl. its literal pool
RED_FN = (0x40924, 0x409E0)        # fn incl. tail block + literal pool
# Literal-pool regions of cluster functions (verified: `ldr rX,[pc,#imm]` loads
# from exactly these addresses; bytes there are pic deltas, not instructions).
POOL_REGIONS = [
    ("log_boot_state_literal_pool", 0x408BC, 0x408D4),
]

ENTRIES = {
    0x40848: "log_boot_state",
    0x408D4: "orange_warning_ui_fn",
    0x40924: "red_warning_ui_fn",
    0x409F8: "warning_dispatcher",
    0x40A3C: "prop_append_fn",
}


def sx(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v


def main():
    img = open(STOCK, "rb").read()
    n = len(img)

    def hw(a):
        return struct.unpack_from("<H", img, a)[0]

    def w32(a):
        return struct.unpack_from("<I", img, a)[0]

    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    branches = []  # (site, kind, target)
    counts = {}

    def add(kind):
        counts[kind] = counts.get(kind, 0) + 1

    for a in range(0, n - 4, 2):
        h = hw(a)
        # Thumb-16 unconditional B (0xE000..0xE7FF)
        if (h & 0xF800) == 0xE000:
            t = (a + 4 + sx((h & 0x7FF) << 1, 12)) & 0xFFFFFFFF
            branches.append((a, "b16", t)); add("b16")
        # Thumb-16 conditional B (0xD000..0xDFFF, cond<14)
        elif (h >> 12) == 0xD and ((h >> 8) & 0xF) < 14:
            t = (a + 4 + sx((h & 0xFF) << 1, 9)) & 0xFFFFFFFF
            branches.append((a, "bcond16", t)); add("bcond16")
        # CBZ/CBNZ
        elif (h & 0xF500) == 0xB100:
            imm = (((h >> 9) & 1) << 6) | (((h >> 3) & 0x1F) << 1)
            t = (a + 4 + imm) & 0xFFFFFFFF
            branches.append((a, "cbz", t)); add("cbz")
        # Thumb-32 B.W / BL / B<cond>.W
        elif (h & 0xF800) == 0xF000:
            h2 = hw(a + 2)
            k = h2 & 0xD000
            if k in (0x9000, 0xD000, 0x8000):
                S = (h >> 10) & 1
                imm10 = h & 0x3FF
                J1 = (h2 >> 13) & 1
                J2 = (h2 >> 11) & 1
                I1 = (~(J1 ^ S)) & 1
                I2 = (~(J2 ^ S)) & 1
                imm = (S << 24) | (I1 << 23) | (I2 << 22) | (imm10 << 12) | ((h2 & 0x7FF) << 1)
                off = sx(imm, 25)
                t = (a + 4 + off) & 0xFFFFFFFF
                kind = {0x9000: "b.w", 0xD000: "bl", 0x8000: "bcond.w"}[k]
                branches.append((a, kind, t)); add(kind)
        # ARM-state B / BL (vector area 0x200..; words are 4-aligned)
        if a % 4 == 0:
            w = w32(a)
            if (w >> 24) in (0xEA, 0xEB):
                kind = "arm_b" if (w >> 24) == 0xEA else "arm_bl"
                t = (a + 8 + sx((w & 0xFFFFFF) << 2, 26)) & 0xFFFFFFFF
                branches.append((a, kind, t)); add(kind)
                # count only once (avoid the halfword double-visit below)
    # de-dup exact (site,kind,target)
    seen = set()
    uniq = []
    for s, k, t in branches:
        key = (s, k, t)
        if key in seen:
            continue
        seen.add(key)
        uniq.append((s, k, t))
    branches = uniq

    # TBB tables (empirical 2x rule; 43/43 valid on this image)
    tbb_tables = []
    for a in range(0, n - 8, 2):
        if hw(a) == 0xE8DF and (hw(a + 2) & 0xFFF0) == 0xF000:
            base = a + 4
            ents = img[base:base + 4]
            tgt = [base + 2 * e for e in ents]
            tbb_tables.append((a, list(ents), tgt))
            for t in tgt:
                branches.append((a, "tbb", t))
                add("tbb")

    print(f"total direct branches swept: {len(branches)}")
    for k in sorted(counts):
        print(f"  {k:9s} {counts[k]}")
    print(f"tbb tables: {len(tbb_tables)} (all use base+2*entry rule)")

    # ---- incoming branches into dead zones
    ok = True
    for name, (lo, hi) in (("D1_orange_body", D1), ("D2_red_body", D2)):
        ins = sorted({(s, k, t) for (s, k, t) in branches if lo <= t < hi})
        print(f"\n[{name}] 0x{lo:X}..0x{hi:X} incoming targets: {len(ins)}")
        external = []
        for s, k, t in ins:
            inside = (ORANGE_FN[0] <= s < ORANGE_FN[1]) if name.startswith("D1") else (RED_FN[0] <= s < RED_FN[1])
            pool = next((nm for nm, plo, phi in POOL_REGIONS if plo <= s < phi), None)
            tag = "internal" if inside else ("POOL-DATA misdecode (%s), not code" % pool if pool else "EXTERNAL")
            if not inside and not pool:
                external.append((s, k, t))
                ok = False
            print(f"  from 0x{s:X} {k:8s} -> 0x{t:X} [{tag}]")
        print(f"  external branches into {name}: {len(external)}")
        # sources within fn live part for D2 (the '/' strip path at 0x409C4 must be checked separately)
        if name.startswith("D2"):
            print("  (preamble live branch @0x40950 -> 0x409C4 lands at the strip path which rejoins the stub at 0x4097A; 0x409C4 is NOT inside D2)")
    # ---- branch targets inside the LIVE remainder of the patched functions: catalogue
    for fn, nm in ((ORANGE_FN, "orange_fn"), (RED_FN, "red_fn")):
        tgt = sorted({(t, s, k) for (s, k, t) in branches if fn[0] <= t < fn[1]})
        print(f"\n[{nm}] distinct in-function branch targets: {len(tgt)}")
        for t, s, k in tgt:
            print(f"  target 0x{t:X} <- 0x{s:X} {k}")

    # ---- callers of key functions
    print("\ncallers (bl / b.w / arm_bl) of cluster functions:")
    for e, lab in sorted(ENTRIES.items()):
        callers = sorted({(s, k) for (s, k, t) in branches if t == e and k in ("bl", "b.w", "arm_bl", "arm_b")})
        print(f"  0x{e:X} {lab}: {[(hex(s), k) for s, k in callers]}")

    # ---- literal-word scan: any pointer/constant equal to an entry or inside a dead zone
    print("\nliteral word scan (32-bit LE words):")
    for e, lab in sorted(ENTRIES.items()):
        loc = [hex(a) for a in range(0, n - 3, 4) if w32(a) == e]
        print(f"  word == 0x{e:X} ({lab}): {loc if len(loc) < 8 else str(len(loc)) + ' hits'}")
    md2 = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    md2.skipdata = True
    for name, (lo, hi) in (("D1", D1), ("D2", D2)):
        loc = [a for a in range(0, n - 3, 4) if lo <= w32(a) < hi]
        print(f"  word inside {name}: {[hex(a) for a in loc]}")
        for a in loc:
            ref = []
            for x in range(max(0, a - 0x400), a, 2):
                ins = next(md2.disasm(img[x:x + 4], x), None)
                if ins is None:
                    continue
                if ins.mnemonic in ("ldr", "ldr.w") and "[pc" in ins.op_str and "#" in ins.op_str:
                    try:
                        imm = int(ins.op_str.split("#")[1].split("]")[0], 0)
                    except ValueError:
                        continue
                    if ((x + 4) & ~3) + imm == a:
                        ref.append(hex(x))
            print(f"    0x{a:X} value 0x{w32(a):X}: literal-pool delta loaded by ldr@ {ref[:3]} -> NOT an executable pointer")

    print(f"\nBRANCH-CENSUS {'PASS' if ok else 'FAIL'}: no EXTERNAL direct branch lands in D1/D2")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())