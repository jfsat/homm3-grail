# game_data.py - Official HoMM3 Complete (SoD) Creatures and Artifacts Database

ARTIFACTS = [
    (  0, "Spell Book"),
    (  1, "Spell Scroll"),
    (  2, "The Grail"),
    (  3, "Catapult"),
    (  4, "Ballista"),
    (  5, "Ammo Cart"),
    (  6, "First Aid Tent"),
    (  7, "Centaurs Axe"),
    (  8, "Blackshard of the Dead Knight"),
    (  9, "Greater Gnoll's Flail"),
    ( 10, "Ogre's Club of Havoc"),
    ( 11, "Sword of Hellfire"),
    ( 12, "Titan's Gladius"),
    ( 13, "Shield of the Dwarven Lords"),
    ( 14, "Shield of the Yawning Dead"),
    ( 15, "Buckler of the Gnoll King"),
    ( 16, "Targ of the Rampaging Ogre"),
    ( 17, "Shield of the Damned"),
    ( 18, "Sentinel's Shield"),
    ( 19, "Helm of the Alabaster Unicorn"),
    ( 20, "Skull Helmet"),
    ( 21, "Helm of Chaos"),
    ( 22, "Crown of the Supreme Magi"),
    ( 23, "Hellstorm Helmet"),
    ( 24, "Thunder Helmet"),
    ( 25, "Breastplate of Petrified Wood"),
    ( 26, "Rib Cage"),
    ( 27, "Scales of the Greater Basilisk"),
    ( 28, "Tunic of the Cyclops King"),
    ( 29, "Breastplate of Brimstone"),
    ( 30, "Titan's Cuirass"),
    ( 31, "Armor of Wonder"),
    ( 32, "Sandals of the Saint"),
    ( 33, "Celestial Necklace of Bliss"),
    ( 34, "Lion's Shield of Courage"),
    ( 35, "Sword of Judgement"),
    ( 36, "Helm of Heavenly Enlightenment"),
    ( 37, "Quiet Eye of the Dragon"),
    ( 38, "Red Dragon Flame Tongue"),
    ( 39, "Dragon Scale Shield"),
    ( 40, "Dragon Scale Armor"),
    ( 41, "Dragonbone Greaves"),
    ( 42, "Dragon Wing Tabard"),
    ( 43, "Necklace of Dragonteeth"),
    ( 44, "Crown of Dragontooth"),
    ( 45, "Still Eye of the Dragon"),
    ( 46, "Clover of Fortune"),
    ( 47, "Cards of Prophecy"),
    ( 48, "Ladybird of Luck"),
    ( 49, "Badge of Courage"),
    ( 50, "Crest of Valor"),
    ( 51, "Glyph of Gallantry"),
    ( 52, "Speculum"),
    ( 53, "Spyglass"),
    ( 54, "Amulet of the Undertaker"),
    ( 55, "Vampire's Cowl"),
    ( 56, "Dead Man's Boots"),
    ( 57, "Garniture of Interference"),
    ( 58, "Surcoat of Counterpoise"),
    ( 59, "Boots of Polarity"),
    ( 60, "Bow of Elven Cherrywood"),
    ( 61, "Bowstring of the Unicorn's Mane"),
    ( 62, "Angel Feather Arrows"),
    ( 63, "Bird of Perception"),
    ( 64, "Stoic Watchman"),
    ( 65, "Emblem of Cognizance"),
    ( 66, "Statesman's Medal"),
    ( 67, "Diplomat's Ring"),
    ( 68, "Ambassador's Sash"),
    ( 69, "Ring of the Wayfarer"),
    ( 70, "Equestrian's Gloves"),
    ( 71, "Necklace of Ocean Guidance"),
    ( 72, "Angel Wings"),
    ( 73, "Charm of Mana"),
    ( 74, "Talisman of Mana"),
    ( 75, "Mystic Orb of Mana"),
    ( 76, "Collar of Conjuring"),
    ( 77, "Ring of Conjuring"),
    ( 78, "Cape of Conjuring"),
    ( 79, "Orb of the Firmament"),
    ( 80, "Orb of Silt"),
    ( 81, "Orb of Tempestuous Fire"),
    ( 82, "Orb of Driving Rain"),
    ( 83, "Recanter's Cloak"),
    ( 84, "Spirit of Oppression"),
    ( 85, "Hourglass of the Evil Hour"),
    ( 86, "Tome of Fire Magic"),
    ( 87, "Tome of Air Magic"),
    ( 88, "Tome of Water Magic"),
    ( 89, "Tome of Earth Magic"),
    ( 90, "Boots of Levitation"),
    ( 91, "Golden Bow"),
    ( 92, "Sphere of Permanence"),
    ( 93, "Orb of Vulnerability"),
    ( 94, "Ring of Vitality"),
    ( 95, "Ring of Life"),
    ( 96, "Vial of Lifeblood"),
    ( 97, "Necklace of Swiftness"),
    ( 98, "Boots of Speed"),
    ( 99, "Cape of Velocity"),
    (100, "Pendant of Dispassion"),
    (101, "Pendant of Second Sight"),
    (102, "Pendant of Holiness"),
    (103, "Pendant of Life"),
    (104, "Pendant of Death"),
    (105, "Pendant of Free Will"),
    (106, "Pendant of Negativity"),
    (107, "Pendant of Total Recall"),
    (108, "Pendant of Courage"),
    (109, "Everflowing Crystal Cloak"),
    (110, "Ring of Infinite Gems"),
    (111, "Everpouring Vial of Mercury"),
    (112, "Inexhaustible Cart of Ore"),
    (113, "Eversmoking Ring of Sulfur"),
    (114, "Inexhaustible Cart of Lumber"),
    (115, "Endless Sack of Gold"),
    (116, "Endless Bag of Gold"),
    (117, "Endless Purse of Gold"),
    (118, "Legs of Legion"),
    (119, "Loins of Legion"),
    (120, "Torso of Legion"),
    (121, "Arms of Legion"),
    (122, "Head of Legion"),
    (123, "Sea Captain's Hat"),
    (124, "Spellbinder's Hat"),
    (125, "Shackles of War"),
    (126, "Orb of Inhibition"),
    (127, "Vial of Dragon Blood"),
    (128, "Armageddon's Blade"),
    (129, "Angelic Alliance"),
    (130, "Cloak of the Undead King"),
    (131, "Elixir of Life"),
    (132, "Armor of the Damned"),
    (133, "Statue of Legion"),
    (134, "Power of the Dragon Father"),
    (135, "Titan's Thunder"),
    (136, "Admiral's Hat"),
    (137, "Bow of the Sharpshooter"),
    (138, "Wizard's Well"),
    (139, "Ring of the Magi"),
    (140, "Cornucopia"),
    (141, "Diplomat's Suit"),
    (142, "Mired in Neutrality"),
    (143, "Ironfist of the Ogre"),
]

