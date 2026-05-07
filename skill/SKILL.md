---
name: crimson-desert-companion
description: "Use when answering Crimson Desert game questions with the bundled SQLite database and CLI: weapons, armor, skills, bosses, quests, shops, mounts, materials, and broad full-text lookup."
version: "1.0.1"
author: Hermes Agent
license: MIT
platforms:
  - windows
  - linux
  - macos
metadata:
  hermes:
    tags:
      - gaming
      - database
      - crimson-desert
    related_skills: []
---

# Crimson Desert Game Companion

## Overview

Use this skill to answer Crimson Desert gameplay questions from a local SQLite database and companion CLI. The database is read-only during normal use and is queried through `game_db.py` actions, then synthesized into practical player advice.

The bundled database currently contains strong coverage for weapons, armor, shields, skills, bosses, quests, shops, mounts, materials, pets, accessories, Abyss gear, ammunition, and full-text search. Some schema-reserved categories may be empty until refreshed data is imported.

## When to Use

Use this skill for questions like:

- “What is the best greatsword?”
- “How do I beat Reed Devil?”
- “Where do I find Bloodstone?”
- “Which merchant sells X?”
- “Show Kliff’s stamina skills.”
- “Search the database for dragon.”

Do not use it for:

- Live news, release dates, or patches after the local DB snapshot — use web search first.
- Questions requiring exact current patch balance if the database has not been refreshed.
- Non-Crimson Desert games.

## Base Command

Use the terminal tool. The normal installed command is:

```bash
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py <ACTION> [OPTIONS] 2>/dev/null
```

Standalone repo usage:

```bash
python3 skill/tools/game_db.py <ACTION> [OPTIONS] --db data/crimson_desert.db
```

If the database is somewhere else, either set `CRIMSON_DESERT_DB` or pass `--db /path/to/crimson_desert.db`.

## Query Strategy

1. Prefer a specific action over broad `search`.
2. Use `search -q` as fallback when names are uncertain.
3. For detail questions, search first if spelling is uncertain, then call the detail action with the closest name.
4. Synthesize results into advice. Do not dump raw command output unless the user asks.
5. Mention when a category returns no results because the table may not be populated in the current DB snapshot.

## Actions and Examples

### Weapons, Armor, Shields, Gear

```bash
# Search weapons by name/type/description
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py weapon_search -q "sword" 2>/dev/null

# Top weapons by type: sword, spear, greatsword, bow, pistol, dagger, etc.
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py best_weapons -t greatsword -l 5 2>/dev/null

# Weapon detail with refinement path
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py weapon_detail -n "Frozen Anguish" 2>/dev/null

# Armor search / detail
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py armor_search -q "helmet" 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py armor_detail -n "Aeserion" 2>/dev/null
```

### Bosses

```bash
# Boss strategy: weakness, phases, attacks, rewards
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py boss_detail -n "Reed Devil" 2>/dev/null

# List bosses by region or type
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py boss_list -r hernand 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py boss_list -t world 2>/dev/null

# Boss drops, if populated
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py boss_drops -n "Reed Devil" 2>/dev/null
```

### Skills

```bash
# Skill search by character: kliff, damiane, oongka
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py skill_search -q "stab" -c kliff 2>/dev/null

# Full skill branch: stamina, health, spirit
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py skill_tree -c kliff -b stamina 2>/dev/null

# Watch and Learn skills
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py watchlearn_list -c kliff 2>/dev/null
```

### Quests

```bash
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py quest_search -q "wolf" 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py quest_detail -n "Shackles of Fate" 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py quest_list --chapter 3 2>/dev/null
```

### Crafting and Materials

```bash
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py recipe_search -q "steak" 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py recipe_detail -n "steak" 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py what_can_i_craft -m "Iron Ore" 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py material_where -n "Bloodstone" 2>/dev/null
```

### Locations and Travel

```bash
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py location_search -q "castle" 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py fast_travel_list -r hernand 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py sealed_artifact_list -r hernand 2>/dev/null
```

### NPCs, Shops, Factions

