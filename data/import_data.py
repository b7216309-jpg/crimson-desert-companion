#!/usr/bin/env python3
"""
Crimson Desert Data Importer
Parses CrimsonDB scraped markdown files and populates crimson_desert.db.

Usage: python import_data.py
"""

import re
import sys
import sqlite3
import os
from pathlib import Path

# ── Paths ──────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "crimson_desert.db"
SCRAPED_DIR = Path(r"C:\Users\Aezaror\Desktop\Crimson desert\CrimsonDB_Scraped")

# ── Logging ────────────────────────────────────────────────────────────────
def log(msg: str):
    print(f"[import] {msg}", file=sys.stderr)

# ── Utility helpers ────────────────────────────────────────────────────────
def parse_int(s: str) -> int | None:
    """Parse an integer from a string, stripping commas and whitespace."""
    if not s:
        return None
    s = s.strip().replace(",", "").replace("\u2014", "").replace("—", "")
    if not s or s == "-":
        return None
    try:
        return int(s)
    except ValueError:
        return None

def read_file(name: str) -> str:
    """Read a scraped markdown file."""
    path = SCRAPED_DIR / name
    if not path.exists():
        log(f"  WARNING: {name} not found at {path}")
        return ""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def slug_from_url(url: str) -> str:
    """Extract the last path segment from a URL."""
    return url.rstrip("/").split("/")[-1] if url else ""

def extract_type_from_url(url: str) -> str:
    """Extract item type from URL path segments."""
    parts = url.rstrip("/").split("/")
    # e.g. /weapons/one-hand-bow/divine-echoes-bow -> one-hand-bow
    if len(parts) >= 2:
        return parts[-2]
    return ""

# ── Generic markdown parsers ───────────────────────────────────────────────

def parse_items_section(text: str) -> list[dict]:
    """
    Parse the ## Items section.  Each item starts with ### Name and has
    key-value lines like  - **key:** value.
    Items are DUPLICATED in the scraped data (once with Link, once without).
    We deduplicate by (name, Link), keeping only entries that have a Link
    (or the first unique name if none has a Link).
    """
    # Find the ## Items section
    m = re.search(r"^## Items \(\d+ found\)\s*$", text, re.MULTILINE)
    if not m:
        return []
    items_text = text[m.end():]
    # Stop at next ## heading if any
    m2 = re.search(r"^## ", items_text, re.MULTILINE)
    if m2:
        items_text = items_text[:m2.start()]

    items: list[dict] = []
    current: dict | None = None
    for line in items_text.split("\n"):
        line = line.rstrip()
        hdr = re.match(r"^### (.+)$", line)
        if hdr:
            if current:
                items.append(current)
            current = {"_name": hdr.group(1).strip(), "_fields": {}}
            continue
        kv = re.match(r"^- \*\*(.+?):\*\*\s*(.*)", line)
        if kv and current is not None:
            key = kv.group(1).strip()
            val = kv.group(2).strip()
            # Keep first occurrence of each key per item
            if key not in current["_fields"]:
                current["_fields"][key] = val
    if current:
        items.append(current)

    return items


def deduplicate_items(items: list[dict], link_key: str = "Link") -> list[dict]:
    """
    Deduplicate items: keep only the first occurrence per name that has a Link.
    If no Link variant exists, keep the first occurrence.
    """
    seen: dict[str, dict] = {}
    for item in items:
        name = item["_name"]
        has_link = link_key in item["_fields"]
        if name not in seen:
            seen[name] = item
        elif has_link and link_key not in seen[name]["_fields"]:
            seen[name] = item
    return list(seen.values())


def parse_tables_section(text: str) -> list[list[dict]]:
    """
    Parse the ## Tables section.  Returns a list of tables, each table being
    a list of row dicts with column headers as keys.
    Only keeps rows where the first column value starts with '+' (refinement rows).
    """
    m = re.search(r"^## Tables \((\d+) found", text, re.MULTILINE)
    if not m:
        return []
    tables_text = text[m.end():]
    # Stop at ## Items or other ## heading
    m2 = re.search(r"^## (?!Tables)", tables_text, re.MULTILINE)
    if m2:
        tables_text = tables_text[:m2.start()]

    tables: list[list[dict]] = []
    current_headers: list[str] = []
    current_rows: list[dict] = []
    in_table = False

    for line in tables_text.split("\n"):
        line = line.strip()
        if line.startswith("### Table"):
            if current_rows or in_table:
                tables.append(current_rows)
            current_headers = []
            current_rows = []
            in_table = True
            continue
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.split("|")]
        # Remove empty first/last from split
        if cells and cells[0] == "":
            cells = cells[1:]
        if cells and cells[-1] == "":
            cells = cells[:-1]
        if not cells:
            continue
        # Separator row
        if all(re.match(r"^-+$", c) for c in cells):
            continue
        # Header row (first row after ### Table N)
        if not current_headers:
            current_headers = cells
            continue
        # Data row - skip duplicate material rows (first col doesn't start with +)
        if current_headers and current_headers[0] == "Level":
            if not cells[0].startswith("+"):
                continue
        row = {}
        for i, h in enumerate(current_headers):
            row[h] = cells[i] if i < len(cells) else ""
        current_rows.append(row)

    if current_rows or in_table:
        tables.append(current_rows)

    return tables