ARTIFACT_DICT = {aid: name for aid, name in ARTIFACTS}

CREATURES = [
    (  0, "Pikeman"),
    (  1, "Halberdier"),
    (  2, "Archer"),
    (  3, "Marksman"),
    (  4, "Griffin"),
    (  5, "Royal Griffin"),
    (  6, "Swordsman"),
    (  7, "Crusader"),
    (  8, "Monk"),
    (  9, "Zealot"),
    ( 10, "Cavalier"),
    ( 11, "Champion"),
    ( 12, "Angel"),
    ( 13, "Archangel"),
    ( 14, "Centaur"),
    ( 15, "Centaur Captain"),
    ( 16, "Dwarf"),
    ( 17, "Battle Dwarf"),
    ( 18, "Wood Elf"),
    ( 19, "Grand Elf"),
    ( 20, "Pegasus"),
    ( 21, "Silver Pegasus"),
    ( 22, "Dendroid Guard"),
    ( 23, "Dendroid Soldier"),
    ( 24, "Unicorn"),
    ( 25, "War Unicorn"),
    ( 26, "Green Dragon"),
    ( 27, "Gold Dragon"),
    ( 28, "Gremlin"),
    ( 29, "Master Gremlin"),
    ( 30, "Stone Gargoyle"),
    ( 31, "Obsidian Gargoyle"),
    ( 32, "Stone Golem"),
    ( 33, "Iron Golem"),
    ( 34, "Mage"),
    ( 35, "Arch Mage"),
    ( 36, "Genie"),
    ( 37, "Master Genie"),
    ( 38, "Naga"),
    ( 39, "Naga Queen"),
    ( 40, "Giant"),
    ( 41, "Titan"),
    ( 42, "Imp"),
    ( 43, "Familiar"),
    ( 44, "Gog"),
    ( 45, "Magog"),
    ( 46, "Hell Hound"),
    ( 47, "Cerberus"),
    ( 48, "Demon"),
    ( 49, "Horned Demon"),
    ( 50, "Pit Fiend"),
    ( 51, "Pit Lord"),
    ( 52, "Efreeti"),
    ( 53, "Efreet Sultan"),
    ( 54, "Devil"),
    ( 55, "Arch Devil"),
    ( 56, "Skeleton"),
    ( 57, "Skeleton Warrior"),
    ( 58, "Walking Dead"),
    ( 59, "Zombie"),
    ( 60, "Wight"),
    ( 61, "Wraith"),
    ( 62, "Vampire"),
    ( 63, "Vampire Lord"),
    ( 64, "Lich"),
    ( 65, "Power Lich"),
    ( 66, "Black Knight"),
    ( 67, "Dread Knight"),
    ( 68, "Bone Dragon"),
    ( 69, "Ghost Dragon"),
    ( 70, "Troglodyte"),
    ( 71, "Infernal Troglodyte"),
    ( 72, "Harpy"),
    ( 73, "Harpy Hag"),
    ( 74, "Beholder"),
    ( 75, "Evil Eye"),
    ( 76, "Medusa"),
    ( 77, "Medusa Queen"),
    ( 78, "Minotaur"),
    ( 79, "Minotaur King"),
    ( 80, "Manticore"),
    ( 81, "Scorpicore"),
    ( 82, "Red Dragon"),
    ( 83, "Black Dragon"),
    ( 84, "Goblin"),
    ( 85, "Hobgoblin"),
    ( 86, "Wolf Rider"),
    ( 87, "Wolf Raider"),
    ( 88, "Orc"),
    ( 89, "Orc Chieftain"),
    ( 90, "Ogre"),
    ( 91, "Ogre Mage"),
    ( 92, "Roc"),
    ( 93, "Thunderbird"),
    ( 94, "Cyclops"),
    ( 95, "Cyclops King"),
    ( 96, "Behemoth"),
    ( 97, "Ancient Behemoth"),
    ( 98, "Gnoll"),
    ( 99, "Gnoll Marauder"),
    (100, "Lizardman"),
    (101, "Lizard Warrior"),
    (102, "Gorgon"),
    (103, "Mighty Gorgon"),
    (104, "Serpent Fly"),
    (105, "Dragon Fly"),
    (106, "Basilisk"),
    (107, "Greater Basilisk"),
    (108, "Wyvern"),
    (109, "Wyvern Monarch"),
    (110, "Hydra"),
    (111, "Chaos Hydra"),
    (112, "Air Elemental"),
    (113, "Earth Elemental"),
    (114, "Fire Elemental"),
    (115, "Water Elemental"),
    (116, "Gold Golem"),
    (117, "Diamond Golem"),
    (118, "Pixie"),
    (119, "Sprite"),
    (120, "Psychic Elemental"),
    (121, "Magic Elemental"),
    (122, "NOT USED (1)"),
    (123, "Ice Elemental"),
    (124, "NOT USED (2)"),
    (125, "Magma Elemental"),
    (126, "NOT USED (3)"),
    (127, "Storm Elemental"),
    (128, "NOT USED (4)"),
    (129, "Energy Elemental"),
    (130, "Firebird"),
    (131, "Phoenix"),
    (132, "Azure Dragon"),
    (133, "Crystal Dragon"),
    (134, "Faerie Dragon"),
    (135, "Rust Dragon"),
    (136, "Enchanter"),
    (137, "Sharpshooter"),
    (138, "Halfling"),
    (139, "Peasant"),
    (140, "Boar"),
    (141, "Mummy"),
    (142, "Nomad"),
    (143, "Rogue"),
    (144, "Troll"),
    (145, "Catapult"),
    (146, "Ballista"),
    (147, "First Aid Tent"),
    (148, "Ammo Cart"),
    (149, "Arrow Tower"),
]

