#!/usr/bin/env python3
"""Carry the inferium-tier slice of Mystical Agriculture 8.0.29 into this package.

The jar is the ATM10 one, resolved by SHA-1 from the pack's Crash Assistant
export (see ../SOURCE.md). Asset bytes are copied verbatim; the few data files
that 26.3 spells differently (item definitions, recipes, loot) are written from
the jar's own values, and the block/item declarations name vanilla templates.

Since the SDK format (2026-11-18) the content lives at the package root
(`assets/`, `data/`) beside `src/`: one flat `.hmod` carries both halves, so
there is no `content/` folder and no second manifest any more.

Run: python3 tools/carry_content.py [--jar PATH] [--check]
  --check  compare the files on disk with what the carry would write, exit 1
           on a difference (no writes).
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_JAR = (
    ROOT.parent / "_shared/carry-work/mysticalagriculture"
    / "MysticalAgriculture-1.21.1-8.0.29.jar"
)
JAR_SHA1 = "4a774506f65899683aa40b92fec972ddcc4fdc4f"
MOD = "mysticalagriculture"

# Bytes copied unchanged from the jar.
VERBATIM = [
    "assets/mysticalagriculture/blockstates/inferium_crop.json",
    *(
        f"assets/mysticalagriculture/models/block/mystical_resource_crop_{age}.json"
        for age in range(8)
    ),
    "assets/mysticalagriculture/models/block/inferium_crop.json",
    "assets/mysticalagriculture/models/item/inferium_seeds.json",
    "assets/mysticalagriculture/models/item/inferium_essence.json",
    "assets/mysticalagriculture/models/item/inferium_ingot.json",
    "assets/mysticalagriculture/models/item/prosperity_ingot.json",
    # Inferium farmland (slice 3): the jar's blockstate + infused models use
    # vanilla dirt/farmland textures only, so no PNG is carried.
    "assets/mysticalagriculture/blockstates/inferium_farmland.json",
    "assets/mysticalagriculture/models/block/infused_farmland.json",
    "assets/mysticalagriculture/models/block/infused_farmland_moist.json",
    "assets/mysticalagriculture/models/item/inferium_farmland.json",
    # Tier-2 farmland/essence (slice 4): same infused models (above); the
    # prudentium crop/seeds do not exist upstream (gate-tier2.log).
    "assets/mysticalagriculture/blockstates/prudentium_farmland.json",
    "assets/mysticalagriculture/models/item/prudentium_farmland.json",
    "assets/mysticalagriculture/models/item/prudentium_essence.json",
    "assets/mysticalagriculture/textures/item/prudentium_essence.png",
    # Tier-3 farmland/essence (slice 5): same pattern; no tertium crop/seeds upstream.
    "assets/mysticalagriculture/blockstates/tertium_farmland.json",
    "assets/mysticalagriculture/models/item/tertium_farmland.json",
    "assets/mysticalagriculture/models/item/tertium_essence.json",
    "assets/mysticalagriculture/textures/item/tertium_essence.png",
    # Tier-4 farmland/essence (slice 6): same pattern; no imperium crop/seeds upstream.
    "assets/mysticalagriculture/blockstates/imperium_farmland.json",
    "assets/mysticalagriculture/models/item/imperium_farmland.json",
    "assets/mysticalagriculture/models/item/imperium_essence.json",
    "assets/mysticalagriculture/textures/item/imperium_essence.png",
    # Tier-5 farmland/essence (slice 7): same pattern; no supremium crop/seeds upstream (gate-tier5.log).
    "assets/mysticalagriculture/blockstates/supremium_farmland.json",
    "assets/mysticalagriculture/models/item/supremium_farmland.json",
    "assets/mysticalagriculture/models/item/supremium_essence.json",
    "assets/mysticalagriculture/textures/item/supremium_essence.png",
    # Stone crop (slice 8, gate-stonecrop.log): blockstate + mature model (stems
    # mystical_resource_crop_0..7 already carried above), essence/seeds models
    # and textures, the flower texture, and the prosperity seed base item the
    # jar's stone-seeds recipe centres on (CropType.RESOURCE crafting seed).
    "assets/mysticalagriculture/blockstates/stone_crop.json",
    "assets/mysticalagriculture/models/block/stone_crop.json",
    "assets/mysticalagriculture/models/item/stone_seeds.json",
    "assets/mysticalagriculture/models/item/stone_essence.json",
    "assets/mysticalagriculture/models/item/prosperity_seed_base.json",
    "assets/mysticalagriculture/textures/block/flower/stone_flower.png",
    "assets/mysticalagriculture/textures/item/essence/stone_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/stone_seeds.png",
    "assets/mysticalagriculture/textures/item/prosperity_seed_base.png",
    *(
        f"assets/mysticalagriculture/textures/block/mystical_resource_crop_{age}.png"
        for age in range(8)
    ),
    "assets/mysticalagriculture/textures/block/flower/inferium_flower.png",
    # Dirt crop (slice 9, gate-dirtcrop.log): blockstate + mature model (stems
    # mystical_resource_crop_0..7 already carried), essence/seeds models and
    # textures, the flower texture.
    "assets/mysticalagriculture/blockstates/dirt_crop.json",
    "assets/mysticalagriculture/models/block/dirt_crop.json",
    "assets/mysticalagriculture/models/item/dirt_seeds.json",
    "assets/mysticalagriculture/models/item/dirt_essence.json",
    "assets/mysticalagriculture/textures/block/flower/dirt_flower.png",
    "assets/mysticalagriculture/textures/item/essence/dirt_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/dirt_seeds.png",
    # Wood crop (slice 10, gate-woodcrop.log): blockstate + mature model (stems
    # mystical_resource_crop_0..7 already carried), essence/seeds models and
    # textures, the flower texture.
    "assets/mysticalagriculture/blockstates/wood_crop.json",
    "assets/mysticalagriculture/models/block/wood_crop.json",
    "assets/mysticalagriculture/models/item/wood_seeds.json",
    "assets/mysticalagriculture/models/item/wood_essence.json",
    "assets/mysticalagriculture/textures/block/flower/wood_flower.png",
    "assets/mysticalagriculture/textures/item/essence/wood_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/wood_seeds.png",
    # Ice crop (slice 11, gate-icecrop.log): blockstate + mature model (stems
    # mystical_resource_crop_0..7 already carried), essence/seeds models and
    # textures, the flower texture.
    "assets/mysticalagriculture/blockstates/ice_crop.json",
    "assets/mysticalagriculture/models/block/ice_crop.json",
    "assets/mysticalagriculture/models/item/ice_seeds.json",
    "assets/mysticalagriculture/models/item/ice_essence.json",
    "assets/mysticalagriculture/textures/block/flower/ice_flower.png",
    "assets/mysticalagriculture/textures/item/essence/ice_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/ice_seeds.png",
    # Deepslate crop (slice 12, gate-deepslatecrop.log): blockstate + mature
    # model (stems mystical_resource_crop_0..7 already carried), essence/seeds
    # models and textures, the flower texture.
    "assets/mysticalagriculture/blockstates/deepslate_crop.json",
    "assets/mysticalagriculture/models/block/deepslate_crop.json",
    "assets/mysticalagriculture/models/item/deepslate_seeds.json",
    "assets/mysticalagriculture/models/item/deepslate_essence.json",
    "assets/mysticalagriculture/textures/block/flower/deepslate_flower.png",
    "assets/mysticalagriculture/textures/item/essence/deepslate_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/deepslate_seeds.png",
    # Coal crop (slice 13, gate-coalcrop.log): blockstate + mature model (stems
    # mystical_resource_crop_0..7 already carried), essence/seeds models and
    # textures, the flower texture.
    "assets/mysticalagriculture/blockstates/coal_crop.json",
    "assets/mysticalagriculture/models/block/coal_crop.json",
    "assets/mysticalagriculture/models/item/coal_seeds.json",
    "assets/mysticalagriculture/models/item/coal_essence.json",
    "assets/mysticalagriculture/textures/block/flower/coal_flower.png",
    "assets/mysticalagriculture/textures/item/essence/coal_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/coal_seeds.png",
    # Amethyst crop (slice 14, gate-amethystcrop.log): blockstate + mature model
    # (stems mystical_resource_crop_0..7 already carried), essence/seeds models
    # and textures, the flower texture.
    "assets/mysticalagriculture/blockstates/amethyst_crop.json",
    "assets/mysticalagriculture/models/block/amethyst_crop.json",
    "assets/mysticalagriculture/models/item/amethyst_seeds.json",
    "assets/mysticalagriculture/models/item/amethyst_essence.json",
    "assets/mysticalagriculture/textures/block/flower/amethyst_flower.png",
    "assets/mysticalagriculture/textures/item/essence/amethyst_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/amethyst_seeds.png",
    # Copper crop (slice 15, gate-coppercrop.log): blockstate + mature model
    # (stems mystical_resource_crop_0..7 already carried), essence/seeds models
    # and textures, the flower texture.
    "assets/mysticalagriculture/blockstates/copper_crop.json",
    "assets/mysticalagriculture/models/block/copper_crop.json",
    "assets/mysticalagriculture/models/item/copper_seeds.json",
    "assets/mysticalagriculture/models/item/copper_essence.json",
    "assets/mysticalagriculture/textures/block/flower/copper_flower.png",
    "assets/mysticalagriculture/textures/item/essence/copper_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/copper_seeds.png",
    # Iron crop (slice 16, gate-ironcrop.log): blockstate + mature model (stems
    # mystical_resource_crop_0..7 already carried), essence/seeds models and
    # textures, the flower texture.
    "assets/mysticalagriculture/blockstates/iron_crop.json",
    "assets/mysticalagriculture/models/block/iron_crop.json",
    "assets/mysticalagriculture/models/item/iron_seeds.json",
    "assets/mysticalagriculture/models/item/iron_essence.json",
    "assets/mysticalagriculture/textures/block/flower/iron_flower.png",
    "assets/mysticalagriculture/textures/item/essence/iron_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/iron_seeds.png",
    # Obsidian crop (slice 17, gate-obsidiancrop.log): blockstate + mature model
    # (stems mystical_resource_crop_0..7 already carried), essence/seeds models
    # and textures, the flower texture.
    "assets/mysticalagriculture/blockstates/obsidian_crop.json",
    "assets/mysticalagriculture/models/block/obsidian_crop.json",
    "assets/mysticalagriculture/models/item/obsidian_seeds.json",
    "assets/mysticalagriculture/models/item/obsidian_essence.json",
    "assets/mysticalagriculture/textures/block/flower/obsidian_flower.png",
    "assets/mysticalagriculture/textures/item/essence/obsidian_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/obsidian_seeds.png",
    # Nether quartz crop (slice 18, gate-netherquartzcrop.log): blockstate +
    # mature model (stems mystical_resource_crop_0..7 already carried),
    # essence/seeds models and textures, the flower texture.
    "assets/mysticalagriculture/blockstates/nether_quartz_crop.json",
    "assets/mysticalagriculture/models/block/nether_quartz_crop.json",
    "assets/mysticalagriculture/models/item/nether_quartz_seeds.json",
    "assets/mysticalagriculture/models/item/nether_quartz_essence.json",
    "assets/mysticalagriculture/textures/block/flower/nether_quartz_flower.png",
    "assets/mysticalagriculture/textures/item/essence/nether_quartz_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/nether_quartz_seeds.png",
    # Glowstone crop (slice 19, gate-glowstonecrop.log): blockstate + mature
    # model (stems mystical_resource_crop_0..7 already carried), essence/seeds
    # models and textures, the flower texture.
    "assets/mysticalagriculture/blockstates/glowstone_crop.json",
    "assets/mysticalagriculture/models/block/glowstone_crop.json",
    "assets/mysticalagriculture/models/item/glowstone_seeds.json",
    "assets/mysticalagriculture/models/item/glowstone_essence.json",
    "assets/mysticalagriculture/textures/block/flower/glowstone_flower.png",
    "assets/mysticalagriculture/textures/item/essence/glowstone_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/glowstone_seeds.png",
    # Redstone crop (slice 20, gate-redstonecrop.log): blockstate + mature model
    # (stems mystical_resource_crop_0..7 already carried), essence/seeds models
    # and textures, the flower texture.
    "assets/mysticalagriculture/blockstates/redstone_crop.json",
    "assets/mysticalagriculture/models/block/redstone_crop.json",
    "assets/mysticalagriculture/models/item/redstone_seeds.json",
    "assets/mysticalagriculture/models/item/redstone_essence.json",
    "assets/mysticalagriculture/textures/block/flower/redstone_flower.png",
    "assets/mysticalagriculture/textures/item/essence/redstone_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/redstone_seeds.png",
    # Sculk crop (slice 21, gate-sculkcrop.log): blockstate + mature model
    # (stems mystical_resource_crop_0..7 already carried), essence/seeds models
    # and textures, the flower texture.
    "assets/mysticalagriculture/blockstates/sculk_crop.json",
    "assets/mysticalagriculture/models/block/sculk_crop.json",
    "assets/mysticalagriculture/models/item/sculk_seeds.json",
    "assets/mysticalagriculture/models/item/sculk_essence.json",
    "assets/mysticalagriculture/textures/block/flower/sculk_flower.png",
    "assets/mysticalagriculture/textures/item/essence/sculk_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/sculk_seeds.png",
    "assets/mysticalagriculture/textures/item/inferium_essence.png",
    "assets/mysticalagriculture/textures/item/inferium_ingot.png",
    "assets/mysticalagriculture/textures/item/prosperity_ingot.png",
    "assets/mysticalagriculture/textures/item/seeds/inferium_seeds.png",
    # Gold crop (slice 22, gate-goldcrop.log): blockstate + mature model (stems
    # mystical_resource_crop_0..7 already carried), essence/seeds models and
    # textures, the flower texture.
    "assets/mysticalagriculture/blockstates/gold_crop.json",
    "assets/mysticalagriculture/models/block/gold_crop.json",
    "assets/mysticalagriculture/models/item/gold_seeds.json",
    "assets/mysticalagriculture/models/item/gold_essence.json",
    "assets/mysticalagriculture/textures/block/flower/gold_flower.png",
    "assets/mysticalagriculture/textures/item/essence/gold_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/gold_seeds.png",
    # Lapis lazuli crop (slice 23, gate-lapiscrop.log): blockstate + mature
    # model (stems mystical_resource_crop_0..7 already carried), essence/seeds
    # models and textures, the flower texture.
    "assets/mysticalagriculture/blockstates/lapis_lazuli_crop.json",
    "assets/mysticalagriculture/models/block/lapis_lazuli_crop.json",
    "assets/mysticalagriculture/models/item/lapis_lazuli_seeds.json",
    "assets/mysticalagriculture/models/item/lapis_lazuli_essence.json",
    "assets/mysticalagriculture/textures/block/flower/lapis_lazuli_flower.png",
    "assets/mysticalagriculture/textures/item/essence/lapis_lazuli_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/lapis_lazuli_seeds.png",
    # Diamond crop (slice 24, gate-diamondcrop.log): blockstate + mature model
    # (stems mystical_resource_crop_0..7 already carried), essence/seeds models
    # and textures, the flower texture.
    "assets/mysticalagriculture/blockstates/diamond_crop.json",
    "assets/mysticalagriculture/models/block/diamond_crop.json",
    "assets/mysticalagriculture/models/item/diamond_seeds.json",
    "assets/mysticalagriculture/models/item/diamond_essence.json",
    "assets/mysticalagriculture/textures/block/flower/diamond_flower.png",
    "assets/mysticalagriculture/textures/item/essence/diamond_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/diamond_seeds.png",
    # Emerald crop (slice 25, gate-emeraldcrop.log): blockstate + mature model
    # (stems mystical_resource_crop_0..7 already carried), essence/seeds models
    # and textures, the flower texture.
    "assets/mysticalagriculture/blockstates/emerald_crop.json",
    "assets/mysticalagriculture/models/block/emerald_crop.json",
    "assets/mysticalagriculture/models/item/emerald_seeds.json",
    "assets/mysticalagriculture/models/item/emerald_essence.json",
    "assets/mysticalagriculture/textures/block/flower/emerald_flower.png",
    "assets/mysticalagriculture/textures/item/essence/emerald_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/emerald_seeds.png",
    # Netherite crop (slice 26): blockstate + mature model (stems
    # mystical_resource_crop_0..7 already carried), essence/seeds models and
    # textures, the flower texture.
    "assets/mysticalagriculture/blockstates/netherite_crop.json",
    "assets/mysticalagriculture/models/block/netherite_crop.json",
    "assets/mysticalagriculture/models/item/netherite_seeds.json",
    "assets/mysticalagriculture/models/item/netherite_essence.json",
    "assets/mysticalagriculture/textures/block/flower/netherite_flower.png",
    "assets/mysticalagriculture/textures/item/essence/netherite_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/netherite_seeds.png",
    # Prismarine crop (slice 28): blockstate + mature model (stems
    # mystical_resource_crop_0..7 already carried), essence/seeds models and
    # textures, the flower texture, and the mod's own prismarine_agglomeratio
    # item (the crop's material) with its model and texture.
    "assets/mysticalagriculture/blockstates/prismarine_crop.json",
    "assets/mysticalagriculture/models/block/prismarine_crop.json",
    "assets/mysticalagriculture/models/item/prismarine_seeds.json",
    "assets/mysticalagriculture/models/item/prismarine_essence.json",
    "assets/mysticalagriculture/models/item/prismarine_agglomeratio.json",
    "assets/mysticalagriculture/textures/block/flower/prismarine_flower.png",
    "assets/mysticalagriculture/textures/item/essence/prismarine_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/prismarine_seeds.png",
    "assets/mysticalagriculture/textures/item/prismarine_agglomeratio.png",
    # Nature crop (slice 29): blockstate + mature model (stems
    # mystical_resource_crop_0..7 already carried), essence/seeds models and
    # textures, the flower texture, and the mod's own nature_agglomeratio item
    # (the crop's material) with its model and texture.
    "assets/mysticalagriculture/blockstates/nature_crop.json",
    "assets/mysticalagriculture/models/block/nature_crop.json",
    "assets/mysticalagriculture/models/item/nature_seeds.json",
    "assets/mysticalagriculture/models/item/nature_essence.json",
    "assets/mysticalagriculture/models/item/nature_agglomeratio.json",
    "assets/mysticalagriculture/textures/block/flower/nature_flower.png",
    "assets/mysticalagriculture/textures/item/essence/nature_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/nature_seeds.png",
    "assets/mysticalagriculture/textures/item/nature_agglomeratio.png",
]

ITEMS = ["inferium_seeds", "inferium_essence", "inferium_ingot", "prosperity_ingot", "prudentium_essence", "tertium_essence", "imperium_essence", "supremium_essence", "stone_seeds", "stone_essence", "prosperity_seed_base", "dirt_seeds", "dirt_essence", "wood_seeds", "wood_essence", "ice_seeds", "ice_essence", "deepslate_seeds", "deepslate_essence", "coal_seeds", "coal_essence", "amethyst_seeds", "amethyst_essence", "copper_seeds", "copper_essence", "iron_seeds", "iron_essence", "obsidian_seeds", "obsidian_essence", "nether_quartz_seeds", "nether_quartz_essence", "glowstone_seeds", "glowstone_essence", "redstone_seeds", "redstone_essence", "sculk_seeds", "sculk_essence", "gold_seeds", "gold_essence", "lapis_lazuli_seeds", "lapis_lazuli_essence", "diamond_seeds", "diamond_essence", "emerald_seeds", "emerald_essence", "netherite_seeds", "netherite_essence", "prismarine_seeds", "prismarine_essence", "prismarine_agglomeratio", "nature_seeds", "nature_essence", "nature_agglomeratio"]

# Items the jar's own models/lang name, with the template each copies. Seeds use
# a plain item template and place their crop through `place_block`; the two
# materials are plain 64-stack items.
ITEM_DECLS = {
    "inferium_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:inferium_crop",
    },
    "inferium_essence": {"template": "minecraft:iron_nugget"},
    "inferium_ingot": {"template": "minecraft:iron_ingot"},
    "prosperity_ingot": {"template": "minecraft:iron_ingot"},
    "prudentium_essence": {"template": "minecraft:iron_nugget"},
    "tertium_essence": {"template": "minecraft:iron_nugget"},
    "imperium_essence": {"template": "minecraft:iron_nugget"},
    "supremium_essence": {"template": "minecraft:iron_nugget"},
    "stone_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:stone_crop",
    },
    "stone_essence": {"template": "minecraft:iron_nugget"},
    # The RESOURCE crafting seed the jar centres every resource-crop seed
    # recipe on; carried as a prerequisite item (given in the harness, like
    # prosperity_ingot) — its shard recipe needs prosperity ore (later slice).
    "prosperity_seed_base": {"template": "minecraft:stick"},
    "dirt_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:dirt_crop",
    },
    "dirt_essence": {"template": "minecraft:iron_nugget"},
    "wood_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:wood_crop",
    },
    "wood_essence": {"template": "minecraft:iron_nugget"},
    "ice_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:ice_crop",
    },
    "ice_essence": {"template": "minecraft:iron_nugget"},
    "deepslate_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:deepslate_crop",
    },
    "deepslate_essence": {"template": "minecraft:iron_nugget"},
    "coal_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:coal_crop",
    },
    "coal_essence": {"template": "minecraft:iron_nugget"},
    "amethyst_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:amethyst_crop",
    },
    "amethyst_essence": {"template": "minecraft:iron_nugget"},
    "copper_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:copper_crop",
    },
    "copper_essence": {"template": "minecraft:iron_nugget"},
    "iron_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:iron_crop",
    },
    "iron_essence": {"template": "minecraft:iron_nugget"},
    "obsidian_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:obsidian_crop",
    },
    "obsidian_essence": {"template": "minecraft:iron_nugget"},
    "nether_quartz_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:nether_quartz_crop",
    },
    "nether_quartz_essence": {"template": "minecraft:iron_nugget"},
    "glowstone_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:glowstone_crop",
    },
    "glowstone_essence": {"template": "minecraft:iron_nugget"},
    "redstone_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:redstone_crop",
    },
    "redstone_essence": {"template": "minecraft:iron_nugget"},
    "sculk_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:sculk_crop",
    },
    "sculk_essence": {"template": "minecraft:iron_nugget"},
    "gold_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:gold_crop",
    },
    "gold_essence": {"template": "minecraft:iron_nugget"},
    "lapis_lazuli_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:lapis_lazuli_crop",
    },
    "lapis_lazuli_essence": {"template": "minecraft:iron_nugget"},
    "diamond_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:diamond_crop",
    },
    "diamond_essence": {"template": "minecraft:iron_nugget"},
    "emerald_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:emerald_crop",
    },
    "emerald_essence": {"template": "minecraft:iron_nugget"},
    "netherite_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:netherite_crop",
    },
    "netherite_essence": {"template": "minecraft:iron_nugget"},
    "prismarine_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:prismarine_crop",
    },
    "prismarine_essence": {"template": "minecraft:iron_nugget"},
    # The prismarine crop's material (ModCrops.java:58): a plain item, itself
    # crafted from vanilla prismarine crystals + shards (recipe below).
    "prismarine_agglomeratio": {"template": "minecraft:iron_nugget"},
    # The nature crop's material (ModCrops.java:35): a plain item, itself
    # crafted from vanilla pumpkin, potato, cactus and sugar cane.
    "nature_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:nature_crop",
    },
    "nature_essence": {"template": "minecraft:iron_nugget"},
    "nature_agglomeratio": {"template": "minecraft:iron_nugget"},
}

LANG = {
    "block.mysticalagriculture.inferium_crop": "Inferium Crop",
    "item.mysticalagriculture.inferium_seeds": "Inferium Seeds",
    "item.mysticalagriculture.inferium_essence": "Inferium Essence",
    "item.mysticalagriculture.inferium_ingot": "Inferium Ingot",
    "item.mysticalagriculture.prosperity_ingot": "Prosperity Ingot",
    "block.mysticalagriculture.inferium_farmland": "Inferium Farmland",
    "block.mysticalagriculture.prudentium_farmland": "Prudentium Farmland",
    "item.mysticalagriculture.prudentium_essence": "Prudentium Essence",
    "block.mysticalagriculture.tertium_farmland": "Tertium Farmland",
    "item.mysticalagriculture.tertium_essence": "Tertium Essence",
    "block.mysticalagriculture.imperium_farmland": "Imperium Farmland",
    "item.mysticalagriculture.imperium_essence": "Imperium Essence",
    "block.mysticalagriculture.supremium_farmland": "Supremium Farmland",
    "item.mysticalagriculture.supremium_essence": "Supremium Essence",
    "block.mysticalagriculture.stone_crop": "Stone Crop",
    "item.mysticalagriculture.stone_seeds": "Stone Seeds",
    "item.mysticalagriculture.stone_essence": "Stone Essence",
    "item.mysticalagriculture.prosperity_seed_base": "Prosperity Seed Base",
    "block.mysticalagriculture.dirt_crop": "Dirt Crop",
    "item.mysticalagriculture.dirt_seeds": "Dirt Seeds",
    "item.mysticalagriculture.dirt_essence": "Dirt Essence",
    "block.mysticalagriculture.wood_crop": "Wood Crop",
    "item.mysticalagriculture.wood_seeds": "Wood Seeds",
    "item.mysticalagriculture.wood_essence": "Wood Essence",
    "block.mysticalagriculture.ice_crop": "Ice Crop",
    "item.mysticalagriculture.ice_seeds": "Ice Seeds",
    "item.mysticalagriculture.ice_essence": "Ice Essence",
    "block.mysticalagriculture.deepslate_crop": "Deepslate Crop",
    "item.mysticalagriculture.deepslate_seeds": "Deepslate Seeds",
    "item.mysticalagriculture.deepslate_essence": "Deepslate Essence",
    "block.mysticalagriculture.coal_crop": "Coal Crop",
    "item.mysticalagriculture.coal_seeds": "Coal Seeds",
    "item.mysticalagriculture.coal_essence": "Coal Essence",
    "block.mysticalagriculture.amethyst_crop": "Amethyst Crop",
    "item.mysticalagriculture.amethyst_seeds": "Amethyst Seeds",
    "item.mysticalagriculture.amethyst_essence": "Amethyst Essence",
    "block.mysticalagriculture.copper_crop": "Copper Crop",
    "item.mysticalagriculture.copper_seeds": "Copper Seeds",
    "item.mysticalagriculture.copper_essence": "Copper Essence",
    "block.mysticalagriculture.iron_crop": "Iron Crop",
    "item.mysticalagriculture.iron_seeds": "Iron Seeds",
    "item.mysticalagriculture.iron_essence": "Iron Essence",
    "block.mysticalagriculture.obsidian_crop": "Obsidian Crop",
    "item.mysticalagriculture.obsidian_seeds": "Obsidian Seeds",
    "item.mysticalagriculture.obsidian_essence": "Obsidian Essence",
    "block.mysticalagriculture.nether_quartz_crop": "Nether Quartz Crop",
    "item.mysticalagriculture.nether_quartz_seeds": "Nether Quartz Seeds",
    "item.mysticalagriculture.nether_quartz_essence": "Nether Quartz Essence",
    "block.mysticalagriculture.glowstone_crop": "Glowstone Crop",
    "item.mysticalagriculture.glowstone_seeds": "Glowstone Seeds",
    "item.mysticalagriculture.glowstone_essence": "Glowstone Essence",
    "block.mysticalagriculture.redstone_crop": "Redstone Crop",
    "item.mysticalagriculture.redstone_seeds": "Redstone Seeds",
    "item.mysticalagriculture.redstone_essence": "Redstone Essence",
    "block.mysticalagriculture.sculk_crop": "Sculk Crop",
    "item.mysticalagriculture.sculk_seeds": "Sculk Seeds",
    "item.mysticalagriculture.sculk_essence": "Sculk Essence",
    "block.mysticalagriculture.gold_crop": "Gold Crop",
    "item.mysticalagriculture.gold_seeds": "Gold Seeds",
    "item.mysticalagriculture.gold_essence": "Gold Essence",
    "block.mysticalagriculture.lapis_lazuli_crop": "Lapis Lazuli Crop",
    "item.mysticalagriculture.lapis_lazuli_seeds": "Lapis Lazuli Seeds",
    "item.mysticalagriculture.lapis_lazuli_essence": "Lapis Lazuli Essence",
    "block.mysticalagriculture.diamond_crop": "Diamond Crop",
    "item.mysticalagriculture.diamond_seeds": "Diamond Seeds",
    "item.mysticalagriculture.diamond_essence": "Diamond Essence",
    "block.mysticalagriculture.emerald_crop": "Emerald Crop",
    "item.mysticalagriculture.emerald_seeds": "Emerald Seeds",
    "item.mysticalagriculture.emerald_essence": "Emerald Essence",
    "block.mysticalagriculture.netherite_crop": "Netherite Crop",
    "item.mysticalagriculture.netherite_seeds": "Netherite Seeds",
    "item.mysticalagriculture.netherite_essence": "Netherite Essence",
    "block.mysticalagriculture.prismarine_crop": "Prismarine Crop",
    "item.mysticalagriculture.prismarine_seeds": "Prismarine Seeds",
    "item.mysticalagriculture.prismarine_essence": "Prismarine Essence",
    "item.mysticalagriculture.prismarine_agglomeratio": "Prismarine Agglomeratio",
    "block.mysticalagriculture.nature_crop": "Nature Crop",
    "item.mysticalagriculture.nature_seeds": "Nature Seeds",
    "item.mysticalagriculture.nature_essence": "Nature Essence",
    "item.mysticalagriculture.nature_agglomeratio": "Nature Agglomeratio",
}

FARMLAND_BLOCK = {"template": "minecraft:farmland", "item": True}

FARMLAND_RECIPE = {
    "type": "minecraft:crafting_shapeless",
    "group": "mysticalagriculture:farmland",
    "ingredients": [f"{MOD}:inferium_essence", "minecraft:farmland"],
    "result": {"id": f"{MOD}:inferium_farmland", "count": 1},
}

def farmland_loot(farmland: str, essence: str) -> dict:
    """InfusedFarmlandBlock.getDrops for one tier: silk gives itself,
    otherwise dirt plus a 1-in-4 chance of the tier's essence."""
    return {
    "type": "minecraft:block",
    "random_sequence": f"{MOD}:blocks/{farmland}",
    "pools": [
        {
            "rolls": 1,
            "entries": [
                {
                    "type": "minecraft:alternatives",
                    "children": [
                        {
                            "type": "minecraft:item",
                            "condition": "minecraft:tool/can_silk_touch",
                            "name": f"{MOD}:{farmland}",
                        },
                        {"type": "minecraft:item", "name": "minecraft:dirt"},
                    ],
                }
            ],
        },
        {
            "rolls": 1,
            "condition": {
                "type": "minecraft:inverted",
                "term": "minecraft:tool/can_silk_touch",
            },
            "entries": [
                {
                    "type": "minecraft:item",
                    "condition": {
                        "type": "minecraft:random_chance",
                        "chance": 0.25,
                    },
                    "name": f"{MOD}:{essence}",
                }
            ],
        },
    ],
    }


