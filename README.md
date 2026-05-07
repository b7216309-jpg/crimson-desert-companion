# Crimson Desert Companion

A Crimson Desert game database and AI companion skill for [Hermes Agent](https://github.com/NousResearch/hermes-agent), also usable standalone from the command line.

The repo bundles:

- a Hermes skill in `skill/`
- a SQLite database in `data/crimson_desert.db`
- import/scraper utilities in `data/` and `scraper/`

Current database snapshot: **12,000+ rows across populated tables and the FTS index**. Some schema tables are intentionally present but currently empty; see “Database Contents” below.

## What's Inside

- `skill/SKILL.md` — Hermes skill instructions.
- `skill/tools/game_db.py` — CLI lookup tool.
- `data/crimson_desert.db` — bundled SQLite database.
- `data/schema.sql` — database schema.
- `data/init_db.py` / `data/import_data.py` — rebuild helpers.
- `scraper/scrape_crimsondb.py` — scraper used to collect source data.

## Quick Start

### Standalone

```bash
# Query using an explicit DB path
python3 skill/tools/game_db.py best_weapons -t greatsword -l 5 --db data/crimson_desert.db
python3 skill/tools/game_db.py boss_detail -n "Reed Devil" --db data/crimson_desert.db
python3 skill/tools/game_db.py search -q "dragon" --db data/crimson_desert.db

# Or set the DB path once for the command
CRIMSON_DESERT_DB=./data/crimson_desert.db python3 skill/tools/game_db.py weapon_detail -n "Frozen Anguish"
```

### With Hermes Agent

Copy the skill and database into your Hermes user directory:

```bash
mkdir -p ~/.hermes/skills/gaming/crimson-desert-companion
mkdir -p ~/.hermes/data

cp skill/SKILL.md ~/.hermes/skills/gaming/crimson-desert-companion/
cp -r skill/tools ~/.hermes/skills/gaming/crimson-desert-companion/
cp data/crimson_desert.db ~/.hermes/data/
```

Optional, if you want to use a custom database location:

```bash
echo 'CRIMSON_DESERT_DB=~/.hermes/data/crimson_desert.db' >> ~/.hermes/.env
```

Then launch Hermes and load/use the skill by name:

```text
/crimson-desert-companion
```

Example questions:

```text
What's the best greatsword?
How do I beat the Reed Devil?
Where do I find Bloodstone?
Search for dragon mounts.
```

Hermes will use the terminal tool to run `game_db.py` queries and synthesize useful answers.

## Database Contents

### Populated in the bundled snapshot

- `weapons`: 142
- `weapon_refinement`: 900
- `armor`: 90
- `armor_refinement`: 880
- `shields`: 76
- `shield_refinement`: 806
- `accessories`: 73
- `abyss_gears`: 178
- `ammunition`: 12
- `bosses`: 332
- `quests`: 972
- `skills`: 249
- `shops`: 217
- `shop_items`: 3,893
- `materials`: 94
- `consumables`: 95
- `mounts`: 162
- `mount_gear`: 99
- `pets`: 18
- `fts_global`: 2,809 indexed entries

### Present in schema but empty in the bundled snapshot

These tables are reserved for refreshed/imported data and the CLI supports them, but the current database may return no rows:

- `achievements`
- `boss_drops`
- `builds`
- `camp_buildings`
- `creatures`
- `dispatch_missions`
- `factions`
- `farming_routes`
- `fast_travel`
- `hidden_bells`
- `locations`
- `npcs`
- `recipes_alchemy`
- `recipes_cooking`
- `recipes_crafting`
- `recipes_dye`
- `sealed_artifacts`

## CLI Actions

Run:

```bash
python3 skill/tools/game_db.py <action> [options] --db data/crimson_desert.db
```

Available actions:

- `weapon_search -q` — Search weapons by name/type.
- `weapon_detail -n` — Full weapon info + refinement table.
- `best_weapons -t -l` — Top weapons by type.
- `armor_search -q` — Search armor.
- `armor_detail -n` — Full armor info + refinement.
- `skill_search -q -c` — Search skills, optionally by character.
- `skill_tree -c -b` — Full skill branch for a character.
- `watchlearn_list -c` — Watch and Learn skills.
- `boss_detail -n` — Boss strategy guide.
- `boss_list -r -t` — List bosses by region/type.
- `boss_drops -n` — Boss loot table, if populated.
- `quest_search -q` — Search quests.
- `quest_detail -n` — Full quest walkthrough.
- `quest_list --chapter -r -t` — Filter quests.
- `recipe_search -q --category` — Search recipes.
- `recipe_detail -n` — Full recipe + ingredients.
- `what_can_i_craft -m` — Recipes using a material.
- `location_search -q -r` — Search locations.
- `fast_travel_list -r` — Fast travel points by region.
- `merchant_search -q -r` — Find merchants + stock.
- `material_where -n` — Where to find a material.
- `npc_search -q` — Search NPCs.
- `faction_detail -n` — Faction info + reputation.
- `faction_list -r` — Factions by region.
- `mount_search -q` — Search mounts.
- `mount_detail -n` — Full mount info.
- `creature_search -q -r` — Search creatures.
- `creature_drops -n` — Creature drop table.
- `build_suggest -c --phase` — Build recommendation.
- `sealed_artifact_list -r` — Sealed artifacts by region.
- `achievement_search -q` — Search achievements.
- `achievement_missable` — List missable achievements.
- `search -q` — Full-text search across populated indexed content.
- `raw_sql -q` — Guarded read-only `SELECT` fallback over approved game-data tables.

## Examples

```bash
# Top greatswords
python3 skill/tools/game_db.py best_weapons -t greatsword -l 5 --db data/crimson_desert.db

# Boss detail
python3 skill/tools/game_db.py boss_detail -n "Reed Devil" --db data/crimson_desert.db

# Material location
python3 skill/tools/game_db.py material_where -n "Bloodstone" --db data/crimson_desert.db

# Merchant lookup
python3 skill/tools/game_db.py merchant_search -q "weapon" -r hernand --db data/crimson_desert.db

# Full-text search
python3 skill/tools/game_db.py search -q "dragon" --db data/crimson_desert.db

# Guarded SQL fallback
python3 skill/tools/game_db.py raw_sql -q "SELECT name, base_attack FROM weapons ORDER BY base_attack DESC LIMIT 5" --db data/crimson_desert.db
```

## Rebuilding the Database

If you want to refresh data from the scraper:

```bash
# 1. Scrape source data; outputs to CrimsonDB_Scraped/
python3 scraper/scrape_crimsondb.py

# 2. Recreate empty database
python3 data/init_db.py

# 3. Import scraped data
python3 data/import_data.py
```

Then verify:

```bash
python3 - <<'PY'
import sqlite3
conn = sqlite3.connect('data/crimson_desert.db')
print(conn.execute('PRAGMA integrity_check').fetchone()[0])
PY
```

## Data Sources

The database was compiled from public Crimson Desert resources, primarily:

- CrimsonDB.gg
- Fextralife Wiki
- Game8
- PowerPyx
- Korean, Japanese, and Chinese community/wiki sources

Because Crimson Desert data changes over time, treat this repository as a snapshot. Refresh the database when exact current-patch data matters.

## License

MIT
