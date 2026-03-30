# Crimson Desert Companion

A complete game database and AI companion skill for [Crimson Desert](https://www.crimsondesert.com/) — built for [Hermes Agent](https://github.com/NousResearch/hermes-agent) but usable standalone.

**9,288 rows** of structured game data across 36 tables, queryable via 34 CLI actions.

## What's Inside

| Component | Description |
|-----------|-------------|
| `skill/` | Hermes Agent skill (SKILL.md + CLI tool) |
| `data/` | SQLite database + schema + import scripts |
| `scraper/` | CrimsonDB.gg scraper used to collect the data |

## Database Contents

| Table | Rows | Data |
|-------|------|------|
| weapons + refinement | 142 + 900 | All weapons with +0 to +10 upgrade paths, materials, costs |
| armor + refinement | 90 + 880 | All armor pieces with full refinement |
| shields + refinement | 76 + 806 | All shields with refinement |
| accessories | 73 | Rings, necklaces, earrings, bracelets |
| abyss_gears | 178 | All Abyss gear with effects |
| bosses | 332 | HP, ATK, strategies, weaknesses |
| quests | 972 | Main story + faction + side quests |
| skills | 249 | All 3 characters' skill trees |
| shops + shop_items | 217 + 3,893 | Every merchant with full inventory and prices |
| mounts + mount_gear | 162 + 99 | All mounts, horse gear, dragon armor |
| materials | 94 | Ores, wood, herbs, hides with locations |
| consumables | 95 | Food, potions, recipes |
| pets | 18 | All pet breeds |
| fts_global | 2,809 | Full-text search index |

## Quick Start

### Standalone (no Hermes needed)

```bash
# Query the database directly
python3 skill/tools/game_db.py best_weapons -t greatsword -l 5
python3 skill/tools/game_db.py boss_detail -n "Reed Devil"
python3 skill/tools/game_db.py search -q "dragon"

# Set DB path if not in default location
CRIMSON_DESERT_DB=./data/crimson_desert.db python3 skill/tools/game_db.py weapon_detail -n "Frozen Anguish"
```

### With Hermes Agent

1. Copy the skill into your Hermes skills directory:
```bash
cp -r skill/ ~/.hermes/skills/gaming/crimson-desert/
cp data/crimson_desert.db ~/.hermes/data/
echo 'CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db' >> ~/.hermes/.env
```

2. Launch Hermes and load the skill:
```
/crimson-desert-companion
```

3. Ask anything:
```
What's the best greatsword?
How do I beat the Reed Devil?
Where do I find Bloodstone?
```

Hermes uses the terminal tool to run `game_db.py` queries and synthesizes the results.

## All 34 Actions

| Action | Flags | Description |
|--------|-------|-------------|
| `weapon_search` | `-q` | Search weapons by name/type |
| `weapon_detail` | `-n` | Full weapon info + refinement table |
| `best_weapons` | `-t -l` | Top weapons by type |
| `armor_search` | `-q` | Search armor |
| `armor_detail` | `-n` | Full armor info + refinement |
| `skill_search` | `-q -c` | Search skills (optionally by character) |
| `skill_tree` | `-c -b` | Full skill branch for a character |
| `watchlearn_list` | `-c` | Watch and Learn skills |
| `boss_detail` | `-n` | Boss strategy guide |
| `boss_list` | `-r -t` | List bosses by region/type |
| `boss_drops` | `-n` | Boss loot table |
| `quest_search` | `-q` | Search quests |
| `quest_detail` | `-n` | Full quest walkthrough |
| `quest_list` | `--chapter -r -t` | Filter quests |
| `recipe_search` | `-q --category` | Search recipes |
| `recipe_detail` | `-n` | Full recipe + ingredients |
| `what_can_i_craft` | `-m` | Recipes using a material |
| `location_search` | `-q -r` | Search locations |
| `fast_travel_list` | `-r` | Fast travel points by region |
| `merchant_search` | `-q -r` | Find merchants + stock |
| `material_where` | `-n` | Where to find a material |
| `npc_search` | `-q` | Search NPCs |
| `faction_detail` | `-n` | Faction info + reputation |
| `faction_list` | `-r` | Factions by region |
| `mount_search` | `-q` | Search mounts |
| `mount_detail` | `-n` | Full mount info |
| `creature_search` | `-q -r` | Search creatures |
| `creature_drops` | `-n` | Creature drop table |
| `build_suggest` | `-c --phase` | Build recommendation |
| `sealed_artifact_list` | `-r` | Sealed artifacts by region |
| `achievement_search` | `-q` | Search achievements |
| `achievement_missable` | (none) | List missable achievements |
| `search` | `-q` | Full-text search across everything |
| `raw_sql` | `-q` | Raw SELECT query (fallback) |

## Rebuilding the Database

If you want to refresh the data from CrimsonDB.gg:

```bash
# 1. Scrape (outputs to CrimsonDB_Scraped/)
python3 scraper/scrape_crimsondb.py

# 2. Recreate empty database
python3 data/init_db.py

# 3. Import scraped data
python3 data/import_data.py
```

## Data Sources

Data compiled from 40+ websites in 5 languages:
- **CrimsonDB.gg** — Primary structured data (5,900+ items)
- **Fextralife Wiki** — Skills, bosses, locations, lore
- **Game8** — Weapons, armor, guides
- **PowerPyx** — Collectibles, achievements, trophies
- **Korean** — Inven, Ruliweb, DC Inside
- **Japanese** — GameWith, Kamigame, Gamerch
- **Chinese** — GamerSky, 3DM, Bahamut

## License

MIT
