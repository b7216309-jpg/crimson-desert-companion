-- Crimson Desert Game Database Schema
-- For use with Hermes Agent game companion skill
-- All names snake_case, TEXT for descriptive, INTEGER for numeric, REAL for floats

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

-- ============================================================
-- EQUIPMENT
-- ============================================================

CREATE TABLE IF NOT EXISTS weapons (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    type            TEXT NOT NULL,  -- sword, spear, greatsword, bow, pistol, rifle, hand_cannon, dagger, axe, hammer, mace, rapier
    subtype         TEXT,           -- one_handed, two_handed, ranged
    base_attack     INTEGER DEFAULT 0,
    attack_speed    TEXT,           -- Lv 1, Lv 2, etc.
    crit_rate       TEXT,           -- Lv 1, Lv 2, etc.
    weight          REAL,
    rarity          TEXT DEFAULT 'common',  -- common, uncommon, rare, unique
    character_restriction TEXT DEFAULT 'all', -- kliff, damiane, oongka, all
    acquisition     TEXT,           -- shop, drop, chest, quest, craft
    location_found  TEXT,
    description     TEXT,
    signature_ability TEXT,
    UNIQUE(name)
);

CREATE TABLE IF NOT EXISTS weapon_refinement (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    weapon_id       INTEGER NOT NULL REFERENCES weapons(id) ON DELETE CASCADE,
    level           INTEGER NOT NULL,  -- 0 to 10
    attack          INTEGER,
    price           INTEGER,           -- silver cost
    materials       TEXT,              -- e.g. "6x Iron Ore, 6x Copper Ore, 1x Bloodstone"
    UNIQUE(weapon_id, level)
);

CREATE TABLE IF NOT EXISTS armor (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    slot            TEXT NOT NULL,      -- head, chest, gloves, boots, cloak
    base_defense    INTEGER DEFAULT 0,
    resistances_json TEXT,              -- JSON: {"fire":5, "frost":3, ...}
    rarity          TEXT DEFAULT 'common',
    character_restriction TEXT DEFAULT 'all',
    acquisition     TEXT,
    location_found  TEXT,
    set_name        TEXT,
    description     TEXT,
    UNIQUE(name)
);

CREATE TABLE IF NOT EXISTS armor_refinement (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    armor_id        INTEGER NOT NULL REFERENCES armor(id) ON DELETE CASCADE,
    level           INTEGER NOT NULL,
    defense         INTEGER,
    price           INTEGER,
    materials       TEXT,
    UNIQUE(armor_id, level)
);

CREATE TABLE IF NOT EXISTS shields (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    base_defense    INTEGER DEFAULT 0,
    guard_rate      TEXT,
    parry_modifier  REAL,
    weight          REAL,
    rarity          TEXT DEFAULT 'common',
    acquisition     TEXT,
    location_found  TEXT,
    description     TEXT,
    UNIQUE(name)
);

CREATE TABLE IF NOT EXISTS shield_refinement (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    shield_id       INTEGER NOT NULL REFERENCES shields(id) ON DELETE CASCADE,
    level           INTEGER NOT NULL,
    defense         INTEGER,
    price           INTEGER,
    materials       TEXT,
    UNIQUE(shield_id, level)
);

CREATE TABLE IF NOT EXISTS accessories (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    type            TEXT,              -- necklace, ring, earring, bracelet
    base_stat       TEXT,
    rarity          TEXT DEFAULT 'common',
    acquisition     TEXT,
    location_found  TEXT,
    description     TEXT,
    UNIQUE(name)
);

CREATE TABLE IF NOT EXISTS abyss_gears (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    category        TEXT,              -- stat_boosting, ability_active, ability_triggered, utility, enemy_type
    effect          TEXT NOT NULL,
    slot_type       TEXT,              -- weapon, armor, shield, any
    rarity          TEXT,
    source          TEXT,
    description     TEXT,
    UNIQUE(name)
);

CREATE TABLE IF NOT EXISTS ammunition (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    type            TEXT,              -- arrow, bullet, cannonball
    damage_bonus    INTEGER DEFAULT 0,
    price           INTEGER,
    description     TEXT,
    UNIQUE(name)
);

-- ============================================================
-- SKILLS
-- ============================================================