FARMLAND_LOOT = farmland_loot("inferium_farmland", "inferium_essence")
PRUDENTIUM_FARMLAND_LOOT = farmland_loot("prudentium_farmland", "prudentium_essence")

PRUDENTIUM_FARMLAND_RECIPE = {
    "type": "minecraft:crafting_shapeless",
    "group": "mysticalagriculture:farmland",
    "ingredients": [f"{MOD}:prudentium_essence", "minecraft:farmland"],
    "result": {"id": f"{MOD}:prudentium_farmland", "count": 1},
}

# The jar's essence uncraft: one prudentium essence breaks back into four
# inferium essence. (The forward craft needs an infusion crystal item,
# which this package does not carry yet.)
PRUDENTIUM_ESSENCE_UNCRAFT = {
    "type": "minecraft:crafting_shapeless",
    "ingredients": [f"{MOD}:prudentium_essence"],
    "result": {"id": f"{MOD}:inferium_essence", "count": 4},
}

TERTIUM_FARMLAND_LOOT = farmland_loot("tertium_farmland", "tertium_essence")

TERTIUM_FARMLAND_RECIPE = {
    "type": "minecraft:crafting_shapeless",
    "group": "mysticalagriculture:farmland",
    "ingredients": [f"{MOD}:tertium_essence", "minecraft:farmland"],
    "result": {"id": f"{MOD}:tertium_farmland", "count": 1},
}