CREATURE_DICT = {cid: name for cid, name in CREATURES}

# Native town of each creature ID (SoD + HotA). Anything not listed is Neutral.
_TOWN_RANGES = [
    ("Castle", range(0, 14)),
    ("Rampart", range(14, 28)),
    ("Tower", range(28, 42)),
    ("Inferno", range(42, 56)),
    ("Necropolis", range(56, 70)),
    ("Dungeon", range(70, 84)),
    ("Stronghold", range(84, 98)),
    ("Fortress", range(98, 112)),
    ("Conflux", (112, 113, 114, 115, 118, 119, 120, 121, 123, 125, 127, 129, 130, 131)),
    ("Cove", (151,) + tuple(range(153, 167))),
    ("Factory", range(171, 186)),
    ("Bulwark", range(186, 200)),
]
CREATURE_TOWNS = {cid: town for town, ids in _TOWN_RANGES for cid in ids}
TOWN_ORDER = [town for town, _ in _TOWN_RANGES] + ["Neutral"]


# Within a town, creatures sort by ID, which already pairs each unit with its upgrade,
# except where the game's IDs don't. These positions put such creatures where the town's
# dwellings list them.
CREATURE_SORT_POS = {
    # Conflux: Pixie/Sprite, Air/Storm, Water/Ice, Fire/Energy, Earth/Magma, Psychic/Magic, Firebird/Phoenix
    118: 112.0, 119: 112.1, 112: 112.2, 127: 112.3, 115: 112.4, 123: 112.5,
    114: 112.6, 129: 112.7, 113: 112.8, 125: 112.9, 120: 113.0, 121: 113.1,
    # Cove: Sea Dog is the Pirate's second upgrade, listed after Corsair
    151: 158.5,
}