CREATE TABLE IF NOT EXISTS skills (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    character       TEXT NOT NULL,      -- kliff, damiane, oongka, universal
    branch          TEXT,              -- stamina, health, spirit
    category        TEXT,              -- armed_combat, marksmanship, keen_senses, grappling, unarmed, elemental, force_palm, flight
    tier            INTEGER,
    input_command   TEXT,              -- e.g. "R1 + Triangle"
    stamina_cost    INTEGER,
    spirit_cost     INTEGER,
    cost_artifacts  INTEGER DEFAULT 0,
    prerequisite_skill TEXT,
    unlock_requirement TEXT,           -- e.g. "Armed Combat Lv 3" or "Watch and Learn"
    description     TEXT,
    effect          TEXT,
    inner_skills    TEXT,              -- comma-separated names of inner skills
    watch_and_learn INTEGER DEFAULT 0, -- boolean
    watch_learn_source TEXT,           -- NPC/enemy name
    watch_learn_location TEXT,
    UNIQUE(name, character)
);

-- ============================================================
-- BOSSES
-- ============================================================

CREATE TABLE IF NOT EXISTS bosses (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    type            TEXT NOT NULL,      -- story, world, dungeon, mini, raid, bounty
    chapter         TEXT,
    region          TEXT,
    location        TEXT,
    health          INTEGER,
    attack          INTEGER,
    difficulty_tier TEXT,               -- tutorial, moderate, hard, very_hard, scripted
    phases          TEXT,
    weakness_element TEXT,
    weakness_weapon_type TEXT,
    attack_patterns TEXT,
    strategy        TEXT,
    rewards_text    TEXT,
    drops_artifact  INTEGER DEFAULT 0,
    learnable_skill TEXT,              -- skill name learned via Watch and Learn
    UNIQUE(name)
);

CREATE TABLE IF NOT EXISTS boss_drops (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    boss_id         INTEGER NOT NULL REFERENCES bosses(id) ON DELETE CASCADE,
    item_type       TEXT,              -- weapon, armor, material, artifact, accessory, consumable
    item_name       TEXT NOT NULL,
    drop_rate_note  TEXT
);

-- ============================================================
-- QUESTS
-- ============================================================

CREATE TABLE IF NOT EXISTS quests (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    type            TEXT NOT NULL,      -- main, side, faction, greymane, repeatable, bounty
    chapter         TEXT,
    region          TEXT,
    giver_npc       TEXT,
    location        TEXT,
    objectives      TEXT,
    rewards_text    TEXT,
    prerequisites   TEXT,
    boss_encounter  TEXT,
    walkthrough     TEXT,
    faction         TEXT,
    UNIQUE(name)
);

-- ============================================================
-- CRAFTING
-- ============================================================

CREATE TABLE IF NOT EXISTS recipes_cooking (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    quality_tier    TEXT,               -- basic, field_grill, field_pot, feast, drink
    hp_restore      INTEGER,
    spirit_restore  INTEGER,
    buff_effect     TEXT,
    buff_duration   TEXT,
    recipe_book_location TEXT,
    ingredients_text TEXT,              -- human-readable ingredient list
    UNIQUE(name)
);

CREATE TABLE IF NOT EXISTS recipes_alchemy (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    type            TEXT,               -- elixir, potion, pill, special
    effect          TEXT,
    duration        TEXT,
    recipe_book_location TEXT,
    ingredients_text TEXT,
    cauldron_location TEXT,
    UNIQUE(name)
);

CREATE TABLE IF NOT EXISTS recipes_crafting (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    item_type       TEXT,               -- weapon, armor, shield
    result_item_name TEXT NOT NULL,
    materials_text  TEXT,               -- human-readable materials list
    blueprint_location TEXT,
    UNIQUE(result_item_name)
);

CREATE TABLE IF NOT EXISTS recipes_dye (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    color_family    TEXT,
    ingredients_text TEXT,
    shade_notes     TEXT,
    UNIQUE(name)
);

CREATE TABLE IF NOT EXISTS materials (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    type            TEXT,               -- ore, wood, herb, hide, meat, fish, cloth, bone, insect, mushroom, other
    region          TEXT,
    gathering_method TEXT,              -- mining, logging, hunting, fishing, gathering, shop
    rarity          TEXT,
    price           INTEGER,
    used_in_text    TEXT,               -- what recipes/crafts use this
    description     TEXT,
    UNIQUE(name)
);

CREATE TABLE IF NOT EXISTS consumables (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    type            TEXT,               -- meal, tea, potion, elixir, ingredient
    effect          TEXT,
    price           INTEGER,
    description     TEXT,
    UNIQUE(name)
);

-- ============================================================
-- WORLD
-- ============================================================

CREATE TABLE IF NOT EXISTS locations (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    type            TEXT,               -- city, town, village, camp, dungeon, cave, ruins, viewpoint, poi, fortress, sanctum
    region          TEXT NOT NULL,      -- hernand, pailune, demeniss, delesyia, crimson_desert, abyss
    description     TEXT,
    notable_npcs    TEXT,
    notable_items   TEXT,
    UNIQUE(name, region)
);