TERTIUM_ESSENCE_UNCRAFT = {
    "type": "minecraft:crafting_shapeless",
    "ingredients": [f"{MOD}:tertium_essence"],
    "result": {"id": f"{MOD}:prudentium_essence", "count": 4},
}

IMPERIUM_FARMLAND_LOOT = farmland_loot("imperium_farmland", "imperium_essence")

IMPERIUM_FARMLAND_RECIPE = {
    "type": "minecraft:crafting_shapeless",
    "group": "mysticalagriculture:farmland",
    "ingredients": [f"{MOD}:imperium_essence", "minecraft:farmland"],
    "result": {"id": f"{MOD}:imperium_farmland", "count": 1},
}

IMPERIUM_ESSENCE_UNCRAFT = {
    "type": "minecraft:crafting_shapeless",
    "ingredients": [f"{MOD}:imperium_essence"],
    "result": {"id": f"{MOD}:tertium_essence", "count": 4},
}

SUPREMIUM_FARMLAND_LOOT = farmland_loot("supremium_farmland", "supremium_essence")

SUPREMIUM_FARMLAND_RECIPE = {
    "type": "minecraft:crafting_shapeless",
    "group": "mysticalagriculture:farmland",
    "ingredients": [f"{MOD}:supremium_essence", "minecraft:farmland"],
    "result": {"id": f"{MOD}:supremium_farmland", "count": 1},
}

