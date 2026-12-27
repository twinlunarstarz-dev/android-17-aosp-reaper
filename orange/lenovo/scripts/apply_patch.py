#!/usr/bin/env python3
"""lk-noorange-v1 patch builder - MT6765 / Lenovo TB-X606F LK (host-side, read-only on AndroidBackup).

Two localized in-place edits suppress the verified-boot warning UI (orange + red
screen bodies and their 5 s countdown) while every side effect, return value and
decision point stays byte-identical to stock:

  S1 @ 0x408EA  (orange-warning fn body, right after its preamble):
      old: 0b 48 78 44          (ldr r0,"Orange State"; add r0,pc)
      new: 00 20 08 bd          (movs r0,#0 ; pop {r3, pc})
      Effect: preamble helpers (0x30320/0x30314/div2/0x302d8) KEPT; three screen
      lines, TOPRGU feed (0x70AC), mdelay(0x1388=5000) (0x4A9C), second feed SKIPPED;
      returns 0 exactly like stock.

  S2 @ 0x4097A  (red-warning fn body, right after its preamble):
      old: 19 48 78 44 ef f7 97 fc  (ldr r0,"Red State"; add r0,pc; bl print 0x302B0)
      new: 4f f0 ff 30 09 b0 f0 bd  (mov.w r0,#-1 ; add sp,#0x24 ; pop {r4-r7, pc})
      Effect: preamble incl. '%s' reason formatting KEPT; six text lines, TOPRGU
      feed, mdelay(5000), second feed SKIPPED; returns -1 via its own stock
      epilogue bytes (identical frame restore: the fn does sub sp,#0x24 / push r4-r7,lr).

Every new byte is copied verbatim from instructions already present in the SAME
function of stock:
  S1: 0x2000 (movs r0,#0)    stock @0x40912 (fn's own exit)
      0xBD08 (pop {r3,pc})   stock @0x40914 (fn's own exit)
  S2: 4F F0 FF 30            stock @0x409BC (fn's own exit, mov.w r0,#-1)
      09 B0 (add sp,#0x24)   stock @0x409C0 (fn's own exit)
      F0 BD (pop {r4-r7,pc}) stock @0x409C2 (fn's own exit)
No cave, no new code references, no watchdog constants, no timing loops.
"""
import hashlib
import json
import sys
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STOCK = os.environ.get("LK_STOCK", "stock/lk.img")
OUT_IMG = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "lk-noorange-v1.img")
OUT_MANIFEST = sys.argv[2] if len(sys.argv) > 2 else str(ROOT / "PATCH-MANIFEST.json")

STOCK_SHA = "17598472eddedcd0d4c5d4a926b81b1cf015f928b37b1019c463a4ed20385055"
SIZE = 1048576

EDITS = [
    {
        "id": "S1",
        "offset": 0x408EA,
        "old": bytes([0x0B, 0x48, 0x78, 0x44]),
        "new": bytes([0x00, 0x20, 0x08, 0xBD]),
        "fn": "orange_warning_ui_fn@0x408D4",
        "rationale": "Skip 3x print_text (Orange-State trio) + TOPRGU feed + mdelay(5000) + TOPRGU feed; keep preamble; return 0 identically to stock.",
    },
    {
        "id": "S2",
        "offset": 0x4097A,
        "old": bytes([0x19, 0x48, 0x78, 0x44, 0xEF, 0xF7, 0x97, 0xFC]),
        "new": bytes([0x4F, 0xF0, 0xFF, 0x30, 0x09, 0xB0, 0xF0, 0xBD]),
        "fn": "red_warning_ui_fn@0x40924",
        "rationale": "Skip 6x print_text (Red-State lines + countdown) + TOPRGU feed + mdelay(5000) + TOPRGU feed; keep preamble; restore frame and return -1 identically to stock exit.",
    },
]