def creature_sort_pos(cid: int) -> float:
    return CREATURE_SORT_POS.get(cid, cid)


def creature_town(cid: int, is_hota: bool = False) -> str:
    """Town a creature belongs to, or "Neutral". HotA moved the Halfling into Factory."""
    if is_hota and cid == 138:
        return "Factory"
    return CREATURE_TOWNS.get(cid, "Neutral")

EQUIPPED_SLOT_NAMES = [
    (0, "Head"),
    (1, "Shoulders"),
    (2, "Neck"),
    (3, "Right Hand"),
    (4, "Left Hand"),
    (5, "Torso"),
    (6, "Right Ring"),
    (7, "Left Ring"),
    (8, "Feet"),
    (9, "Misc 1"),
    (10, "Misc 2"),
    (11, "Misc 3"),
    (12, "Misc 4")
]

WAR_MACHINE_SLOTS = [
    ("ballista", 13, 4, "Ballista"),
    ("ammo_cart", 14, 5, "Ammo Cart"),
    ("first_aid", 15, 6, "First Aid Tent"),
    ("catapult", 16, 3, "Catapult"),
    ("spell_book", 17, 0, "Spell Book"),
]

# Equipped Artifact Slot Valid ID Definitions (0-12 Paperdoll Slots)
# Generated from official ARTRAITS.TXT + SoD Combination Artifact mappings
EQUIPPED_SLOT_ARTIFACT_IDS = {
    0: [19, 20, 21, 22, 23, 24, 36, 44, 123, 124, 136],  # Head
    1: [42, 55, 58, 68, 72, 78, 83, 99, 109, 130, 141],  # Shoulders
    2: [33, 43, 54, 57, 66, 71, 76, 97, 100, 101, 102, 103, 104, 105, 106, 107, 108],  # Neck
    3: [7, 8, 9, 10, 11, 12, 35, 38, 128, 129, 135, 143],  # Right Hand (Weapons)
    4: [13, 14, 15, 16, 17, 18, 34, 39],  # Left Hand (Shields)
    5: [25, 26, 27, 28, 29, 30, 31, 40, 132, 134],  # Torso (Armor)
    6: [37, 45, 67, 69, 70, 77, 94, 95, 110, 113, 139],  # Right Ring
    7: [37, 45, 67, 69, 70, 77, 94, 95, 110, 113, 139],  # Left Ring
    8: [32, 41, 56, 59, 90, 98],  # Feet (Boots)
    9: [46, 47, 48, 49, 50, 51, 52, 53, 60, 61, 62, 63, 64, 65, 73, 74, 75, 79, 80, 81, 82, 84, 85, 86, 87, 88, 89, 91, 92, 93, 96, 111, 112, 114, 115, 116, 117, 118, 119, 120, 121, 122, 125, 126, 127, 131, 133, 137, 138, 140, 142],  # Misc 1
}

# Slots 10, 11, 12 share the exact same Misc pool as Slot 9
for _sidx in (10, 11, 12):
    EQUIPPED_SLOT_ARTIFACT_IDS[_sidx] = list(EQUIPPED_SLOT_ARTIFACT_IDS[9])

SLOT_ALLOWED_ARTIFACTS = {
    sidx: [(aid, ARTIFACT_DICT[aid]) for aid in aids if aid in ARTIFACT_DICT]
    for sidx, aids in EQUIPPED_SLOT_ARTIFACT_IDS.items()
}



