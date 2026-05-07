#!/usr/bin/env python3
"""
Crimson Desert Game Database Tool for Hermes Agent.

Exposes a single `crimson_desert_lookup` function with action-based dispatch.
All queries use parameterized SQL templates — no raw SQL generation needed by the LLM.
"""

import json
import logging
import os
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any, Optional

log = logging.getLogger("crimson_desert")
log.addHandler(logging.StreamHandler(sys.stderr))
log.setLevel(logging.DEBUG)

# ─── Config ──────────────────────────────────────────────────────────────────

DEFAULT_DB_PATH = Path(
    os.environ.get(
        "CRIMSON_DESERT_DB",
        str(Path.home() / ".hermes" / "data" / "crimson_desert.db"),
    )
).expanduser()

ALLOWED_TABLES = {
    "weapons", "weapon_refinement", "armor", "armor_refinement",
    "shields", "shield_refinement", "accessories", "abyss_gears", "ammunition",
    "skills", "bosses", "boss_drops", "quests",
    "recipes_cooking", "recipes_alchemy", "recipes_crafting", "recipes_dye",
    "materials", "consumables",
    "locations", "fast_travel", "sealed_artifacts", "hidden_bells",
    "npcs", "shops", "shop_items", "factions",
    "mounts", "mount_gear", "creatures", "pets",
    "builds", "farming_routes", "achievements",
    "camp_buildings", "dispatch_missions",
}

MAX_RESULTS = 10
MAX_RAW_RESULTS = 10


# ─── Database Connection ─────────────────────────────────────────────────────

