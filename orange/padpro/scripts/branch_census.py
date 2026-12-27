#!/usr/bin/env python3
"""Capstone linear-sweep branch/call census over the LK code region.

Collects every direct bl/blx/b/b.w target in 0x0..0x57000 and reports
callers of the verified-boot cluster functions, plus reachability notes.
Read-only on the stock image.
"""
import struct
import sys
import os
from collections import defaultdict
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

STOCK = os.environ.get("LK_STOCK", "stock/lk.img")
FUNCS = {
    0x2328: "log_boot_state_fn",
    0x2394: "orange_ui_fn_B",
    0x23E4: "red_ui_fn_C",
    0x2440: "warning_dispatcher",
    0x2470: "prop_append_fn",
    0x2F1A8: "print_text_helper",
    0x2F1D0: "delay_helper",
    0x2F214: "pre_helper_1",
    0x2F224: "pre_helper_2",
    0x2F414: "printk_like",
    0x4364: "mdelay_like",
    0xB900: "toprgu_feed",
    0x19A04: "cmdline_append",
}


def main():
    img = open(STOCK, "rb").read()
    end = 0x57000
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    callers = defaultdict(list)
    taken = 0
    a = 0
    while a < end:
        chunk = img[a:a + 4]
        insn = next(md.disasm(chunk, a), None)
        if insn is None:
            a += 2
            continue
        m, ops = insn.mnemonic, insn.op_str
        tgt = None
        if m in ("bl", "blx") and ops.startswith("#"):
            tgt = int(ops[1:], 0)
        elif m == "b" and ops.startswith("#") and len(insn.bytes) == 4:
            tgt = int(ops[1:], 0)
        elif m == "b" and ops.startswith("#"):
            tgt = int(ops[1:], 0)
        if tgt is not None:
            taken += 1
            if tgt in FUNCS:
                callers[tgt].append((a, m))
        a += insn.size

    print(f"total direct branch/call instructions swept: {taken}")
    for f, name in sorted(FUNCS.items()):
        cs = callers.get(f, [])
        print(f"0x{f:X} {name}: {len(cs)} direct refs")
        for site, m in cs:
            print(f"    {m} @0x{site:X}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