# =============================================================================
# Horn of the Abyss (HotA 1.8.x) additions
# Extracted directly from the running h3hota HD.exe creature / artifact / skill
# tables. The artifact "position" value is the game's own slot category:
#   1=Head 2=Shoulders 3=Neck 4=Right Hand 5=Left Hand 6=Torso 7=Ring 8=Feet 9=Misc
# =============================================================================

SKILLS_SOD = [
    "Pathfinding", "Archery", "Logistics", "Scouting", "Diplomacy",
    "Navigation", "Leadership", "Wisdom", "Mysticism", "Luck",
    "Ballistics", "Eagle Eye", "Necromancy", "Estates", "Fire Magic",
    "Air Magic", "Water Magic", "Earth Magic", "Scholar", "Tactics",
    "Artillery", "Learning", "Offense", "Armorer", "Intelligence",
    "Sorcery", "Resistance", "First Aid",
]
SKILLS_HOTA = SKILLS_SOD + ["Interference", "Runes"]

HOTA_CANNON_ID = 146

# Artifacts whose names / slots differ in HotA
HOTA_ARTIFACT_RENAMES = {
    7: "Centaur's Axe",
    141: "Diplomat's Cloak",
    142: "Pendant of Reflection",
}

HOTA_EXTRA_CREATURES = [
    (150, "Cannon"),
    (151, "Sea Dog"),
    (152, "Electric Tower"),
    (153, "Nymph"),
    (154, "Oceanid"),
    (155, "Crew Mate"),
    (156, "Seaman"),
    (157, "Pirate"),
    (158, "Corsair"),
    (159, "Stormbird"),
    (160, "Ayssid"),
    (161, "Sea Witch"),
    (162, "Sorceress"),
    (163, "Nix"),
    (164, "Nix Warrior"),
    (165, "Sea Serpent"),
    (166, "Haspid"),
    (167, "Satyr"),
    (168, "Fangarm"),
    (169, "Leprechaun"),
    (170, "Steel Golem"),
    (171, "Halfling Grenadier"),
    (172, "Mechanic"),
    (173, "Engineer"),
    (174, "Armadillo"),
    (175, "Bellwether Armadillo"),
    (176, "Automaton"),
    (177, "Sentinel Automaton"),
    (178, "Sandworm"),
    (179, "Olgoi-Khorkhoi"),
    (180, "Gunslinger"),
    (181, "Bounty Hunter"),
    (182, "Couatl"),
    (183, "Crimson Couatl"),
    (184, "Dreadnought"),
    (185, "Juggernaut"),
    (186, "Kobold"),
    (187, "Kobold Foreman"),
    (188, "Mountain Ram"),
    (189, "Argali"),
    (190, "Snow Elf"),
    (191, "Steel Elf"),
    (192, "Yeti"),
    (193, "Yeti Runemaster"),
    (194, "Shaman"),
    (195, "Great Shaman"),
    (196, "Mammoth"),
    (197, "War Mammoth"),
    (198, "Jotunn"),
    (199, "Jotunn Warlord"),
]

# (id, name, game slot category)
HOTA_EXTRA_ARTIFACTS = [
    (147, "Trident of Dominion", 4),
    (148, "Shield of Naval Glory", 5),
    (149, "Royal Armor of Nix", 6),
    (150, "Crown of the Five Seas", 1),
    (151, "Wayfarer's Boots", 8),
    (152, "Runes of Imminency", 9),
    (153, "Demon's Horseshoe", 9),
    (154, "Shaman's Puppet", 9),
    (155, "Hideous Mask", 9),
    (156, "Ring of Suppression", 7),
    (157, "Pendant of Downfall", 3),
    (158, "Ring of Oblivion", 7),
    (159, "Cape of Silence", 2),
    (160, "Golden Goose", 9),
    (161, "Horn of the Abyss", 9),
    (162, "Charm of Eclipse", 9),
    (163, "Seal of Sunset", 7),
    (164, "Plate of Dying Light", 6),
    (165, "Sleepkeeper", 9),
]

# Game slot category -> paperdoll slot indices (Misc 5 / slot 18 is filled in separately for HotA)
_CATEGORY_TO_SLOTS_SOD = {1: [0], 2: [1], 3: [2], 4: [3], 5: [4], 6: [5], 7: [6, 7], 8: [8], 9: [9, 10, 11, 12]}