SUPREMIUM_ESSENCE_UNCRAFT = {
    "type": "minecraft:crafting_shapeless",
    "ingredients": [f"{MOD}:supremium_essence"],
    "result": {"id": f"{MOD}:imperium_essence", "count": 4},
}

FARMLANDS = ["inferium_farmland", "prudentium_farmland", "tertium_farmland", "imperium_farmland", "supremium_farmland"]

FARMLAND_TAGS = [
    "data/minecraft/tags/block/supports_crops.json",
    "data/minecraft/tags/block/grows_crops.json",
    "data/minecraft/tags/block/mineable/shovel.json",
]

CROP_BLOCK = {
    "template": "minecraft:wheat",
    "item": False,
    "properties": {"hardness": 0.0},
    # MysticalCropBlock.SHAPE: a 4-pixel-high box for every age, no collision
    # (vanilla wheat's outline grows with the age; the jar's does not).
    "shapes": {"default": [[0.0, 0.0, 0.0, 1.0, 0.25, 1.0]]},
    "collision_shapes": {"default": []},
}

INFERIUM_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "ESE", "EEE"],
    "key": {
        "E": f"{MOD}:inferium_essence",
        "S": "minecraft:wheat_seeds",
    },
    "result": {"id": f"{MOD}:inferium_seeds", "count": 1},
}

# The jar's stone seed-crafting recipe (data/.../recipe/seed/crafting/stone.json,
# pattern MEM/ESE/MEM) with its crop components resolved the way
# CropComponentIngredient resolves them: E = the tier's essence (inferium,
# CropComponentIngredient:70), M = the crop's material (minecraft:stone,
# ModCrops:29), S = the RESOURCE crafting seed (prosperity_seed_base,
# ModCorePlugin:47). See gate-stonecrop.log.
STONE_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": "minecraft:stone",
        "E": f"{MOD}:inferium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:stone_seeds", "count": 1},
}

INFERIUM_INGOT_RECIPE = {
    "type": "minecraft:crafting_shapeless",
    "ingredients": [
        f"{MOD}:prosperity_ingot",
        f"{MOD}:inferium_essence",
        f"{MOD}:inferium_essence",
    ],
    "result": {"id": f"{MOD}:inferium_ingot", "count": 1},
}

# The jar's getDrops for a crop on plain farmland: one seed at every age, and
# one essence plus one seed at age 7. The native half replaces this with the
# farmland-aware formula (the table is the content-only fallback).
#
# **26.3's dialect**, not 1.21.1's (the defect this slice fixes): the ripe crop is
# a singular `"condition": {"type": "minecraft:match_block", …}` — on the item
# entry and on the pool — where 1.21.1 wrote an array of `block_state_property`,
# and a pool has no `bonus_rolls` and spells its integral roll `1`. Compare
# `data/minecraft/loot_table/blocks/wheat.json` (the crop) and
# `acacia_button.json` (the pool) in the prepared 26.3 resources; with the old
# array form the block dropped nothing at all. `tools/data_shape.py` is the check.
RIPE = {
    "type": "minecraft:match_block",
    "blocks": f"{MOD}:inferium_crop",
    "state": {"age": "7"},
}

def crop_loot(crop: str, essence: str, seeds: str) -> dict:
    """The plain-farmland fallback for one crop: ripe gives one essence and
    one seed, young gives one seed (the native half rolls the farmland-aware
    counts; see `runtime::harvest` / `runtime::harvest_resource`)."""
    ripe = {
        "type": "minecraft:match_block",
        "blocks": f"{MOD}:{crop}",
        "state": {"age": "7"},
    }
    return {
        "type": "minecraft:block",
        "random_sequence": f"{MOD}:blocks/{crop}",
        "pools": [
            {
                "rolls": 1,
                "entries": [
                    {
                        "type": "minecraft:alternatives",
                        "children": [
                            {
                                "type": "minecraft:item",
                                "condition": ripe,
                                "name": f"{MOD}:{essence}",
                            },
                            {"type": "minecraft:item", "name": f"{MOD}:{seeds}"},
                        ],
                    }
                ],
            },
            {
                "rolls": 1,
                "condition": ripe,
                "entries": [{"type": "minecraft:item", "name": f"{MOD}:{seeds}"}],
            },
        ],
    }


CROP_LOOT = crop_loot("inferium_crop", "inferium_essence", "inferium_seeds")

STONE_CROP_LOOT = crop_loot("stone_crop", "stone_essence", "stone_seeds")

# The jar's dirt seed-crafting recipe (data/.../recipe/seed/crafting/dirt.json,
# pattern MEM/ESE/MEM) with its crop components resolved the way
# CropComponentIngredient resolves them: E = the tier's essence (tier ONE ->
# inferium), M = the crop's material (minecraft:dirt, ModCrops.java:30), S =
# the RESOURCE crafting seed (prosperity_seed_base, ModCorePlugin.java:47).
# See gate-dirtcrop.log.
DIRT_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": "minecraft:dirt",
        "E": f"{MOD}:inferium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:dirt_seeds", "count": 1},
}

# The jar's essence conversion (data/.../recipe/essence/minecraft/dirt.json):
# eight dirt essence in a ring give 24 dirt (its neoforge:conditions are
# config gates, not carried).
DIRT_ESSENCE_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "E E", "EEE"],
    "key": {"E": f"{MOD}:dirt_essence"},
    "result": {"id": "minecraft:dirt", "count": 24},
}

DIRT_CROP_LOOT = crop_loot("dirt_crop", "dirt_essence", "dirt_seeds")

# The jar's wood seed-crafting recipe (data/.../recipe/seed/crafting/wood.json,
# pattern MEM/ESE/MEM). Its material is a TAG, not an item: ModCrops.java:31
# `LazyIngredient.tag("minecraft:logs")`, so M is `#minecraft:logs` (the bare
# string 26.3's ingredient format takes; shaped keys expand tags like vanilla's
# own oak_planks.json). E = the tier's essence (inferium, CropComponentIngredient:70),
# S = prosperity_seed_base (:71). See gate-woodcrop.log.
WOOD_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": "#minecraft:logs",
        "E": f"{MOD}:inferium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:wood_seeds", "count": 1},
}

# The jar's wood essence conversions (data/.../recipe/essence/minecraft/<log>.json):
# one per log, three wood essence in the log's own pattern give 16 of it. The
# patterns are the jar's, verbatim (they distinguish which log you get).
WOOD_ESSENCE_RECIPES = {
    "acacia_log": [" E ", " E ", "  E"],
    "birch_log": ["   ", "  E", "EE "],
    "cherry_log": ["  E", " E ", "E  "],
    "dark_oak_log": ["  E", "  E", "  E"],
    "jungle_log": ["E  ", " E ", " E "],
    "mangrove_log": ["E  ", "EE ", "   "],
    "oak_log": ["EEE", "   ", "   "],
    "spruce_log": [" EE", "E  ", "   "],
}

WOOD_CROP_LOOT = crop_loot("wood_crop", "wood_essence", "wood_seeds")

# The jar's ice seed-crafting recipe (data/.../recipe/seed/crafting/ice.json,
# pattern MEM/ESE/MEM). Its material is an ITEM, not a tag: ModCrops.java:32
# `LazyIngredient.item("minecraft:ice")`, so M is `minecraft:ice`. E = the
# tier's essence (inferium, CropComponentIngredient:70), S =
# prosperity_seed_base (:71). See gate-icecrop.log.
ICE_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": "minecraft:ice",
        "E": f"{MOD}:inferium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:ice_seeds", "count": 1},
}

