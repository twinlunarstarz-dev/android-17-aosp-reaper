#!/usr/bin/env python3
"""lk-noorange-v1 PIC xref scanner (host-side, read-only on stock image).

Convention (calibrated per FASTBOOT-DOOR-SURFACE-SUMMARY.md, cross-validated
against evidence/xref_pic_map.json androidboot.verifiedbootstate sites):
  ldr Rd,[pc,#imm]  (halfword 0x48xx) loads pool word D from
      P = Align(addr+4,4) + imm
  add Rd, pc        (capstone-validated 'add Rx, pc') completes it:
      target_file_offset = D_signed + add_site_addr + 4

Scans the ENTIRE 2 MiB image (not just 0x57000), verifies every 'add'
candidate with capstone before accepting, and reports hits for the task's
string anchors plus a full resolved-thunk inventory JSON.
"""
import json
import struct
import sys
import os

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

STOCK = os.environ.get("LK_STOCK", "stock/lk.img")

ANCHORS = {
    0x3D488: "boot state: orange",
    0x3D49C: "boot state: yellow",
    0x3D4B0: "boot state: red",
    0x3D4C4: "boot state: green",
    0x3D4D8: "boot state: unknown",
    0x3D4F0: "yellow state",
    0x3D500: "Your device has loaded a different operating system",
    0x3D540: "Cannot get custom public key, abort in 5 seconds",
    0x3D590: "Yes (Volume UP)   : Confirm and Boot.",
    0x3D5B8: "No  (Volume Down) : Abort.",
    0x3D5D8: "Orange State",
    0x3D5E8: "Your device has been unlocked and can't be trusted",
    0x3D61C: "Your device will boot in 5 seconds",
    0x3D640: "Red State",
    0x3D64C: "Your device has failed verification and may not",
    0x3D680: "work properly",
    0x3D690: "androidboot.verifiedbootstate=orange",
    0x3D6B8: "androidboot.verifiedbootstate=yellow",
    0x3D6E0: "androidboot.verifiedbootstate=red",
    0x3D704: "androidboot.verifiedbootstate=green",
}


def main(out_json):
    img = open(STOCK, "rb").read()
    n = len(img)
    assert n == 2097152, f"unexpected size {n}"

    def hw(a):
        return struct.unpack_from("<H", img, a)[0]

    def w32(a):
        return struct.unpack_from("<I", img, a)[0]

    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)

    all_thunks = []
    hits = []
    for a in range(0, n - 4, 2):
        h = hw(a)
        if (h & 0xF800) != 0x4800:
            continue
        imm = (h & 0xFF) * 4
        p = ((a + 4) & ~3) + imm
        if p + 4 > n:
            continue
        word = w32(p)
        sd = word - (1 << 32) if word >= (1 << 31) else word
        for dx in range(2, 34, 2):
            x = a + dx
            if x + 2 > n:
                break
            hx = hw(x)
            if (hx >> 8) != 0x44:
                continue
            inst = next(md.disasm(img[x:x + 2], x), None)
            if inst is None:
                continue
            txt = inst.mnemonic + " " + inst.op_str
            if txt.startswith("add ") and ", pc" in txt:
                t = sd + x + 4
                all_thunks.append([a, x, p, sd, t])
                if t in ANCHORS:
                    hits.append((t, a, x, p, sd))
                break

    print(f"resolved thunks (whole image): {len(all_thunks)}")
    print(f"anchor hits: {len(hits)}")
    seen = set()
    for t, a, x, p, sd in sorted(hits, key=lambda r: (r[0], r[1])):
        print(f"str@0x{t:X} \"{ANCHORS[t][:45]}\" <- ldr@0x{a:X} add@0x{x:X} pool@0x{p:X}")
        seen.add(t)
    missing = sorted(set(ANCHORS) - seen)
    print("anchors without direct thunk refs:", [hex(m) for m in missing])
    json.dump(
        {"thunks": all_thunks, "hits": hits},
        open(out_json, "w"),
    )
    print(f"wrote {out_json}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "thunks_fullscan.json"))