MISC5_SLOT = 18

# Canonical HoMM3 Spell Metadata (all 70 spells in ID order 0..69)
# Format: (spell_id, name, level, school, is_adventure)
SPELL_SCHOOLS = ("Fire", "Air", "Water", "Earth")
SPELL_METADATA = [
    # Adventure Map Spells (0..9)
    ( 0, "Summon Boat", 1, "Water", True),
    ( 1, "Scuttle Boat", 2, "Water", True),
    ( 2, "Visions", 2, "All", True),
    ( 3, "View Earth", 1, "Earth", True),
    ( 4, "Disguise", 2, "Air", True),
    ( 5, "View Air", 1, "Air", True),
    ( 6, "Fly", 5, "Air", True),
    ( 7, "Water Walk", 4, "Water", True),
    ( 8, "Dimension Door", 5, "Air", True),
    ( 9, "Town Portal", 4, "Earth", True),
    # Combat Spells (10..69)
    (10, "Quicksand", 2, "Earth", False),
    (11, "Land Mine", 3, "Fire", False),
    (12, "Force Field", 3, "Earth", False),
    (13, "Fire Wall", 2, "Fire", False),
    (14, "Earthquake", 3, "Earth", False),
    (15, "Magic Arrow", 1, "All", False),
    (16, "Ice Bolt", 2, "Water", False),
    (17, "Lightning Bolt", 2, "Air", False),
    (18, "Implosion", 5, "Earth", False),
    (19, "Chain Lightning", 4, "Air", False),
    (20, "Frost Ring", 3, "Water", False),
    (21, "Fireball", 3, "Fire", False),
    (22, "Inferno", 4, "Fire", False),
    (23, "Meteor Shower", 4, "Earth", False),
    (24, "Death Ripple", 2, "Earth", False),
    (25, "Destroy Undead", 3, "Air", False),
    (26, "Armageddon", 4, "Fire", False),
    (27, "Shield", 1, "Earth", False),
    (28, "Air Shield", 3, "Air", False),
    (29, "Fire Shield", 4, "Fire", False),
    (30, "Protection from Air", 2, "Air", False),
    (31, "Protection from Fire", 1, "Fire", False),
    (32, "Protection from Water", 1, "Water", False),
    (33, "Protection from Earth", 3, "Earth", False),
    (34, "Anti-Magic", 3, "Earth", False),
    (35, "Dispel", 1, "Water", False),
    (36, "Magic Mirror", 5, "Air", False),
    (37, "Cure", 1, "Water", False),
    (38, "Resurrection", 4, "Earth", False),
    (39, "Animate Dead", 3, "Earth", False),
    (40, "Sacrifice", 5, "Fire", False),
    (41, "Bless", 1, "Water", False),
    (42, "Curse", 1, "Fire", False),
    (43, "Bloodlust", 1, "Fire", False),
    (44, "Precision", 2, "Air", False),
    (45, "Weakness", 2, "Water", False),
    (46, "Stone Skin", 1, "Earth", False),
    (47, "Disrupting Ray", 2, "Air", False),
    (48, "Prayer", 4, "Water", False),
    (49, "Mirth", 3, "Water", False),
    (50, "Sorrow", 4, "Earth", False),
    (51, "Fortune", 2, "Air", False),
    (52, "Misfortune", 3, "Fire", False),
    (53, "Haste", 1, "Air", False),
    (54, "Slow", 1, "Earth", False),
    (55, "Slayer", 4, "Fire", False),
    (56, "Frenzy", 4, "Fire", False),
    (57, "Titans Lightning Bolt", 5, "Air", False),
    (58, "Counterstrike", 4, "Air", False),
    (59, "Berserk", 4, "Fire", False),
    (60, "Hypnotize", 3, "Air", False),
    (61, "Forgetfulness", 3, "Water", False),
    (62, "Blind", 2, "Fire", False),
    (63, "Teleport", 3, "Water", False),
    (64, "Remove Obstacle", 2, "Water", False),
    (65, "Clone", 4, "Water", False),
    (66, "Fire Elemental", 5, "Fire", False),
    (67, "Earth Elemental", 5, "Earth", False),
    (68, "Water Elemental", 5, "Water", False),
    (69, "Air Elemental", 5, "Air", False),
]