# The jar's two ice-essence conversions (data/.../recipe/essence/minecraft/
# {ice,packed_ice}.json): a ring of seven essence gives 24 ice, a full 3x3 of
# nine gives 20 packed ice. Patterns verbatim; the neoforge:conditions are
# config gates, not carried.
ICE_ESSENCE_RECIPES = {
    "ice": (["EEE", "E E", "EEE"], 24),
    "packed_ice": (["EEE", "EEE", "EEE"], 20),
}

ICE_CROP_LOOT = crop_loot("ice_crop", "ice_essence", "ice_seeds")

# The jar's deepslate seed-crafting recipe (data/.../recipe/seed/crafting/
# deepslate.json, pattern MEM/ESE/MEM). Its material is an ITEM, not a tag:
# ModCrops.java:33 `LazyIngredient.item("minecraft:deepslate")`, so M is
# `minecraft:deepslate`. E = the tier's essence (inferium,
# CropComponentIngredient:70), S = prosperity_seed_base (:71).
# See gate-deepslatecrop.log.
DEEPSLATE_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": "minecraft:deepslate",
        "E": f"{MOD}:inferium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:deepslate_seeds", "count": 1},
}

# The jar's deepslate-essence conversion that only needs deepslate essence
# (data/.../recipe/essence/minecraft/cobbled_deepslate.json): a ring of eight
# gives 24 cobbled deepslate. The other one
# (data/.../recipe/essence/minecraft/deepslate.json, EEE/ECE/EEE -> 20
# deepslate) needs a `mysticalagriculture:coal_essence` in the centre; the coal
# crop is carried in slice 13, so it is carried below as
# DEEPSLATE_COAL_ESSENCE_RECIPE.
DEEPSLATE_ESSENCE_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "E E", "EEE"],
    "key": {"E": f"{MOD}:deepslate_essence"},
    "result": {"id": "minecraft:cobbled_deepslate", "count": 24},
}

DEEPSLATE_CROP_LOOT = crop_loot("deepslate_crop", "deepslate_essence", "deepslate_seeds")


def coal_centre_recipe(ring_essence: str, product: str, count: int) -> dict:
    """One `EEE/ECE/EEE` essence conversion whose centre is coal essence.

    The jar's shape (data/.../recipe/essence/minecraft/{stone,deepslate,
    charcoal}.json): E is another crop's essence, C is
    `mysticalagriculture:coal_essence`."""
    return {
        "type": "minecraft:crafting_shaped",
        "pattern": ["EEE", "ECE", "EEE"],
        "key": {"E": f"{MOD}:{ring_essence}", "C": f"{MOD}:coal_essence"},
        "result": {"id": product, "count": count},
    }


# The jar's coal seed-crafting recipe (data/.../recipe/seed/crafting/coal.json,
# pattern MEM/ESE/MEM). Its material is an ITEM: ModCrops.java:38
# `LazyIngredient.item("minecraft:coal")`, and the crop is tier TWO, so
# CropComponentIngredient:70 resolves E to the tier's essence -
# **prudentium essence**, not inferium. S = prosperity_seed_base (:71).
# See gate-coalcrop.log.
COAL_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": "minecraft:coal",
        "E": f"{MOD}:prudentium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:coal_seeds", "count": 1},
}

# The jar's coal-essence conversion (data/.../recipe/essence/minecraft/coal.json):
# a ring of eight gives 12 coal.
COAL_ESSENCE_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "E E", "EEE"],
    "key": {"E": f"{MOD}:coal_essence"},
    "result": {"id": "minecraft:coal", "count": 12},
}

# The three conversions that were carried-but-blocked on coal essence and are
# now craftable (their centre is coal essence):
#   stone.json     8 stone essence     + 1 coal essence -> 20 minecraft:stone
#   deepslate.json 8 deepslate essence + 1 coal essence -> 20 minecraft:deepslate
#   charcoal.json  8 wood essence     + 1 coal essence -> 12 minecraft:charcoal
STONE_COAL_ESSENCE_RECIPE = coal_centre_recipe("stone_essence", "minecraft:stone", 20)
DEEPSLATE_COAL_ESSENCE_RECIPE = coal_centre_recipe("deepslate_essence", "minecraft:deepslate", 20)
CHARCOAL_COAL_ESSENCE_RECIPE = coal_centre_recipe("wood_essence", "minecraft:charcoal", 12)

COAL_CROP_LOOT = crop_loot("coal_crop", "coal_essence", "coal_seeds")

# The jar's amethyst seed-crafting recipe (data/.../recipe/seed/crafting/
# amethyst.json, pattern MEM/ESE/MEM). Its material is an ITEM: ModCrops.java:41
# `LazyIngredient.item("minecraft:amethyst_shard")`, and the crop is tier TWO,
# so CropComponentIngredient:70 resolves E to the tier's essence -
# **prudentium essence**, not inferium. S = prosperity_seed_base (:71).
# See gate-amethystcrop.log.
AMETHYST_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": "minecraft:amethyst_shard",
        "E": f"{MOD}:prudentium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:amethyst_seeds", "count": 1},
}

# The jar's amethyst-essence conversion (data/.../recipe/essence/minecraft/
# amethyst.json): a ring of eight gives 20 amethyst shards.
AMETHYST_ESSENCE_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "E E", "EEE"],
    "key": {"E": f"{MOD}:amethyst_essence"},
    "result": {"id": "minecraft:amethyst_shard", "count": 20},
}

AMETHYST_CROP_LOOT = crop_loot("amethyst_crop", "amethyst_essence", "amethyst_seeds")

# The jar's copper seed-crafting recipe (data/.../recipe/seed/crafting/copper.json,
# pattern MEM/ESE/MEM). Its material is an ITEM: ModCrops.java:53
# `LazyIngredient.item("minecraft:copper_ingot")`, and the crop is tier THREE, so
# CropComponentIngredient:70 resolves E to the tier's essence -
# **tertium essence**, not prudentium. S = prosperity_seed_base (:71).
# See gate-coppercrop.log.
COPPER_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": "minecraft:copper_ingot",
        "E": f"{MOD}:tertium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:copper_seeds", "count": 1},
}

# The jar's copper-essence conversion (data/.../recipe/essence/minecraft/
# copper_ingot.json): a ring of eight gives 6 copper ingots.
COPPER_ESSENCE_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "E E", "EEE"],
    "key": {"E": f"{MOD}:copper_essence"},
    "result": {"id": "minecraft:copper_ingot", "count": 6},
}

COPPER_CROP_LOOT = crop_loot("copper_crop", "copper_essence", "copper_seeds")

# The jar's iron seed-crafting recipe (data/.../recipe/seed/crafting/iron.json,
# pattern MEM/ESE/MEM). Its material is a TAG, not an item: ModCrops.java:52
# `LazyIngredient.tag("c:ingots/iron")`, so M is `#c:ingots/iron` (the bare
# string 26.3's ingredient format takes; see WOOD_SEEDS_RECIPE). The crop is
# tier THREE, so CropComponentIngredient:70 resolves E to **tertium essence**.
# S = prosperity_seed_base (:71). See gate-ironcrop.log.
IRON_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": "#c:ingots/iron",
        "E": f"{MOD}:tertium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:iron_seeds", "count": 1},
}

# The jar's iron-essence conversion (data/.../recipe/essence/minecraft/
# iron_ingot.json): a ring of eight gives 6 iron ingots.
IRON_ESSENCE_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "E E", "EEE"],
    "key": {"E": f"{MOD}:iron_essence"},
    "result": {"id": "minecraft:iron_ingot", "count": 6},
}

# 26.3 ships no `c` namespace tags, and the jar's iron seed recipe reads
# `c:ingots/iron` (ModCrops.java:52). Declare the tag ourselves with the
# vanilla member, as dyenamics does for `c:dyes` (ARCHITECTURE item 20), so
# the carried recipe matches exactly as it would in an ATM10 install.
IRON_INGOT_TAG = {"values": ["minecraft:iron_ingot"]}

IRON_CROP_LOOT = crop_loot("iron_crop", "iron_essence", "iron_seeds")

# The jar's obsidian seed-crafting recipe (data/.../recipe/seed/crafting/
# obsidian.json, pattern MEM/ESE/MEM). Its material is an ITEM: ModCrops.java:57
# `LazyIngredient.item("minecraft:obsidian")`, and the crop is tier THREE, so
# CropComponentIngredient:70 resolves E to the tier's essence -
# **tertium essence**. S = prosperity_seed_base (:71). See gate-obsidiancrop.log.
OBSIDIAN_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": "minecraft:obsidian",
        "E": f"{MOD}:tertium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:obsidian_seeds", "count": 1},
}

# The jar's obsidian-essence conversion (data/.../recipe/essence/minecraft/
# obsidian.json): a ring of eight gives 8 obsidian.
OBSIDIAN_ESSENCE_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "E E", "EEE"],
    "key": {"E": f"{MOD}:obsidian_essence"},
    "result": {"id": "minecraft:obsidian", "count": 8},
}

OBSIDIAN_CROP_LOOT = crop_loot("obsidian_crop", "obsidian_essence", "obsidian_seeds")

# The jar's nether quartz seed-crafting recipe (data/.../recipe/seed/crafting/
# nether_quartz.json, pattern MEM/ESE/MEM). Its material is a TAG, not an item:
# ModCrops.java:54 `LazyIngredient.tag("c:gems/quartz")`, so M is
# `#c:gems/quartz` (the bare string 26.3's ingredient format takes; see
# WOOD_SEEDS_RECIPE). The crop is tier THREE, so CropComponentIngredient:70
# resolves E to **tertium essence**. S = prosperity_seed_base (:71).
# See gate-netherquartzcrop.log.
NETHER_QUARTZ_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": "#c:gems/quartz",
        "E": f"{MOD}:tertium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:nether_quartz_seeds", "count": 1},
}

# The jar's nether-quartz-essence conversion (data/.../recipe/essence/minecraft/
# quartz.json): a ring of eight gives 12 quartz.
NETHER_QUARTZ_ESSENCE_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "E E", "EEE"],
    "key": {"E": f"{MOD}:nether_quartz_essence"},
    "result": {"id": "minecraft:quartz", "count": 12},
}

# 26.3 ships no `c` namespace tags, and the jar's nether quartz seed recipe
# reads `c:gems/quartz` (ModCrops.java:54). Declare the tag ourselves with the
# vanilla member, as dyenamics does for `c:dyes` (ARCHITECTURE item 20), so the
# carried recipe matches exactly as it would in an ATM10 install.
NETHER_QUARTZ_TAG = {"values": ["minecraft:quartz"]}

