#!/usr/bin/env python3
"""Thumb disassembly of a stock file-offset region with annotated PIC-thunk resolution."""
import struct
import sys
import os

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

STOCK = os.environ.get("LK_STOCK", "stock/lk.img")


def cstr(img, a):
    e = img.find(b"\0", a)
    if e < 0 or e - a > 90:
        return None
    b = img[a:e]
    if b and all(32 <= c < 127 or c in (10, 13) for c in b):
        return b.decode()
    return None


def main(start, end):
    img = open(STOCK, "rb").read()
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    md.skipdata = True
    for ins in md.disasm(img[start:end], start):
        note = ""
        if "[pc" in ins.op_str and "#" in ins.op_str:
            try:
                imm = int(ins.op_str.split("#")[1].split("]")[0], 0)
            except ValueError:
                imm = None
            if imm is not None:
                p = ((ins.address + 4) & ~3) + imm
                if 0 <= p < len(img) - 4:
                    w = struct.unpack_from("<I", img, p)[0]
                    sd = w - (1 << 32) if w >= (1 << 31) else w
                    note = f"  ; pool@0x{p:X} D={sd}"
                    if ins.mnemonic.startswith("ldr") and ins.op_str.startswith("r"):
                        rd = ins.op_str.split(",")[0].strip()
                        nxt = list(md.disasm(img[ins.address + ins.size:ins.address + ins.size + 24], ins.address + ins.size))
                        for j in nxt[:6]:
                            if j.mnemonic in ("add", "add.w") and j.op_str.startswith(rd + ", pc"):
                                t = sd + j.address + 4
                                s = cstr(img, t) if 0 <= t < len(img) else None
                                note += f" -> str@0x{t:X} {s!r}" if s else f" -> target@0x{t:X}"
                                break
                    elif ins.mnemonic.startswith("ldr.w") and ins.op_str.startswith("r"):
                        rd = ins.op_str.split(",")[0].strip()
                        nxt = list(md.disasm(img[ins.address + ins.size:ins.address + ins.size + 24], ins.address + ins.size))
                        for j in nxt[:6]:
                            if j.mnemonic in ("add", "add.w") and j.op_str.startswith(rd + ", pc"):
                                t = sd + j.address + 4
                                s = cstr(img, t) if 0 <= t < len(img) else None
                                note += f" -> str@0x{t:X} {s!r}" if s else f" -> target@0x{t:X}"
                                break
        print(f"0x{ins.address:05X}: {ins.bytes.hex(' '):<12} {ins.mnemonic:<8} {ins.op_str}{note}")


if __name__ == "__main__":
    main(int(sys.argv[1], 0), int(sys.argv[2], 0))