CREATE TABLE IF NOT EXISTS fast_travel (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    type            TEXT,               -- nexus, cresset, waystone, abyss_trace
    region          TEXT,
    location_description TEXT,
    puzzle_description TEXT,
    puzzle_solution TEXT,
    UNIQUE(name)
);

CREATE TABLE IF NOT EXISTS sealed_artifacts (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    region          TEXT NOT NULL,
    location_description TEXT NOT NULL,
    challenge_name  TEXT,
    challenge_type  TEXT,               -- mastery, combat, life, exploration, minigame
    challenge_requirement TEXT,
    reward_type     TEXT,
    nearby_landmark TEXT,
    UNIQUE(location_description)
);

CREATE TABLE IF NOT EXISTS hidden_bells (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    number          INTEGER NOT NULL,
    region          TEXT,
    location        TEXT NOT NULL,
    instructions    TEXT,
    chapter_available TEXT,
    UNIQUE(number)
);

-- ============================================================
-- NPCs & FACTIONS
-- ============================================================

CREATE TABLE IF NOT EXISTS npcs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    role            TEXT,               -- merchant, quest_giver, recruit, blacksmith, cook, innkeeper, trainer, bounty_target
    region          TEXT,
    location        TEXT,
    faction         TEXT,
    merchant_stock_summary TEXT,
    quest_associations TEXT,
    recruitable     INTEGER DEFAULT 0,
    recruit_quest   TEXT,
    affinity_reward TEXT,
    description     TEXT,
    UNIQUE(name, region)
);

CREATE TABLE IF NOT EXISTS shops (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_name       TEXT NOT NULL,
    npc_name        TEXT,
    region          TEXT,
    location        TEXT,
    shop_type       TEXT,               -- equipment, grocer, blackmarket, general, saddlery, tanner, tailor, bank, ore_vendor, contribution
    UNIQUE(shop_name, location)
);

CREATE TABLE IF NOT EXISTS shop_items (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_id         INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    item_name       TEXT NOT NULL,
    price           INTEGER,
    currency        TEXT DEFAULT 'copper', -- copper, silver, contribution_points
    category        TEXT,
    description     TEXT
);

CREATE TABLE IF NOT EXISTS factions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    region          TEXT,
    alignment       TEXT,               -- friendly, neutral, hostile
    type            TEXT,               -- noble_house, merchant, military, religious, academic, guardian, outlaw, community
    description     TEXT,
    reputation_rewards_json TEXT,       -- JSON tiers
    quest_chain_names TEXT,
    key_npcs        TEXT,
    UNIQUE(name)
);

-- ============================================================
-- MOUNTS & CREATURES
-- ============================================================

CREATE TABLE IF NOT EXISTS mounts (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    type            TEXT,               -- horse, bear, wolf, boar, buffalo, camel, elephant, dragon, mech, raptor, vehicle, other
    category        TEXT,               -- permanent, temporary, vehicle
    speed           TEXT,
    stamina         TEXT,
    combat_capable  INTEGER DEFAULT 0,
    permanent       INTEGER DEFAULT 0,
    acquisition     TEXT,
    location        TEXT,
    abilities       TEXT,
    progression_notes TEXT,
    UNIQUE(name)
);

CREATE TABLE IF NOT EXISTS mount_gear (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    slot            TEXT,               -- champron, barding, saddle, stirrups, horseshoes, dragon_armor, mech_gear
    tier            TEXT,
    attack_bonus    INTEGER DEFAULT 0,
    defense_bonus   INTEGER DEFAULT 0,
    other_stats     TEXT,
    price           INTEGER,
    acquisition     TEXT,
    UNIQUE(name)
);

CREATE TABLE IF NOT EXISTS creatures (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    type            TEXT,               -- herbivore, predator, bird, fish, insect, reptile, arthropod, amphibian, domestic, ambient
    region          TEXT,
    behavior        TEXT,               -- aggressive, passive, passive_until_provoked, flees
    drops_json      TEXT,               -- JSON array of drops
    hunting_tips    TEXT,
    tameable        INTEGER DEFAULT 0,
    rideable        INTEGER DEFAULT 0,
    UNIQUE(name)
);

CREATE TABLE IF NOT EXISTS pets (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    species         TEXT,               -- dog, cat
    breed           TEXT,
    location_found  TEXT,
    trust_threshold INTEGER DEFAULT 100,
    abilities       TEXT,
    description     TEXT,
    UNIQUE(name)
);