NETHER_QUARTZ_CROP_LOOT = crop_loot("nether_quartz_crop", "nether_quartz_essence", "nether_quartz_seeds")

# The jar's glowstone seed-crafting recipe (data/.../recipe/seed/crafting/
# glowstone.json, pattern MEM/ESE/MEM). Its material is a TAG, not an item:
# ModCrops.java:55 `LazyIngredient.tag("c:dusts/glowstone")`, so M is
# `#c:dusts/glowstone` (the bare string 26.3's ingredient format takes; see
# WOOD_SEEDS_RECIPE). The crop is tier THREE, so CropComponentIngredient:70
# resolves E to **tertium essence**. S = prosperity_seed_base (:71).
# See gate-glowstonecrop.log.
GLOWSTONE_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": "#c:dusts/glowstone",
        "E": f"{MOD}:tertium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:glowstone_seeds", "count": 1},
}

# The jar's glowstone-essence conversion (data/.../recipe/essence/minecraft/
# glowstone_dust.json): a ring of eight gives 12 glowstone dust.
GLOWSTONE_ESSENCE_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "E E", "EEE"],
    "key": {"E": f"{MOD}:glowstone_essence"},
    "result": {"id": "minecraft:glowstone_dust", "count": 12},
}

# 26.3 ships no `c` namespace tags, and the jar's glowstone seed recipe reads
# `c:dusts/glowstone` (ModCrops.java:55). Declare the tag ourselves with the
# vanilla member, as dyenamics does for `c:dyes` (ARCHITECTURE item 20), so the
# carried recipe matches exactly as it would in an ATM10 install.
GLOWSTONE_TAG = {"values": ["minecraft:glowstone_dust"]}

GLOWSTONE_CROP_LOOT = crop_loot("glowstone_crop", "glowstone_essence", "glowstone_seeds")

# The jar's redstone seed-crafting recipe (data/.../recipe/seed/crafting/
# redstone.json, pattern MEM/ESE/MEM). Its material is a TAG, not an item:
# ModCrops.java:56 `LazyIngredient.tag("c:dusts/redstone")`, so M is
# `#c:dusts/redstone` (the bare string 26.3's ingredient format takes; see
# WOOD_SEEDS_RECIPE). The crop is tier THREE, so CropComponentIngredient:70
# resolves E to **tertium essence**. S = prosperity_seed_base (:71).
# See gate-redstonecrop.log.
REDSTONE_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": "#c:dusts/redstone",
        "E": f"{MOD}:tertium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:redstone_seeds", "count": 1},
}

# The jar's redstone-essence conversion (data/.../recipe/essence/minecraft/
# redstone.json): a ring of eight gives 12 redstone.
REDSTONE_ESSENCE_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "E E", "EEE"],
    "key": {"E": f"{MOD}:redstone_essence"},
    "result": {"id": "minecraft:redstone", "count": 12},
}

# 26.3 ships no `c` namespace tags, and the jar's redstone seed recipe reads
# `c:dusts/redstone` (ModCrops.java:56). Declare the tag ourselves with the
# vanilla member, as dyenamics does for `c:dyes` (ARCHITECTURE item 20), so the
# carried recipe matches exactly as it would in an ATM10 install.
REDSTONE_TAG = {"values": ["minecraft:redstone"]}

REDSTONE_CROP_LOOT = crop_loot("redstone_crop", "redstone_essence", "redstone_seeds")

# The jar's sculk seed-crafting recipe (data/.../recipe/seed/crafting/sculk.json,
# pattern MEM/ESE/MEM). Its material is an ITEM: ModCrops.java:59
# `LazyIngredient.item("minecraft:sculk")`, and the crop is tier THREE, so
# CropComponentIngredient:70 resolves E to **tertium essence**. S =
# prosperity_seed_base (:71). See gate-sculkcrop.log.
SCULK_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": "minecraft:sculk",
        "E": f"{MOD}:tertium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:sculk_seeds", "count": 1},
}

# The jar's five sculk-essence conversions (data/.../recipe/essence/minecraft/
# sculk*.json): each pattern and result is the jar's, verbatim.
#   sculk.json          3 in the middle row   -> 16 minecraft:sculk
#   sculk_catalyst.json 8-ring                -> 3  minecraft:sculk_catalyst
#   sculk_sensor.json   EEE/ E /EEE           -> 2  minecraft:sculk_sensor
#   sculk_shrieker.json E E/EEE/E E           -> 2  minecraft:sculk_shrieker
#   sculk_vein.json     vertical 3            -> 12 minecraft:sculk_vein
SCULK_ESSENCE_RECIPES = {
    "sculk": (["   ", "EEE", "   "], 16),
    "sculk_catalyst": (["EEE", "E E", "EEE"], 3),
    "sculk_sensor": (["EEE", " E ", "EEE"], 2),
    "sculk_shrieker": (["E E", "EEE", "E E"], 2),
    "sculk_vein": ([" E ", " E ", " E "], 12),
}

SCULK_CROP_LOOT = crop_loot("sculk_crop", "sculk_essence", "sculk_seeds")

# The jar's gold seed-crafting recipe (data/.../recipe/seed/crafting/gold.json,
# pattern MEM/ESE/MEM). Its material is a TAG, not an item: ModCrops.java:67
# `LazyIngredient.tag("c:ingots/gold")`, so M is `#c:ingots/gold` (the bare
# string 26.3's ingredient format takes; see WOOD_SEEDS_RECIPE). The crop is
# tier FOUR, so CropComponentIngredient:70 resolves E to **imperium essence**.
# S = prosperity_seed_base (:71). See gate-goldcrop.log.
GOLD_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": "#c:ingots/gold",
        "E": f"{MOD}:imperium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:gold_seeds", "count": 1},
}

# The jar's gold-essence conversion (data/.../recipe/essence/minecraft/
# gold_ingot.json): a ring of eight gives 4 gold ingots.
GOLD_ESSENCE_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "E E", "EEE"],
    "key": {"E": f"{MOD}:gold_essence"},
    "result": {"id": "minecraft:gold_ingot", "count": 4},
}

# 26.3 ships no `c` namespace tags, and the jar's gold seed recipe reads
# `c:ingots/gold` (ModCrops.java:67). Declare the tag ourselves with the
# vanilla member, as dyenamics does for `c:dyes` (ARCHITECTURE item 20), so
# the carried recipe matches exactly as it would in an ATM10 install.
GOLD_INGOT_TAG = {"values": ["minecraft:gold_ingot"]}

GOLD_CROP_LOOT = crop_loot("gold_crop", "gold_essence", "gold_seeds")

# The jar's lapis lazuli seed-crafting recipe (data/.../recipe/seed/crafting/
# lapis_lazuli.json, pattern MEM/ESE/MEM). Its material is a TAG, not an item:
# ModCrops.java:68 `LazyIngredient.tag("c:gems/lapis")`, so M is `#c:gems/lapis`
# (the bare string 26.3's ingredient format takes; see WOOD_SEEDS_RECIPE). The
# crop is tier FOUR, so CropComponentIngredient:70 resolves E to **imperium
# essence**. S = prosperity_seed_base (:71). See gate-lapiscrop.log.
LAPIS_LAZULI_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": "#c:gems/lapis",
        "E": f"{MOD}:imperium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:lapis_lazuli_seeds", "count": 1},
}

# The jar's lapis-lazuli-essence conversion (data/.../recipe/essence/minecraft/
# lapis_lazuli.json): a ring of eight gives 12 lapis lazuli. The neoforge:
# conditions are config gates, not carried.
LAPIS_LAZULI_ESSENCE_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "E E", "EEE"],
    "key": {"E": f"{MOD}:lapis_lazuli_essence"},
    "result": {"id": "minecraft:lapis_lazuli", "count": 12},
}

# 26.3 ships no `c` namespace tags, and the jar's lapis seed recipe reads
# `c:gems/lapis` (ModCrops.java:68). Declare the tag ourselves with the vanilla
# member, as dyenamics does for `c:dyes` (ARCHITECTURE item 20), so the carried
# recipe matches exactly as it would in an ATM10 install.
LAPIS_LAZULI_TAG = {"values": ["minecraft:lapis_lazuli"]}

LAPIS_LAZULI_CROP_LOOT = crop_loot("lapis_lazuli_crop", "lapis_lazuli_essence", "lapis_lazuli_seeds")

# The jar's diamond seed-crafting recipe (data/.../recipe/seed/crafting/
# diamond.json, pattern MEM/ESE/MEM). Its material is a TAG, not an item:
# ModCrops.java:76 `LazyIngredient.tag("c:gems/diamond")`, so M is
# `#c:gems/diamond` (the bare string 26.3's ingredient format takes; see
# WOOD_SEEDS_RECIPE). The crop is tier FIVE, so CropComponentIngredient:70
# resolves E to **supremium essence** (ModCorePlugin.java:45). S =
# prosperity_seed_base (:71). See gate-diamondcrop.log.
DIAMOND_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": "#c:gems/diamond",
        "E": f"{MOD}:supremium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:diamond_seeds", "count": 1},
}

# The jar's diamond-essence conversion (data/.../recipe/essence/minecraft/
# diamond.json): the full 3x3 of nine essence gives 1 diamond (unlike the
# eight-essence rings of the lower tiers). The neoforge: conditions are config
# gates, not carried.
DIAMOND_ESSENCE_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "EEE", "EEE"],
    "key": {"E": f"{MOD}:diamond_essence"},
    "result": {"id": "minecraft:diamond", "count": 1},
}

# 26.3 ships no `c` namespace tags, and the jar's diamond seed recipe reads
# `c:gems/diamond` (ModCrops.java:76). Declare the tag ourselves with the
# vanilla member, as dyenamics does for `c:dyes` (ARCHITECTURE item 20), so
# the carried recipe matches exactly as it would in an ATM10 install.
DIAMOND_TAG = {"values": ["minecraft:diamond"]}

DIAMOND_CROP_LOOT = crop_loot("diamond_crop", "diamond_essence", "diamond_seeds")

# The jar's emerald seed-crafting recipe (data/.../recipe/seed/crafting/
# emerald.json, pattern MEM/ESE/MEM). Its material is a TAG, not an item:
# ModCrops.java:77 `LazyIngredient.tag("c:gems/emerald")`, so M is
# `#c:gems/emerald` (the bare string 26.3's ingredient format takes; see
# WOOD_SEEDS_RECIPE). The crop is tier FIVE, so CropComponentIngredient:70
# resolves E to **supremium essence** (ModCorePlugin.java:45). S =
# prosperity_seed_base (:71). See gate-emeraldcrop.log.
EMERALD_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": "#c:gems/emerald",
        "E": f"{MOD}:supremium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:emerald_seeds", "count": 1},
}

