#!/usr/bin/env python3
"""Thumb disassembly of a file-offset region with annotated PIC-thunk resolution."""
import struct, sys
import os
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

STOCK = os.environ.get("LK_STOCK", "stock/lk.img")

def main(start, end):
    img = open(STOCK, "rb").read()
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    md.detail = True
    for insn in md.disasm(img[start:end], start):
        note = ""
        h = insn.bytes[0] | (insn.bytes[1] << 8) if len(insn.bytes) >= 2 else 0
        if insn.mnemonic == "ldr" and "[pc" in insn.op_str:
            imm = int(insn.op_str.split("#")[1].rstrip("]"), 0) if "#" in insn.op_str else 0
            p = ((insn.address + 4) & ~3) + imm
            word = struct.unpack_from("<I", img, p)[0]
            sd = word - (1 << 32) if word >= (1 << 31) else word
            note = f"  ; pool@0x{p:X} D={sd}"
        print(f"0x{insn.address:05X}: {insn.bytes.hex(' '):<16} {insn.mnemonic:<8} {insn.op_str}{note}")

if __name__ == "__main__":
    main(int(sys.argv[1], 0), int(sys.argv[2], 0))
