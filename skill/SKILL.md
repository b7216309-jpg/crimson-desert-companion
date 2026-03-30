---
name: Crimson Desert Companion
description: Complete Crimson Desert game database — weapons, armor, skills, bosses, quests, crafting, NPCs, mounts, and more. Query 9,000+ rows via CLI tool.
version: "1.0.0"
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
---

# Crimson Desert Game Companion

You have a CLI tool that queries a SQLite database with 9,000+ rows of Crimson Desert game data.

## How to query

Use the **terminal** tool to run commands. The base command is always:

```
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert/tools/game_db.py <ACTION> [OPTIONS] 2>/dev/null
```

## Actions and examples

### Weapons & Gear
```bash
# Search weapons by name/type
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert/tools/game_db.py weapon_search -q "sword" 2>/dev/null
# Top weapons by type (sword, spear, greatsword, bow, pistol, dagger)
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert/tools/game_db.py best_weapons -t greatsword -l 5 2>/dev/null
# Weapon detail with full +0 to +10 refinement costs
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert/tools/game_db.py weapon_detail -n "Aeserion Sword" 2>/dev/null
# Armor search / detail
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert/tools/game_db.py armor_search -q "helmet" 2>/dev/null
```

### Bosses
```bash
# Boss strategy (weakness, phases, drops)
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert/tools/game_db.py boss_detail -n "Reed Devil" 2>/dev/null
# List bosses by region or type
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert/tools/game_db.py boss_list -r hernand 2>/dev/null
```

### Skills
```bash
# Skill search by character (kliff/damiane/oongka)
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert/tools/game_db.py skill_search -q "stab" -c kliff 2>/dev/null
# Full skill tree branch (stamina/health/spirit)
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert/tools/game_db.py skill_tree -c kliff -b stamina 2>/dev/null
```

### Quests
```bash
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert/tools/game_db.py quest_search -q "wolf" 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert/tools/game_db.py quest_list --chapter 3 2>/dev/null
```

### Crafting & Materials
```bash
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert/tools/game_db.py recipe_search -q "steak" 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert/tools/game_db.py what_can_i_craft -m "Iron Ore" 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert/tools/game_db.py material_where -n "Bloodstone" 2>/dev/null
```

### NPCs, Shops, Factions
```bash
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert/tools/game_db.py merchant_search -q "weapon" -r hernand 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert/tools/game_db.py faction_detail -n "House Celeste" 2>/dev/null
```

### Mounts, Creatures, Builds
```bash
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert/tools/game_db.py mount_search -q "dragon" 2>/dev/null
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert/tools/game_db.py build_suggest -c kliff --phase late 2>/dev/null
```

### Full-text search (fallback)
```bash
CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db python3 ~/.hermes/skills/gaming/crimson-desert/tools/game_db.py search -q "dragon" 2>/dev/null
```

## Quick reference

| Action | Flags | What it does |
|--------|-------|-------------|
| weapon_search | -q | Search weapons |
| weapon_detail | -n | Weapon + refinement |
| best_weapons | -t -l | Top weapons by type |
| armor_search | -q | Search armor |
| armor_detail | -n | Armor + refinement |
| skill_search | -q -c | Search skills |
| skill_tree | -c -b | Full skill branch |
| boss_detail | -n | Boss strategy |
| boss_list | -r -t | List bosses |
| boss_drops | -n | Boss loot |
| quest_search | -q | Search quests |
| quest_list | --chapter -r | Filter quests |
| recipe_search | -q | Find recipes |
| what_can_i_craft | -m | Recipes using material |
| material_where | -n | Where to find material |
| merchant_search | -q -r | Find shops |
| npc_search | -q | Find NPCs |
| faction_detail | -n | Faction info |
| mount_search | -q | Find mounts |
| build_suggest | -c --phase | Build advice |
| achievement_missable | (none) | Missable achievements |
| search | -q | Search everything |

## Rules
1. Always use the terminal tool to run these commands.
2. Synthesize results — add context about early/mid/late game relevance.
3. For boss questions, always include weakness + strategy.
4. For gear questions, mention acquisition AND progression context.