def parse_shop_tables(text: str) -> list[list[dict]]:
    """
    Parse shop tables specifically.  Shop tables have columns like
    | (empty) | Item | Price | Currency |
    We keep all rows regardless of first column.
    """
    m = re.search(r"^## Tables \((\d+) found", text, re.MULTILINE)
    if not m:
        return []
    tables_text = text[m.end():]
    m2 = re.search(r"^## (?!Tables)", tables_text, re.MULTILINE)
    if m2:
        tables_text = tables_text[:m2.start()]

    tables: list[list[dict]] = []
    current_headers: list[str] = []
    current_rows: list[dict] = []
    in_table = False

    for line in tables_text.split("\n"):
        line = line.strip()
        if line.startswith("### Table"):
            if current_rows or in_table:
                tables.append(current_rows)
            current_headers = []
            current_rows = []
            in_table = True
            continue
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.split("|")]
        if cells and cells[0] == "":
            cells = cells[1:]
        if cells and cells[-1] == "":
            cells = cells[:-1]
        if not cells:
            continue
        if all(re.match(r"^-+$", c) for c in cells):
            continue
        if not current_headers:
            current_headers = cells
            continue
        row = {}
        for i, h in enumerate(current_headers):
            if h:  # skip empty header columns
                row[h] = cells[i] if i < len(cells) else ""
        current_rows.append(row)

    if current_rows or in_table:
        tables.append(current_rows)

    return tables


# ── Weapon type mapping from URL slugs ─────────────────────────────────────
WEAPON_TYPE_MAP = {
    "one-hand-sword": ("sword", "one_handed"),
    "one-hand-longsword": ("longsword", "one_handed"),
    "one-hand-rapier": ("rapier", "one_handed"),
    "one-hand-dagger": ("dagger", "one_handed"),
    "one-hand-mace": ("mace", "one_handed"),
    "one-hand-axe": ("axe", "one_handed"),
    "one-hand-hammer": ("hammer", "one_handed"),
    "one-hand-spear": ("spear", "one_handed"),
    "one-hand-bow": ("bow", "ranged"),
    "one-hand-musket": ("musket", "ranged"),
    "one-hand-cannon": ("hand_cannon", "ranged"),
    "two-hand-sword": ("greatsword", "two_handed"),
    "two-hand-greatsword": ("greatsword", "two_handed"),
    "two-hand-hammer": ("greathammer", "two_handed"),
    "two-hand-spear": ("greatspear", "two_handed"),
    "two-hand-axe": ("greataxe", "two_handed"),
    "two-hand-bow": ("greatbow", "ranged"),
    "two-hand-rifle": ("rifle", "ranged"),
}

ARMOR_SLOT_MAP = {
    "headgear": "head",
    "upperbody": "chest",
    "gloves": "gloves",
    "shoes": "boots",
    "boots": "boots",
    "cloak": "cloak",
}

SHIELD_TYPE_MAP = {
    "one-hand-shield": "shield",
    "one-hand-shield-right": "shield",
    "one-hand-tower-shield": "large_shield",
}

ACCESSORY_TYPE_MAP = {
    "ring": "ring",
    "necklace": "necklace",
    "earring": "earring",
    "bracelet": "bracelet",
    "belt": "belt",
}

# ── Import functions ───────────────────────────────────────────────────────

