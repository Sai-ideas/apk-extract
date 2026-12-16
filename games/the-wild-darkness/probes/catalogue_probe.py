"""Reproducible static probe for The Wild Darkness 1.4.31 content catalogue.

Scans extracted/the-wild-darkness/lua/media/script/data/*.lua to generate structured
metadata JSON at games/the-wild-darkness/evidence/catalogue-summary.json (no full raw dumps).

Usage:
    uv run games/the-wild-darkness/probes/catalogue_probe.py
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

EXPECTED_XAPK_SHA256 = "4c9d0ae74dac44c856aea7e147b1cd74677d8904392bda21f9553a97732640ce"
PROJECT_ROOT = Path(__file__).resolve().parents[3]
XAPK_PATH = PROJECT_ROOT / "apks" / "the-wild-darkness.xapk"
DATA_DIR = PROJECT_ROOT / "extracted" / "the-wild-darkness" / "lua" / "media" / "script" / "data"
OUT_PATH = PROJECT_ROOT / "games" / "the-wild-darkness" / "evidence" / "catalogue-summary.json"

ESCAPE_RE = re.compile(r"(?:\\\d{1,3})+")
ENTRY_RE = re.compile(r'^\["([^"]+)"\]=\{(.*)\},?\s*$', re.M)


def dec(text: str) -> str:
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


def field(body: str, key: str, default: str = "") -> str:
    m = re.search(rf'(?:\["{re.escape(key)}"\]|{re.escape(key)})="([^"]*)"', body)
    if m:
        return m.group(1)
    m = re.search(rf'(?:\["{re.escape(key)}"\]|{re.escape(key)})=([^,}}]+)', body)
    return m.group(1).strip() if m else default


def main() -> int:
    if not DATA_DIR.is_dir():
        print(f"ERROR: extracted Lua data directory not found: {DATA_DIR}", file=sys.stderr)
        return 1

    xapk_sha = sha256_file(XAPK_PATH) if XAPK_PATH.is_file() else None

    # 1. Skills (24)
    st = dec((DATA_DIR / "skilltable.lua").read_text(encoding="utf-8"))
    skills = []
    for m in ENTRY_RE.finditer(st):
        k, b = m.group(1), m.group(2)
        if k.endswith(("/E", "/H")):
            continue
        skills.append({
            "id": k,
            "name_zh": field(b, "name_zh", k),
            "name_en": field(b, "name_en"),
            "cd": field(b, "쿨타임", "-"),
            "desc_zh": field(b, "설명_zh").replace("\\n", " "),
        })

    # 2. Learnable Magic Spells (from spelltable.lua where *소모에너지 exists)
    sp = dec((DATA_DIR / "spelltable.lua").read_text(encoding="utf-8"))
    spells = []
    total_spell_entries = 0
    for m in ENTRY_RE.finditer(sp):
        k, b = m.group(1), m.group(2)
        if k.endswith(("/E", "/H")):
            continue
        total_spell_entries += 1
        ep = field(b, "*소모에너지")
        if ep:
            spells.append({
                "id": k,
                "name_zh": field(b, "name_zh", k),
                "name_en": field(b, "name_en"),
                "element": field(b, "속성", field(b, "마법속성", "-")),
                "ep_formula": ep,
                "range": field(b, "*타겟 범위", "-"),
                "desc_zh": field(b, "설명_zh").replace("\\n", " "),
            })

    # 3. Options / Affixes (optiontable.lua)
    opt = dec((DATA_DIR / "optiontable.lua").read_text(encoding="utf-8"))
    affixes = []
    affix_polarity = Counter()
    for m in ENTRY_RE.finditer(opt):
        k, b = m.group(1), m.group(2)
        if k.endswith(("/E", "/H")):
            continue
        pol = field(b, "등급", field(b, "성향", field(b, "계열", "unknown")))
        # Check actual polarity field name (좋음/중간/나쁨)
        pm = re.search(r'\["([^"]+)"\]="(좋음|중간|나쁨)"', b)
        if pm:
            pol = pm.group(2)
        affix_polarity[pol] += 1
        affixes.append({
            "id": k,
            "name_zh": field(b, "name_zh", k),
            "name_en": field(b, "name_en"),
            "polarity": pol,
            "effect1": field(b, "효과1"),
            "effect2": field(b, "효과2"),
            "desc_zh": field(b, "설명_zh").replace("\\n", " "),
        })

    # 4. Items (potions, scrolls, category counts)
    it = dec((DATA_DIR / "itemtable.lua").read_text(encoding="utf-8"))
    item_cats = Counter()
    potions = []
    scrolls = []
    for m in ENTRY_RE.finditer(it):
        k, b = m.group(1), m.group(2)
        if k.endswith(("/E", "/H")):
            continue
        kind = field(b, "종류", "(other)")
        item_cats[kind] += 1
        if kind == "물약":
            potions.append({"id": k, "name_zh": field(b, "name_zh", k), "desc_zh": field(b, "설명_zh").replace("\\n", " ")})
        elif kind in ("주문서", "꿈 주문서"):
            scrolls.append({"id": k, "kind": kind, "name_zh": field(b, "name_zh", k), "desc_zh": field(b, "설명_zh").replace("\\n", " ")})

    # 5. Cooking & Recipes counts
    ck = dec((DATA_DIR / "cooktable.lua").read_text(encoding="utf-8"))
    cook_count = sum(1 for m in ENTRY_RE.finditer(ck) if not m.group(1).endswith(("/E", "/H")))
    rc = dec((DATA_DIR / "recipetable.lua").read_text(encoding="utf-8"))
    recipe_cats = Counter()
    for m in ENTRY_RE.finditer(rc):
        k, b = m.group(1), m.group(2)
        if k.endswith(("/E", "/H")):
            continue
        recipe_cats[field(b, "분류", field(b, "제작대", "(other)"))] += 1

    # 6. Classes (17)
    jt = dec((DATA_DIR / "jobtable.lua").read_text(encoding="utf-8"))
    classes = []
    for m in re.finditer(r"\[(\d+)\]=\{(.*?)\},?\s*$", jt, re.M):
        idx, b = int(m.group(1)), m.group(2)
        classes.append({
            "id": idx,
            "name_zh": field(b, "name_zh"),
            "name_en": field(b, "name_en"),
            "stats": {
                "STR": int(field(b, "힘", "0") or 0),
                "AGI": int(field(b, "민", "0") or 0),
                "VIT": int(field(b, "체", "0") or 0),
                "INT": int(field(b, "지", "0") or 0),
                "LUK": int(field(b, "운", "0") or 0),
            },
            "skills": [field(b, "스킬1"), field(b, "스킬2"), field(b, "스킬3")],
            "class_skill": field(b, "패시브스킬"),
        })

    # 7. Totems (63)
    tt = dec((DATA_DIR / "totemtable.lua").read_text(encoding="utf-8"))
    totems = []
    for m in ENTRY_RE.finditer(tt):
        k, b = m.group(1), m.group(2)
        if k.endswith(("/E", "/H")):
            continue
        totems.append({
            "id": k,
            "name_zh": field(b, "name_zh", k),
            "name_en": field(b, "name_en"),
            "category": field(b, "분류"),
            "grade": field(b, "등급"),
            "desc_zh": field(b, "설명_zh").replace("\\n", " "),
        })

    # 8. Regional Monster Spawns (from spawntable.lua array entries)
    sw = dec((DATA_DIR / "spawntable.lua").read_text(encoding="utf-8"))
    mt = dec((DATA_DIR / "monstertable.lua").read_text(encoding="utf-8"))
    mon_zh = {}
    mon_boss = set()
    for m in ENTRY_RE.finditer(mt):
        k, b = m.group(1), m.group(2)
        if k.endswith(("/E", "/H")):
            continue
        mon_zh[k] = field(b, "name_zh", k)
        if field(b, "보스") == "true" or "보스" in field(b, "종류"):
            mon_boss.add(k)

    region_monsters: dict[str, set[str]] = defaultdict(set)
    for m in re.finditer(r"^\[\d+\]=\{(.*)\},?\s*$", sw, re.M):
        b = m.group(1)
        reg_m = re.search(r'\["지역"\]=(\{[^}]*\}|"[^"]+")', b)
        if not reg_m:
            regions = ["(通用)"]
        else:
            regions = re.findall(r'"([^"]+)"', reg_m.group(1))
        spawned = re.findall(r'\["생성\d+"\]="([^"]+)"', b)
        for r in regions:
            for mk in spawned:
                if mk in mon_zh:
                    region_monsters[r].add(mon_zh[mk])

    result = {
        "game": "The Wild Darkness",
        "version": "1.4.31",
        "expected_xapk_sha256": EXPECTED_XAPK_SHA256,
        "verified_xapk_sha256": xapk_sha,
        "counts": {
            "skills": len(skills),
            "spelltable_total": total_spell_entries,
            "learnable_magic_spells": len(spells),
            "affixes": len(affixes),
            "affix_polarity": dict(affix_polarity),
            "items_total": sum(item_cats.values()),
            "item_categories": dict(item_cats.most_common(35)),
            "potions": len(potions),
            "scrolls": len(scrolls),
            "cook_recipes": cook_count,
            "craft_recipes_by_category": dict(recipe_cats.most_common(25)),
            "classes": len(classes),
            "totems": len(totems),
            "monsters_total": len(mon_zh),
            "boss_monsters": len(mon_boss),
            "spawn_regions": len(region_monsters),
        },
        "skills": skills,
        "learnable_magic_spells": spells,
        "potions": potions,
        "scrolls": scrolls,
        "classes": classes,
        "totems": totems,
        "affix_polarity_counts": dict(affix_polarity),
        "regional_monsters": {r: sorted(ms) for r, ms in sorted(region_monsters.items())},
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_PATH}")
    print("Counts:", json.dumps(result["counts"], ensure_ascii=False)[:600])
    return 0


if __name__ == "__main__":
    sys.exit(main())