-- ============================================================
-- BUILDS & META
-- ============================================================

CREATE TABLE IF NOT EXISTS builds (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    character       TEXT NOT NULL,
    phase           TEXT,               -- early, mid, late, endgame
    weapons         TEXT,
    armor_priority  TEXT,
    abyss_cores     TEXT,
    key_skills      TEXT,
    playstyle_notes TEXT,
    UNIQUE(name, character)
);

CREATE TABLE IF NOT EXISTS farming_routes (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    type            TEXT,               -- artifact, silver, material, abyss_core, exp
    method          TEXT,
    location        TEXT,
    estimated_rate  TEXT,
    notes           TEXT,
    UNIQUE(name)
);

-- ============================================================
-- ACHIEVEMENTS
-- ============================================================

CREATE TABLE IF NOT EXISTS achievements (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    description     TEXT,
    requirement     TEXT,
    trophy_type     TEXT,               -- platinum, gold, silver, bronze
    missable        INTEGER DEFAULT 0,
    category        TEXT,
    tips            TEXT,
    UNIQUE(name)
);

-- ============================================================
-- CAMP MANAGEMENT
-- ============================================================

CREATE TABLE IF NOT EXISTS camp_buildings (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    function        TEXT,
    unlock_requirement TEXT,
    upgrade_tiers   TEXT,
    upgrade_costs   TEXT,
    UNIQUE(name)
);

CREATE TABLE IF NOT EXISTS dispatch_missions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    type            TEXT,
    resource_cost   TEXT,
    rewards         TEXT,
    optimal_comrade TEXT,
    duration        TEXT,
    UNIQUE(name)
);

-- ============================================================
-- INDEXES
-- ============================================================

CREATE INDEX IF NOT EXISTS idx_weapons_name ON weapons(name);
CREATE INDEX IF NOT EXISTS idx_weapons_type ON weapons(type);
CREATE INDEX IF NOT EXISTS idx_weapons_subtype ON weapons(subtype);
CREATE INDEX IF NOT EXISTS idx_armor_name ON armor(name);
CREATE INDEX IF NOT EXISTS idx_armor_slot ON armor(slot);
CREATE INDEX IF NOT EXISTS idx_shields_name ON shields(name);
CREATE INDEX IF NOT EXISTS idx_skills_name ON skills(name);
CREATE INDEX IF NOT EXISTS idx_skills_character ON skills(character);
CREATE INDEX IF NOT EXISTS idx_skills_branch ON skills(branch);
CREATE INDEX IF NOT EXISTS idx_bosses_name ON bosses(name);
CREATE INDEX IF NOT EXISTS idx_bosses_region ON bosses(region);
CREATE INDEX IF NOT EXISTS idx_bosses_type ON bosses(type);
CREATE INDEX IF NOT EXISTS idx_quests_name ON quests(name);
CREATE INDEX IF NOT EXISTS idx_quests_type ON quests(type);
CREATE INDEX IF NOT EXISTS idx_quests_region ON quests(region);
CREATE INDEX IF NOT EXISTS idx_quests_chapter ON quests(chapter);
CREATE INDEX IF NOT EXISTS idx_locations_name ON locations(name);
CREATE INDEX IF NOT EXISTS idx_locations_region ON locations(region);
CREATE INDEX IF NOT EXISTS idx_npcs_name ON npcs(name);
CREATE INDEX IF NOT EXISTS idx_npcs_region ON npcs(region);
CREATE INDEX IF NOT EXISTS idx_factions_name ON factions(name);
CREATE INDEX IF NOT EXISTS idx_factions_region ON factions(region);
CREATE INDEX IF NOT EXISTS idx_materials_name ON materials(name);
CREATE INDEX IF NOT EXISTS idx_materials_type ON materials(type);
CREATE INDEX IF NOT EXISTS idx_mounts_name ON mounts(name);
CREATE INDEX IF NOT EXISTS idx_mounts_type ON mounts(type);
CREATE INDEX IF NOT EXISTS idx_creatures_name ON creatures(name);
CREATE INDEX IF NOT EXISTS idx_creatures_region ON creatures(region);
CREATE INDEX IF NOT EXISTS idx_shop_items_item ON shop_items(item_name);
CREATE INDEX IF NOT EXISTS idx_achievements_name ON achievements(name);
CREATE INDEX IF NOT EXISTS idx_sealed_artifacts_region ON sealed_artifacts(region);

-- Full-text search virtual tables
CREATE VIRTUAL TABLE IF NOT EXISTS fts_global USING fts5(
    source_table,
    source_id,
    name,
    content,
    tokenize='porter unicode61'
);