SPELL_LEVEL_MAP = {sid: lvl for sid, _name, lvl, _sch, _adv in SPELL_METADATA}
SPELL_SCROLL_LEVEL_POINTS = {1: 0.5, 2: 1.0, 3: 2.0, 4: 3.0, 5: 4.0}

# Artifact Trade Tiers & Combo Recipes (from ARTRAITS.TXT and heroes.thelazy.net)
ARTIFACT_TIER_POINTS = {
    "Treasure": 1,
    "Minor": 2,
    "Major": 3,
    "Relic": 4,
}

ARTIFACT_TIERS_SOD = {
    **{aid: "Special" for aid in (0, 1, 2, 3, 4, 5, 6, 141, 142, 143)},
    **{aid: "Combo" for aid in range(129, 141)},
    **{aid: "Treasure" for aid in (
        7, 13, 19, 20, 25, 37, 41, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54,
        60, 63, 64, 73, 74, 75, 76, 77, 78, 84, 85, 94, 97, 100, 102, 103,
        104, 105, 107, 118,
    )},
    **{aid: "Minor" for aid in (
        8, 9, 14, 15, 21, 22, 26, 27, 31, 38, 42, 55, 61, 65, 70, 95, 98,
        112, 114, 119, 120,
    )},
    **{aid: "Major" for aid in (
        10, 11, 16, 17, 23, 28, 29, 39, 43, 56, 57, 58, 62, 66, 67, 68, 69,
        71, 79, 80, 81, 82, 83, 91, 92, 96, 99, 101, 106, 108, 109, 110, 111,
        113, 116, 117, 121, 122, 125,
    )},
    **{aid: "Relic" for aid in (
        12, 18, 24, 30, 32, 33, 34, 35, 36, 40, 44, 59, 72, 86, 87, 88, 89,
        90, 93, 115, 123, 124, 126, 127, 128,
    )},
}

ARTIFACT_TIERS_HOTA_OVERRIDES = {
    141: "Combo",
    142: "Combo",
    143: "Combo",
    146: "Special",
    147: "Major",
    148: "Major",
    149: "Major",
    150: "Major",
    151: "Major",
    152: "Treasure",
    153: "Treasure",
    154: "Minor",
    155: "Minor",
    156: "Treasure",
    157: "Major",
    158: "Major",
    159: "Major",
    160: "Combo",
    161: "Relic",
    162: "Minor",
    163: "Minor",
    164: "Relic",
    165: "Relic",
}

COMBO_RECIPES_SOD = {
    129: [31, 32, 33, 34, 35, 36],                  # Angelic Alliance
    130: [54, 55, 56],                              # Cloak of the Undead King
    131: [94, 95, 96],                              # Elixir of Life
    132: [8, 14, 20, 26],                           # Armor of the Damned
    133: [118, 119, 120, 121, 122],                 # Statue of Legion
    134: [37, 38, 39, 40, 41, 42, 43, 44, 45],      # Power of the Dragon Father
    135: [12, 18, 24, 30],                          # Titan's Thunder
    136: [71, 123],                                 # Admiral's Hat
    137: [60, 61, 62],                              # Bow of the Sharpshooter
    138: [73, 74, 75],                              # Wizard's Well
    139: [76, 77, 78],                              # Ring of the Magi
    140: [109, 110, 111, 113],                      # Cornucopia
}

COMBO_RECIPES_HOTA_EXTRA = {
    141: [66, 67, 68],                              # Diplomat's Cloak
    142: [57, 58, 59],                              # Pendant of Reflection
    143: [10, 16, 22, 28],                          # Ironfist of the Ogre
    160: [115, 116, 117],                           # Golden Goose
}

