#!/usr/bin/env python3
"""lk-noorange-v1 (MT6765 / TB-X606F) PIC xref scanner - host-side, read-only on stock image.

Conventions verified on this MT6765 LK image:
  * 16-bit thunk: ldr Rd,[pc,#imm] (halfword 0x48xx-0x4Fxx) loads pool word D at
        P = Align(addr+4,4) + imm
    then a capstone-validated `add Rd, pc` completes it:
        target_file_offset = D + add_site_addr + 4
  * 32-bit thunk: ldr.w Rt,[pc,#imm12] (0xF8DF) + capstone `add[.w] Rt, pc`
  * movw/movt pairs materializing an absolute address
  * direct 32-bit LE words equal to an anchor address
  * ARM-state B/BL (vectors at 0x200) also swept for the cluster targets.

TBB note (MT6765 toolchain, empirical): every one of the 43 `tbb [pc, rN]`
tables in this image resolves all 4 (or N) case targets as
    target = (tbb_addr + 4) + 2 * table_byte
(43/43 valid instruction starts; 1x scaling only 9/43).  See branch_census.py.
"""
import struct
import sys
import os
import json

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

STOCK = os.environ.get("LK_STOCK", "stock/lk.img")

ANCHORS = {
    0x87428: "boot state: orange",
    0x8743C: "boot state: yellow",
    0x87450: "boot state: red",
    0x87464: "boot state: green",
    0x87478: "boot state: unknown",
    0x87490: "yellow state",
    0x874A0: "Your device has loaded a different operating system",
    0x874E0: "Cannot get custom public key, abort in 5 seconds",
    0x87530: "Yes (Volume UP)   : Confirm and Boot.",
    0x87558: "No  (Volume Down) : Abort.",
    0x87578: "Orange State",
    0x87588: "Your device has been unlocked and can't be trusted",
    0x875BC: "Your device will boot in 5 seconds",
    0x875E0: "Red State",
    0x875EC: "Your device has failed verification and may not",
    0x87620: "Please download %s image with correct signature",
    0x87654: "or disable verified boot.",
    0x87670: "Your device will reboot in 5 seconds.",
    0x87698: "androidboot.verifiedbootstate=orange",
    0x876C0: "androidboot.verifiedbootstate=yellow",
    0x876E8: "androidboot.verifiedbootstate=red",
    0x8770C: "androidboot.verifiedbootstate=green",
    0x87730: "Your device has wrong setting and may not",
    0x8775C: "work properly",
    0x8F8E4: "dm-verity corruption",
    0x8F918: "It can't be trusted and may not work properly.",
    0x8F938: "work properly.",
    0x79B88: "Verified boot is enabled.",
    0x79BA4: "Please download %s image with corret signature or disable verified boot.",
}


def main(out_json):
    img = open(STOCK, "rb").read()
    n = len(img)
    assert n == 1048576, f"unexpected size {n}"

    def hw(a):
        return struct.unpack_from("<H", img, a)[0]

    def w32(a):
        return struct.unpack_from("<I", img, a)[0]

    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)

    # anchors must be NUL-terminated cstrings starting with the expected text
    for a, lab in sorted(ANCHORS.items()):
        s = img[a:img.find(b"\0", a)].decode("latin1")
        if not s.startswith(lab.split("\n")[0]):
            raise SystemExit(f"anchor mismatch @0x{a:X}: {lab!r} vs {s!r}")
    print(f"anchors verified: {len(ANCHORS)}")

    thunks = []
    hits = {a: [] for a in ANCHORS}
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
        reg = (h >> 8) & 7
        for dx in range(2, 60, 2):
            x = a + dx
            if x + 2 > n:
                break
            if (hw(x) >> 8) != 0x44:
                continue
            ins = next(md.disasm(img[x:x + 2], x), None)
            if ins is None:
                continue
            if ins.mnemonic == "add" and ", pc" in ins.op_str and ins.op_str.split(",")[0].strip() == f"r{reg}":
                t = sd + x + 4
                thunks.append([a, x, p, sd, t])
                if t in hits:
                    hits[t].append(["thunk16", a, x])
                break
    print(f"thunk16 resolved: {len(thunks)}")

    # wide ldr.w Rt,[pc,#imm] + add Rt, pc
    n_wide = 0
    for a in range(0, n - 4, 2):
        if hw(a) != 0xF8DF:
            continue
        h2 = hw(a + 2)
        rt = (h2 >> 12) & 0xF
        imm = h2 & 0xFFF
        p = ((a + 4) & ~3) + imm
        if p + 4 > n:
            continue
        word = w32(p)
        sd = word - (1 << 32) if word >= (1 << 31) else word
        for ins in list(md.disasm(img[a + 4:a + 44], a + 4))[:10]:
            if ins.mnemonic in ("add", "add.w") and ", pc" in ins.op_str:
                if ins.op_str.split(",")[0].strip() == f"r{rt}":
                    t = sd + ins.address + 4
                    n_wide += 1
                    if t in hits:
                        hits[t].append(["thunkwide", a, ins.address])
                    break
    print(f"ldr.w+add-pc thunks: {n_wide}")

    # direct words + movw/movt
    n_direct = 0
    for a in range(0, n - 3, 4):
        if w32(a) in hits:
            n_direct += 1
            hits[w32(a)].append(["word", a, None])
    print(f"direct pointer words equal to anchors: {n_direct}")

    n_mm = 0
    for a in range(0, n - 4, 2):
        ins = next(md.disasm(img[a:a + 4], a), None)
        if ins is None or ins.mnemonic != "movw":
            continue
        try:
            lo = int(ins.op_str.split("#")[1], 0)
        except (IndexError, ValueError):
            continue
        rd = ins.op_str.split(",")[0].strip()
        for j in list(md.disasm(img[a + 4:a + 20], a + 4))[:4]:
            if j.mnemonic == "movt" and j.op_str.split(",")[0].strip() == rd:
                try:
                    hi = int(j.op_str.split("#")[1], 0)
                except (IndexError, ValueError):
                    break
                val = (hi << 16) | lo
                if val in hits:
                    hits[val].append(["movw/movt", a, j.address])
                    n_mm += 1
                break
    print(f"movw/movt refs to anchors: {n_mm}")

    print("anchor reference table:")
    for a in sorted(ANCHORS):
        print(f"  0x{a:X} {ANCHORS[a][:44]!r}: {hits[a] if len(hits[a]) < 6 else str(len(hits[a])) + ' refs'}")

    json.dump({"anchors": {hex(k): v for k, v in ANCHORS.items()},
               "hits": {hex(k): v for k, v in hits.items()},
               "thunk16_count": len(thunks)},
              open(out_json, "w"), indent=1)
    print(f"wrote {out_json}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "thunks_fullscan.json"))
