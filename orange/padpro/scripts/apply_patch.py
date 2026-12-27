#!/usr/bin/env python3
"""lk-noorange-v1 patch builder (host-side, read-only on AndroidBackup).

Two localized in-place edits suppress the verified-boot warning UI entirely
while preserving every side effect, return value, and decision point:

  S1 @ 0x23AA (orange-warning fn B body, after preamble):
      old: 0b 48 78 44                 (ldr r0,"Orange State"; add r0,pc; bl print)
      new: 00 20 08 bd                 (movs r0,#0 ; pop {pc})  == stock epilogue shape
      Effect: preamble helpers + conditional cell stores KEPT; three orange
      text lines, TOPRGU feed, mdelay(0x1388=5000ms), TOPRGU feed SKIPPED;
      returns 0 exactly like stock B.

  S2 @ 0x23FA (red-warning fn C body, after preamble):
      old: 0d 48 78 44 2c f0           (ldr r0,"Red State"; add r0,pc; bl print-prefix)
      new: 4f f0 ff 30 08 bd           (mov.w r0,#-1 ; pop {pc}) == stock C epilogue shape
      Effect: preamble kept; red text lines + countdown + feeds SKIPPED;
      returns -1 exactly like stock C (dispatcher overrides to -1 anyway).

Every new byte is copied verbatim from instructions already present in the
same image (movs r0,#0 = 0x2000 e.g. @0x2346; pop {pc}-frame = 0xBD08 e.g.
@0x23D4; mov.w r0,#-1 = F04F 30FF e.g. @0x242A/@0x2458). No cave, no new
references, no watchdog constants, no timing loops.
"""
import hashlib
import json
import struct
import sys
import os

STOCK = os.environ.get("LK_STOCK", "stock/lk.img")
OUT_IMG = sys.argv[1] if len(sys.argv) > 1 else "lk-noorange-v1.img"
OUT_MANIFEST = sys.argv[2] if len(sys.argv) > 2 else "PATCH-MANIFEST.json"

STOCK_SHA = "19d5efb23a0ba28942ab18807bbc465dbb7d2dbecfbb46e223e8b38d533d94ef"

EDITS = [
    {
        "id": "S1",
        "offset": 0x23AA,
        "old": bytes([0x0B, 0x48, 0x78, 0x44]),
        "new": bytes([0x00, 0x20, 0x08, 0xBD]),
        "fn": "orange_ui_fn_B",
        "rationale": "Skip 3x print_text(Orange-State trio) + TOPRGU feed + mdelay(5000) + TOPRGU feed; keep preamble (0x2F224/0x2F214/div2/0x2F1D0 conditional stores) and return 0 identically to stock.",
    },
    {
        "id": "S2",
        "offset": 0x23FA,
        "old": bytes([0x0D, 0x48, 0x78, 0x44, 0x2C, 0xF0]),
        "new": bytes([0x4F, 0xF0, 0xFF, 0x30, 0x08, 0xBD]),
        "fn": "red_ui_fn_C",
        "rationale": "Skip 3x print_text(Red-State trio + countdown) + TOPRGU feed + mdelay(5000) + TOPRGU feed; keep preamble; return -1 identically to stock C exit (0x242A)." ,
    },
]


def main():
    img = bytearray(open(STOCK, "rb").read())
    assert len(img) == 2097152, f"stock size unexpected: {len(img)}"
    sha = hashlib.sha256(bytes(img)).hexdigest()
    assert sha == STOCK_SHA, f"stock sha mismatch: {sha}"
    print(f"[preflight] stock sha256 {sha} PASS; size {len(img)} PASS")

    for e in EDITS:
        off, old, new = e["offset"], e["old"], e["new"]
        cur = bytes(img[off:off + len(old)])
        assert cur == old, f"{e['id']}: pre-state mismatch at 0x{off:X}: {cur.hex(' ')} != {old.hex(' ')}"
        img[off:off + len(old)] = new
        print(f"[edit {e['id']}] 0x{off:X}: {old.hex(' ')} -> {new.hex(' ')} OK")

    out = bytes(img)
    assert len(out) == 2097152
    with open(OUT_IMG, "wb") as f:
        f.write(out)
    patched_sha = hashlib.sha256(out).hexdigest()
    print(f"[built] {OUT_IMG} sha256 {patched_sha}")

    manifest = {
        "artifact": OUT_IMG,
        "base": {"path": STOCK, "sha256": STOCK_SHA, "size": 2097152},
        "patched_sha256": patched_sha,
        "edits": [
            {k: (v.hex(" ") if isinstance(v, bytes) else (hex(v) if isinstance(v, int) else v))
             for k, v in e.items()}
            for e in EDITS
        ],
        "encoding_provenance": {
            "movs_r0_0": "halfword 0x2000, occurrences in stock e.g. 0x2346/0x2352/0x235E",
            "pop_frame": "halfword 0xBD08, stock epilogues e.g. 0x2348/0x23D4/0x242E",
            "mov_w_r0_minus1": "bytes 4F F0 FF 30, stock e.g. 0x242A (fn C own exit) / 0x2458 (dispatcher)",
        },
        "semantics": {
            "state_enum": {"0": "green", "1": "orange", "2": "yellow", "3": "red", ">3": "unknown"},
            "decision_points_untouched": ["warning_dispatcher@0x2440", "log_boot_state_fn@0x2328", "prop_append_fn@0x2470", "caller_seq@0x24FA-0x2512"],
            "return_contracts": {"orange_ui_fn_B": 0, "red_ui_fn_C": -1},
        },
    }
    with open(OUT_MANIFEST, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"[manifest] {OUT_MANIFEST} written")
    return 0


if __name__ == "__main__":
    sys.exit(main())