def import_weapons(conn: sqlite3.Connection):
    """Import weapons and weapon_refinement tables."""
    log("Importing weapons...")
    text = read_file("weapons.md")
    if not text:
        return

    tables = parse_tables_section(text)
    items_raw = parse_items_section(text)
    items = deduplicate_items(items_raw)

    # Insert weapons from items
    count = 0
    for item in items:
        name = item["_name"]
        fields = item["_fields"]
        link = fields.get("Link", "")
        url_type = extract_type_from_url(link)
        wtype, subtype = WEAPON_TYPE_MAP.get(url_type, ("unknown", None))

        # Parse stats from card-stats field
        card_stats = fields.get("card-stats", "")
        stat_val = fields.get("stat-value", "")
        stat_label = fields.get("stat-label", "")
        card_type = fields.get("card-type", "")

        # Base attack from stat-value when label is Attack
        base_attack = None
        attack_speed = None
        crit_rate = None
        if "Attack" in stat_label and stat_val:
            base_attack = parse_int(stat_val)
        # Also look for attack in card-stats: "30AttackLv 2Critical Rate"
        atk_m = re.match(r"(\d+)Attack", card_stats)
        if atk_m:
            base_attack = int(atk_m.group(1))
        # Attack speed
        spd_m = re.search(r"Lv (\d+)Attack Speed", card_stats)
        if spd_m:
            attack_speed = f"Lv {spd_m.group(1)}"
        # Critical rate
        crit_m = re.search(r"Lv (\d+)Critical Rate", card_stats)
        if crit_m:
            crit_rate = f"Lv {crit_m.group(1)}"

        # Remap card-type to our type if we couldn't from URL
        if wtype == "unknown" and card_type:
            ct = card_type.lower()
            type_guess = {
                "sword": "sword", "longsword": "longsword",
                "rapiers": "rapier", "rapier": "rapier",
                "dagger": "dagger", "mace": "mace",
                "axe": "axe", "hammer": "hammer",
                "bow": "bow", "musket": "musket",
                "blaster": "hand_cannon", "gauntlets": "gauntlets",
                "greatsword": "greatsword", "greathammer": "greathammer",
                "spear": "spear",
            }
            wtype = type_guess.get(ct, ct)

        # Special buff
        buff = fields.get("card-stat card-stat-buff", "")
        desc = buff if buff else None

        conn.execute("""
            INSERT OR REPLACE INTO weapons
                (name, type, subtype, base_attack, attack_speed, crit_rate, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (name, wtype, subtype, base_attack, attack_speed, crit_rate, desc))
        count += 1

    log(f"  Inserted {count} weapons")

    # Now import refinement tables - match table[i] to item[i]
    ref_count = 0
    for i, table in enumerate(tables):
        if i >= len(items):
            break
        weapon_name = items[i]["_name"]
        # Get weapon_id
        row = conn.execute("SELECT id FROM weapons WHERE name = ?", (weapon_name,)).fetchone()
        if not row:
            continue
        weapon_id = row[0]
        for trow in table:
            level_str = trow.get("Level", "")
            level = parse_int(level_str.replace("+", ""))
            if level is None:
                continue
            attack = parse_int(trow.get("Attack", ""))
            price = parse_int(trow.get("Price", ""))
            materials = trow.get("Materials", "").strip()
            if materials in ("—", "-", ""):
                materials = None

            conn.execute("""
                INSERT OR REPLACE INTO weapon_refinement
                    (weapon_id, level, attack, price, materials)
                VALUES (?, ?, ?, ?, ?)
            """, (weapon_id, level, attack, price, materials))
            ref_count += 1

    log(f"  Inserted {ref_count} weapon refinement rows")


def import_armor(conn: sqlite3.Connection):
    """Import armor and armor_refinement tables."""
    log("Importing armor...")
    text = read_file("armor.md")
    if not text:
        return

    tables = parse_tables_section(text)
    items_raw = parse_items_section(text)
    items = deduplicate_items(items_raw)

    count = 0
    for item in items:
        name = item["_name"]
        fields = item["_fields"]
        link = fields.get("Link", "")
        url_type = extract_type_from_url(link)
        slot = ARMOR_SLOT_MAP.get(url_type, "unknown")
        card_type = fields.get("card-type", "").lower()
        if slot == "unknown" and card_type:
            slot_map = {
                "headgear": "head", "armor": "chest",
                "gloves": "gloves", "boots": "boots",
                "cloak": "cloak",
            }
            slot = slot_map.get(card_type, card_type)

        card_stats = fields.get("card-stats", "")
        base_defense = None
        def_m = re.search(r"(\d+)Defense", card_stats)
        if def_m:
            base_defense = int(def_m.group(1))

        buff = fields.get("card-stat card-stat-buff", "")
        desc = buff if buff else None

        conn.execute("""
            INSERT OR REPLACE INTO armor
                (name, slot, base_defense, description)
            VALUES (?, ?, ?, ?)
        """, (name, slot, base_defense, desc))
        count += 1

    log(f"  Inserted {count} armor pieces")

    ref_count = 0
    for i, table in enumerate(tables):
        if i >= len(items):
            break
        armor_name = items[i]["_name"]
        row = conn.execute("SELECT id FROM armor WHERE name = ?", (armor_name,)).fetchone()
        if not row:
            continue
        armor_id = row[0]
        for trow in table:
            level_str = trow.get("Level", "")
            level = parse_int(level_str.replace("+", ""))
            if level is None:
                continue
            defense = parse_int(trow.get("Defense", ""))
            price = parse_int(trow.get("Price", ""))
            materials = trow.get("Materials", "").strip()
            if materials in ("—", "-", ""):
                materials = None

            conn.execute("""
                INSERT OR REPLACE INTO armor_refinement
                    (armor_id, level, defense, price, materials)
                VALUES (?, ?, ?, ?, ?)
            """, (armor_id, level, defense, price, materials))
            ref_count += 1

    log(f"  Inserted {ref_count} armor refinement rows")


def import_shields(conn: sqlite3.Connection):
    """Import shields and shield_refinement tables."""
    log("Importing shields...")
    text = read_file("shields.md")
    if not text:
        return

    tables = parse_tables_section(text)
    items_raw = parse_items_section(text)
    items = deduplicate_items(items_raw)

    count = 0
    for item in items:
        name = item["_name"]
        fields = item["_fields"]
        link = fields.get("Link", "")
        card_stats = fields.get("card-stats", "")

        base_defense = None
        guard_rate = None
        def_m = re.search(r"(\d+)Defense", card_stats)
        if def_m:
            base_defense = int(def_m.group(1))
        gr_m = re.search(r"(\d+)Guard Rate", card_stats)
        if gr_m:
            guard_rate = gr_m.group(1)

        buff = fields.get("card-stat card-stat-buff", "")
        desc = buff if buff else None

        conn.execute("""
            INSERT OR REPLACE INTO shields
                (name, base_defense, guard_rate, description)
            VALUES (?, ?, ?, ?)
        """, (name, base_defense, guard_rate, desc))
        count += 1

    log(f"  Inserted {count} shields")

    ref_count = 0
    for i, table in enumerate(tables):
        if i >= len(items):
            break
        shield_name = items[i]["_name"]
        row = conn.execute("SELECT id FROM shields WHERE name = ?", (shield_name,)).fetchone()
        if not row:
            continue
        shield_id = row[0]
        for trow in table:
            level_str = trow.get("Level", "")
            level = parse_int(level_str.replace("+", ""))
            if level is None:
                continue
            defense = parse_int(trow.get("Defense", ""))
            price = parse_int(trow.get("Price", ""))
            materials = trow.get("Materials", "").strip()
            if materials in ("—", "-", ""):
                materials = None

            conn.execute("""
                INSERT OR REPLACE INTO shield_refinement
                    (shield_id, level, defense, price, materials)
                VALUES (?, ?, ?, ?, ?)
            """, (shield_id, level, defense, price, materials))
            ref_count += 1

    log(f"  Inserted {ref_count} shield refinement rows")


def import_accessories(conn: sqlite3.Connection):
    """Import accessories."""
    log("Importing accessories...")
    text = read_file("accessories.md")
    if not text:
        return

    items_raw = parse_items_section(text)
    items = deduplicate_items(items_raw)

    count = 0
    for item in items:
        name = item["_name"]
        fields = item["_fields"]
        link = fields.get("Link", "")
        card_type = fields.get("card-type", "").lower()
        atype = ACCESSORY_TYPE_MAP.get(card_type, card_type if card_type else None)

        card_stats = fields.get("card-stats", "")
        buff = fields.get("card-stat card-stat-buff", "")
        base_stat = card_stats if card_stats else None
        desc = buff if buff else None

        conn.execute("""
            INSERT OR REPLACE INTO accessories
                (name, type, base_stat, description)
            VALUES (?, ?, ?, ?)
        """, (name, atype, base_stat, desc))
        count += 1

    log(f"  Inserted {count} accessories")


def import_abyss_gears(conn: sqlite3.Connection):
    """Import abyss gear items."""
    log("Importing abyss gears...")
    text = read_file("abyss-gears.md")
    if not text:
        return

    items_raw = parse_items_section(text)
    items = deduplicate_items(items_raw)

    count = 0
    for item in items:
        name = item["_name"]
        fields = item["_fields"]
        card_stats = fields.get("card-stats", "")
        buff = fields.get("card-stat card-stat-buff", "")
        stat_label = fields.get("stat-label", "")

        effect = buff or stat_label or card_stats or "Unknown"
        desc = card_stats if card_stats != effect else None

        conn.execute("""
            INSERT OR REPLACE INTO abyss_gears
                (name, effect, description)
            VALUES (?, ?, ?)
        """, (name, effect, desc))
        count += 1

    log(f"  Inserted {count} abyss gears")


def import_ammunition(conn: sqlite3.Connection):
    """Import ammunition."""
    log("Importing ammunition...")
    text = read_file("ammunition.md")
    if not text:
        return

    items_raw = parse_items_section(text)
    items = deduplicate_items(items_raw)

    # Also parse detail pages for descriptions/prices
    detail_descs: dict[str, str] = {}
    detail_prices: dict[str, int] = {}
    detail_section = re.search(r"^## Detail Pages", text, re.MULTILINE)
    if detail_section:
        dtext = text[detail_section.end():]
        for block in re.split(r"^### https://", dtext, flags=re.MULTILINE):
            lines = block.strip().split("\n")
            # Find name and price
            for ln in lines:
                ln = ln.strip()
                price_m = re.match(r"(\d[\d,]*)\s+Copper", ln)
                if price_m:
                    # name is the line before
                    idx = lines.index(ln.strip()) if ln.strip() in [l.strip() for l in lines] else -1
                    break

    count = 0
    for item in items:
        name = item["_name"]
        fields = item["_fields"]
        buff = fields.get("card-stat card-stat-buff", "")
        desc = buff if buff else None

        # Skip items that look like refinement level sub-items (e.g., "Arrow Rain (+0)")
        if re.search(r"\(\+\d+\)$", name):
            continue
        # Skip generic sub-components like "Fortification I", "Swift I", "Poison"
        if name in ("Fortification I", "Swift I", "Composure I", "Vigor I", "Poison"):
            continue

        conn.execute("""
            INSERT OR REPLACE INTO ammunition
                (name, description)
            VALUES (?, ?)
        """, (name, desc))
        count += 1

    log(f"  Inserted {count} ammunition")


def import_bosses(conn: sqlite3.Connection):
    """Import bosses."""
    log("Importing bosses...")
    text = read_file("bosses.md")
    if not text:
        return

    items_raw = parse_items_section(text)
    items = deduplicate_items(items_raw)

    count = 0
    for item in items:
        name = item["_name"]
        fields = item["_fields"]
        boss_stats = fields.get("boss-card-stats", "")

        hp = None
        atk = None
        hp_m = re.search(r"HP([\d,]+)", boss_stats)
        if hp_m:
            hp = parse_int(hp_m.group(1))
        atk_m = re.search(r"ATK([\d,]+)", boss_stats)
        if atk_m:
            atk = parse_int(atk_m.group(1))

        # Default type - we can't reliably determine from the card data
        boss_type = "world"

        conn.execute("""
            INSERT OR REPLACE INTO bosses
                (name, type, health, attack)
            VALUES (?, ?, ?, ?)
        """, (name, boss_type, hp, atk))
        count += 1

    log(f"  Inserted {count} bosses")


def import_quests(conn: sqlite3.Connection):
    """Import quests from quests.md and faction-quests.md."""
    log("Importing quests...")

    count = 0

    # Parse main quests from quests.md
    text = read_file("quests.md")
    if text:
        items_raw = parse_items_section(text)

        # Track chapter context: items with chapter-card-info are chapter headers
        current_chapter = None
        current_region = None

        for item in items_raw:
            name = item["_name"]
            fields = item["_fields"]
            chapter_info = fields.get("chapter-card-info", "")
            region_info = fields.get("region-card-info", "")
            mission_info = fields.get("mission-info", "")
            mission_desc = fields.get("mission-desc", "")

            # Chapter header (e.g., "Prologue. Dead of Night")
            if chapter_info:
                current_chapter = name
                continue

            # Region header
            if region_info:
                current_region = name
                continue

            # Quest/mission entries
            if mission_info or mission_desc:
                quest_type = "main" if current_chapter and not current_region else "faction"
                objectives = mission_desc if mission_desc else None
                reward_type = fields.get("reward-type", "")

                conn.execute("""
                    INSERT OR REPLACE INTO quests
                        (name, type, chapter, region, objectives, rewards_text)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (name, quest_type, current_chapter, current_region,
                      objectives, reward_type if reward_type else None))
                count += 1
                continue

            # Bare quest names (no duplicate Link entries, no chapter/region headers)
            if not fields and name and name != current_chapter and name != current_region:
                # These are often location/reward sub-entries - skip
                continue

    # Parse faction quests
    ftext = read_file("faction-quests.md")
    if ftext:
        items_raw = parse_items_section(ftext)
        current_region = None

        for item in items_raw:
            name = item["_name"]
            fields = item["_fields"]
            region_info = fields.get("region-card-info", "")
            mission_info = fields.get("mission-info", "")
            mission_desc = fields.get("mission-desc", "")

            if region_info:
                current_region = name
                continue

            if mission_info or mission_desc:
                reward_type = fields.get("reward-type", "")
                conn.execute("""
                    INSERT OR REPLACE INTO quests
                        (name, type, region, objectives, rewards_text, faction)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (name, "faction", current_region,
                      mission_desc if mission_desc else None,
                      reward_type if reward_type else None,
                      current_region))
                count += 1

    log(f"  Inserted {count} quests")


def import_skills(conn: sqlite3.Connection):
    """Import skills from skill-kliff, skill-damiane, skill-oongka."""
    log("Importing skills...")

    char_files = {
        "kliff": "skill-kliff.md",
        "damiane": "skill-damiane.md",
        "oongka": "skill-oongka.md",
    }

    count = 0
    for character, filename in char_files.items():
        text = read_file(filename)
        if not text:
            continue

        items_raw = parse_items_section(text)

        # Skills come in groups: a parent skill at various levels,
        # then unlocked sub-skills.  Track parent for context.
        current_parent = None
        current_level = None

        seen_skills: set[tuple[str, str]] = set()

        for item in items_raw:
            name = item["_name"]
            fields = item["_fields"]
            kl_level = fields.get("kl-level", "")
            kl_desc = fields.get("kl-description", "")
            kl_unlock_info = fields.get("kl-unlock-info", "")
            kl_unlock_desc = fields.get("kl-unlock-desc", "")

            if kl_level:
                # This is a parent/base skill at a specific level
                current_parent = name
                current_level = kl_level
                tier_m = re.search(r"Lv (\d+)", kl_level)
                tier = int(tier_m.group(1)) if tier_m else None

                key = (name, character)
                if key in seen_skills:
                    # Update to highest level seen
                    conn.execute("""
                        UPDATE skills SET tier = ?, description = ?
                        WHERE name = ? AND character = ? AND (tier IS NULL OR tier < ?)
                    """, (tier, kl_desc, name, character, tier or 0))
                    continue

                seen_skills.add(key)
                conn.execute("""
                    INSERT OR REPLACE INTO skills
                        (name, character, tier, description, unlock_requirement)
                    VALUES (?, ?, ?, ?, ?)
                """, (name, character, tier, kl_desc,
                      f"{current_parent} {current_level}" if current_parent != name else None))
                count += 1

            elif kl_unlock_info or kl_unlock_desc:
                # This is a sub-skill unlocked by the parent
                key = (name, character)
                if key in seen_skills:
                    continue
                seen_skills.add(key)

                desc = kl_unlock_desc or kl_unlock_info or None
                unlock_req = f"{current_parent} {current_level}" if current_parent else None

                conn.execute("""
                    INSERT OR REPLACE INTO skills
                        (name, character, description, unlock_requirement)
                    VALUES (?, ?, ?, ?)
                """, (name, character, desc, unlock_req))
                count += 1

    log(f"  Inserted {count} skills")


def import_shops(conn: sqlite3.Connection):
    """Import shops and shop_items."""
    log("Importing shops...")
    text = read_file("shops.md")
    if not text:
        return

    tables = parse_shop_tables(text)
    items_raw = parse_items_section(text)

    # Parse shop items section to identify shops and their items
    # Pattern: shop entries have Link, followed by their inventory items
    shops: list[dict] = []
    current_shop: dict | None = None

    for item in items_raw:
        name = item["_name"]
        fields = item["_fields"]
        has_link = "Link" in fields

        if has_link:
            # This might be a shop entry (has link)
            if current_shop and current_shop.get("_items"):
                shops.append(current_shop)
            current_shop = {"_name": name, "_fields": fields, "_items": []}
        elif current_shop is not None:
            # Duplicate shop header (no link) or inventory item
            # If name matches current shop, skip duplicate header
            if name == current_shop["_name"]:
                continue
            current_shop["_items"].append(name)

    if current_shop and current_shop.get("_items"):
        shops.append(current_shop)

    # Insert shops and match with tables for inventory/prices
    shop_count = 0
    item_count = 0

    for i, shop in enumerate(shops):
        shop_name = shop["_name"]
        link = shop["_fields"].get("Link", "")

        # Determine shop type from name
        sn_lower = shop_name.lower()
        shop_type = "general"
        if "equipment" in sn_lower:
            shop_type = "equipment"
        elif "tavern" in sn_lower or "grocer" in sn_lower or "farmhouse" in sn_lower:
            shop_type = "grocer"
        elif "smuggler" in sn_lower or "blackmarket" in sn_lower or "black market" in sn_lower:
            shop_type = "blackmarket"
        elif "saddlery" in sn_lower or "stable" in sn_lower:
            shop_type = "saddlery"
        elif "tanner" in sn_lower:
            shop_type = "tanner"
        elif "tailor" in sn_lower:
            shop_type = "tailor"
        elif "bank" in sn_lower:
            shop_type = "bank"
        elif "mineral" in sn_lower or "ore" in sn_lower:
            shop_type = "ore_vendor"
        elif "church" in sn_lower or "temple" in sn_lower:
            shop_type = "general"
        elif "furniture" in sn_lower:
            shop_type = "general"
        elif "art" in sn_lower:
            shop_type = "general"
        elif "trade" in sn_lower or "merchant" in sn_lower:
            shop_type = "general"
        elif "contribution" in sn_lower:
            shop_type = "contribution"

        # Use link ID for uniqueness
        link_id = slug_from_url(link)
        location = link_id  # use as location stub

        conn.execute("""
            INSERT OR REPLACE INTO shops
                (shop_name, shop_type, location)
            VALUES (?, ?, ?)
        """, (shop_name, shop_type, location))
        shop_count += 1

        shop_row = conn.execute(
            "SELECT id FROM shops WHERE shop_name = ? AND location = ?",
            (shop_name, location)
        ).fetchone()
        if not shop_row:
            continue
        shop_id = shop_row[0]

        # Try to match with a table for price data
        if i < len(tables):
            table = tables[i]
            for trow in table:
                item_name = trow.get("Item", "").strip()
                if not item_name:
                    continue
                price = parse_int(trow.get("Price", ""))
                currency = trow.get("Currency", "Copper").strip().lower()
                if not currency:
                    currency = "copper"

                conn.execute("""
                    INSERT OR IGNORE INTO shop_items
                        (shop_id, item_name, price, currency)
                    VALUES (?, ?, ?, ?)
                """, (shop_id, item_name, price, currency))
                item_count += 1

    log(f"  Inserted {shop_count} shops, {item_count} shop items")


def import_materials(conn: sqlite3.Connection):
    """Import materials."""
    log("Importing materials...")
    text = read_file("materials.md")
    if not text:
        return

    items_raw = parse_items_section(text)
    items = deduplicate_items(items_raw)

    count = 0
    for item in items:
        name = item["_name"]
        conn.execute("""
            INSERT OR REPLACE INTO materials (name)
            VALUES (?)
        """, (name,))
        count += 1

    log(f"  Inserted {count} materials")


def import_consumables(conn: sqlite3.Connection):
    """Import consumables."""
    log("Importing consumables...")
    text = read_file("consumables.md")
    if not text:
        return

    items_raw = parse_items_section(text)
    items = deduplicate_items(items_raw)

    count = 0
    for item in items:
        name = item["_name"]
        fields = item["_fields"]
        link = fields.get("Link", "")

        # Determine type from URL
        ctype = None
        if "/food/" in link:
            ctype = "meal"
        elif "/tea/" in link:
            ctype = "tea"
        elif "/potion/" in link:
            ctype = "potion"
        elif "/elixir/" in link:
            ctype = "elixir"

        conn.execute("""
            INSERT OR REPLACE INTO consumables (name, type)
            VALUES (?, ?)
        """, (name, ctype))
        count += 1

    log(f"  Inserted {count} consumables")


def import_mounts(conn: sqlite3.Connection):
    """Import mounts."""
    log("Importing mounts...")
    text = read_file("mounts.md")
    if not text:
        return

    items_raw = parse_items_section(text)
    items = deduplicate_items(items_raw)

    count = 0
    for item in items:
        name = item["_name"]
        fields = item["_fields"]
        link = fields.get("Link", "")

        # Guess type from common names
        nl = name.lower()
        mtype = "other"
        if any(w in nl for w in ["horse", "stallion", "mare", "pony", "colt"]):
            mtype = "horse"
        elif any(w in nl for w in ["bear"]):
            mtype = "bear"
        elif any(w in nl for w in ["wolf", "hyena", "lion", "tiger"]):
            mtype = "wolf"
        elif any(w in nl for w in ["boar", "pig", "warthog"]):
            mtype = "boar"
        elif any(w in nl for w in ["buffalo", "bison", "bull", "cow", "longhorn", "calf", "dairy"]):
            mtype = "buffalo"
        elif any(w in nl for w in ["camel"]):
            mtype = "camel"
        elif any(w in nl for w in ["elephant", "mammoth"]):
            mtype = "elephant"
        elif any(w in nl for w in ["dragon", "drake", "wyvern"]):
            mtype = "dragon"
        elif any(w in nl for w in ["mech", "a.t.a.g", "atag", "robot"]):
            mtype = "mech"
        elif any(w in nl for w in ["raptor", "dinosaur"]):
            mtype = "raptor"
        elif any(w in nl for w in ["cart", "wagon", "vehicle", "ironcrawler"]):
            mtype = "vehicle"
        elif any(w in nl for w in ["donkey", "mule"]):
            mtype = "horse"

        conn.execute("""
            INSERT OR REPLACE INTO mounts (name, type)
            VALUES (?, ?)
        """, (name, mtype))
        count += 1

    log(f"  Inserted {count} mounts")


def import_pets(conn: sqlite3.Connection):
    """Import pets."""
    log("Importing pets...")
    text = read_file("pets.md")
    if not text:
        return

    items_raw = parse_items_section(text)
    items = deduplicate_items(items_raw)

    count = 0
    for item in items:
        name = item["_name"]
        fields = item["_fields"]
        link = fields.get("Link", "")

        # Only import actual pets (from /pets/ URL), skip gear/consumable refs
        if link and "/pets/" not in link:
            continue

        # Determine species
        nl = name.lower()
        species = None
        breed = None
        if any(w in nl for w in ["cat", "kitten"]):
            species = "cat"
            breed = name
        elif any(w in nl for w in ["dog", "hound", "puppy", "husky", "saluki",
                                     "greyhound", "beagle", "bulldog", "shepherd",
                                     "jindo"]):
            species = "dog"
            breed = name

        if species is None:
            # Skip items that aren't actually pets (gear, food, etc.)
            if not link or "/pets/" not in link:
                continue
            species = "unknown"

        conn.execute("""
            INSERT OR REPLACE INTO pets (name, species, breed)
            VALUES (?, ?, ?)
        """, (name, species, breed))
        count += 1

    log(f"  Inserted {count} pets")


def import_mount_gear(conn: sqlite3.Connection):
    """Import mount gear."""
    log("Importing mount gear...")
    text = read_file("mount-gear.md")
    if not text:
        return

    items_raw = parse_items_section(text)
    items = deduplicate_items(items_raw)

    count = 0
    for item in items:
        name = item["_name"]
        fields = item["_fields"]
        card_type = fields.get("card-type", "").lower()
        card_stats = fields.get("card-stats", "")
        buff = fields.get("card-stat card-stat-buff", "")
        link = fields.get("Link", "")

        # Determine slot from card-type or URL
        slot = None
        if "stirrups" in card_type or "stirrup" in link:
            slot = "stirrups"
        elif "saddle" in card_type or "saddle" in link:
            slot = "saddle"
        elif "horseshoe" in card_type or "horseshoe" in link:
            slot = "horseshoes"
        elif "champron" in card_type or "champron" in link or "head" in link:
            slot = "champron"
        elif "barding" in card_type or "barding" in link:
            slot = "barding"
        elif "armor" in card_type or "body" in link:
            slot = "barding"
        elif "helm" in card_type or "helm" in link:
            slot = "champron"
        elif "footwear" in card_type or "foot" in link:
            slot = "horseshoes"
        elif "inventory" in card_type or "back" in link:
            slot = "saddle"
        elif "pet" in card_type.lower() or "pet" in link:
            slot = "barding"

        # Parse stats
        defense_bonus = None
        attack_bonus = None
        def_m = re.search(r"(\d+)Defense", card_stats)
        if def_m:
            defense_bonus = int(def_m.group(1))
        atk_m = re.search(r"(\d+)Attack", card_stats)
        if atk_m:
            attack_bonus = int(atk_m.group(1))

        other_stats = buff if buff else None

        conn.execute("""
            INSERT OR REPLACE INTO mount_gear
                (name, slot, attack_bonus, defense_bonus, other_stats)
            VALUES (?, ?, ?, ?, ?)
        """, (name, slot, attack_bonus or 0, defense_bonus or 0, other_stats))
        count += 1

    log(f"  Inserted {count} mount gear items")


def import_tools(conn: sqlite3.Connection):
    """Import tools as weapons (since they have attack stats like weapons)."""
    log("Importing tools (as weapons)...")
    text = read_file("tools.md")
    if not text:
        return

    items_raw = parse_items_section(text)
    items = deduplicate_items(items_raw)

    count = 0
    for item in items:
        name = item["_name"]
        fields = item["_fields"]
        card_type = fields.get("card-type", "").lower()
        card_stats = fields.get("card-stats", "")
        stat_val = fields.get("stat-value", "")
        buff = fields.get("card-stat card-stat-buff", "")

        base_attack = None
        atk_m = re.match(r"(\d[\d,]*)Attack", card_stats)
        if atk_m:
            base_attack = parse_int(atk_m.group(1))

        tool_type = card_type if card_type else "tool"
        desc = buff if buff else None

        # Insert as weapon with type = tool_type, subtype = tool
        conn.execute("""
            INSERT OR REPLACE INTO weapons
                (name, type, subtype, base_attack, description)
            VALUES (?, ?, ?, ?, ?)
        """, (name, tool_type, "tool", base_attack, desc))
        count += 1

    log(f"  Inserted {count} tools")


# ── FTS Index ──────────────────────────────────────────────────────────────

def populate_fts(conn: sqlite3.Connection):
    """Populate the fts_global full-text search index."""
    log("Populating FTS index...")

    # Clear existing FTS data
    conn.execute("DELETE FROM fts_global")

    count = 0

    # Weapons
    for row in conn.execute("SELECT id, name, description FROM weapons"):
        content = f"{row[1]} {row[2] or ''}"
        conn.execute(
            "INSERT INTO fts_global (source_table, source_id, name, content) VALUES (?,?,?,?)",
            ("weapons", str(row[0]), row[1], content.strip())
        )
        count += 1

    # Armor
    for row in conn.execute("SELECT id, name, slot, description FROM armor"):
        content = f"{row[1]} {row[2] or ''} {row[3] or ''}"
        conn.execute(
            "INSERT INTO fts_global (source_table, source_id, name, content) VALUES (?,?,?,?)",
            ("armor", str(row[0]), row[1], content.strip())
        )
        count += 1

    # Shields
    for row in conn.execute("SELECT id, name, description FROM shields"):
        content = f"{row[1]} {row[2] or ''}"
        conn.execute(
            "INSERT INTO fts_global (source_table, source_id, name, content) VALUES (?,?,?,?)",
            ("shields", str(row[0]), row[1], content.strip())
        )
        count += 1

    # Accessories
    for row in conn.execute("SELECT id, name, type, base_stat, description FROM accessories"):
        content = f"{row[1]} {row[2] or ''} {row[3] or ''} {row[4] or ''}"
        conn.execute(
            "INSERT INTO fts_global (source_table, source_id, name, content) VALUES (?,?,?,?)",
            ("accessories", str(row[0]), row[1], content.strip())
        )
        count += 1

    # Abyss gears
    for row in conn.execute("SELECT id, name, effect, description FROM abyss_gears"):
        content = f"{row[1]} {row[2] or ''} {row[3] or ''}"
        conn.execute(
            "INSERT INTO fts_global (source_table, source_id, name, content) VALUES (?,?,?,?)",
            ("abyss_gears", str(row[0]), row[1], content.strip())
        )
        count += 1

    # Ammunition
    for row in conn.execute("SELECT id, name, description FROM ammunition"):
        content = f"{row[1]} {row[2] or ''}"
        conn.execute(
            "INSERT INTO fts_global (source_table, source_id, name, content) VALUES (?,?,?,?)",
            ("ammunition", str(row[0]), row[1], content.strip())
        )
        count += 1

    # Bosses
    for row in conn.execute("SELECT id, name, type, health, attack FROM bosses"):
        content = f"{row[1]} type:{row[2] or ''} HP:{row[3] or ''} ATK:{row[4] or ''}"
        conn.execute(
            "INSERT INTO fts_global (source_table, source_id, name, content) VALUES (?,?,?,?)",
            ("bosses", str(row[0]), row[1], content.strip())
        )
        count += 1

    # Quests
    for row in conn.execute("SELECT id, name, type, chapter, region, objectives FROM quests"):
        content = f"{row[1]} type:{row[2] or ''} chapter:{row[3] or ''} region:{row[4] or ''} {row[5] or ''}"
        conn.execute(
            "INSERT INTO fts_global (source_table, source_id, name, content) VALUES (?,?,?,?)",
            ("quests", str(row[0]), row[1], content.strip())
        )
        count += 1

    # Skills
    for row in conn.execute("SELECT id, name, character, description, unlock_requirement FROM skills"):
        content = f"{row[1]} character:{row[2] or ''} {row[3] or ''} unlock:{row[4] or ''}"
        conn.execute(
            "INSERT INTO fts_global (source_table, source_id, name, content) VALUES (?,?,?,?)",
            ("skills", str(row[0]), row[1], content.strip())
        )
        count += 1

    # Shops
    for row in conn.execute("SELECT id, shop_name, shop_type, location FROM shops"):
        content = f"{row[1]} type:{row[2] or ''} location:{row[3] or ''}"
        conn.execute(
            "INSERT INTO fts_global (source_table, source_id, name, content) VALUES (?,?,?,?)",
            ("shops", str(row[0]), row[1], content.strip())
        )
        count += 1

    # Materials
    for row in conn.execute("SELECT id, name, type, description FROM materials"):
        content = f"{row[1]} {row[2] or ''} {row[3] or ''}"
        conn.execute(
            "INSERT INTO fts_global (source_table, source_id, name, content) VALUES (?,?,?,?)",
            ("materials", str(row[0]), row[1], content.strip())
        )
        count += 1

    # Consumables
    for row in conn.execute("SELECT id, name, type, effect FROM consumables"):
        content = f"{row[1]} {row[2] or ''} {row[3] or ''}"
        conn.execute(
            "INSERT INTO fts_global (source_table, source_id, name, content) VALUES (?,?,?,?)",
            ("consumables", str(row[0]), row[1], content.strip())
        )
        count += 1

    # Mounts
    for row in conn.execute("SELECT id, name, type FROM mounts"):
        content = f"{row[1]} type:{row[2] or ''}"
        conn.execute(
            "INSERT INTO fts_global (source_table, source_id, name, content) VALUES (?,?,?,?)",
            ("mounts", str(row[0]), row[1], content.strip())
        )
        count += 1

    # Pets
    for row in conn.execute("SELECT id, name, species, breed FROM pets"):
        content = f"{row[1]} species:{row[2] or ''} breed:{row[3] or ''}"
        conn.execute(
            "INSERT INTO fts_global (source_table, source_id, name, content) VALUES (?,?,?,?)",
            ("pets", str(row[0]), row[1], content.strip())
        )
        count += 1

    # Mount gear
    for row in conn.execute("SELECT id, name, slot, other_stats FROM mount_gear"):
        content = f"{row[1]} slot:{row[2] or ''} {row[3] or ''}"
        conn.execute(
            "INSERT INTO fts_global (source_table, source_id, name, content) VALUES (?,?,?,?)",
            ("mount_gear", str(row[0]), row[1], content.strip())
        )
        count += 1

    log(f"  FTS index: {count} entries")


# ── Summary ────────────────────────────────────────────────────────────────

def print_summary(conn: sqlite3.Connection):
    """Print row counts per table."""
    tables = [
        "weapons", "weapon_refinement", "armor", "armor_refinement",
        "shields", "shield_refinement", "accessories", "abyss_gears",
        "ammunition", "bosses", "quests", "skills", "shops", "shop_items",
        "materials", "consumables", "mounts", "pets", "mount_gear", "fts_global",
    ]
    print("\n=== Import Summary ===")
    total = 0
    for t in tables:
        try:
            row = conn.execute(f"SELECT COUNT(*) FROM [{t}]").fetchone()
            n = row[0] if row else 0
        except sqlite3.OperationalError:
            n = 0
        print(f"  {t:30s} {n:>6d} rows")
        total += n
    print(f"  {'TOTAL':30s} {total:>6d} rows")


# ── Main ───────────────────────────────────────────────────────────────────

def main():
    if not DB_PATH.exists():
        log(f"ERROR: Database not found at {DB_PATH}")
        log("Run schema.sql first to create the database.")
        sys.exit(1)

    if not SCRAPED_DIR.exists():
        log(f"ERROR: Scraped data directory not found at {SCRAPED_DIR}")
        sys.exit(1)

    log(f"Database: {DB_PATH}")
    log(f"Data source: {SCRAPED_DIR}")

    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")

    try:
        import_weapons(conn)
        conn.commit()

        import_armor(conn)
        conn.commit()

        import_shields(conn)
        conn.commit()

        import_accessories(conn)
        conn.commit()

        import_abyss_gears(conn)
        conn.commit()

        import_ammunition(conn)
        conn.commit()

        import_bosses(conn)
        conn.commit()

        import_quests(conn)
        conn.commit()

        import_skills(conn)
        conn.commit()

        import_shops(conn)
        conn.commit()

        import_materials(conn)
        conn.commit()

        import_consumables(conn)
        conn.commit()

        import_mounts(conn)
        conn.commit()

        import_pets(conn)
        conn.commit()

        import_mount_gear(conn)
        conn.commit()

        import_tools(conn)
        conn.commit()

        populate_fts(conn)
        conn.commit()

        print_summary(conn)
        log("Import complete!")

    except Exception as e:
        conn.rollback()
        log(f"ERROR: {e}")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