def _get_conn(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Get a SQLite connection with row_factory."""
    path = Path(db_path).expanduser() if db_path else DEFAULT_DB_PATH
    if not path.exists():
        raise FileNotFoundError(
            f"Crimson Desert database not found at {path}. "
            "Set CRIMSON_DESERT_DB or pass --db /path/to/crimson_desert.db."
        )
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _query(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> list[dict]:
    """Execute a query and return list of dicts."""
    try:
        cursor = conn.execute(sql, params)
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as e:
        log.error(f"SQL error: {e}\nQuery: {sql}\nParams: {params}")
        return []


def _like(term: str) -> str:
    """Wrap a search term for LIKE matching."""
    return f"%{term}%"


# ─── Formatters ──────────────────────────────────────────────────────────────

def _fmt_weapon(w: dict) -> str:
    parts = [f"\u2694\ufe0f {w['name']}"]
    tags = []
    if w.get("type"): tags.append(w["type"].replace("_", " ").title())
    if w.get("subtype"): tags.append(w["subtype"].replace("_", " "))
    if tags: parts.append(f"Type: {' | '.join(tags)}")
    stats = []
    if w.get("base_attack"): stats.append(f"ATK {w['base_attack']}")
    if w.get("attack_speed"): stats.append(f"SPD {w['attack_speed']}")
    if w.get("crit_rate"): stats.append(f"Crit {w['crit_rate']}")
    if stats: parts.append(" | ".join(stats))
    if w.get("rarity") and w["rarity"] != "common": parts.append(f"Rarity: {w['rarity'].title()}")
    if w.get("character_restriction") and w["character_restriction"] != "all":
        parts.append(f"Character: {w['character_restriction'].title()}")
    if w.get("acquisition"): parts.append(f"Acquisition: {w['acquisition']}")
    if w.get("location_found"): parts.append(f"Location: {w['location_found']}")
    if w.get("signature_ability"): parts.append(f"Signature: {w['signature_ability']}")
    if w.get("description"): parts.append(w["description"])
    return "\n".join(parts)


def _fmt_armor(a: dict) -> str:
    parts = [f"\U0001f6e1\ufe0f {a['name']}"]
    if a.get("slot"): parts.append(f"Slot: {a['slot'].title()}")
    if a.get("base_defense"): parts.append(f"DEF: {a['base_defense']}")
    if a.get("set_name"): parts.append(f"Set: {a['set_name']}")
    if a.get("acquisition"): parts.append(f"Acquisition: {a['acquisition']}")
    if a.get("location_found"): parts.append(f"Location: {a['location_found']}")
    if a.get("description"): parts.append(a["description"])
    return "\n".join(parts)


def _fmt_skill(s: dict) -> str:
    parts = [f"\u2728 {s['name']}"]
    if s.get("character"): parts.append(f"Character: {s['character'].title()}")
    tags = []
    if s.get("branch"): tags.append(s["branch"].title())
    if s.get("category"): tags.append(s["category"].replace("_", " ").title())
    if tags: parts.append(f"Tree: {' > '.join(tags)}")
    if s.get("input_command"): parts.append(f"Input: {s['input_command']}")
    costs = []
    if s.get("stamina_cost"): costs.append(f"{s['stamina_cost']} Stamina")
    if s.get("spirit_cost"): costs.append(f"{s['spirit_cost']} Spirit")
    if s.get("cost_artifacts"): costs.append(f"{s['cost_artifacts']} Abyss Artifacts")
    if costs: parts.append(f"Cost: {', '.join(costs)}")
    if s.get("unlock_requirement"): parts.append(f"Unlock: {s['unlock_requirement']}")
    if s.get("description"): parts.append(s["description"])
    if s.get("effect"): parts.append(f"Effect: {s['effect']}")
    if s.get("watch_and_learn") and s["watch_and_learn"]:
        src = s.get("watch_learn_source", "?")
        loc = s.get("watch_learn_location", "?")
        parts.append(f"Watch & Learn: Observe {src} at {loc}")
    return "\n".join(parts)


def _fmt_boss(b: dict) -> str:
    parts = [f"\U0001f480 {b['name']}"]
    tags = []
    if b.get("type"): tags.append(b["type"].title())
    if b.get("difficulty_tier"): tags.append(f"Difficulty: {b['difficulty_tier'].title()}")
    if tags: parts.append(" | ".join(tags))
    if b.get("region"): parts.append(f"Region: {b['region']}")
    if b.get("location"): parts.append(f"Location: {b['location']}")
    if b.get("chapter"): parts.append(f"Chapter: {b['chapter']}")
    stats = []
    if b.get("health"): stats.append(f"HP {b['health']:,}")
    if b.get("attack"): stats.append(f"ATK {b['attack']}")
    if stats: parts.append(" | ".join(stats))
    if b.get("phases"): parts.append(f"Phases: {b['phases']}")
    if b.get("weakness_element"): parts.append(f"Weakness (Element): {b['weakness_element']}")
    if b.get("weakness_weapon_type"): parts.append(f"Weakness (Weapon): {b['weakness_weapon_type']}")
    if b.get("attack_patterns"): parts.append(f"Patterns: {b['attack_patterns']}")
    if b.get("strategy"): parts.append(f"Strategy: {b['strategy']}")
    if b.get("rewards_text"): parts.append(f"Rewards: {b['rewards_text']}")
    if b.get("learnable_skill"): parts.append(f"Learnable Skill: {b['learnable_skill']}")
    return "\n".join(parts)


def _fmt_quest(q: dict) -> str:
    parts = [f"\U0001f4dc {q['name']}"]
    tags = []
    if q.get("type"): tags.append(q["type"].title())
    if q.get("chapter"): tags.append(f"Ch.{q['chapter']}")
    if q.get("region"): tags.append(q["region"].title())
    if tags: parts.append(" | ".join(tags))
    if q.get("giver_npc"): parts.append(f"Quest Giver: {q['giver_npc']}")
    if q.get("location"): parts.append(f"Location: {q['location']}")
    if q.get("objectives"): parts.append(f"Objectives: {q['objectives']}")
    if q.get("rewards_text"): parts.append(f"Rewards: {q['rewards_text']}")
    if q.get("prerequisites"): parts.append(f"Prerequisites: {q['prerequisites']}")
    if q.get("boss_encounter"): parts.append(f"Boss: {q['boss_encounter']}")
    if q.get("walkthrough"): parts.append(f"Walkthrough: {q['walkthrough']}")
    return "\n".join(parts)


def _fmt_location(l: dict) -> str:
    parts = [f"\U0001f4cd {l['name']}"]
    if l.get("type"): parts.append(f"Type: {l['type'].title()}")
    if l.get("region"): parts.append(f"Region: {l['region'].title()}")
    if l.get("description"): parts.append(l["description"])
    if l.get("notable_npcs"): parts.append(f"NPCs: {l['notable_npcs']}")
    if l.get("notable_items"): parts.append(f"Items: {l['notable_items']}")
    return "\n".join(parts)


def _fmt_npc(n: dict) -> str:
    parts = [f"\U0001f464 {n['name']}"]
    if n.get("role"): parts.append(f"Role: {n['role'].title()}")
    if n.get("region"): parts.append(f"Region: {n['region']}")
    if n.get("location"): parts.append(f"Location: {n['location']}")
    if n.get("faction"): parts.append(f"Faction: {n['faction']}")
    if n.get("merchant_stock_summary"): parts.append(f"Stock: {n['merchant_stock_summary']}")
    if n.get("quest_associations"): parts.append(f"Quests: {n['quest_associations']}")
    if n.get("affinity_reward"): parts.append(f"Affinity Reward: {n['affinity_reward']}")
    if n.get("description"): parts.append(n["description"])
    return "\n".join(parts)


def _fmt_mount(m: dict) -> str:
    parts = [f"\U0001f40e {m['name']}"]
    tags = []
    if m.get("type"): tags.append(m["type"].title())
    if m.get("category"): tags.append(m["category"].title())
    if tags: parts.append(" | ".join(tags))
    if m.get("speed"): parts.append(f"Speed: {m['speed']}")
    if m.get("stamina"): parts.append(f"Stamina: {m['stamina']}")
    if m.get("combat_capable"): parts.append("Combat capable: Yes")
    if m.get("acquisition"): parts.append(f"How to get: {m['acquisition']}")
    if m.get("location"): parts.append(f"Location: {m['location']}")
    if m.get("abilities"): parts.append(f"Abilities: {m['abilities']}")
    return "\n".join(parts)


def _fmt_recipe(r: dict) -> str:
    parts = [f"\U0001f372 {r.get('name', 'Unknown')}"]
    if r.get("quality_tier"): parts.append(f"Tier: {r['quality_tier']}")
    if r.get("type"): parts.append(f"Type: {r['type']}")
    if r.get("buff_effect"): parts.append(f"Effect: {r['buff_effect']}")
    if r.get("effect"): parts.append(f"Effect: {r['effect']}")
    if r.get("buff_duration") or r.get("duration"):
        parts.append(f"Duration: {r.get('buff_duration') or r.get('duration')}")
    if r.get("ingredients_text"): parts.append(f"Ingredients: {r['ingredients_text']}")
    if r.get("recipe_book_location"): parts.append(f"Recipe found at: {r['recipe_book_location']}")
    return "\n".join(parts)


def _fmt_material(m: dict) -> str:
    parts = [f"\U0001fab5 {m['name']}"]
    if m.get("type"): parts.append(f"Type: {m['type'].title()}")
    if m.get("region"): parts.append(f"Region: {m['region']}")
    if m.get("gathering_method"): parts.append(f"Gathering: {m['gathering_method']}")
    if m.get("rarity"): parts.append(f"Rarity: {m['rarity']}")
    if m.get("price"): parts.append(f"Price: {m['price']}")
    if m.get("used_in_text"): parts.append(f"Used in: {m['used_in_text']}")
    if m.get("description"): parts.append(m["description"])
    return "\n".join(parts)


def _fmt_generic(row: dict, emoji: str = "\u2022") -> str:
    parts = []
    name = row.get("name", "")
    if name:
        parts.append(f"{emoji} {name}")
    for k, v in row.items():
        if k in ("id", "name") or v is None or v == "":
            continue
        label = k.replace("_", " ").title()
        parts.append(f"{label}: {v}")
    return "\n".join(parts)


def _fmt_refinement(rows: list[dict]) -> str:
    if not rows:
        return "No refinement data available."
    lines = ["Refinement Path:"]
    lines.append(f"{'Lv':>4} | {'ATK/DEF':>8} | {'Price':>8} | Materials")
    lines.append(f"{'----':>4}-+-{'--------':>8}-+-{'--------':>8}-+----------")
    for r in rows:
        lvl = f"+{r.get('level', '?')}"
        stat = str(r.get("attack") or r.get("defense", "?"))
        price = f"{r.get('price', '?'):,}" if isinstance(r.get("price"), int) else str(r.get("price", "?"))
        mats = r.get("materials", "-")
        lines.append(f"{lvl:>4} | {stat:>8} | {price:>8} | {mats}")
    return "\n".join(lines)


def _format_results(rows: list[dict], formatter, total: int = 0) -> str:
    if not rows:
        return "No results found. Try broadening your search or using the 'search' action."
    parts = [formatter(r) for r in rows]
    result = "\n---\n".join(parts)
    if total > len(rows):
        result += f"\n\n... showing {len(rows)} of {total} results."
    return result


# ─── Action Handlers ─────────────────────────────────────────────────────────

def _weapon_search(conn: sqlite3.Connection, query: str = "", **_) -> str:
    rows = _query(conn, """
        SELECT * FROM weapons WHERE name LIKE ? OR type LIKE ? OR description LIKE ?
        ORDER BY base_attack DESC LIMIT ?
    """, (_like(query), _like(query), _like(query), MAX_RESULTS))
    return _format_results(rows, _fmt_weapon)


def _weapon_detail(conn: sqlite3.Connection, name: str = "", **_) -> str:
    rows = _query(conn, "SELECT * FROM weapons WHERE name LIKE ? LIMIT 1", (_like(name),))
    if not rows:
        return f"Weapon '{name}' not found. Try weapon_search."
    w = rows[0]
    base = _fmt_weapon(w)
    ref = _query(conn, """
        SELECT * FROM weapon_refinement WHERE weapon_id = ? ORDER BY level
    """, (w["id"],))
    return base + "\n\n" + _fmt_refinement(ref) if ref else base


def _best_weapons(conn: sqlite3.Connection, type: str = "", limit: int = 5, **_) -> str:
    if type:
        rows = _query(conn, """
            SELECT * FROM weapons WHERE type LIKE ? ORDER BY base_attack DESC LIMIT ?
        """, (_like(type), limit))
    else:
        rows = _query(conn, "SELECT * FROM weapons ORDER BY base_attack DESC LIMIT ?", (limit,))
    return _format_results(rows, _fmt_weapon)


def _armor_search(conn: sqlite3.Connection, query: str = "", **_) -> str:
    rows = _query(conn, """
        SELECT * FROM armor WHERE name LIKE ? OR slot LIKE ? OR set_name LIKE ?
        ORDER BY base_defense DESC LIMIT ?
    """, (_like(query), _like(query), _like(query), MAX_RESULTS))
    return _format_results(rows, _fmt_armor)


def _armor_detail(conn: sqlite3.Connection, name: str = "", **_) -> str:
    rows = _query(conn, "SELECT * FROM armor WHERE name LIKE ? LIMIT 1", (_like(name),))
    if not rows:
        return f"Armor '{name}' not found. Try armor_search."
    a = rows[0]
    base = _fmt_armor(a)
    ref = _query(conn, """
        SELECT * FROM armor_refinement WHERE armor_id = ? ORDER BY level
    """, (a["id"],))
    return base + "\n\n" + _fmt_refinement(ref) if ref else base


def _skill_search(conn: sqlite3.Connection, query: str = "", character: str = "", **_) -> str:
    if character:
        rows = _query(conn, """
            SELECT * FROM skills WHERE (name LIKE ? OR description LIKE ? OR category LIKE ?)
            AND character LIKE ? LIMIT ?
        """, (_like(query), _like(query), _like(query), _like(character), MAX_RESULTS))
    else:
        rows = _query(conn, """
            SELECT * FROM skills WHERE name LIKE ? OR description LIKE ? OR category LIKE ? LIMIT ?
        """, (_like(query), _like(query), _like(query), MAX_RESULTS))
    return _format_results(rows, _fmt_skill)


def _skill_tree(conn: sqlite3.Connection, character: str = "", branch: str = "", **_) -> str:
    if branch:
        rows = _query(conn, """
            SELECT * FROM skills WHERE character LIKE ? AND branch LIKE ? ORDER BY tier, name
        """, (_like(character), _like(branch)))
    else:
        rows = _query(conn, """
            SELECT * FROM skills WHERE character LIKE ? ORDER BY branch, tier, name
        """, (_like(character),))
    return _format_results(rows, _fmt_skill, len(rows))


def _watchlearn_list(conn: sqlite3.Connection, character: str = "", **_) -> str:
    if character:
        rows = _query(conn, """
            SELECT * FROM skills WHERE watch_and_learn = 1 AND character LIKE ? ORDER BY name
        """, (_like(character),))
    else:
        rows = _query(conn, "SELECT * FROM skills WHERE watch_and_learn = 1 ORDER BY character, name")
    return _format_results(rows, _fmt_skill, len(rows))


def _boss_detail(conn: sqlite3.Connection, name: str = "", **_) -> str:
    rows = _query(conn, "SELECT * FROM bosses WHERE name LIKE ? LIMIT 1", (_like(name),))
    if not rows:
        return f"Boss '{name}' not found. Try boss_list."
    b = rows[0]
    base = _fmt_boss(b)
    drops = _query(conn, "SELECT * FROM boss_drops WHERE boss_id = ?", (b["id"],))
    if drops:
        drop_lines = ["\nDrops:"]
        for d in drops:
            drop_lines.append(f"  - [{d.get('item_type', '?')}] {d['item_name']}" +
                              (f" ({d['drop_rate_note']})" if d.get("drop_rate_note") else ""))
        base += "\n".join(drop_lines)
    return base


def _boss_list(conn: sqlite3.Connection, region: str = "", type: str = "", **_) -> str:
    conditions, params = [], []
    if region:
        conditions.append("region LIKE ?")
        params.append(_like(region))
    if type:
        conditions.append("type LIKE ?")
        params.append(_like(type))
    where = " AND ".join(conditions) if conditions else "1=1"
    rows = _query(conn, f"SELECT * FROM bosses WHERE {where} ORDER BY chapter, name", tuple(params))
    return _format_results(rows, _fmt_boss, len(rows))


def _boss_drops(conn: sqlite3.Connection, name: str = "", **_) -> str:
    rows = _query(conn, "SELECT * FROM bosses WHERE name LIKE ? LIMIT 1", (_like(name),))
    if not rows:
        return f"Boss '{name}' not found."
    drops = _query(conn, "SELECT * FROM boss_drops WHERE boss_id = ?", (rows[0]["id"],))
    if not drops:
        return f"No drops recorded for {rows[0]['name']}."
    lines = [f"Drops from {rows[0]['name']}:"]
    for d in drops:
        lines.append(f"  - [{d.get('item_type', '?')}] {d['item_name']}" +
                      (f" ({d['drop_rate_note']})" if d.get("drop_rate_note") else ""))
    return "\n".join(lines)


def _quest_search(conn: sqlite3.Connection, query: str = "", **_) -> str:
    rows = _query(conn, """
        SELECT * FROM quests WHERE name LIKE ? OR objectives LIKE ? OR giver_npc LIKE ? LIMIT ?
    """, (_like(query), _like(query), _like(query), MAX_RESULTS))
    return _format_results(rows, _fmt_quest)


def _quest_detail(conn: sqlite3.Connection, name: str = "", **_) -> str:
    rows = _query(conn, "SELECT * FROM quests WHERE name LIKE ? LIMIT 1", (_like(name),))
    if not rows:
        return f"Quest '{name}' not found. Try quest_search."
    return _fmt_quest(rows[0])


def _quest_list(conn: sqlite3.Connection, type: str = "", region: str = "", chapter: str = "", **_) -> str:
    conditions, params = [], []
    if type:
        conditions.append("type LIKE ?")
        params.append(_like(type))
    if region:
        conditions.append("region LIKE ?")
        params.append(_like(region))
    if chapter:
        conditions.append("chapter LIKE ?")
        params.append(_like(chapter))
    where = " AND ".join(conditions) if conditions else "1=1"
    rows = _query(conn, f"SELECT * FROM quests WHERE {where} ORDER BY chapter, name LIMIT 30", tuple(params))
    total_row = _query(conn, f"SELECT count(*) as cnt FROM quests WHERE {where}", tuple(params))
    total = total_row[0]["cnt"] if total_row else 0
    return _format_results(rows, _fmt_quest, total)


def _recipe_search(conn: sqlite3.Connection, query: str = "", category: str = "", **_) -> str:
    results = []
    tables = {
        "cooking": ("recipes_cooking", _fmt_recipe),
        "alchemy": ("recipes_alchemy", _fmt_recipe),
        "crafting": ("recipes_crafting", _fmt_generic),
        "dye": ("recipes_dye", _fmt_generic),
    }
    targets = {category: tables[category]} if category in tables else tables
    for cat, (tbl, fmt) in targets.items():
        rows = _query(conn, f"""
            SELECT * FROM {tbl} WHERE name LIKE ? OR ingredients_text LIKE ? LIMIT ?
        """, (_like(query), _like(query), MAX_RESULTS))
        for r in rows:
            r["_category"] = cat
        results.extend((r, fmt) for r in rows)
    if not results:
        return "No recipes found. Try broadening your search."
    return "\n---\n".join(fmt(r) for r, fmt in results[:MAX_RESULTS])


def _recipe_detail(conn: sqlite3.Connection, name: str = "", **_) -> str:
    for tbl in ["recipes_cooking", "recipes_alchemy", "recipes_crafting", "recipes_dye"]:
        rows = _query(conn, f"SELECT * FROM {tbl} WHERE name LIKE ? LIMIT 1", (_like(name),))
        if rows:
            return _fmt_recipe(rows[0]) if "ingredients_text" in rows[0] else _fmt_generic(rows[0])
    return f"Recipe '{name}' not found."


def _what_can_i_craft(conn: sqlite3.Connection, material: str = "", **_) -> str:
    results = []
    for tbl in ["recipes_cooking", "recipes_alchemy", "recipes_crafting", "recipes_dye"]:
        rows = _query(conn, f"""
            SELECT * FROM {tbl} WHERE ingredients_text LIKE ? LIMIT 10
        """, (_like(material),))
        results.extend(rows)
    if not results:
        return f"No recipes found using '{material}'."
    lines = [f"Recipes using '{material}':"]
    for r in results[:15]:
        lines.append(f"  - {r.get('name', '?')}: {r.get('ingredients_text', '?')}")
    return "\n".join(lines)


def _location_search(conn: sqlite3.Connection, query: str = "", region: str = "", **_) -> str:
    if region:
        rows = _query(conn, """
            SELECT * FROM locations WHERE (name LIKE ? OR description LIKE ?) AND region LIKE ? LIMIT ?
        """, (_like(query), _like(query), _like(region), MAX_RESULTS))
    else:
        rows = _query(conn, """
            SELECT * FROM locations WHERE name LIKE ? OR description LIKE ? LIMIT ?
        """, (_like(query), _like(query), MAX_RESULTS))
    return _format_results(rows, _fmt_location)


def _fast_travel_list(conn: sqlite3.Connection, region: str = "", **_) -> str:
    if region:
        rows = _query(conn, "SELECT * FROM fast_travel WHERE region LIKE ? ORDER BY name", (_like(region),))
    else:
        rows = _query(conn, "SELECT * FROM fast_travel ORDER BY region, name")
    return _format_results(rows, lambda r: _fmt_generic(r, "\U0001f4a0"), len(rows))


def _merchant_search(conn: sqlite3.Connection, query: str = "", region: str = "", **_) -> str:
    conditions = ["(s.shop_name LIKE ? OR s.npc_name LIKE ? OR si.item_name LIKE ?)"]
    params: list[Any] = [_like(query), _like(query), _like(query)]
    if region:
        conditions.append("s.region LIKE ?")
        params.append(_like(region))
    where = " AND ".join(conditions)
    rows = _query(conn, f"""
        SELECT DISTINCT s.*, GROUP_CONCAT(si.item_name || ' (' || si.price || ')' , ', ') as sample_stock
        FROM shops s LEFT JOIN shop_items si ON s.id = si.shop_id
        WHERE {where} GROUP BY s.id LIMIT ?
    """, (*params, MAX_RESULTS))
    if not rows:
        return f"No merchants found for '{query}'."
    lines = []
    for r in rows:
        lines.append(f"\U0001f6d2 {r['shop_name']}")
        if r.get("npc_name"): lines.append(f"  NPC: {r['npc_name']}")
        if r.get("region"): lines.append(f"  Region: {r['region']}")
        if r.get("location"): lines.append(f"  Location: {r['location']}")
        if r.get("sample_stock"): lines.append(f"  Stock: {r['sample_stock'][:300]}")
        lines.append("---")
    return "\n".join(lines)


def _material_where(conn: sqlite3.Connection, name: str = "", **_) -> str:
    rows = _query(conn, "SELECT * FROM materials WHERE name LIKE ? LIMIT 5", (_like(name),))
    if not rows:
        return f"Material '{name}' not found."
    return _format_results(rows, _fmt_material)


def _npc_search(conn: sqlite3.Connection, query: str = "", **_) -> str:
    rows = _query(conn, """
        SELECT * FROM npcs WHERE name LIKE ? OR role LIKE ? OR faction LIKE ? LIMIT ?
    """, (_like(query), _like(query), _like(query), MAX_RESULTS))
    return _format_results(rows, _fmt_npc)


def _faction_detail(conn: sqlite3.Connection, name: str = "", **_) -> str:
    rows = _query(conn, "SELECT * FROM factions WHERE name LIKE ? LIMIT 1", (_like(name),))
    if not rows:
        return f"Faction '{name}' not found."
    f = rows[0]
    parts = [f"\U0001f3f0 {f['name']}"]
    if f.get("region"): parts.append(f"Region: {f['region']}")
    if f.get("alignment"): parts.append(f"Alignment: {f['alignment'].title()}")
    if f.get("type"): parts.append(f"Type: {f['type'].replace('_', ' ').title()}")
    if f.get("description"): parts.append(f["description"])
    if f.get("key_npcs"): parts.append(f"Key NPCs: {f['key_npcs']}")
    if f.get("quest_chain_names"): parts.append(f"Quests: {f['quest_chain_names']}")
    if f.get("reputation_rewards_json"):
        try:
            rewards = json.loads(f["reputation_rewards_json"])
            parts.append("Reputation Rewards:")
            for tier, reward in rewards.items():
                parts.append(f"  {tier}: {reward}")
        except (json.JSONDecodeError, TypeError):
            parts.append(f"Rewards: {f['reputation_rewards_json']}")
    return "\n".join(parts)


def _faction_list(conn: sqlite3.Connection, region: str = "", **_) -> str:
    if region:
        rows = _query(conn, "SELECT * FROM factions WHERE region LIKE ? ORDER BY name", (_like(region),))
    else:
        rows = _query(conn, "SELECT * FROM factions ORDER BY region, name")
    lines = []
    for f in rows:
        align = f.get("alignment", "?")
        lines.append(f"  [{align}] {f['name']} ({f.get('region', '?')})")
    return "\n".join(lines) if lines else "No factions found."


def _mount_search(conn: sqlite3.Connection, query: str = "", **_) -> str:
    rows = _query(conn, """
        SELECT * FROM mounts WHERE name LIKE ? OR type LIKE ? LIMIT ?
    """, (_like(query), _like(query), MAX_RESULTS))
    return _format_results(rows, _fmt_mount)


def _mount_detail(conn: sqlite3.Connection, name: str = "", **_) -> str:
    rows = _query(conn, "SELECT * FROM mounts WHERE name LIKE ? LIMIT 1", (_like(name),))
    if not rows:
        return f"Mount '{name}' not found."
    return _fmt_mount(rows[0])


def _creature_search(conn: sqlite3.Connection, query: str = "", region: str = "", **_) -> str:
    if region:
        rows = _query(conn, """
            SELECT * FROM creatures WHERE (name LIKE ? OR type LIKE ?) AND region LIKE ? LIMIT ?
        """, (_like(query), _like(query), _like(region), MAX_RESULTS))
    else:
        rows = _query(conn, """
            SELECT * FROM creatures WHERE name LIKE ? OR type LIKE ? LIMIT ?
        """, (_like(query), _like(query), MAX_RESULTS))
    return _format_results(rows, lambda r: _fmt_generic(r, "\U0001f43e"))


def _creature_drops(conn: sqlite3.Connection, name: str = "", **_) -> str:
    rows = _query(conn, "SELECT * FROM creatures WHERE name LIKE ? LIMIT 1", (_like(name),))
    if not rows:
        return f"Creature '{name}' not found."
    c = rows[0]
    drops = c.get("drops_json", "")
    if drops:
        try:
            drop_list = json.loads(drops)
            return f"Drops from {c['name']}: {', '.join(drop_list)}"
        except (json.JSONDecodeError, TypeError):
            return f"Drops from {c['name']}: {drops}"
    return f"No drop data for {c['name']}."


def _build_suggest(conn: sqlite3.Connection, character: str = "", phase: str = "", **_) -> str:
    conditions, params = [], []
    if character:
        conditions.append("character LIKE ?")
        params.append(_like(character))
    if phase:
        conditions.append("phase LIKE ?")
        params.append(_like(phase))
    where = " AND ".join(conditions) if conditions else "1=1"
    rows = _query(conn, f"SELECT * FROM builds WHERE {where} LIMIT 5", tuple(params))
    if not rows:
        return f"No builds found for {character or 'any character'} ({phase or 'any phase'})."
    lines = []
    for b in rows:
        lines.append(f"\U0001f3af {b['name']} ({b.get('character', '?').title()} - {b.get('phase', '?').title()})")
        if b.get("weapons"): lines.append(f"  Weapons: {b['weapons']}")
        if b.get("armor_priority"): lines.append(f"  Armor: {b['armor_priority']}")
        if b.get("abyss_cores"): lines.append(f"  Abyss Cores: {b['abyss_cores']}")
        if b.get("key_skills"): lines.append(f"  Skills: {b['key_skills']}")
        if b.get("playstyle_notes"): lines.append(f"  Playstyle: {b['playstyle_notes']}")
        lines.append("---")
    return "\n".join(lines)


def _sealed_artifact_list(conn: sqlite3.Connection, region: str = "", challenge_type: str = "", **_) -> str:
    conditions, params = [], []
    if region:
        conditions.append("region LIKE ?")
        params.append(_like(region))
    if challenge_type:
        conditions.append("challenge_type LIKE ?")
        params.append(_like(challenge_type))
    where = " AND ".join(conditions) if conditions else "1=1"
    rows = _query(conn, f"SELECT * FROM sealed_artifacts WHERE {where} ORDER BY region LIMIT 30", tuple(params))
    total_row = _query(conn, f"SELECT count(*) as cnt FROM sealed_artifacts WHERE {where}", tuple(params))
    total = total_row[0]["cnt"] if total_row else 0
    lines = []
    for s in rows:
        lines.append(f"\U0001f48e [{s.get('region', '?')}] {s.get('location_description', '?')}")
        if s.get("challenge_name"): lines.append(f"  Challenge: {s['challenge_name']}")
        if s.get("challenge_requirement"): lines.append(f"  Requirement: {s['challenge_requirement']}")
        lines.append("---")
    header = f"Sealed Artifacts ({len(rows)} of {total}):\n"
    return header + "\n".join(lines) if lines else "No sealed artifacts found."


def _achievement_search(conn: sqlite3.Connection, query: str = "", **_) -> str:
    rows = _query(conn, """
        SELECT * FROM achievements WHERE name LIKE ? OR description LIKE ? LIMIT ?
    """, (_like(query), _like(query), MAX_RESULTS))
    return _format_results(rows, lambda r: _fmt_generic(r, "\U0001f3c6"))


def _achievement_missable(conn: sqlite3.Connection, **_) -> str:
    rows = _query(conn, "SELECT * FROM achievements WHERE missable = 1 ORDER BY name")
    if not rows:
        return "No missable achievements found (or none flagged)."
    lines = ["Missable Achievements:"]
    for a in rows:
        lines.append(f"  \u26a0\ufe0f {a['name']}: {a.get('requirement', '?')}")
        if a.get("tips"): lines.append(f"     Tip: {a['tips']}")
    return "\n".join(lines)


def _search(conn: sqlite3.Connection, query: str = "", **_) -> str:
    """Full-text search across FTS index, falling back to LIKE scans."""
    # Try FTS first
    fts_rows = _query(conn, """
        SELECT source_table, source_id, name, snippet(fts_global, 3, '>>>', '<<<', '...', 30) as excerpt
        FROM fts_global WHERE fts_global MATCH ? LIMIT ?
    """, (query, MAX_RESULTS))
    if fts_rows:
        lines = [f"Found {len(fts_rows)} results for '{query}':"]
        for r in fts_rows:
            lines.append(f"  [{r['source_table']}] {r['name']}: {r.get('excerpt', '')}")
        return "\n".join(lines)

    # Fallback: scan major tables
    results = []
    scan_tables = [
        ("weapons", _fmt_weapon), ("armor", _fmt_armor), ("bosses", _fmt_boss),
        ("quests", _fmt_quest), ("skills", _fmt_skill), ("npcs", _fmt_npc),
        ("locations", _fmt_location), ("mounts", _fmt_mount), ("materials", _fmt_material),
    ]
    for tbl, fmt in scan_tables:
        rows = _query(conn, f"SELECT * FROM {tbl} WHERE name LIKE ? LIMIT 3", (_like(query),))
        for r in rows:
            results.append(f"[{tbl}] " + fmt(r).split("\n")[0])
    if results:
        return f"Results for '{query}':\n" + "\n".join(results[:MAX_RESULTS])
    return f"Nothing found for '{query}'. Check spelling or try a different search term."


def _raw_sql(conn: sqlite3.Connection, query: str = "", **_) -> str:
    """Execute read-only SELECT SQL with table whitelist guardrails."""
    q = query.strip().rstrip(";")
    if not q.upper().startswith("SELECT"):
        return "Only SELECT queries are allowed."
    if ";" in q:
        return "Multiple SQL statements are not allowed."

    referenced_tables = {
        match.group(1).strip('"`[]').lower()
        for match in re.finditer(r"\b(?:FROM|JOIN)\s+([\w\"`\[\].]+)", q, re.IGNORECASE)
    }
    normalized_tables = {table.split(".")[-1] for table in referenced_tables}
    disallowed = sorted(table for table in normalized_tables if table not in ALLOWED_TABLES)
    if disallowed:
        return (
            "Raw SQL can only query approved game-data tables. "
            f"Blocked table(s): {', '.join(disallowed)}"
        )

    if "LIMIT" not in q.upper():
        q = q + f" LIMIT {MAX_RAW_RESULTS}"
    try:
        rows = _query(conn, q)
        if not rows:
            return "Query returned 0 rows."
        lines = []
        for r in rows:
            lines.append(" | ".join(f"{k}={v}" for k, v in r.items() if v is not None))
        return "\n".join(lines)
    except Exception as e:
        return f"Query error: {e}"


# ─── Action Registry ─────────────────────────────────────────────────────────

ACTIONS: dict[str, dict] = {
    "weapon_search":       {"fn": _weapon_search,       "params": ["query"],                    "desc": "Search weapons by name or type"},
    "weapon_detail":       {"fn": _weapon_detail,        "params": ["name"],                     "desc": "Full details + refinement for a weapon"},
    "best_weapons":        {"fn": _best_weapons,         "params": ["type", "limit"],            "desc": "Top weapons by attack for a type"},
    "armor_search":        {"fn": _armor_search,         "params": ["query"],                    "desc": "Search armor by name, slot, or set"},
    "armor_detail":        {"fn": _armor_detail,         "params": ["name"],                     "desc": "Full details + refinement for armor"},
    "skill_search":        {"fn": _skill_search,         "params": ["query", "character"],       "desc": "Search skills by name/keyword"},
    "skill_tree":          {"fn": _skill_tree,           "params": ["character", "branch"],      "desc": "Full skill tree for a character"},
    "watchlearn_list":     {"fn": _watchlearn_list,      "params": ["character"],                "desc": "All Watch and Learn skills"},
    "boss_detail":         {"fn": _boss_detail,          "params": ["name"],                     "desc": "Full boss strategy guide"},
    "boss_list":           {"fn": _boss_list,            "params": ["region", "type"],           "desc": "List bosses by region or type"},
    "boss_drops":          {"fn": _boss_drops,           "params": ["name"],                     "desc": "All drops from a boss"},
    "quest_search":        {"fn": _quest_search,         "params": ["query"],                    "desc": "Search quests by name/keyword"},
    "quest_detail":        {"fn": _quest_detail,         "params": ["name"],                     "desc": "Full quest walkthrough"},
    "quest_list":          {"fn": _quest_list,           "params": ["type", "region", "chapter"],"desc": "List quests with filters"},
    "recipe_search":       {"fn": _recipe_search,        "params": ["query", "category"],        "desc": "Search recipes (cooking/alchemy/crafting/dye)"},
    "recipe_detail":       {"fn": _recipe_detail,        "params": ["name"],                     "desc": "Full recipe details"},
    "what_can_i_craft":    {"fn": _what_can_i_craft,     "params": ["material"],                 "desc": "What recipes use this material"},
    "location_search":     {"fn": _location_search,      "params": ["query", "region"],          "desc": "Search locations"},
    "fast_travel_list":    {"fn": _fast_travel_list,     "params": ["region"],                   "desc": "All fast travel points"},
    "merchant_search":     {"fn": _merchant_search,      "params": ["query", "region"],          "desc": "Find merchants and stock"},
    "material_where":      {"fn": _material_where,       "params": ["name"],                     "desc": "Where to find a material"},
    "npc_search":          {"fn": _npc_search,           "params": ["query"],                    "desc": "Search NPCs"},
    "faction_detail":      {"fn": _faction_detail,       "params": ["name"],                     "desc": "Faction info + reputation rewards"},
    "faction_list":        {"fn": _faction_list,         "params": ["region"],                   "desc": "All factions in a region"},
    "mount_search":        {"fn": _mount_search,         "params": ["query"],                    "desc": "Search mounts"},
    "mount_detail":        {"fn": _mount_detail,         "params": ["name"],                     "desc": "Full mount details"},
    "creature_search":     {"fn": _creature_search,      "params": ["query", "region"],          "desc": "Search creatures"},
    "creature_drops":      {"fn": _creature_drops,       "params": ["name"],                     "desc": "What a creature drops"},
    "build_suggest":       {"fn": _build_suggest,        "params": ["character", "phase"],       "desc": "Suggest a build"},
    "sealed_artifact_list":{"fn": _sealed_artifact_list,  "params": ["region", "challenge_type"], "desc": "List sealed artifacts"},
    "achievement_search":  {"fn": _achievement_search,    "params": ["query"],                    "desc": "Search achievements"},
    "achievement_missable":{"fn": _achievement_missable,  "params": [],                           "desc": "List missable achievements"},
    "search":              {"fn": _search,                "params": ["query"],                    "desc": "Full-text search across everything"},
    "raw_sql":             {"fn": _raw_sql,               "params": ["query"],                    "desc": "Raw SELECT query (fallback)"},
}


# ─── Main Entry Point ────────────────────────────────────────────────────────

def crimson_desert_lookup(
    action: str,
    query: str = "",
    name: str = "",
    character: str = "",
    branch: str = "",
    type: str = "",
    region: str = "",
    chapter: str = "",
    phase: str = "",
    category: str = "",
    material: str = "",
    challenge_type: str = "",
    limit: int = 10,
    db_path: Optional[str] = None,
) -> str:
    """
    Main entry point for the Crimson Desert game database tool.

    Args:
        action: The lookup action to perform (see ACTIONS dict).
        query/name/character/etc.: Context-dependent parameters.
        db_path: Optional override for the database file path.

    Returns:
        Formatted text result ready for the user.
    """
    if action not in ACTIONS:
        available = ", ".join(sorted(ACTIONS.keys()))
        return f"Unknown action '{action}'. Available: {available}"

    handler = ACTIONS[action]
    conn = _get_conn(db_path)
    try:
        result = handler["fn"](
            conn,
            query=query, name=name, character=character, branch=branch,
            type=type, region=region, chapter=chapter, phase=phase,
            category=category, material=material, challenge_type=challenge_type,
            limit=limit,
        )
        return result
    except Exception as e:
        log.exception(f"Error in action '{action}'")
        return f"Error: {e}. Try rephrasing or use the 'search' action."
    finally:
        conn.close()


# ─── OpenAI-Compatible Tool Schema ──────────────────────────────────────────

TOOL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "crimson_desert_lookup",
        "description": "Query the Crimson Desert game database for weapons, armor, skills, bosses, quests, crafting, locations, NPCs, mounts, and more.",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "description": "The lookup action to perform.",
                    "enum": sorted(ACTIONS.keys()),
                },
                "query":          {"type": "string", "description": "Search term (for search actions)"},
                "name":           {"type": "string", "description": "Exact or partial name (for detail actions)"},
                "character":      {"type": "string", "description": "Character filter: kliff, damiane, oongka"},
                "branch":         {"type": "string", "description": "Skill branch: stamina, health, spirit"},
                "type":           {"type": "string", "description": "Type filter (weapon type, boss type, etc.)"},
                "region":         {"type": "string", "description": "Region filter: hernand, pailune, demeniss, delesyia, crimson_desert"},
                "chapter":        {"type": "string", "description": "Story chapter number"},
                "phase":          {"type": "string", "description": "Build phase: early, mid, late, endgame"},
                "category":       {"type": "string", "description": "Recipe category: cooking, alchemy, crafting, dye"},
                "material":       {"type": "string", "description": "Material name (for what_can_i_craft)"},
                "challenge_type": {"type": "string", "description": "Sealed artifact challenge type"},
                "limit":          {"type": "integer", "description": "Max results (default 10)"},
            },
            "required": ["action"],
        },
    },
}


# ─── CLI Test Mode ───────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Crimson Desert DB Tool CLI")
    parser.add_argument("action", help="Action to perform")
    parser.add_argument("--query", "-q", default="")
    parser.add_argument("--name", "-n", default="")
    parser.add_argument("--character", "-c", default="")
    parser.add_argument("--branch", "-b", default="")
    parser.add_argument("--type", "-t", default="")
    parser.add_argument("--region", "-r", default="")
    parser.add_argument("--chapter", default="")
    parser.add_argument("--phase", default="")
    parser.add_argument("--category", default="")
    parser.add_argument("--material", "-m", default="")
    parser.add_argument("--challenge-type", default="")
    parser.add_argument("--limit", "-l", type=int, default=10)
    parser.add_argument("--db", default=None)
    args = parser.parse_args()

    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    print(crimson_desert_lookup(
        action=args.action,
        query=args.query, name=args.name, character=args.character,
        branch=args.branch, type=args.type, region=args.region,
        chapter=args.chapter, phase=args.phase, category=args.category,
        material=args.material, challenge_type=args.challenge_type,
        limit=args.limit, db_path=args.db,
    ))