def main():
    img = bytearray(open(STOCK, "rb").read())
    sha = hashlib.sha256(bytes(img)).hexdigest()
    assert len(img) == SIZE, f"stock size unexpected: {len(img)}"
    assert sha == STOCK_SHA, f"stock sha mismatch: {sha}"
    print(f"[preflight] stock sha256 {sha} PASS; size {len(img)} PASS")

    for e in EDITS:
        off, old, new = e["offset"], e["old"], e["new"]
        cur = bytes(img[off:off + len(old)])
        assert cur == old, f"{e['id']}: pre-state mismatch at 0x{off:X}: {cur.hex(' ')} != {old.hex(' ')}"
        img[off:off + len(old)] = new
        print(f"[edit {e['id']}] 0x{off:X}: {old.hex(' ')} -> {new.hex(' ')} OK")

    out = bytes(img)
    assert len(out) == SIZE
    with open(OUT_IMG, "wb") as f:
        f.write(out)
    patched_sha = hashlib.sha256(out).hexdigest()
    print(f"[built] {OUT_IMG} sha256 {patched_sha}")

    # reverse-patch self check (in memory): new -> old everywhere
    rev = bytearray(out)
    for e in EDITS:
        off, old, new = e["offset"], e["old"], e["new"]
        assert bytes(rev[off:off + len(new)]) == new
        rev[off:off + len(old)] = old
    rev_sha = hashlib.sha256(bytes(rev)).hexdigest()
    assert rev_sha == STOCK_SHA, f"reverse patch sha mismatch {rev_sha}"
    print(f"[reverse-patch] sha256 {rev_sha} == stock PASS")

    manifest = {
        "artifact": OUT_IMG,
        "device": "Lenovo Tab M10 FHD TB-X606F (achilles6_row_wifi), MT6765/MT8768",
        "base": {"path": STOCK, "sha256": STOCK_SHA, "size": SIZE},
        "patched_sha256": patched_sha,
        "edits": [
            {k: (v.hex(" ") if isinstance(v, bytes) else (hex(v) if isinstance(v, int) else v))
             for k, v in e.items()}
            for e in EDITS
        ],
        "encoding_provenance": {
            "S1_movs_r0_0": "halfword 0x2000 - stock @0x40912 (orange fn own exit)",
            "S1_pop_r3_pc": "halfword 0xBD08 - stock @0x40914 (orange fn own exit)",
            "S2_mov_w_r0_minus1": "bytes 4F F0 FF 30 - stock @0x409BC (red fn own exit)",
            "S2_add_sp_0x24": "halfword 0xB009 - stock @0x409C0 (red fn own exit)",
            "S2_pop_r4_r7_pc": "halfword 0xBDF0 - stock @0x409C2 (red fn own exit)",
        },
        "semantics": {
            "state_enum": {"0": "green", "1": "yellow", "2": "orange", "3": "red",
                           ">3": "unknown (log) / default-return-0 (dispatcher)"},
            "state_enum_note": "MT6765 LK enum differs from MT6735 PadPro LK: 1=yellow, 2=orange (PadPro: 1=orange, 2=yellow). Proven from both tbb dispatchers (2x table rule).",
            "tbb_rule": "target = (tbb_addr + 4) + 2*table_byte (43/43 tables valid; 1x only 9/43)",
            "decision_points_untouched": [
                "warning_dispatcher@0x409F8",
                "prop_append_fn@0x40A3C",
                "log_boot_state_fn@0x40848",
                "caller_seq@0x53608 (calls at 0x53760/0x53830/0x5383a/0x53852)",
                "dm_verity_corruption_ui@0x53508 (separate screen, intentionally untouched)",
            ],
            "return_contracts": {"orange_warning_ui_fn": 0, "red_warning_ui_fn": -1},
        },
    }
    with open(OUT_MANIFEST, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"[manifest] {OUT_MANIFEST} written")
    return 0


if __name__ == "__main__":
    sys.exit(main())