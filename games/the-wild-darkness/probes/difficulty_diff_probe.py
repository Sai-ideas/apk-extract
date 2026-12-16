"""Reproducible static probe for Easy (/E), Normal (base), and Hard (/H) difficulty overrides
in The Wild Darkness 1.4.31.

Verifies source XAPK SHA-256 (when present) and scans extracted/the-wild-darkness/lua/media/script/data/*.lua
to emit structured metadata JSON to games/the-wild-darkness/evidence/difficulty-diff.json.

Usage:
    uv run games/the-wild-darkness/probes/difficulty_diff_probe.py
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

EXPECTED_XAPK_SHA256 = "4c9d0ae74dac44c856aea7e147b1cd74677d8904392bda21f9553a97732640ce"
PROJECT_ROOT = Path(__file__).resolve().parents[3]
XAPK_PATH = PROJECT_ROOT / "apks" / "the-wild-darkness.xapk"
DATA_DIR = PROJECT_ROOT / "extracted" / "the-wild-darkness" / "lua" / "media" / "script" / "data"
OUT_PATH = PROJECT_ROOT / "games" / "the-wild-darkness" / "evidence" / "difficulty-diff.json"

ESCAPE_RE = re.compile(r"(?:\\\d{1,3})+")
ENTRY_RE = re.compile(r'^\["([^"]+)"\]=(.+?),?\s*$', re.M)


def decode_lua_escapes(text: str) -> str:
    def _repl(m: re.Match[str]) -> str:
        nums = [int(x) for x in re.findall(r"\\(\d{1,3})", m.group(0))]
        return bytes(nums).decode("utf-8", "replace")

    return ESCAPE_RE.sub(_repl, text)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    if not DATA_DIR.is_dir():
        print(f"ERROR: extracted Lua data directory not found: {DATA_DIR}", file=sys.stderr)
        return 1

    xapk_sha = sha256_file(XAPK_PATH) if XAPK_PATH.is_file() else None
    if xapk_sha and xapk_sha != EXPECTED_XAPK_SHA256:
        print(f"WARNING: XAPK SHA-256 mismatch: {xapk_sha} != {EXPECTED_XAPK_SHA256}", file=sys.stderr)

    per_table = {}
    const_diffs = {"E": {}, "H": {}}
    eval_diffs = {"E": {}, "H": {}}

    for lua_file in sorted(DATA_DIR.glob("*.lua")):
        txt = decode_lua_escapes(lua_file.read_text(encoding="utf-8"))
        entries = {m.group(1): m.group(2).strip() for m in ENTRY_RE.finditer(txt)}

        e_changed = []
        h_changed = []
        e_only = []
        h_only = []

        for k, v in entries.items():
            if k.endswith("/E"):
                base_k = k[:-2]
                bv = entries.get(base_k)
                if bv is None:
                    e_only.append(base_k)
                elif v != bv and v != '"-"':
                    e_changed.append(base_k)
                    if lua_file.name == "consttable.lua":
                        const_diffs["E"][base_k] = {"N": bv, "E": v}
                    elif lua_file.name == "evaltable.lua":
                        eval_diffs["E"][base_k] = {"N": bv, "E": v}
            elif k.endswith("/H"):
                base_k = k[:-2]
                bv = entries.get(base_k)
                if bv is None:
                    h_only.append(base_k)
                elif v != bv and v != '"-"':
                    h_changed.append(base_k)
                    if lua_file.name == "consttable.lua":
                        const_diffs["H"][base_k] = {"N": bv, "H": v}
                    elif lua_file.name == "evaltable.lua":
                        eval_diffs["H"][base_k] = {"N": bv, "H": v}

        if e_changed or h_changed or e_only or h_only:
            per_table[lua_file.name] = {
                "E_changed": len(e_changed),
                "H_changed": len(h_changed),
                "E_only": len(e_only),
                "H_only": len(h_only),
            }

    result = {
        "game": "The Wild Darkness",
        "version": "1.4.31",
        "expected_xapk_sha256": EXPECTED_XAPK_SHA256,
        "verified_xapk_sha256": xapk_sha,
        "tables_with_overrides": per_table,
        "consttable_diffs": const_diffs,
        "evaltable_diffs": eval_diffs,
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({len(per_table)} tables, evaltable E={len(eval_diffs['E'])}, H={len(eval_diffs['H'])})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