```bash
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py merchant_search -q "weapon" -r hernand 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py npc_search -q "blacksmith" 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py faction_detail -n "House Celeste" 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py faction_list -r hernand 2>/dev/null
```

### Mounts, Creatures, Builds, Achievements

```bash
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py mount_search -q "dragon" 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py mount_detail -n "Wyvern" 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py creature_search -q "wolf" 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py creature_drops -n "wolf" 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py build_suggest -c kliff --phase late 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py achievement_search -q "dragon" 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py achievement_missable 2>/dev/null
```

### Broad Search and Raw SQL Fallback

```bash
# Full-text search across populated indexed content
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py search -q "dragon" 2>/dev/null

# Read-only SELECT fallback for advanced lookups. Guarded by table whitelist and LIMIT.
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert-companion/tools/game_db.py raw_sql -q "SELECT name, base_attack FROM weapons ORDER BY base_attack DESC LIMIT 5" 2>/dev/null
```

## Quick Reference

- `weapon_search -q`: Search weapons.
- `weapon_detail -n`: Weapon detail + refinement.
- `best_weapons -t -l`: Top weapons by type.
- `armor_search -q`: Search armor.
- `armor_detail -n`: Armor detail + refinement.
- `skill_search -q -c`: Search skills.
- `skill_tree -c -b`: Full skill branch.
- `watchlearn_list -c`: Watch and Learn skills.
- `boss_detail -n`: Boss strategy.
- `boss_list -r -t`: List bosses.
- `boss_drops -n`: Boss loot.
- `quest_search -q`: Search quests.
- `quest_detail -n`: Quest walkthrough.
- `quest_list --chapter -r -t`: Filter quests.
- `recipe_search -q --category`: Search recipes.
- `recipe_detail -n`: Recipe details.
- `what_can_i_craft -m`: Recipes using material.
- `material_where -n`: Where to find material.
- `location_search -q -r`: Search locations.
- `fast_travel_list -r`: Fast travel points.
- `merchant_search -q -r`: Find shops.
- `npc_search -q`: Find NPCs.
- `faction_detail -n`: Faction info.
- `faction_list -r`: Factions by region.
- `mount_search -q`: Search mounts.
- `mount_detail -n`: Mount details.
- `creature_search -q -r`: Search creatures.
- `creature_drops -n`: Creature drops.
- `build_suggest -c --phase`: Build advice.
- `sealed_artifact_list -r`: Sealed artifacts.
- `achievement_search -q`: Search achievements.
- `achievement_missable`: Missable achievements.
- `search -q`: Search everything indexed.
- `raw_sql -q`: Guarded read-only SQL fallback.

## Response Rules

1. Always query the database before giving specific item/boss/quest/skill facts.
2. For boss questions, include weakness, dangerous patterns, and practical strategy when available.
3. For gear questions, include acquisition/location and progression context when available.
4. For build questions, explain why the build fits early/mid/late/endgame.
5. If a command returns no results, try one broader `search -q` before concluding.
6. Be clear when data appears missing from the current snapshot.

## Common Pitfalls

1. **Wrong installed path.** The canonical skill directory is `~/.hermes/skills/gaming/crimson-desert-companion/`.
2. **Forgetting the database.** Install `data/crimson_desert.db` to `~/.hermes/data/` or set `CRIMSON_DESERT_DB`.
3. **Assuming all schema categories are populated.** Some tables are reserved for future/imported data and may be empty.
4. **Overusing `raw_sql`.** Prefer named actions; use raw SQL only when no action fits.
5. **Dumping huge output.** Summarize the useful bits and ask if the user wants the full list.

## Verification Checklist

- [ ] `CRIMSON_DESERT_DB=... game_db.py search -q dragon` returns results.
- [ ] `game_db.py best_weapons -t greatsword -l 3 --db data/crimson_desert.db` works standalone.
- [ ] Skill name is `crimson-desert-companion`.
- [ ] Database path exists and is readable.
- [ ] Empty-table results are treated as missing snapshot data, not definitive game truth.