# The jar's emerald-essence conversion (data/.../recipe/essence/minecraft/
# emerald.json): the full 3x3 of nine essence gives 1 emerald (like diamond,
# unlike the eight-essence rings of the lower tiers). The neoforge: conditions
# are config gates, not carried.
EMERALD_ESSENCE_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "EEE", "EEE"],
    "key": {"E": f"{MOD}:emerald_essence"},
    "result": {"id": "minecraft:emerald", "count": 1},
}

# 26.3 ships no `c` namespace tags, and the jar's emerald seed recipe reads
# `c:gems/emerald` (ModCrops.java:77). Declare the tag ourselves with the
# vanilla member, as dyenamics does for `c:dyes` (ARCHITECTURE item 20), so
# the carried recipe matches exactly as it would in an ATM10 install.
EMERALD_TAG = {"values": ["minecraft:emerald"]}

EMERALD_CROP_LOOT = crop_loot("emerald_crop", "emerald_essence", "emerald_seeds")

# The jar's netherite seed-crafting recipe (data/.../recipe/seed/crafting/
# netherite.json, pattern MEM/ESE/MEM). Its material is an ITEM, not a tag:
# ModCrops.java:78 `LazyIngredient.item("minecraft:netherite_ingot")`, so no
# `c:` tag is declared. The crop is tier FIVE, so CropComponentIngredient:70
# resolves E to **supremium essence** (ModCorePlugin.java:45). S =
# prosperity_seed_base (:71).
NETHERITE_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": "minecraft:netherite_ingot",
        "E": f"{MOD}:supremium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:netherite_seeds", "count": 1},
}

# The jar's netherite-essence conversion (data/.../recipe/essence/minecraft/
# netherite_ingot.json): the eight-essence RING gives 1 netherite ingot
# (unlike diamond/emerald's full 3x3). The neoforge: conditions are config
# gates, not carried.
NETHERITE_ESSENCE_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "E E", "EEE"],
    "key": {"E": f"{MOD}:netherite_essence"},
    "result": {"id": "minecraft:netherite_ingot", "count": 1},
}

NETHERITE_CROP_LOOT = crop_loot("netherite_crop", "netherite_essence", "netherite_seeds")

# The jar's prismarine_agglomeratio craft (data/.../recipe/
# prismarine_agglomeratio.json): 2 prismarine crystals + 2 prismarine shards
# in the 2x2 CS/SC -> one agglomeratio. Both materials are vanilla items, so
# this needs nothing the game does not have.
PRISMARINE_AGGLOMERATIO_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["CS", "SC"],
    "key": {
        "C": "minecraft:prismarine_crystals",
        "S": "minecraft:prismarine_shard",
    },
    "result": {"id": f"{MOD}:prismarine_agglomeratio", "count": 1},
}

# The jar's prismarine seed-crafting recipe (data/.../recipe/seed/crafting/
# prismarine.json, pattern MEM/ESE/MEM). Its material is the mod's OWN item
# mysticalagriculture:prismarine_agglomeratio (ModCrops.java:58), and the crop
# is tier THREE, so CropComponentIngredient:70 resolves E to **tertium
# essence**. S = prosperity_seed_base (:71).
PRISMARINE_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": f"{MOD}:prismarine_agglomeratio",
        "E": f"{MOD}:tertium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:prismarine_seeds", "count": 1},
}

# The jar's two prismarine-essence conversions (data/.../recipe/essence/
# minecraft/{prismarine_crystals,prismarine_shard}.json): a diagonal of three
# gives 8 prismarine crystals, the top row of three gives 8 prismarine shards.
PRISMARINE_ESSENCE_RECIPES = {
    "prismarine_crystals": (["E  ", " E ", "  E"], 8),
    "prismarine_shard": (["EEE", "   ", "   "], 8),
}

PRISMARINE_CROP_LOOT = crop_loot("prismarine_crop", "prismarine_essence", "prismarine_seeds")

# The jar's nature_agglomeratio craft (data/.../recipe/nature_agglomeratio.json):
# pumpkin, potato, cactus and sugar cane in the 2x2 PO/CS -> one agglomeratio.
# Every material is a vanilla item, so this needs nothing the game does not have.
NATURE_AGGLOMERATIO_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["PO", "CS"],
    "key": {
        "P": "minecraft:pumpkin",
        "O": "minecraft:potato",
        "C": "minecraft:cactus",
        "S": "minecraft:sugar_cane",
    },
    "result": {"id": f"{MOD}:nature_agglomeratio", "count": 1},
}

# The jar's nature seed-crafting recipe (data/.../recipe/seed/crafting/nature.json,
# pattern MEM/ESE/MEM). Its material is the mod's OWN item
# mysticalagriculture:nature_agglomeratio (ModCrops.java:35), and the crop is
# tier TWO, so CropComponentIngredient:70 resolves E to **prudentium essence**
# (ModCorePlugin.java:42). S = prosperity_seed_base (:71).
NATURE_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": f"{MOD}:nature_agglomeratio",
        "E": f"{MOD}:prudentium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:nature_seeds", "count": 1},
}

# The jar's nature-only essence conversions (data/.../recipe/essence/minecraft/
# <product>.json): each pattern and count is the jar's, verbatim. The neoforge:
# conditions are config gates, not carried.
NATURE_ESSENCE_RECIPES = {
    "apple": (["E  ", " E ", "  E"], 8),
    "bamboo": (["  E", " E ", "  E"], 12),
    "beetroot": (["E  ", " E ", " E "], 8),
    "cactus": (["EEE", " E ", "EEE"], 16),
    "carrot": (["  E", "EE ", "   "], 8),
    "cocoa_beans": (["E  ", "E  ", "  E"], 8),
    "lily_pad": (["EEE", "EEE", " E "], 8),
    "melon": (["EEE", "EEE", "EEE"], 16),
    "potato": (["   ", "EEE", "   "], 8),
    "pumpkin": (["EEE", "E E", "EEE"], 16),
    "sugar_cane": ([" E ", "EEE", "E E"], 16),
    "vine": ([" E ", " E ", " E "], 12),
    "wheat": (["EE ", "  E", "   "], 8),
}

# The one nature conversion whose other ingredient is an item, not an essence
# (data/.../recipe/essence/minecraft/poisonous_potato.json): potato + nature
# essence -> one poisonous potato.
NATURE_POISONOUS_POTATO_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["PE ", "   ", "   "],
    "key": {
        "P": "minecraft:potato",
        "E": f"{MOD}:nature_essence",
    },
    "result": {"id": "minecraft:poisonous_potato", "count": 1},
}

NATURE_CROP_LOOT = crop_loot("nature_crop", "nature_essence", "nature_seeds")