# Primary stat deltas granted by equipped artifacts: (Attack, Defense, Power, Knowledge)
ARTIFACT_PRIMARY_BONUSES = {
    # Right Hand Weapons
    7: (2, 0, 0, 0),
    8: (3, 0, 0, 0),
    9: (4, 0, 0, 0),
    10: (5, 0, 0, 0),
    11: (6, 0, 0, 0),
    12: (12, -3, 0, 0),
    147: (7, 0, 0, 0),
    # Left Hand Shields
    13: (0, 2, 0, 0),
    14: (0, 3, 0, 0),
    15: (0, 4, 0, 0),
    16: (0, 5, 0, 0),
    17: (0, 6, 0, 0),
    18: (-3, 12, 0, 0),
    148: (0, 7, 0, 0),
    # Helms
    19: (0, 0, 0, 1),
    20: (0, 0, 0, 2),
    21: (0, 0, 0, 3),
    22: (0, 0, 0, 4),
    23: (0, 0, 0, 5),
    24: (0, 0, -2, 10),
    150: (0, 0, 0, 6),
    # Torso Armor
    25: (0, 0, 1, 0),
    26: (0, 0, 2, 0),
    27: (0, 0, 3, 0),
    28: (0, 0, 4, 0),
    29: (0, 0, 5, 0),
    30: (0, 0, 10, -2),
    149: (0, 0, 6, 0),
    # All-4 Stat Relics / Armor of Wonder
    31: (1, 1, 1, 1),
    32: (2, 2, 2, 2),
    33: (3, 3, 3, 3),
    34: (4, 4, 4, 4),
    35: (5, 5, 5, 5),
    36: (6, 6, 6, 6),
    # Dragon Set
    37: (1, 1, 0, 0),
    38: (2, 2, 0, 0),
    39: (3, 3, 0, 0),
    40: (4, 4, 0, 0),
    41: (0, 0, 1, 1),
    42: (0, 0, 2, 2),
    43: (0, 0, 3, 3),
    44: (0, 0, 4, 4),
    # Armageddon's Blade
    128: (3, 3, 3, 6),
    # Combination Artifacts with Primary Stat Bonuses
    129: (21, 21, 21, 21),
    132: (3, 3, 2, 2),
    134: (16, 16, 16, 16),
    135: (9, 9, 8, 8),
    143: (5, 5, 4, 4),
}


def build_profile(is_hota: bool) -> dict:
    """Returns the creature / artifact / skill data appropriate for the running game."""
    if not is_hota:
        slot_ids = {k: list(v) for k, v in EQUIPPED_SLOT_ARTIFACT_IDS.items()}
        combo_recipes = {k: list(v) for k, v in COMBO_RECIPES_SOD.items()}
        comp_to_combo = {cid: combo_id for combo_id, comps in combo_recipes.items() for cid in comps}
        return {
            "name": "SoD",
            "skills": list(SKILLS_SOD),
            "creatures": list(CREATURES),
            "artifacts": list(ARTIFACTS),
            "artifact_dict": dict(ARTIFACT_DICT),
            "slot_artifact_ids": slot_ids,
            "artifact_tiers": dict(ARTIFACT_TIERS_SOD),
            "combo_recipes": combo_recipes,
            "component_to_combo": comp_to_combo,
            "max_artifact_id": 143,
            "max_heroes": 156,
        }

    arts = [(aid, HOTA_ARTIFACT_RENAMES.get(aid, name)) for aid, name in ARTIFACTS]
    arts += [(aid, name) for aid, name, _ in HOTA_EXTRA_ARTIFACTS]
    art_dict = {aid: name for aid, name in arts}
    art_dict[HOTA_CANNON_ID] = "Cannon"

    slot_ids = {k: list(v) for k, v in EQUIPPED_SLOT_ARTIFACT_IDS.items()}
    # Pendant of Reflection (142) is a Neck item in HotA (was Misc "Mired in Neutrality")
    for s in (9, 10, 11, 12):
        if 142 in slot_ids[s]:
            slot_ids[s].remove(142)
    slot_ids[2].append(142)
    for aid, _name, cat in HOTA_EXTRA_ARTIFACTS:
        for s in _CATEGORY_TO_SLOTS_SOD.get(cat, []):
            slot_ids[s].append(aid)
    slot_ids[MISC5_SLOT] = list(slot_ids[9])

    tiers = dict(ARTIFACT_TIERS_SOD)
    tiers.update(ARTIFACT_TIERS_HOTA_OVERRIDES)
    combo_recipes = {k: list(v) for k, v in COMBO_RECIPES_SOD.items()}
    combo_recipes.update({k: list(v) for k, v in COMBO_RECIPES_HOTA_EXTRA.items()})
    comp_to_combo = {cid: combo_id for combo_id, comps in combo_recipes.items() for cid in comps}

    return {
        "name": "HotA",
        "skills": list(SKILLS_HOTA),
        "creatures": list(CREATURES) + list(HOTA_EXTRA_CREATURES),
        "artifacts": arts,
        "artifact_dict": art_dict,
        "slot_artifact_ids": slot_ids,
        "artifact_tiers": tiers,
        "combo_recipes": combo_recipes,
        "component_to_combo": comp_to_combo,
        "max_artifact_id": 165,
        "max_heroes": 215,
    }