def generated() -> dict[str, bytes]:
    """Every file the carry writes beyond the verbatim jar bytes."""
    files: dict[str, bytes] = {}
    for item in ITEMS:
        files[f"assets/{MOD}/items/{item}.json"] = _json(
            {"model": {"type": "minecraft:model", "model": f"{MOD}:item/{item}"}}
        )
    files[f"assets/{MOD}/lang/en_us.json"] = _json(LANG)
    files[f"data/{MOD}/horizon/block/inferium_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/horizon/block/stone_crop.json"] = _json(CROP_BLOCK)
    for item, decl in ITEM_DECLS.items():
        files[f"data/{MOD}/horizon/item/{item}.json"] = _json(decl)
    files[f"data/{MOD}/recipe/inferium_seeds.json"] = _json(INFERIUM_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/inferium_ingot.json"] = _json(INFERIUM_INGOT_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/inferium_crop.json"] = _json(CROP_LOOT)
    files[f"data/{MOD}/recipe/stone_seeds.json"] = _json(STONE_SEEDS_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/stone_crop.json"] = _json(STONE_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/dirt_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/dirt_seeds.json"] = _json(DIRT_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/dirt_essence.json"] = _json(DIRT_ESSENCE_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/dirt_crop.json"] = _json(DIRT_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/wood_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/wood_seeds.json"] = _json(WOOD_SEEDS_RECIPE)
    for log, pattern in WOOD_ESSENCE_RECIPES.items():
        files[f"data/{MOD}/recipe/wood_essence_to_{log}.json"] = _json(
            {
                "type": "minecraft:crafting_shaped",
                "pattern": pattern,
                "key": {"E": f"{MOD}:wood_essence"},
                "result": {"id": f"minecraft:{log}", "count": 16},
            }
        )
    files[f"data/{MOD}/loot_table/blocks/wood_crop.json"] = _json(WOOD_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/ice_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/ice_seeds.json"] = _json(ICE_SEEDS_RECIPE)
    for product, (pattern, count) in ICE_ESSENCE_RECIPES.items():
        files[f"data/{MOD}/recipe/ice_essence_to_{product}.json"] = _json(
            {
                "type": "minecraft:crafting_shaped",
                "pattern": pattern,
                "key": {"E": f"{MOD}:ice_essence"},
                "result": {"id": f"minecraft:{product}", "count": count},
            }
        )
    files[f"data/{MOD}/loot_table/blocks/ice_crop.json"] = _json(ICE_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/deepslate_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/deepslate_seeds.json"] = _json(DEEPSLATE_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/deepslate_essence.json"] = _json(DEEPSLATE_ESSENCE_RECIPE)
    files[f"data/{MOD}/recipe/deepslate_essence_coal.json"] = _json(DEEPSLATE_COAL_ESSENCE_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/deepslate_crop.json"] = _json(DEEPSLATE_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/coal_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/coal_seeds.json"] = _json(COAL_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/coal_essence.json"] = _json(COAL_ESSENCE_RECIPE)
    files[f"data/{MOD}/recipe/stone_essence.json"] = _json(STONE_COAL_ESSENCE_RECIPE)
    files[f"data/{MOD}/recipe/charcoal_essence.json"] = _json(CHARCOAL_COAL_ESSENCE_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/coal_crop.json"] = _json(COAL_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/amethyst_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/amethyst_seeds.json"] = _json(AMETHYST_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/amethyst_essence.json"] = _json(AMETHYST_ESSENCE_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/amethyst_crop.json"] = _json(AMETHYST_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/copper_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/copper_seeds.json"] = _json(COPPER_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/copper_essence.json"] = _json(COPPER_ESSENCE_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/copper_crop.json"] = _json(COPPER_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/iron_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/iron_seeds.json"] = _json(IRON_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/iron_essence.json"] = _json(IRON_ESSENCE_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/iron_crop.json"] = _json(IRON_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/obsidian_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/obsidian_seeds.json"] = _json(OBSIDIAN_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/obsidian_essence.json"] = _json(OBSIDIAN_ESSENCE_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/obsidian_crop.json"] = _json(OBSIDIAN_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/nether_quartz_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/nether_quartz_seeds.json"] = _json(NETHER_QUARTZ_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/nether_quartz_essence.json"] = _json(NETHER_QUARTZ_ESSENCE_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/nether_quartz_crop.json"] = _json(NETHER_QUARTZ_CROP_LOOT)
    files["data/c/tags/item/gems/quartz.json"] = _json(NETHER_QUARTZ_TAG)
    files[f"data/{MOD}/horizon/block/glowstone_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/glowstone_seeds.json"] = _json(GLOWSTONE_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/glowstone_essence.json"] = _json(GLOWSTONE_ESSENCE_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/glowstone_crop.json"] = _json(GLOWSTONE_CROP_LOOT)
    files["data/c/tags/item/dusts/glowstone.json"] = _json(GLOWSTONE_TAG)
    files[f"data/{MOD}/horizon/block/redstone_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/redstone_seeds.json"] = _json(REDSTONE_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/redstone_essence.json"] = _json(REDSTONE_ESSENCE_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/redstone_crop.json"] = _json(REDSTONE_CROP_LOOT)
    files["data/c/tags/item/dusts/redstone.json"] = _json(REDSTONE_TAG)
    files["data/c/tags/item/ingots/iron.json"] = _json(IRON_INGOT_TAG)
    files[f"data/{MOD}/horizon/block/sculk_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/sculk_seeds.json"] = _json(SCULK_SEEDS_RECIPE)
    for product, (pattern, count) in SCULK_ESSENCE_RECIPES.items():
        files[f"data/{MOD}/recipe/sculk_essence_to_{product}.json"] = _json(
            {
                "type": "minecraft:crafting_shaped",
                "pattern": pattern,
                "key": {"E": f"{MOD}:sculk_essence"},
                "result": {"id": f"minecraft:{product}", "count": count},
            }
        )
    files[f"data/{MOD}/loot_table/blocks/sculk_crop.json"] = _json(SCULK_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/gold_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/gold_seeds.json"] = _json(GOLD_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/gold_essence.json"] = _json(GOLD_ESSENCE_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/gold_crop.json"] = _json(GOLD_CROP_LOOT)
    files["data/c/tags/item/ingots/gold.json"] = _json(GOLD_INGOT_TAG)
    files[f"data/{MOD}/horizon/block/lapis_lazuli_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/lapis_lazuli_seeds.json"] = _json(LAPIS_LAZULI_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/lapis_lazuli_essence.json"] = _json(LAPIS_LAZULI_ESSENCE_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/lapis_lazuli_crop.json"] = _json(LAPIS_LAZULI_CROP_LOOT)
    files["data/c/tags/item/gems/lapis.json"] = _json(LAPIS_LAZULI_TAG)
    files[f"data/{MOD}/horizon/block/diamond_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/diamond_seeds.json"] = _json(DIAMOND_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/diamond_essence.json"] = _json(DIAMOND_ESSENCE_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/diamond_crop.json"] = _json(DIAMOND_CROP_LOOT)
    files["data/c/tags/item/gems/diamond.json"] = _json(DIAMOND_TAG)
    files[f"data/{MOD}/horizon/block/emerald_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/emerald_seeds.json"] = _json(EMERALD_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/emerald_essence.json"] = _json(EMERALD_ESSENCE_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/emerald_crop.json"] = _json(EMERALD_CROP_LOOT)
    files["data/c/tags/item/gems/emerald.json"] = _json(EMERALD_TAG)
    files[f"data/{MOD}/horizon/block/netherite_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/netherite_seeds.json"] = _json(NETHERITE_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/netherite_essence.json"] = _json(NETHERITE_ESSENCE_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/netherite_crop.json"] = _json(NETHERITE_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/prismarine_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/prismarine_agglomeratio.json"] = _json(PRISMARINE_AGGLOMERATIO_RECIPE)
    files[f"data/{MOD}/recipe/prismarine_seeds.json"] = _json(PRISMARINE_SEEDS_RECIPE)
    for product, (pattern, count) in PRISMARINE_ESSENCE_RECIPES.items():
        files[f"data/{MOD}/recipe/prismarine_essence_to_{product}.json"] = _json(
            {
                "type": "minecraft:crafting_shaped",
                "pattern": pattern,
                "key": {"E": f"{MOD}:prismarine_essence"},
                "result": {"id": f"minecraft:{product}", "count": count},
            }
        )
    files[f"data/{MOD}/loot_table/blocks/prismarine_crop.json"] = _json(PRISMARINE_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/nature_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/nature_agglomeratio.json"] = _json(NATURE_AGGLOMERATIO_RECIPE)
    files[f"data/{MOD}/recipe/nature_seeds.json"] = _json(NATURE_SEEDS_RECIPE)
    for product, (pattern, count) in NATURE_ESSENCE_RECIPES.items():
        files[f"data/{MOD}/recipe/nature_essence_to_{product}.json"] = _json(
            {
                "type": "minecraft:crafting_shaped",
                "pattern": pattern,
                "key": {"E": f"{MOD}:nature_essence"},
                "result": {"id": f"minecraft:{product}", "count": count},
            }
        )
    files[f"data/{MOD}/recipe/nature_essence_to_poisonous_potato.json"] = _json(
        NATURE_POISONOUS_POTATO_RECIPE
    )
    files[f"data/{MOD}/loot_table/blocks/nature_crop.json"] = _json(NATURE_CROP_LOOT)
    files[f"assets/{MOD}/items/inferium_farmland.json"] = _json(
        {"model": {"type": "minecraft:model", "model": f"{MOD}:item/inferium_farmland"}}
    )
    files[f"data/{MOD}/horizon/block/inferium_farmland.json"] = _json(FARMLAND_BLOCK)
    files[f"data/{MOD}/recipe/inferium_farmland.json"] = _json(FARMLAND_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/inferium_farmland.json"] = _json(FARMLAND_LOOT)
    files[f"assets/{MOD}/items/prudentium_farmland.json"] = _json(
        {"model": {"type": "minecraft:model", "model": f"{MOD}:item/prudentium_farmland"}}
    )
    files[f"data/{MOD}/horizon/block/prudentium_farmland.json"] = _json(FARMLAND_BLOCK)
    files[f"data/{MOD}/recipe/prudentium_farmland.json"] = _json(PRUDENTIUM_FARMLAND_RECIPE)
    files[f"data/{MOD}/recipe/prudentium_essence_uncraft.json"] = _json(PRUDENTIUM_ESSENCE_UNCRAFT)
    files[f"data/{MOD}/loot_table/blocks/prudentium_farmland.json"] = _json(PRUDENTIUM_FARMLAND_LOOT)
    files[f"assets/{MOD}/items/tertium_farmland.json"] = _json(
        {"model": {"type": "minecraft:model", "model": f"{MOD}:item/tertium_farmland"}}
    )
    files[f"data/{MOD}/horizon/block/tertium_farmland.json"] = _json(FARMLAND_BLOCK)
    files[f"data/{MOD}/recipe/tertium_farmland.json"] = _json(TERTIUM_FARMLAND_RECIPE)
    files[f"data/{MOD}/recipe/tertium_essence_uncraft.json"] = _json(TERTIUM_ESSENCE_UNCRAFT)
    files[f"data/{MOD}/loot_table/blocks/tertium_farmland.json"] = _json(TERTIUM_FARMLAND_LOOT)
    files[f"assets/{MOD}/items/imperium_farmland.json"] = _json(
        {"model": {"type": "minecraft:model", "model": f"{MOD}:item/imperium_farmland"}}
    )
    files[f"data/{MOD}/horizon/block/imperium_farmland.json"] = _json(FARMLAND_BLOCK)
    files[f"data/{MOD}/recipe/imperium_farmland.json"] = _json(IMPERIUM_FARMLAND_RECIPE)
    files[f"data/{MOD}/recipe/imperium_essence_uncraft.json"] = _json(IMPERIUM_ESSENCE_UNCRAFT)
    files[f"data/{MOD}/loot_table/blocks/imperium_farmland.json"] = _json(IMPERIUM_FARMLAND_LOOT)
    files[f"assets/{MOD}/items/supremium_farmland.json"] = _json(
        {"model": {"type": "minecraft:model", "model": f"{MOD}:item/supremium_farmland"}}
    )
    files[f"data/{MOD}/horizon/block/supremium_farmland.json"] = _json(FARMLAND_BLOCK)
    files[f"data/{MOD}/recipe/supremium_farmland.json"] = _json(SUPREMIUM_FARMLAND_RECIPE)
    files[f"data/{MOD}/recipe/supremium_essence_uncraft.json"] = _json(SUPREMIUM_ESSENCE_UNCRAFT)
    files[f"data/{MOD}/loot_table/blocks/supremium_farmland.json"] = _json(SUPREMIUM_FARMLAND_LOOT)
    for tag in FARMLAND_TAGS:
        files[tag] = _json(
            {"replace": False, "values": [f"{MOD}:{name}" for name in FARMLANDS]}
        )
    return files


def _json(value: object) -> bytes:
    return (json.dumps(value, indent=2) + "\n").encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--jar", type=Path, default=DEFAULT_JAR)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    digest = hashlib.sha1(args.jar.read_bytes()).hexdigest()
    if digest != JAR_SHA1:
        print(f"{args.jar}: SHA-1 {digest} is not the ATM10 file {JAR_SHA1}", file=sys.stderr)
        return 1

    wanted = {**generated()}
    with zipfile.ZipFile(args.jar) as jar:
        for name in VERBATIM:
            wanted[name] = jar.read(name)

    changed = 0
    for name, data in sorted(wanted.items()):
        path = ROOT / name
        current = path.read_bytes() if path.exists() else None
        if current == data:
            continue
        changed += 1
        print(("would write " if args.check else "write ") + name)
        if not args.check:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

    print(
        f"{len(wanted)} files, {changed} {'pending' if args.check else 'written'}"
        f" (jar sha1 {digest})"
    )
    return 1 if args.check and changed else 0


if __name__ == "__main__":
    raise SystemExit(main())
