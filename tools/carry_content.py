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
    # Dye crop (slice 30): blockstate + mature model (stems
    # mystical_resource_crop_0..7 already carried), essence/seeds/agglomeratio
    # models and textures (each animated texture with its .mcmeta, as the jar
    # ships them), the flower texture and its .mcmeta, and the mod's own
    # dye_agglomeratio item (the crop's material).
    "assets/mysticalagriculture/blockstates/dye_crop.json",
    "assets/mysticalagriculture/models/block/dye_crop.json",
    "assets/mysticalagriculture/models/item/dye_seeds.json",
    "assets/mysticalagriculture/models/item/dye_essence.json",
    "assets/mysticalagriculture/models/item/dye_agglomeratio.json",
    "assets/mysticalagriculture/textures/block/flower/dye_flower.png",
    "assets/mysticalagriculture/textures/block/flower/dye_flower.png.mcmeta",
    "assets/mysticalagriculture/textures/item/essence/dye_essence.png",
    "assets/mysticalagriculture/textures/item/essence/dye_essence.png.mcmeta",
    "assets/mysticalagriculture/textures/item/seeds/dye_seeds.png",
    "assets/mysticalagriculture/textures/item/seeds/dye_seeds.png.mcmeta",
    "assets/mysticalagriculture/textures/item/dye_agglomeratio.png",
    "assets/mysticalagriculture/textures/item/dye_agglomeratio.png.mcmeta",
    # Nether crop (slice 31): blockstate + mature model (stems
    # mystical_resource_crop_0..7 already carried), essence/seeds/agglomeratio
    # models and textures, the flower texture, and the mod's own
    # nether_agglomeratio item (the crop's material).
    "assets/mysticalagriculture/blockstates/nether_crop.json",
    "assets/mysticalagriculture/models/block/nether_crop.json",
    "assets/mysticalagriculture/models/item/nether_seeds.json",
    "assets/mysticalagriculture/models/item/nether_essence.json",
    "assets/mysticalagriculture/models/item/nether_agglomeratio.json",
    "assets/mysticalagriculture/textures/block/flower/nether_flower.png",
    "assets/mysticalagriculture/textures/item/essence/nether_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/nether_seeds.png",
    "assets/mysticalagriculture/textures/item/nether_agglomeratio.png",
    # Coral crop (slice 32): blockstate + mature model (stems
    # mystical_resource_crop_0..7 already carried), essence/seeds/agglomeratio
    # models and textures (each animated texture with its .mcmeta, as the jar
    # ships them), the flower texture and its .mcmeta, and the mod's own
    # coral_agglomeratio item (the crop's material).
    "assets/mysticalagriculture/blockstates/coral_crop.json",
    "assets/mysticalagriculture/models/block/coral_crop.json",
    "assets/mysticalagriculture/models/item/coral_seeds.json",
    "assets/mysticalagriculture/models/item/coral_essence.json",
    "assets/mysticalagriculture/models/item/coral_agglomeratio.json",
    "assets/mysticalagriculture/textures/block/flower/coral_flower.png",
    "assets/mysticalagriculture/textures/block/flower/coral_flower.png.mcmeta",
    "assets/mysticalagriculture/textures/item/essence/coral_essence.png",
    "assets/mysticalagriculture/textures/item/essence/coral_essence.png.mcmeta",
    "assets/mysticalagriculture/textures/item/seeds/coral_seeds.png",
    "assets/mysticalagriculture/textures/item/seeds/coral_seeds.png.mcmeta",
    "assets/mysticalagriculture/textures/item/coral_agglomeratio.png",
    "assets/mysticalagriculture/textures/item/coral_agglomeratio.png.mcmeta",
    # Honey crop (slice 33): blockstate + mature model (stems
    # mystical_resource_crop_0..7 already carried), essence/seeds/agglomeratio
    # models and textures (none animated - the jar ships no .mcmeta for honey),
    # the flower texture, and the mod's own honey_agglomeratio item (the
    # crop's material).
    "assets/mysticalagriculture/blockstates/honey_crop.json",
    "assets/mysticalagriculture/models/block/honey_crop.json",
    "assets/mysticalagriculture/models/item/honey_seeds.json",
    "assets/mysticalagriculture/models/item/honey_essence.json",
    "assets/mysticalagriculture/models/item/honey_agglomeratio.json",
    "assets/mysticalagriculture/textures/block/flower/honey_flower.png",
    "assets/mysticalagriculture/textures/item/essence/honey_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/honey_seeds.png",
    "assets/mysticalagriculture/textures/item/honey_agglomeratio.png",
    # End crop (slice 34): blockstate + mature model (stems
    # mystical_resource_crop_0..7 already carried), essence/seeds/agglomeratio
    # models and textures (none animated - the jar ships no .mcmeta for end),
    # the flower texture, and the mod's own end_agglomeratio item (the crop's
    # material).
    "assets/mysticalagriculture/blockstates/end_crop.json",
    "assets/mysticalagriculture/models/block/end_crop.json",
    "assets/mysticalagriculture/models/item/end_seeds.json",
    "assets/mysticalagriculture/models/item/end_essence.json",
    "assets/mysticalagriculture/models/item/end_agglomeratio.json",
    "assets/mysticalagriculture/textures/block/flower/end_flower.png",
    "assets/mysticalagriculture/textures/item/essence/end_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/end_seeds.png",
    "assets/mysticalagriculture/textures/item/end_agglomeratio.png",
    # Experience crop (slice 35): blockstate + mature model (stems
    # mystical_resource_crop_0..7 already carried), essence/seeds/droplet models
    # and textures (none animated - the jar ships no .mcmeta for experience),
    # the flower texture, and the capsule craft's ingredient items (soulium
    # ingot, soul glass; soul glass as an item - its block form belongs to the
    # soul family). The capsule's own model is generated (below): the jar's
    # carries ten `fill` overrides this pin's item models do not read.
    "assets/mysticalagriculture/blockstates/experience_crop.json",
    "assets/mysticalagriculture/models/block/experience_crop.json",
    "assets/mysticalagriculture/models/item/experience_seeds.json",
    "assets/mysticalagriculture/models/item/experience_essence.json",
    "assets/mysticalagriculture/models/item/experience_droplet.json",
    "assets/mysticalagriculture/models/item/soulium_ingot.json",
    "assets/mysticalagriculture/models/item/soul_glass.json",
    "assets/mysticalagriculture/models/block/soul_glass.json",
    "assets/mysticalagriculture/textures/block/flower/experience_flower.png",
    "assets/mysticalagriculture/textures/item/essence/experience_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/experience_seeds.png",
    "assets/mysticalagriculture/textures/item/experience_capsule.png",
    "assets/mysticalagriculture/textures/item/experience_droplet.png",
    "assets/mysticalagriculture/textures/item/soulium_ingot.png",
    "assets/mysticalagriculture/textures/block/soul_glass.png",
    "assets/mysticalagriculture/textures/block/soul_glass.png.mcmeta",
    # Air crop (slice 36): the first ELEMENTAL crop. Its blockstate names the
    # shared stem models for ages 0..6 and its own mature model for age 7; the
    # mature model, essence/seeds/agglomeratio models and their textures are the
    # shared ELEMENTAL blanks (CropTextures.ELEMENTAL_CROP_TEXTURES:
    # block/flower_ingot, item/essence_flame, item/mystical_seeds), plus the
    # agglomeratio's blank texture. None is animated (no .mcmeta in the jar).
    "assets/mysticalagriculture/blockstates/air_crop.json",
    "assets/mysticalagriculture/models/block/air_crop.json",
    "assets/mysticalagriculture/models/item/air_seeds.json",
    "assets/mysticalagriculture/models/item/air_essence.json",
    "assets/mysticalagriculture/models/item/air_agglomeratio.json",
    "assets/mysticalagriculture/textures/block/flower_ingot.png",
    "assets/mysticalagriculture/textures/item/essence_flame.png",
    "assets/mysticalagriculture/textures/item/mystical_seeds.png",
    "assets/mysticalagriculture/textures/item/blank_agglomeratio.png",
    # Earth crop (slice 37): the second ELEMENTAL crop. Same shared stem models
    # and the same ELEMENTAL blank textures as air (listed above), so only its
    # own blockstate, mature model and item models are added.
    "assets/mysticalagriculture/blockstates/earth_crop.json",
    "assets/mysticalagriculture/models/block/earth_crop.json",
    "assets/mysticalagriculture/models/item/earth_seeds.json",
    "assets/mysticalagriculture/models/item/earth_essence.json",
    "assets/mysticalagriculture/models/item/earth_agglomeratio.json",
    # Water crop (slice 38): the third ELEMENTAL crop. Same shared stem models
    # and ELEMENTAL blank textures as air/earth (listed above), so only its own
    # blockstate, mature model and item models are added.
    "assets/mysticalagriculture/blockstates/water_crop.json",
    "assets/mysticalagriculture/models/block/water_crop.json",
    "assets/mysticalagriculture/models/item/water_seeds.json",
    "assets/mysticalagriculture/models/item/water_essence.json",
    "assets/mysticalagriculture/models/item/water_agglomeratio.json",
    # Fire crop (slice 39): the fourth and last ELEMENTAL crop. Same shared stem
    # models and ELEMENTAL blank textures as air/earth/water (listed above), so
    # only its own blockstate, mature model and item models are added.
    "assets/mysticalagriculture/blockstates/fire_crop.json",
    "assets/mysticalagriculture/models/block/fire_crop.json",
    "assets/mysticalagriculture/models/item/fire_seeds.json",
    "assets/mysticalagriculture/models/item/fire_essence.json",
    "assets/mysticalagriculture/models/item/fire_agglomeratio.json",
    # Soulium crop (slice 40): the MYSTICAL AGRICULTURE block's own crop. Its
    # blockstate names the shared stem models for ages 0..6 and its own mature
    # model for age 7 (parent mystical_resource_crop_7, already carried); the
    # mature flower, essence and seeds textures are its own, and the dust is its
    # material item (ModCrops.java:110).
    "assets/mysticalagriculture/blockstates/soulium_crop.json",
    "assets/mysticalagriculture/models/block/soulium_crop.json",
    "assets/mysticalagriculture/models/item/soulium_seeds.json",
    "assets/mysticalagriculture/models/item/soulium_essence.json",
    "assets/mysticalagriculture/models/item/soulium_dust.json",
    "assets/mysticalagriculture/textures/block/flower/soulium_flower.png",
    "assets/mysticalagriculture/textures/item/essence/soulium_essence.png",
    "assets/mysticalagriculture/textures/item/seeds/soulium_seeds.png",
    "assets/mysticalagriculture/textures/item/soulium_dust.png",
    # Soulium material family (slice 41): the four soulium blocks and the
    # dust/ingot/gemstone/nugget chain. Blockstates, block and item models and
    # textures for soulium_ore (its model overlays the ore texture on the
    # soulstone one), the three storage blocks, the gemstone/nugget items and
    # the prosperity gemstone the gemstone craft takes.
    "assets/mysticalagriculture/blockstates/soulium_ore.json",
    "assets/mysticalagriculture/blockstates/soulium_block.json",
    "assets/mysticalagriculture/blockstates/soulium_ingot_block.json",
    "assets/mysticalagriculture/blockstates/soulium_gemstone_block.json",
    "assets/mysticalagriculture/models/block/soulium_ore.json",
    "assets/mysticalagriculture/models/block/soulium_block.json",
    "assets/mysticalagriculture/models/block/soulium_ingot_block.json",
    "assets/mysticalagriculture/models/block/soulium_gemstone_block.json",
    "assets/mysticalagriculture/models/item/soulium_ore.json",
    "assets/mysticalagriculture/models/item/soulium_block.json",
    "assets/mysticalagriculture/models/item/soulium_ingot_block.json",
    "assets/mysticalagriculture/models/item/soulium_gemstone_block.json",
    "assets/mysticalagriculture/models/item/soulium_gemstone.json",
    "assets/mysticalagriculture/models/item/soulium_nugget.json",
    "assets/mysticalagriculture/models/item/prosperity_gemstone.json",
    "assets/mysticalagriculture/textures/block/soulstone.png",
    "assets/mysticalagriculture/textures/block/soulium_ore.png",
    "assets/mysticalagriculture/textures/block/soulium_block.png",
    "assets/mysticalagriculture/textures/block/soulium_ingot_block.png",
    "assets/mysticalagriculture/textures/block/soulium_gemstone_block.png",
    "assets/mysticalagriculture/textures/item/soulium_gemstone.png",
    "assets/mysticalagriculture/textures/item/soulium_nugget.png",
    "assets/mysticalagriculture/textures/item/prosperity_gemstone.png",
    # Prosperity material family (slice 42): the two ores, the three storage
    # blocks and the shard/nugget items. The ore models overlay the
    # prosperity_ore texture on stone/deepslate; the storage blocks are
    # cube_all. prosperity_gemstone/ingot/seed_base models are carried above
    # (their items predate this slice); prosperity_ore.png is also the
    # deepslate ore's overlay.
    "assets/mysticalagriculture/blockstates/prosperity_ore.json",
    "assets/mysticalagriculture/blockstates/deepslate_prosperity_ore.json",
    "assets/mysticalagriculture/blockstates/prosperity_block.json",
    "assets/mysticalagriculture/blockstates/prosperity_ingot_block.json",
    "assets/mysticalagriculture/blockstates/prosperity_gemstone_block.json",
    "assets/mysticalagriculture/models/block/prosperity_ore.json",
    "assets/mysticalagriculture/models/block/deepslate_prosperity_ore.json",
    "assets/mysticalagriculture/models/block/prosperity_block.json",
    "assets/mysticalagriculture/models/block/prosperity_ingot_block.json",
    "assets/mysticalagriculture/models/block/prosperity_gemstone_block.json",
    "assets/mysticalagriculture/models/item/prosperity_ore.json",
    "assets/mysticalagriculture/models/item/deepslate_prosperity_ore.json",
    "assets/mysticalagriculture/models/item/prosperity_block.json",
    "assets/mysticalagriculture/models/item/prosperity_ingot_block.json",
    "assets/mysticalagriculture/models/item/prosperity_gemstone_block.json",
    "assets/mysticalagriculture/models/item/prosperity_shard.json",
    "assets/mysticalagriculture/models/item/prosperity_nugget.json",
    "assets/mysticalagriculture/textures/block/prosperity_ore.png",
    "assets/mysticalagriculture/textures/block/prosperity_block.png",
    "assets/mysticalagriculture/textures/block/prosperity_ingot_block.png",
    "assets/mysticalagriculture/textures/block/prosperity_gemstone_block.png",
    "assets/mysticalagriculture/textures/item/prosperity_shard.png",
    "assets/mysticalagriculture/textures/item/prosperity_nugget.png",
    # Inferium ore pair (slice 43): both ores' blockstates, block models (the
    # inferium_ore texture overlaid on stone/deepslate) and item models; the
    # single inferium_ore texture is shared by both ores.
    "assets/mysticalagriculture/blockstates/inferium_ore.json",
    "assets/mysticalagriculture/blockstates/deepslate_inferium_ore.json",
    "assets/mysticalagriculture/models/block/inferium_ore.json",
    "assets/mysticalagriculture/models/block/deepslate_inferium_ore.json",
    "assets/mysticalagriculture/models/item/inferium_ore.json",
    "assets/mysticalagriculture/models/item/deepslate_inferium_ore.json",
    "assets/mysticalagriculture/textures/block/inferium_ore.png",
    # Inferium material chain (slice 44): the three storage blocks
    # (cube_all), their block item models, and the gemstone/nugget item
    # models+textures. The inferium_ingot model/texture is carried above
    # (its item predates this slice).
    "assets/mysticalagriculture/blockstates/inferium_block.json",
    "assets/mysticalagriculture/blockstates/inferium_ingot_block.json",
    "assets/mysticalagriculture/blockstates/inferium_gemstone_block.json",
    "assets/mysticalagriculture/models/block/inferium_block.json",
    "assets/mysticalagriculture/models/block/inferium_ingot_block.json",
    "assets/mysticalagriculture/models/block/inferium_gemstone_block.json",
    "assets/mysticalagriculture/models/item/inferium_block.json",
    "assets/mysticalagriculture/models/item/inferium_ingot_block.json",
    "assets/mysticalagriculture/models/item/inferium_gemstone_block.json",
    "assets/mysticalagriculture/models/item/inferium_gemstone.json",
    "assets/mysticalagriculture/models/item/inferium_nugget.json",
    "assets/mysticalagriculture/textures/block/inferium_block.png",
    "assets/mysticalagriculture/textures/block/inferium_ingot_block.png",
    "assets/mysticalagriculture/textures/block/inferium_gemstone_block.png",
    "assets/mysticalagriculture/textures/item/inferium_gemstone.png",
    "assets/mysticalagriculture/textures/item/inferium_nugget.png",
    # Growth accelerator (slice 45): the jar's blockstate, its cube_all block
    # model, the item model and the one texture. The `_static` model siblings are
    # referenced by no blockstate, item model or class, so they are not carried.
    "assets/mysticalagriculture/blockstates/inferium_growth_accelerator.json",
    "assets/mysticalagriculture/models/block/inferium_growth_accelerator.json",
    "assets/mysticalagriculture/models/item/inferium_growth_accelerator.json",
    "assets/mysticalagriculture/textures/block/inferium_growth_accelerator.png",
    # Prudentium accelerator (slice 46): the same four asset shapes at tier 2, plus
    # the prudentium gemstone item (its model and texture) its recipe centre reads.
    "assets/mysticalagriculture/blockstates/prudentium_growth_accelerator.json",
    "assets/mysticalagriculture/models/block/prudentium_growth_accelerator.json",
    "assets/mysticalagriculture/models/item/prudentium_growth_accelerator.json",
    "assets/mysticalagriculture/textures/block/prudentium_growth_accelerator.png",
    "assets/mysticalagriculture/models/item/prudentium_gemstone.json",
    "assets/mysticalagriculture/textures/item/prudentium_gemstone.png",
    # Tertium accelerator (slice 47): the same four asset shapes at tier 3, plus
    # the tertium gemstone item (its model and texture) its recipe centre reads.
    "assets/mysticalagriculture/blockstates/tertium_growth_accelerator.json",
    "assets/mysticalagriculture/models/block/tertium_growth_accelerator.json",
    "assets/mysticalagriculture/models/item/tertium_growth_accelerator.json",
    "assets/mysticalagriculture/textures/block/tertium_growth_accelerator.png",
    "assets/mysticalagriculture/models/item/tertium_gemstone.json",
    "assets/mysticalagriculture/textures/item/tertium_gemstone.png",
    # Imperium accelerator (slice 48): the same four asset shapes at tier 4, plus
    # the imperium gemstone item (its model and texture) its recipe centre reads.
    "assets/mysticalagriculture/blockstates/imperium_growth_accelerator.json",
    "assets/mysticalagriculture/models/block/imperium_growth_accelerator.json",
    "assets/mysticalagriculture/models/item/imperium_growth_accelerator.json",
    "assets/mysticalagriculture/textures/block/imperium_growth_accelerator.png",
    "assets/mysticalagriculture/models/item/imperium_gemstone.json",
    "assets/mysticalagriculture/textures/item/imperium_gemstone.png",
    # Supremium accelerator (slice 49): the same four asset shapes at tier 5, plus
    # the supremium gemstone item (its model and texture) its recipe centre reads.
    "assets/mysticalagriculture/blockstates/supremium_growth_accelerator.json",
    "assets/mysticalagriculture/models/block/supremium_growth_accelerator.json",
    "assets/mysticalagriculture/models/item/supremium_growth_accelerator.json",
    "assets/mysticalagriculture/textures/block/supremium_growth_accelerator.png",
    "assets/mysticalagriculture/models/item/supremium_gemstone.json",
    "assets/mysticalagriculture/textures/item/supremium_gemstone.png",
]

ITEMS = ["inferium_seeds", "inferium_essence", "inferium_ingot", "prosperity_ingot", "prudentium_essence", "tertium_essence", "imperium_essence", "supremium_essence", "stone_seeds", "stone_essence", "prosperity_seed_base", "dirt_seeds", "dirt_essence", "wood_seeds", "wood_essence", "ice_seeds", "ice_essence", "deepslate_seeds", "deepslate_essence", "coal_seeds", "coal_essence", "amethyst_seeds", "amethyst_essence", "copper_seeds", "copper_essence", "iron_seeds", "iron_essence", "obsidian_seeds", "obsidian_essence", "nether_quartz_seeds", "nether_quartz_essence", "glowstone_seeds", "glowstone_essence", "redstone_seeds", "redstone_essence", "sculk_seeds", "sculk_essence", "gold_seeds", "gold_essence", "lapis_lazuli_seeds", "lapis_lazuli_essence", "diamond_seeds", "diamond_essence", "emerald_seeds", "emerald_essence", "netherite_seeds", "netherite_essence", "prismarine_seeds", "prismarine_essence", "prismarine_agglomeratio", "nature_seeds", "nature_essence", "nature_agglomeratio", "dye_seeds", "dye_essence", "dye_agglomeratio", "nether_seeds", "nether_essence", "nether_agglomeratio", "coral_seeds", "coral_essence", "coral_agglomeratio", "honey_seeds", "honey_essence", "honey_agglomeratio", "end_seeds", "end_essence", "end_agglomeratio", "experience_seeds", "experience_essence", "experience_capsule", "experience_droplet", "soulium_ingot", "soul_glass", "air_seeds", "air_essence", "air_agglomeratio", "earth_seeds", "earth_essence", "earth_agglomeratio", "water_seeds", "water_essence", "water_agglomeratio", "fire_seeds", "fire_essence", "fire_agglomeratio", "soulium_seeds", "soulium_essence", "soulium_dust", "prosperity_gemstone", "soulium_gemstone", "soulium_nugget", "prosperity_shard", "prosperity_nugget", "inferium_gemstone", "inferium_nugget", "prudentium_gemstone", "tertium_gemstone", "imperium_gemstone", "supremium_gemstone"]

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
    # The dye crop's material (ModCrops.java:36): a plain item, itself crafted
    # from the four dyes (recipe below).
    "dye_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:dye_crop",
    },
    "dye_essence": {"template": "minecraft:iron_nugget"},
    "dye_agglomeratio": {"template": "minecraft:iron_nugget"},
    # The nether crop's material (ModCrops.java:37): a plain item, itself
    # crafted from netherrack, soul sand, nether bricks and nether wart.
    "nether_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:nether_crop",
    },
    "nether_essence": {"template": "minecraft:iron_nugget"},
    "nether_agglomeratio": {"template": "minecraft:iron_nugget"},
    # The coral crop's material (ModCrops.java:39): a plain item, itself
    # crafted from the four coral blocks (recipe below).
    "coral_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:coral_crop",
    },
    "coral_essence": {"template": "minecraft:iron_nugget"},
    "coral_agglomeratio": {"template": "minecraft:iron_nugget"},
    # The honey crop's material (ModCrops.java:40): a plain item, itself
    # crafted from honey bottles and honeycomb (recipe below).
    "honey_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:honey_crop",
    },
    "honey_essence": {"template": "minecraft:iron_nugget"},
    "honey_agglomeratio": {"template": "minecraft:iron_nugget"},
    # The end crop's material (ModCrops.java:69): a plain item, itself
    # crafted from end stone, chorus fruit and purpur block (recipe below).
    "end_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:end_crop",
    },
    "end_essence": {"template": "minecraft:iron_nugget"},
    "end_agglomeratio": {"template": "minecraft:iron_nugget"},
    # The experience crop's material (ModCrops.java:70): the capsule carries the
    # mod's own XP component (ModDataComponentTypes.EXPERIENCE_CAPSULE, an int
    # defaulting to 0; ExperienceCapsuleUtils.MAX_XP_POINTS is 1200) and holds one
    # per slot (ExperienceCapsuleItem: stacksTo(1)). The three ingredients of its
    # craft are ordinary items; soulium ingot and soul glass have no acquisition
    # path in this slice (their own recipes are gaps).
    "experience_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:experience_crop",
    },
    "experience_essence": {"template": "minecraft:iron_nugget"},
    "experience_capsule": {
        "template": "minecraft:glass_bottle",
        "max_stack_size": 1,
        "components": {"mysticalagriculture:experience_capsule": 0},
    },
    "experience_droplet": {"template": "minecraft:iron_nugget"},
    "soulium_ingot": {"template": "minecraft:iron_ingot"},
    "soul_glass": {"template": "minecraft:glass"},
    # The air crop's family (slice 36): the first ELEMENTAL crop. Its material
    # (ModCrops.java:12) is the mod's own plain air_agglomeratio item, itself a
    # 2x2 craft of glass bottle, gravel, dirt and clay ball.
    "air_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:air_crop",
    },
    "air_essence": {"template": "minecraft:iron_nugget"},
    "air_agglomeratio": {"template": "minecraft:iron_nugget"},
    # The earth crop's family (slice 37): the second ELEMENTAL crop. Its
    # material (ModCrops.java:13) is the mod's own plain earth_agglomeratio
    # item, itself a 2x2 craft of short grass, gravel, dirt and clay ball.
    "earth_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:earth_crop",
    },
    "earth_essence": {"template": "minecraft:iron_nugget"},
    "earth_agglomeratio": {"template": "minecraft:iron_nugget"},
    # The water crop's family (slice 38): the third ELEMENTAL crop. Its
    # material (ModCrops.java:14) is the mod's own plain water_agglomeratio
    # item, itself a 2x2 craft of water bucket, gravel, dirt and clay ball.
    "water_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:water_crop",
    },
    "water_essence": {"template": "minecraft:iron_nugget"},
    "water_agglomeratio": {"template": "minecraft:iron_nugget"},
    # The fire crop's family (slice 39): the fourth and last ELEMENTAL crop.
    # Its material (ModCrops.java:15) is the mod's own plain
    # fire_agglomeratio item, itself a 2x2 craft of lava bucket, gravel, dirt
    # and clay ball.
    "fire_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:fire_crop",
    },
    "fire_essence": {"template": "minecraft:iron_nugget"},
    "fire_agglomeratio": {"template": "minecraft:iron_nugget"},
    # The soulium crop's family (slice 40): the MYSTICAL AGRICULTURE block's
    # own crop. Its material (ModCrops.java:110) is the mod's own
    # soulium_dust item, which the soulium-essence ring crafts (8 essence ->
    # 4 dust); the harvest item is soulium_essence.
    "soulium_seeds": {
        "template": "minecraft:stick",
        "block": "mysticalagriculture:soulium_crop",
    },
    "soulium_essence": {"template": "minecraft:iron_nugget"},
    "soulium_dust": {"template": "minecraft:iron_nugget"},
    # The soulium material chain (slice 41). prosperity_gemstone is carried
    # as the gemstone craft's other ingredient, read from the jar as an
    # ordinary item; the prosperity material family (slice 42) gives it and
    # prosperity_ingot their own ore chain.
    "prosperity_gemstone": {"template": "minecraft:diamond"},
    "soulium_gemstone": {"template": "minecraft:diamond"},
    "soulium_nugget": {"template": "minecraft:iron_nugget"},
    # The prosperity material chain (slice 42): the shard is the ores' drop
    # and the nugget the ingot's 9:1 unit, both plain items.
    "prosperity_shard": {"template": "minecraft:amethyst_shard"},
    "prosperity_nugget": {"template": "minecraft:iron_nugget"},
    # The inferium material chain (slice 44): the gemstone the gemstone
    # block's 3x3 stores and the nugget the ingot's recraft unit uses.
    "inferium_gemstone": {"template": "minecraft:diamond"},
    "prudentium_gemstone": {"template": "minecraft:diamond"},
    "tertium_gemstone": {"template": "minecraft:diamond"},
    "imperium_gemstone": {"template": "minecraft:diamond"},
    "supremium_gemstone": {"template": "minecraft:diamond"},
    "inferium_nugget": {"template": "minecraft:iron_nugget"},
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
    "block.mysticalagriculture.dye_crop": "Dye Crop",
    "item.mysticalagriculture.dye_seeds": "Dye Seeds",
    "item.mysticalagriculture.dye_essence": "Dye Essence",
    "item.mysticalagriculture.dye_agglomeratio": "Dye Agglomeratio",
    "block.mysticalagriculture.nether_crop": "Nether Crop",
    "item.mysticalagriculture.nether_seeds": "Nether Seeds",
    "item.mysticalagriculture.nether_essence": "Nether Essence",
    "item.mysticalagriculture.nether_agglomeratio": "Nether Agglomeratio",
    "block.mysticalagriculture.coral_crop": "Coral Crop",
    "item.mysticalagriculture.coral_seeds": "Coral Seeds",
    "item.mysticalagriculture.coral_essence": "Coral Essence",
    "item.mysticalagriculture.coral_agglomeratio": "Coral Agglomeratio",
    "block.mysticalagriculture.honey_crop": "Honey Crop",
    "item.mysticalagriculture.honey_seeds": "Honey Seeds",
    "item.mysticalagriculture.honey_essence": "Honey Essence",
    "item.mysticalagriculture.honey_agglomeratio": "Honey Agglomeratio",
    "block.mysticalagriculture.end_crop": "End Crop",
    "item.mysticalagriculture.end_seeds": "End Seeds",
    "item.mysticalagriculture.end_essence": "End Essence",
    "item.mysticalagriculture.end_agglomeratio": "End Agglomeratio",
    "block.mysticalagriculture.experience_crop": "Experience Crop",
    "item.mysticalagriculture.experience_seeds": "Experience Seeds",
    "item.mysticalagriculture.experience_essence": "Experience Essence",
    "item.mysticalagriculture.experience_capsule": "Experience Capsule",
    "item.mysticalagriculture.experience_droplet": "Experience Droplet",
    "item.mysticalagriculture.soulium_ingot": "Soulium Ingot",
    "item.mysticalagriculture.soul_glass": "Soul Glass",
    "block.mysticalagriculture.air_crop": "Air Crop",
    "item.mysticalagriculture.air_seeds": "Air Seeds",
    "item.mysticalagriculture.air_essence": "Air Essence",
    "item.mysticalagriculture.air_agglomeratio": "Air Agglomeratio",
    "block.mysticalagriculture.earth_crop": "Earth Crop",
    "item.mysticalagriculture.earth_seeds": "Earth Seeds",
    "item.mysticalagriculture.earth_essence": "Earth Essence",
    "item.mysticalagriculture.earth_agglomeratio": "Earth Agglomeratio",
    "block.mysticalagriculture.water_crop": "Water Crop",
    "item.mysticalagriculture.water_seeds": "Water Seeds",
    "item.mysticalagriculture.water_essence": "Water Essence",
    "item.mysticalagriculture.water_agglomeratio": "Water Agglomeratio",
    "block.mysticalagriculture.fire_crop": "Fire Crop",
    "item.mysticalagriculture.fire_seeds": "Fire Seeds",
    "item.mysticalagriculture.fire_essence": "Fire Essence",
    "item.mysticalagriculture.fire_agglomeratio": "Fire Agglomeratio",
    "block.mysticalagriculture.soulium_crop": "Soulium Crop",
    "item.mysticalagriculture.soulium_seeds": "Soulium Seeds",
    "item.mysticalagriculture.soulium_essence": "Soulium Essence",
    "item.mysticalagriculture.soulium_dust": "Soulium Dust",
    "block.mysticalagriculture.soulium_ore": "Soulium Ore",
    "block.mysticalagriculture.soulium_block": "Soulium Block",
    "block.mysticalagriculture.soulium_ingot_block": "Soulium Ingot Block",
    "block.mysticalagriculture.soulium_gemstone_block": "Soulium Gemstone Block",
    "item.mysticalagriculture.prosperity_gemstone": "Prosperity Gemstone",
    "item.mysticalagriculture.soulium_gemstone": "Soulium Gemstone",
    "item.mysticalagriculture.soulium_nugget": "Soulium Nugget",
    "block.mysticalagriculture.prosperity_ore": "Prosperity Ore",
    "block.mysticalagriculture.deepslate_prosperity_ore": "Deepslate Prosperity Ore",
    "block.mysticalagriculture.prosperity_block": "Prosperity Block",
    "block.mysticalagriculture.prosperity_ingot_block": "Prosperity Ingot Block",
    "block.mysticalagriculture.prosperity_gemstone_block": "Prosperity Gemstone Block",
    "item.mysticalagriculture.prosperity_shard": "Prosperity Shard",
    "item.mysticalagriculture.prosperity_nugget": "Prosperity Nugget",
    "block.mysticalagriculture.inferium_ore": "Inferium Ore",
    "block.mysticalagriculture.deepslate_inferium_ore": "Deepslate Inferium Ore",
    "block.mysticalagriculture.inferium_block": "Inferium Block",
    "block.mysticalagriculture.inferium_ingot_block": "Inferium Ingot Block",
    "block.mysticalagriculture.inferium_gemstone_block": "Inferium Gemstone Block",
    "item.mysticalagriculture.inferium_gemstone": "Inferium Gemstone",
    "item.mysticalagriculture.inferium_nugget": "Inferium Nugget",
    "block.mysticalagriculture.inferium_growth_accelerator": "Inferium Growth Accelerator",
    "block.mysticalagriculture.prudentium_growth_accelerator": "Prudentium Growth Accelerator",
    "item.mysticalagriculture.prudentium_gemstone": "Prudentium Gemstone",
    "block.mysticalagriculture.tertium_growth_accelerator": "Tertium Growth Accelerator",
    "item.mysticalagriculture.tertium_gemstone": "Tertium Gemstone",
    "block.mysticalagriculture.imperium_growth_accelerator": "Imperium Growth Accelerator",
    "item.mysticalagriculture.imperium_gemstone": "Imperium Gemstone",
    "block.mysticalagriculture.supremium_growth_accelerator": "Supremium Growth Accelerator",
    "item.mysticalagriculture.supremium_gemstone": "Supremium Gemstone",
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

# The jar's dye_agglomeratio craft (data/.../recipe/dye_agglomeratio.json):
# cyan, orange, pink and lime dyes in the 2x2 CO/PL. The jar reads them through
# the `c:dyes/<colour>` tags; 26.3 ships no `c` tags, so each is declared below
# with its vanilla member (the gold-ingot pattern).
DYE_AGGLOMERATIO_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["CO", "PL"],
    "key": {
        "C": "#c:dyes/cyan",
        "O": "#c:dyes/orange",
        "P": "#c:dyes/pink",
        "L": "#c:dyes/lime",
    },
    "result": {"id": f"{MOD}:dye_agglomeratio", "count": 1},
}

DYE_TAGS = {
    "cyan": {"values": ["minecraft:cyan_dye"]},
    "orange": {"values": ["minecraft:orange_dye"]},
    "pink": {"values": ["minecraft:pink_dye"]},
    "lime": {"values": ["minecraft:lime_dye"]},
}

# The jar's dye seed-crafting recipe (data/.../recipe/seed/crafting/dye.json,
# pattern MEM/ESE/MEM). Its material is the mod's OWN item
# mysticalagriculture:dye_agglomeratio (ModCrops.java:36), and the crop is
# tier TWO, so CropComponentIngredient:70 resolves E to prudentium essence
# (ModCorePlugin.java:42). S = prosperity_seed_base (:71).
DYE_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": f"{MOD}:dye_agglomeratio",
        "E": f"{MOD}:prudentium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:dye_seeds", "count": 1},
}

# The jar's dye-essence conversions (data/.../recipe/essence/minecraft/
# <colour>_dye.json): three essence in each colour's own pattern -> six dyes.
# The neoforge: conditions are config gates, not carried.
DYE_ESSENCE_RECIPES = {
    "black_dye": ["   ", "EE ", "  E"],
    "blue_dye": ["   ", " E ", "E E"],
    "brown_dye": ["  E", " E ", "  E"],
    "cyan_dye": ["E E", " E ", "   "],
    "gray_dye": ["  E", " E ", "E  "],
    "green_dye": ["  E", "EE ", "   "],
    "light_blue_dye": ["EE ", "   ", "  E"],
    "light_gray_dye": [" E ", " E ", "  E"],
    "lime_dye": ["  E", "  E", "E  "],
    "magenta_dye": [" E ", "  E", "E  "],
    "orange_dye": ["  E", "   ", "EE "],
    "pink_dye": ["E  ", "   ", "E E"],
    "purple_dye": ["   ", "  E", "E E"],
    "red_dye": ["  E", " E ", " E "],
    "white_dye": ["EEE", "   ", "   "],
    "yellow_dye": ["  E", "E  ", " E "],
}

DYE_CROP_LOOT = crop_loot("dye_crop", "dye_essence", "dye_seeds")

# The jar's nether_agglomeratio craft (data/.../recipe/nether_agglomeratio.json):
# netherrack, soul sand, nether bricks and nether wart in the 2x2 NS/BW.
NETHER_AGGLOMERATIO_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["NS", "BW"],
    "key": {
        "N": "minecraft:netherrack",
        "S": "minecraft:soul_sand",
        "B": "minecraft:nether_bricks",
        "W": "minecraft:nether_wart",
    },
    "result": {"id": f"{MOD}:nether_agglomeratio", "count": 1},
}

# The jar's nether seed-crafting recipe (data/.../recipe/seed/crafting/nether.json,
# pattern MEM/ESE/MEM). Its material is the mod's OWN item
# mysticalagriculture:nether_agglomeratio (ModCrops.java:37), and the crop is
# tier TWO, so CropComponentIngredient:70 resolves E to prudentium essence
# (ModCorePlugin.java:42). S = prosperity_seed_base (:71).
NETHER_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": f"{MOD}:nether_agglomeratio",
        "E": f"{MOD}:prudentium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:nether_seeds", "count": 1},
}

# The jar's nether-essence conversions (data/.../recipe/essence/minecraft/
# {nether_bricks,netherrack}.json): the 4-essence ring -> 8 nether bricks and
# the 8-essence ring -> 24 netherrack. The neoforge: conditions are config
# gates, not carried.
NETHER_ESSENCE_RECIPES = {
    "nether_bricks": ([" E ", "E E", " E "], 8),
    "netherrack": (["EEE", "E E", "EEE"], 24),
}

# The cross-essence conversion (data/.../recipe/essence/minecraft/nether_wart.json):
# E N E in the top row = 2 nether essence + 1 nature essence -> 8 nether wart.
# Nature essence is carried since slice 29.
NETHER_WART_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["ENE", "   ", "   "],
    "key": {
        "E": f"{MOD}:nether_essence",
        "N": f"{MOD}:nature_essence",
    },
    "result": {"id": "minecraft:nether_wart", "count": 8},
}

NETHER_CROP_LOOT = crop_loot("nether_crop", "nether_essence", "nether_seeds")

# The jar's coral_agglomeratio craft (data/.../recipe/coral_agglomeratio.json):
# brain and tube coral blocks in the top row, fire and horn in the bottom
# (2x2 CO/PL).
CORAL_AGGLOMERATIO_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["CO", "PL"],
    "key": {
        "C": "minecraft:brain_coral_block",
        "O": "minecraft:tube_coral_block",
        "P": "minecraft:fire_coral_block",
        "L": "minecraft:horn_coral_block",
    },
    "result": {"id": f"{MOD}:coral_agglomeratio", "count": 1},
}

# The jar's coral seed-crafting recipe (data/.../recipe/seed/crafting/coral.json,
# pattern MEM/ESE/MEM). Its material is the mod's OWN item
# mysticalagriculture:coral_agglomeratio (ModCrops.java:39), and the crop is
# tier TWO, so CropComponentIngredient:70 resolves E to prudentium essence
# (ModCorePlugin.java:42). S = prosperity_seed_base (:71).
CORAL_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": f"{MOD}:coral_agglomeratio",
        "E": f"{MOD}:prudentium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:coral_seeds", "count": 1},
}

# The jar's fifteen coral-essence conversions (data/.../recipe/essence/minecraft/
# <coral>[_block|_fan].json): five coral colours, each with the coral (8), its
# block (12) and its fan (6), the centre being that colour's c:dyes tag. The
# neoforge: conditions are config gates, not carried.
CORAL_ESSENCE_RECIPES = {
    "brain_coral": ("pink", [" E ", "EDE", " E "], 8),
    "brain_coral_block": ("pink", ["EEE", "EDE", "EEE"], 12),
    "brain_coral_fan": ("pink", ["E E", " D ", "E E"], 6),
    "bubble_coral": ("magenta", [" E ", "EDE", " E "], 8),
    "bubble_coral_block": ("magenta", ["EEE", "EDE", "EEE"], 12),
    "bubble_coral_fan": ("magenta", ["E E", " D ", "E E"], 6),
    "fire_coral": ("red", [" E ", "EDE", " E "], 8),
    "fire_coral_block": ("red", ["EEE", "EDE", "EEE"], 12),
    "fire_coral_fan": ("red", ["E E", " D ", "E E"], 6),
    "horn_coral": ("yellow", [" E ", "EDE", " E "], 8),
    "horn_coral_block": ("yellow", ["EEE", "EDE", "EEE"], 12),
    "horn_coral_fan": ("yellow", ["E E", " D ", "E E"], 6),
    "tube_coral": ("blue", [" E ", "EDE", " E "], 8),
    "tube_coral_block": ("blue", ["EEE", "EDE", "EEE"], 12),
    "tube_coral_fan": ("blue", ["E E", " D ", "E E"], 6),
}

# The c:dyes tags the coral conversions read that the dye slice does not
# already declare (it ships cyan/orange/pink/lime).
CORAL_DYE_TAGS = {
    "blue": "minecraft:blue_dye",
    "magenta": "minecraft:magenta_dye",
    "red": "minecraft:red_dye",
    "yellow": "minecraft:yellow_dye",
}

CORAL_CROP_LOOT = crop_loot("coral_crop", "coral_essence", "coral_seeds")

# The jar's honey_agglomeratio craft (data/.../recipe/honey_agglomeratio.json):
# honey bottle and honeycomb in the 2x2 BC/CB.
HONEY_AGGLOMERATIO_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["BC", "CB"],
    "key": {
        "B": "minecraft:honey_bottle",
        "C": "minecraft:honeycomb",
    },
    "result": {"id": f"{MOD}:honey_agglomeratio", "count": 1},
}

# The jar's honey seed-crafting recipe (data/.../recipe/seed/crafting/honey.json,
# pattern MEM/ESE/MEM). Its material is the mod's OWN item
# mysticalagriculture:honey_agglomeratio (ModCrops.java:40), and the crop is
# tier TWO, so CropComponentIngredient:70 resolves E to prudentium essence
# (ModCorePlugin.java:42). S = prosperity_seed_base (:71).
HONEY_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": f"{MOD}:honey_agglomeratio",
        "E": f"{MOD}:prudentium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:honey_seeds", "count": 1},
}

# The jar's honeycomb conversion (data/.../recipe/essence/minecraft/
# honeycomb.json): the top row of honey essence -> 6 honeycomb.
HONEYCOMB_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "   ", "   "],
    "key": {"E": f"{MOD}:honey_essence"},
    "result": {"id": "minecraft:honeycomb", "count": 6},
}

# The jar's honey-bottle conversion (data/.../recipe/essence/minecraft/
# honey_bottle.json): shapeless glass bottle + one honey essence.
HONEY_BOTTLE_RECIPE = {
    "type": "minecraft:crafting_shapeless",
    "ingredients": ["minecraft:glass_bottle", f"{MOD}:honey_essence"],
    "result": {"id": "minecraft:honey_bottle", "count": 1},
}

HONEY_CROP_LOOT = crop_loot("honey_crop", "honey_essence", "honey_seeds")

# The jar's end_agglomeratio craft (data/.../recipe/end_agglomeratio.json):
# end stone, chorus fruit and purpur block in the 2x2 SC/PS (end stone twice).
END_AGGLOMERATIO_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["SC", "PS"],
    "key": {
        "S": "minecraft:end_stone",
        "C": "minecraft:chorus_fruit",
        "P": "minecraft:purpur_block",
    },
    "result": {"id": f"{MOD}:end_agglomeratio", "count": 1},
}

# The jar's end seed-crafting recipe (data/.../recipe/seed/crafting/end.json,
# pattern MEM/ESE/MEM). Its material is the mod's OWN item
# mysticalagriculture:end_agglomeratio (ModCrops.java:69), and the crop is
# tier FOUR, so CropComponentIngredient:70 resolves E to imperium essence
# (ModCorePlugin.java:44). S = prosperity_seed_base (:71).
END_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": f"{MOD}:end_agglomeratio",
        "E": f"{MOD}:imperium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:end_seeds", "count": 1},
}

# The jar's end-stone conversion (data/.../recipe/essence/minecraft/
# end_stone.json): the eight-essence ring -> 24 end stone.
END_STONE_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "E E", "EEE"],
    "key": {"E": f"{MOD}:end_essence"},
    "result": {"id": "minecraft:end_stone", "count": 24},
}

END_CROP_LOOT = crop_loot("end_crop", "end_essence", "end_seeds")

# The jar's experience_capsule craft (data/.../recipe/experience_capsule.json):
# soulium ingots top and bottom, soul glass left and right of the middle row.
EXPERIENCE_CAPSULE_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": [" S ", "G G", " S "],
    "key": {"S": f"{MOD}:soulium_ingot", "G": f"{MOD}:soul_glass"},
    "result": {"id": f"{MOD}:experience_capsule", "count": 1},
}

# The jar's experience-droplet conversion (data/.../recipe/essence/minecraft/
# experience_droplet.json): the eight-essence ring -> 8 droplets.
EXPERIENCE_DROPLET_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "E E", "EEE"],
    "key": {"E": f"{MOD}:experience_essence"},
    "result": {"id": f"{MOD}:experience_droplet", "count": 8},
}

# The jar's experience_bottle recipe (data/.../recipe/experience_bottle.json):
# a glass bottle plus one droplet.
EXPERIENCE_BOTTLE_RECIPE = {
    "type": "minecraft:crafting_shapeless",
    "ingredients": [
        "minecraft:glass_bottle",
        f"{MOD}:experience_droplet",
    ],
    "result": {"id": "minecraft:experience_bottle", "count": 1},
}

# The jar's experience seed-crafting recipe (data/.../recipe/seed/crafting/
# experience.json, MEM/ESE/MEM). The material is the experience capsule
# carrying MAX_XP_POINTS: ModCrops.java:70 wraps LazyIngredient.item(...,
# ExperienceCapsuleUtils.makeComponentMap(MAX_XP_POINTS)) in a
# DataComponentIngredient, so the empty capsule is refused. At this pin a
# `neoforge:components` patch cannot express that: JSON numbers become the
# smallest NBT width (1200 is a Short) while a stack's own component is an Int,
# and the equality is raw. The material is therefore this mod's own ingredient
# kind, read by value (src/support.rs `on_ingredient_test`), the closest
# supported API with the difference stated in the notes. E is imperium essence
# (tier FOUR, ModCorePlugin.java:44) and S prosperity_seed_base (:71).
EXPERIENCE_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": {
            "type": f"{MOD}:experience_capsule",
            "xp": 1200,
        },
        "E": f"{MOD}:imperium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:experience_seeds", "count": 1},
}

EXPERIENCE_CROP_LOOT = crop_loot("experience_crop", "experience_essence", "experience_seeds")

# The jar's air_agglomeratio craft (data/.../recipe/air_agglomeratio.json):
# a 2x2 of glass bottle, gravel / dirt, clay ball.
AIR_AGGLOMERATIO_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["IG", "DC"],
    "key": {
        "I": "minecraft:glass_bottle",
        "G": "minecraft:gravel",
        "D": "minecraft:dirt",
        "C": "minecraft:clay_ball",
    },
    "result": {"id": f"{MOD}:air_agglomeratio", "count": 1},
}

# The jar's air seed-crafting recipe (data/.../recipe/seed/crafting/air.json,
# MEM/ESE/MEM). The crop is ELEMENTAL: CropTier.ELEMENTAL has value 1 and
# ModCorePlugin.java:40-41 points its essence and farmland at inferium's, so
# CropComponentIngredient:70 resolves E to INFERIUM essence (not a new tier
# item), M is the crop's material (air_agglomeratio, ModCrops.java:12) and S is
# the RESOURCE crafting seed (prosperity_seed_base, ModCorePlugin.java:47).
AIR_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": f"{MOD}:air_agglomeratio",
        "E": f"{MOD}:inferium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:air_seeds", "count": 1},
}

# The jar ships no air_crop loot table (the drops are code), so the
# plain-farmland fallback is generated; the native hook is authoritative.
# The jar also ships no air-essence conversion: air_essence is only an
# awakening-altar input (a machine this package does not port).
AIR_CROP_LOOT = crop_loot("air_crop", "air_essence", "air_seeds")

# The jar's earth_agglomeratio craft (data/.../recipe/earth_agglomeratio.json):
# a 2x2 of short grass, gravel / dirt, clay ball.
EARTH_AGGLOMERATIO_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["IG", "DC"],
    "key": {
        "I": "minecraft:short_grass",
        "G": "minecraft:gravel",
        "D": "minecraft:dirt",
        "C": "minecraft:clay_ball",
    },
    "result": {"id": f"{MOD}:earth_agglomeratio", "count": 1},
}

# The jar's earth seed-crafting recipe (data/.../recipe/seed/crafting/earth.json,
# MEM/ESE/MEM). The crop is ELEMENTAL: CropTier.ELEMENTAL has value 1 and
# ModCorePlugin.java:40-41 points its essence and farmland at inferium's, so
# CropComponentIngredient:70 resolves E to INFERIUM essence (not a new tier
# item), M is the crop's material (earth_agglomeratio, ModCrops.java:13) and S is
# the RESOURCE crafting seed (prosperity_seed_base, ModCorePlugin.java:47).
EARTH_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": f"{MOD}:earth_agglomeratio",
        "E": f"{MOD}:inferium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:earth_seeds", "count": 1},
}

# The jar ships no earth_crop loot table (the drops are code), so the
# plain-farmland fallback is generated; the native hook is authoritative.
# The jar also ships no earth-essence conversion: earth_essence is only an
# awakening-altar input (a machine this package does not port).
EARTH_CROP_LOOT = crop_loot("earth_crop", "earth_essence", "earth_seeds")

# The jar's water_agglomeratio craft (data/.../recipe/water_agglomeratio.json):
# a 2x2 of water bucket, gravel / dirt, clay ball.
WATER_AGGLOMERATIO_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["IG", "DC"],
    "key": {
        "I": "minecraft:water_bucket",
        "G": "minecraft:gravel",
        "D": "minecraft:dirt",
        "C": "minecraft:clay_ball",
    },
    "result": {"id": f"{MOD}:water_agglomeratio", "count": 1},
}

# The jar's water seed-crafting recipe (data/.../recipe/seed/crafting/water.json,
# MEM/ESE/MEM). The crop is ELEMENTAL: CropTier.ELEMENTAL has value 1 and
# ModCorePlugin.java:40-41 points its essence and farmland at inferium's, so
# CropComponentIngredient:70 resolves E to INFERIUM essence (not a new tier
# item), M is the crop's material (water_agglomeratio, ModCrops.java:14) and S
# is the RESOURCE crafting seed (prosperity_seed_base, ModCorePlugin.java:47).
WATER_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": f"{MOD}:water_agglomeratio",
        "E": f"{MOD}:inferium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:water_seeds", "count": 1},
}

# The jar's water-bucket conversion (data/.../recipe/essence/minecraft/
# water_bucket.json): four water essence around one bucket -> a water bucket.
WATER_BUCKET_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": [" E ", "EBE", " E "],
    "key": {"E": f"{MOD}:water_essence", "B": "minecraft:bucket"},
    "result": {"id": "minecraft:water_bucket", "count": 1},
}

# The jar ships no water_crop loot table (the drops are code), so the
# plain-farmland fallback is generated; the native hook is authoritative.
WATER_CROP_LOOT = crop_loot("water_crop", "water_essence", "water_seeds")

# The jar's fire_agglomeratio craft (data/.../recipe/fire_agglomeratio.json):
# a 2x2 of lava bucket, gravel / dirt, clay ball.
FIRE_AGGLOMERATIO_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["IG", "DC"],
    "key": {
        "I": "minecraft:lava_bucket",
        "G": "minecraft:gravel",
        "D": "minecraft:dirt",
        "C": "minecraft:clay_ball",
    },
    "result": {"id": f"{MOD}:fire_agglomeratio", "count": 1},
}

# The jar's fire seed-crafting recipe (data/.../recipe/seed/crafting/fire.json,
# MEM/ESE/MEM). The crop is ELEMENTAL: CropTier.ELEMENTAL has value 1 and
# ModCorePlugin.java:40-41 points its essence and farmland at inferium's, so
# CropComponentIngredient:70 resolves E to INFERIUM essence (not a new tier
# item), M is the crop's material (fire_agglomeratio, ModCrops.java:15) and S
# is the RESOURCE crafting seed (prosperity_seed_base, ModCorePlugin.java:47).
FIRE_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": f"{MOD}:fire_agglomeratio",
        "E": f"{MOD}:inferium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:fire_seeds", "count": 1},
}

# The jar's six fire-essence conversions (data/.../recipe/essence/minecraft/
# <product>.json); every pattern, key and count is the jar's.
# four fire essence around one bucket -> a lava bucket.
FIRE_LAVA_BUCKET_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": [" E ", "EBE", " E "],
    "key": {"E": f"{MOD}:fire_essence", "B": "minecraft:bucket"},
    "result": {"id": "minecraft:lava_bucket", "count": 1},
}
# two fire essence + two dirt essence -> 16 sand.
FIRE_SAND_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EF ", "FE ", "   "],
    "key": {"E": f"{MOD}:fire_essence", "F": f"{MOD}:dirt_essence"},
    "result": {"id": "minecraft:sand", "count": 16},
}
# four fire essence + two dirt essence -> 16 red sand.
FIRE_RED_SAND_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": [" E ", "F F", " E "],
    "key": {"E": f"{MOD}:fire_essence", "F": f"{MOD}:dirt_essence"},
    "result": {"id": "minecraft:red_sand", "count": 16},
}
# two stone essence + two fire essence -> 8 flint.
FIRE_FLINT_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EF ", "FE ", "   "],
    "key": {"E": f"{MOD}:stone_essence", "F": f"{MOD}:fire_essence"},
    "result": {"id": "minecraft:flint", "count": 8},
}
# four stone essence + one fire essence -> 12 tuff.
FIRE_TUFF_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": [" E ", "EAE", " E "],
    "key": {"E": f"{MOD}:stone_essence", "A": f"{MOD}:fire_essence"},
    "result": {"id": "minecraft:tuff", "count": 12},
}
# eight nether essence + one fire essence -> 16 soul sand.
FIRE_SOUL_SAND_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "EFE", "EEE"],
    "key": {"E": f"{MOD}:nether_essence", "F": f"{MOD}:fire_essence"},
    "result": {"id": "minecraft:soul_sand", "count": 16},
}

# The jar ships no fire_crop loot table (the drops are code), so the
# plain-farmland fallback is generated; the native hook is authoritative.
FIRE_CROP_LOOT = crop_loot("fire_crop", "fire_essence", "fire_seeds")

# The jar's soulium seed-crafting recipe (data/.../recipe/seed/crafting/
# soulium.json, MEM/ESE/MEM). The crop is tier FOUR (ModCrops.java:110), and
# ModCorePlugin.java:44 points tier FOUR's essence and farmland at imperium's,
# so CropComponentIngredient:70 resolves E to IMPERIUM essence, M is the crop's
# material (soulium_dust) and S is the RESOURCE crafting seed
# (prosperity_seed_base, ModCorePlugin.java:47).
SOULIUM_SEEDS_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["MEM", "ESE", "MEM"],
    "key": {
        "M": f"{MOD}:soulium_dust",
        "E": f"{MOD}:imperium_essence",
        "S": f"{MOD}:prosperity_seed_base",
    },
    "result": {"id": f"{MOD}:soulium_seeds", "count": 1},
}

# The jar's soulium-essence ring (data/.../recipe/essence/mysticalagriculture/
# soulium_dust.json): the full eight-essence ring -> 4 soulium dust.
SOULIUM_DUST_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["EEE", "E E", "EEE"],
    "key": {"E": f"{MOD}:soulium_essence"},
    "result": {"id": f"{MOD}:soulium_dust", "count": 4},
}

# The jar ships no soulium_crop loot table (the drops are code), so the
# plain-farmland fallback is generated; the native hook is authoritative.
SOULIUM_CROP_LOOT = crop_loot("soulium_crop", "soulium_essence", "soulium_seeds")

# ---------------------------------------------------------------- soulium
# material family (slice 41)
# The four soulium blocks and the dust/ingot/gemstone/nugget chain, re-derived
# from the exact jar at the gate: ModBlocks.java:54/62/70/86 are
#   soulium_ore            BaseOreBlock(STONE, 3.0F, 3.0F, 3, 7)
#   soulium_block          BaseBlock(STONE, 4.0F, 6.0F, true)
#   soulium_ingot_block    BaseBlock(METAL, 5.0F, 6.0F, true)
#   soulium_gemstone_block BaseBlock(METAL, 5.0F, 6.0F, true)
# and the data files: the ore's table drops 1..3 soulium dust uniformly
# (fortune ore_drops, explosion decay) or itself with silk touch; the storage
# blocks drop themselves. Its 3..7 break experience has no content field and
# the pin's break experience is name-based over vanilla ids (a mod ore gets
# none): recorded as a gap in notes.md.
SOULIUM_ORE_BLOCK = {
    "template": "minecraft:coal_ore",
    "properties": {
        "hardness": 3.0,
        "explosion_resistance": 3.0,
        "sounds": "minecraft:stone",
        "requires_tool": True,
    },
    "item": True,
}

# name -> (sounds block, hardness) from ModBlocks.java.
SOULIUM_STORAGE_BLOCKS = {
    "soulium_block": ("minecraft:stone", 4.0),
    "soulium_ingot_block": ("minecraft:iron_block", 5.0),
    "soulium_gemstone_block": ("minecraft:iron_block", 5.0),
}


def storage_block(sounds: str, hardness: float) -> dict:
    """A full storage cube: the stone class, the jar's own numbers."""
    return {
        "template": "minecraft:stone",
        "properties": {
            "hardness": hardness,
            "explosion_resistance": 6.0,
            "sounds": sounds,
            "requires_tool": True,
        },
        "item": True,
    }


# 26.3's ore shape (data/minecraft/loot_table/blocks/lapis_ore.json): the
# silk-touch alternative is the string shortcut `minecraft:tool/can_silk_touch`,
# the dust entry carries `modifier` (not `functions`), a uniform int count and
# the jar's fortune ore_drops + explosion_decay.
SOULIUM_ORE_LOOT = {
    "type": "minecraft:block",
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
                            "name": f"{MOD}:soulium_ore",
                        },
                        {
                            "type": "minecraft:item",
                            "modifier": [
                                {
                                    "type": "minecraft:set_count",
                                    "count": {
                                        "type": "minecraft:uniform",
                                        "min": 1,
                                        "max": 3,
                                    },
                                },
                                {
                                    "type": "minecraft:apply_bonus",
                                    "enchantment": "minecraft:fortune",
                                    "formula": "minecraft:ore_drops",
                                },
                                {"type": "minecraft:explosion_decay"},
                            ],
                            "name": f"{MOD}:soulium_dust",
                        },
                    ],
                }
            ],
        }
    ],
    "random_sequence": f"{MOD}:blocks/soulium_ore",
}


def self_loot(name: str) -> dict:
    """A block that drops itself, in 26.3's shape (`condition` object)."""
    return {
        "type": "minecraft:block",
        "pools": [
            {
                "condition": {"type": "minecraft:survives_explosion"},
                "entries": [{"type": "minecraft:item", "name": f"{MOD}:{name}"}],
                "rolls": 1,
            }
        ],
        "random_sequence": f"{MOD}:blocks/{name}",
    }


def shapeless(ingredients: list[str], product: str, count: int = 1) -> dict:
    """One shapeless craft in 26.3's dialect (bare ingredient strings)."""
    return {
        "type": "minecraft:crafting_shapeless",
        "ingredients": ingredients,
        "result": {"id": f"{MOD}:{product}", "count": count},
    }


def storage_3x3(member: str, product: str) -> dict:
    """The jar's `###/###/###` storage/recraft pattern."""
    return {
        "type": "minecraft:crafting_shaped",
        "pattern": ["###", "###", "###"],
        "key": {"#": member},
        "result": {"id": f"{MOD}:{product}", "count": 1},
    }


# The jar's own recipe files (recipe/soulium_*.json), file name -> recipe.
SOULIUM_MATERIAL_RECIPES = {
    "soulium_ingot": shapeless(
        [f"{MOD}:prosperity_ingot", f"{MOD}:soulium_dust", f"{MOD}:soulium_dust"],
        "soulium_ingot",
    ),
    "soulium_gemstone": shapeless(
        [f"{MOD}:prosperity_gemstone", f"{MOD}:soulium_dust", f"{MOD}:soulium_dust"],
        "soulium_gemstone",
    ),
    "soulium_block": storage_3x3(f"{MOD}:soulium_dust", "soulium_block"),
    "soulium_block_uncraft": shapeless([f"{MOD}:soulium_block"], "soulium_dust", 9),
    "soulium_ingot_block": storage_3x3(f"{MOD}:soulium_ingot", "soulium_ingot_block"),
    "soulium_ingot_block_uncraft": shapeless(
        [f"{MOD}:soulium_ingot_block"], "soulium_ingot", 9
    ),
    "soulium_gemstone_block": storage_3x3(
        f"{MOD}:soulium_gemstone", "soulium_gemstone_block"
    ),
    "soulium_gemstone_block_uncraft": shapeless(
        [f"{MOD}:soulium_gemstone_block"], "soulium_gemstone", 9
    ),
    "soulium_ingot_recraft": storage_3x3(f"{MOD}:soulium_nugget", "soulium_ingot"),
    "soulium_ingot_uncraft": shapeless([f"{MOD}:soulium_ingot"], "soulium_nugget", 9),
}

# The jar's furnace recipe (recipe/soulium_dust_smelted.json): the ores tag
# smelts to one dust, 0.1 experience, 200 ticks.
SOULIUM_DUST_SMELTING = {
    "type": "minecraft:smelting",
    "ingredient": "#c:ores/soulium",
    "result": {"id": f"{MOD}:soulium_dust"},
    "experience": 0.1,
    "cookingtime": 200,
}

# The jar's conventional tags, member by member.
SOULIUM_TAGS = {
    "data/c/tags/block/ores/soulium.json": [f"{MOD}:soulium_ore"],
    "data/c/tags/item/ores/soulium.json": [f"{MOD}:soulium_ore"],
    "data/c/tags/block/storage_blocks/soulium_dust.json": [f"{MOD}:soulium_block"],
    "data/c/tags/item/storage_blocks/soulium_dust.json": [f"{MOD}:soulium_block"],
    "data/c/tags/block/storage_blocks/soulium_ingot.json": [f"{MOD}:soulium_ingot_block"],
    "data/c/tags/item/storage_blocks/soulium_ingot.json": [f"{MOD}:soulium_ingot_block"],
    "data/c/tags/block/storage_blocks/soulium_gemstone.json": [
        f"{MOD}:soulium_gemstone_block"
    ],
    "data/c/tags/item/storage_blocks/soulium_gemstone.json": [
        f"{MOD}:soulium_gemstone_block"
    ],
    "data/c/tags/item/gems/soulium.json": [f"{MOD}:soulium_gemstone"],
    "data/c/tags/item/ingots/soulium.json": [f"{MOD}:soulium_ingot"],
    "data/c/tags/item/nuggets/soulium.json": [f"{MOD}:soulium_nugget"],
}

# The jar's tool tags for the material families (soulium slice 41, prosperity
# slice 42, inferium ore pair slice 43): every material block is
# pickaxe-mineable; the ingot blocks need a stone pickaxe, the gemstone blocks
# an iron one and the prosperity ores an iron one (the inferium ores need a
# stone pickaxe; the soulium ore and the dust blocks need no tier, exactly the
# jar's data).
MATERIAL_TOOL_TAGS = {
    "data/minecraft/tags/block/mineable/pickaxe.json": [
        "soulium_ore",
        "soulium_block",
        "soulium_ingot_block",
        "soulium_gemstone_block",
        "prosperity_ore",
        "deepslate_prosperity_ore",
        "prosperity_block",
        "prosperity_ingot_block",
        "prosperity_gemstone_block",
        "inferium_ore",
        "deepslate_inferium_ore",
        "inferium_block",
        "inferium_ingot_block",
        "inferium_gemstone_block",
        "inferium_growth_accelerator",
        "prudentium_growth_accelerator",
        "tertium_growth_accelerator",
        "imperium_growth_accelerator",
        "supremium_growth_accelerator",
    ],
    "data/minecraft/tags/block/needs_stone_tool.json": [
        "soulium_ingot_block",
        "prosperity_ingot_block",
        "inferium_ore",
        "deepslate_inferium_ore",
        "inferium_ingot_block",
    ],
    "data/minecraft/tags/block/needs_iron_tool.json": [
        "soulium_gemstone_block",
        "prosperity_gemstone_block",
        "prosperity_ore",
        "deepslate_prosperity_ore",
        "inferium_gemstone_block",
    ],
}

# ---------------------------------------------------------------- prosperity
# material family (slice 42)
# The two ores, the three storage blocks and the shard/nugget chain, re-derived
# from the exact jar at the gate: ModBlocks.java:47/55/63/82/83 are
#   prosperity_block          BaseBlock(STONE, 4.0F, 6.0F, true)
#   prosperity_ingot_block    BaseBlock(METAL, 5.0F, 6.0F, true)
#   prosperity_gemstone_block BaseBlock(METAL, 5.0F, 6.0F, true)
#   prosperity_ore            BaseOreBlock(STONE, 3.0F, 3.0F, 2, 5)
#   deepslate_prosperity_ore  BaseOreBlock(DEEPSLATE, 4.5F, 3.0F, 2, 5)
# and the data files: each ore's table drops 1..4 prosperity shards uniformly
# (fortune ore_drops, explosion decay) or itself with silk touch; the storage
# blocks drop themselves. Their 2..5 break experience has no content field and
# the pin's break experience is name-based over vanilla ids (a mod ore gets
# none): recorded as a gap in notes.md.
PROSPERITY_ORE_BLOCK = {
    "template": "minecraft:coal_ore",
    "properties": {
        "hardness": 3.0,
        "explosion_resistance": 3.0,
        "sounds": "minecraft:stone",
        "requires_tool": True,
    },
    "item": True,
}

DEEPSLATE_PROSPERITY_ORE_BLOCK = {
    "template": "minecraft:deepslate_coal_ore",
    "properties": {
        "hardness": 4.5,
        "explosion_resistance": 3.0,
        "sounds": "minecraft:deepslate",
        "requires_tool": True,
    },
    "item": True,
}

# name -> (sounds block, hardness) from ModBlocks.java.
PROSPERITY_STORAGE_BLOCKS = {
    "prosperity_block": ("minecraft:stone", 4.0),
    "prosperity_ingot_block": ("minecraft:iron_block", 5.0),
    "prosperity_gemstone_block": ("minecraft:iron_block", 5.0),
}


def ore_loot(name: str, drop: str, minimum: int, maximum: int) -> dict:
    """26.3's ore shape (data/minecraft/loot_table/blocks/lapis_ore.json).

    The silk-touch alternative is the string shortcut
    `minecraft:tool/can_silk_touch`, the drop entry carries `modifier` (not
    `functions`), a uniform int count and the jar's fortune ore_drops +
    explosion_decay.
    """
    return {
        "type": "minecraft:block",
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
                                "name": f"{MOD}:{name}",
                            },
                            {
                                "type": "minecraft:item",
                                "modifier": [
                                    {
                                        "type": "minecraft:set_count",
                                        "count": {
                                            "type": "minecraft:uniform",
                                            "min": minimum,
                                            "max": maximum,
                                        },
                                    },
                                    {
                                        "type": "minecraft:apply_bonus",
                                        "enchantment": "minecraft:fortune",
                                        "formula": "minecraft:ore_drops",
                                    },
                                    {"type": "minecraft:explosion_decay"},
                                ],
                                "name": f"{MOD}:{drop}",
                            },
                        ],
                    }
                ],
            }
        ],
        "random_sequence": f"{MOD}:blocks/{name}",
    }


PROSPERITY_ORE_LOOT = ore_loot("prosperity_ore", "prosperity_shard", 1, 4)
DEEPSLATE_PROSPERITY_ORE_LOOT = ore_loot(
    "deepslate_prosperity_ore", "prosperity_shard", 1, 4
)


def ring(centre: str, product: str) -> dict:
    """The jar's ` # / #C# /  # ` shard-ring craft; centre is item or tag."""
    return {
        "type": "minecraft:crafting_shaped",
        "pattern": [" # ", "#C#", " # "],
        "key": {"#": f"{MOD}:prosperity_shard", "C": centre},
        "result": {"id": f"{MOD}:{product}", "count": 1},
    }


# The jar's own recipe files (recipe/prosperity_*.json), file name -> recipe.
PROSPERITY_MATERIAL_RECIPES = {
    "prosperity_block": storage_3x3(f"{MOD}:prosperity_shard", "prosperity_block"),
    "prosperity_block_uncraft": shapeless(
        [f"{MOD}:prosperity_block"], "prosperity_shard", 9
    ),
    "prosperity_gemstone_block": storage_3x3(
        f"{MOD}:prosperity_gemstone", "prosperity_gemstone_block"
    ),
    "prosperity_gemstone_block_uncraft": shapeless(
        [f"{MOD}:prosperity_gemstone_block"], "prosperity_gemstone", 9
    ),
    "prosperity_gemstone": ring("#c:gems/diamond", "prosperity_gemstone"),
    "prosperity_ingot_block": storage_3x3(
        f"{MOD}:prosperity_ingot", "prosperity_ingot_block"
    ),
    "prosperity_ingot_block_uncraft": shapeless(
        [f"{MOD}:prosperity_ingot_block"], "prosperity_ingot", 9
    ),
    "prosperity_ingot": ring("#c:ingots/iron", "prosperity_ingot"),
    "prosperity_ingot_recraft": storage_3x3(
        f"{MOD}:prosperity_nugget", "prosperity_ingot"
    ),
    "prosperity_ingot_uncraft": shapeless(
        [f"{MOD}:prosperity_ingot"], "prosperity_nugget", 9
    ),
    "prosperity_seed_base": ring("minecraft:wheat_seeds", "prosperity_seed_base"),
}

# The jar's furnace recipe (recipe/prosperity_shard_smelted.json): the ores tag
# smelts to one shard, 0.1 experience, 200 ticks.
PROSPERITY_SHARD_SMELTING = {
    "type": "minecraft:smelting",
    "ingredient": "#c:ores/prosperity",
    "result": {"id": f"{MOD}:prosperity_shard"},
    "experience": 0.1,
    "cookingtime": 200,
}

# The jar's conventional tags, member by member.
PROSPERITY_TAGS = {
    "data/c/tags/block/ores/prosperity.json": [
        f"{MOD}:prosperity_ore",
        f"{MOD}:deepslate_prosperity_ore",
    ],
    "data/c/tags/item/ores/prosperity.json": [
        f"{MOD}:prosperity_ore",
        f"{MOD}:deepslate_prosperity_ore",
    ],
    "data/c/tags/block/storage_blocks/prosperity_shard.json": [
        f"{MOD}:prosperity_block"
    ],
    "data/c/tags/item/storage_blocks/prosperity_shard.json": [
        f"{MOD}:prosperity_block"
    ],
    "data/c/tags/block/storage_blocks/prosperity_ingot.json": [
        f"{MOD}:prosperity_ingot_block"
    ],
    "data/c/tags/item/storage_blocks/prosperity_ingot.json": [
        f"{MOD}:prosperity_ingot_block"
    ],
    "data/c/tags/block/storage_blocks/prosperity_gemstone.json": [
        f"{MOD}:prosperity_gemstone_block"
    ],
    "data/c/tags/item/storage_blocks/prosperity_gemstone.json": [
        f"{MOD}:prosperity_gemstone_block"
    ],
    "data/c/tags/item/gems/prosperity.json": [f"{MOD}:prosperity_gemstone"],
    "data/c/tags/item/ingots/prosperity.json": [f"{MOD}:prosperity_ingot"],
    "data/c/tags/item/nuggets/prosperity.json": [f"{MOD}:prosperity_nugget"],
}

# ---------------------------------------------------------------- inferium ore
# pair (slice 43)
# The two inferium ores, re-derived from the exact jar at the gate:
# ModBlocks.java:84/85 are
#   inferium_ore           BaseOreBlock(STONE, 3.0F, 3.0F, 2, 5)
#   deepslate_inferium_ore BaseOreBlock(DEEPSLATE, 4.5F, 3.0F, 2, 5)
# and the data files: each ore's table drops 2..4 inferium essence uniformly
# (fortune ore_drops, explosion decay) or itself with silk touch; the
# c:ores/inferium tag smelts to one essence (0.1 xp, 200 ticks). Their 2..5
# break experience is not expressible (the pin's break experience is name-based
# over vanilla ids; a mod ore gets none) - recorded as a gap in notes.md, like
# the prosperity and soulium ores'.
INFERIUM_ORE_BLOCK = {
    "template": "minecraft:coal_ore",
    "properties": {
        "hardness": 3.0,
        "explosion_resistance": 3.0,
        "sounds": "minecraft:stone",
        "requires_tool": True,
    },
    "item": True,
}

DEEPSLATE_INFERIUM_ORE_BLOCK = {
    "template": "minecraft:deepslate_coal_ore",
    "properties": {
        "hardness": 4.5,
        "explosion_resistance": 3.0,
        "sounds": "minecraft:deepslate",
        "requires_tool": True,
    },
    "item": True,
}

INFERIUM_ORE_LOOT = ore_loot("inferium_ore", "inferium_essence", 2, 4)
DEEPSLATE_INFERIUM_ORE_LOOT = ore_loot(
    "deepslate_inferium_ore", "inferium_essence", 2, 4
)

INFERIUM_ORE_TAGS = {
    "data/c/tags/block/ores/inferium.json": [
        f"{MOD}:inferium_ore",
        f"{MOD}:deepslate_inferium_ore",
    ],
    "data/c/tags/item/ores/inferium.json": [
        f"{MOD}:inferium_ore",
        f"{MOD}:deepslate_inferium_ore",
    ],
}

# The jar's furnace recipe (recipe/inferium_essence_smelted.json): the ores tag
# smelts to one essence, 0.1 experience, 200 ticks.
INFERIUM_ESSENCE_SMELTING = {
    "type": "minecraft:smelting",
    "ingredient": "#c:ores/inferium",
    "result": {"id": f"{MOD}:inferium_essence"},
    "experience": 0.1,
    "cookingtime": 200,
}

# ---------------------------------------------------------------- inferium
# material chain (slice 44)
# The three storage blocks and the gemstone/nugget chain, re-derived from the
# exact jar at the gate: ModBlocks.java:48/56/64 are
#   inferium_block          BaseBlock(STONE, 4.0F, 6.0F, true)
#   inferium_ingot_block    BaseBlock(METAL, 5.0F, 6.0F, true)
#   inferium_gemstone_block BaseBlock(METAL, 5.0F, 6.0F, true)
# ModItems.java:77/85 register INFERIUM_NUGGET/INFERIUM_GEMSTONE, and the data
# files: the storage blocks drop themselves (survives_explosion); the recipes
# are recipe/inferium_{block,ingot_block,gemstone_block}.json (3x3 storage),
# their _uncraft files (shapeless back to 9), inferium_gemstone.json
# (prosperity gemstone + 2 inferium essence), inferium_ingot_recraft.json
# (9 nuggets -> ingot) and inferium_ingot_uncraft.json (ingot -> 9 nuggets).
# The jar ships no inferium ring for the essence (the gemstone craft is
# shapeless); the growth accelerator is slice 45, below; the upgrade recipes
# stay with the unported machines.
INFERIUM_STORAGE_BLOCKS = {
    "inferium_block": ("minecraft:stone", 4.0),
    "inferium_ingot_block": ("minecraft:iron_block", 5.0),
    "inferium_gemstone_block": ("minecraft:iron_block", 5.0),
}

# The jar's own recipe files (recipe/inferium_*.json), file name -> recipe.
INFERIUM_MATERIAL_RECIPES = {
    "inferium_block": storage_3x3(f"{MOD}:inferium_essence", "inferium_block"),
    "inferium_block_uncraft": shapeless(
        [f"{MOD}:inferium_block"], "inferium_essence", 9
    ),
    "inferium_gemstone": shapeless(
        [
            f"{MOD}:prosperity_gemstone",
            f"{MOD}:inferium_essence",
            f"{MOD}:inferium_essence",
        ],
        "inferium_gemstone",
    ),
    "inferium_gemstone_block": storage_3x3(
        f"{MOD}:inferium_gemstone", "inferium_gemstone_block"
    ),
    "inferium_gemstone_block_uncraft": shapeless(
        [f"{MOD}:inferium_gemstone_block"], "inferium_gemstone", 9
    ),
    "inferium_ingot_block": storage_3x3(
        f"{MOD}:inferium_ingot", "inferium_ingot_block"
    ),
    "inferium_ingot_block_uncraft": shapeless(
        [f"{MOD}:inferium_ingot_block"], "inferium_ingot", 9
    ),
    "inferium_ingot_recraft": storage_3x3(
        f"{MOD}:inferium_nugget", "inferium_ingot"
    ),
    "inferium_ingot_uncraft": shapeless(
        [f"{MOD}:inferium_ingot"], "inferium_nugget", 9
    ),
}

# The jar's conventional tags, member by member.
INFERIUM_MATERIAL_TAGS = {
    "data/c/tags/block/storage_blocks/inferium_essence.json": [
        f"{MOD}:inferium_block"
    ],
    "data/c/tags/item/storage_blocks/inferium_essence.json": [
        f"{MOD}:inferium_block"
    ],
    "data/c/tags/block/storage_blocks/inferium_ingot.json": [
        f"{MOD}:inferium_ingot_block"
    ],
    "data/c/tags/item/storage_blocks/inferium_ingot.json": [
        f"{MOD}:inferium_ingot_block"
    ],
    "data/c/tags/block/storage_blocks/inferium_gemstone.json": [
        f"{MOD}:inferium_gemstone_block"
    ],
    "data/c/tags/item/storage_blocks/inferium_gemstone.json": [
        f"{MOD}:inferium_gemstone_block"
    ],
    "data/c/tags/item/gems/inferium.json": [f"{MOD}:inferium_gemstone"],
    "data/c/tags/item/ingots/inferium.json": [f"{MOD}:inferium_ingot"],
    "data/c/tags/item/nuggets/inferium.json": [f"{MOD}:inferium_nugget"],
}

# The growth accelerator (slice 45), re-derived from the exact jar:
# ModBlocks.java:76 `new GrowthAcceleratorBlock(9, CropTier.ONE.getTextColor())`
# - GrowthAcceleratorBlock extends BaseBlock (SoundType.STONE, 5.0F, 8.0F, true)
# with a self-rescheduling scheduled tick and **no block entity**; the range is
# the constructor's 9; ModConfigs' common `growthAcceleratorCooldown` defaults
# to 10 s. The jar's data: recipe/inferium_growth_accelerator.json is the shaped
# ESE/SDS/ESE (E inferium essence, S c:stones, D inferium gemstone) -> 3, and
# loot_table/blocks/inferium_growth_accelerator.json drops itself.
GROWTH_ACCELERATOR_BLOCK = {
    "template": "minecraft:stone",
    "properties": {
        "hardness": 5.0,
        "explosion_resistance": 8.0,
        "sounds": "minecraft:stone",
        "requires_tool": True,
    },
    "item": True,
}

GROWTH_ACCELERATOR_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["ESE", "SDS", "ESE"],
    "key": {
        "E": f"{MOD}:inferium_essence",
        "S": "#c:stones",
        "D": f"{MOD}:inferium_gemstone",
    },
    "result": {"id": f"{MOD}:inferium_growth_accelerator", "count": 3},
}

# NeoForge's `c:stones` convention tag, absent from 26.3 like every `c` tag: the
# package declares it with the six stone-family members the theurgy and
# actuallyadditions ports record (all present in 26.3).
GROWTH_ACCELERATOR_TAG = {
    "values": [
        "minecraft:andesite",
        "minecraft:deepslate",
        "minecraft:diorite",
        "minecraft:granite",
        "minecraft:stone",
        "minecraft:tuff",
    ]
}

# The prudentium growth accelerator (slice 46): ModBlocks.java:77
# `new GrowthAcceleratorBlock(18, CropTier.TWO.getTextColor())` - the same class
# and numbers as the inferium one (the range 18 is the constructor's, kept in the
# Rust runtime, not in the content). The jar's data:
# recipe/prudentium_growth_accelerator.json is ESE/SDS/ESE (E prudentium essence,
# S c:stones, D prudentium gemstone) -> 3, its loot table drops itself, and its
# centre item, prudentium_gemstone, is the jar's shapeless
# prosperity gemstone + 2 prudentium essence.
PRUDENTIUM_GROWTH_ACCELERATOR_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["ESE", "SDS", "ESE"],
    "key": {
        "E": f"{MOD}:prudentium_essence",
        "S": "#c:stones",
        "D": f"{MOD}:prudentium_gemstone",
    },
    "result": {"id": f"{MOD}:prudentium_growth_accelerator", "count": 3},
}

PRUDENTIUM_GEMSTONE_RECIPE = {
    "type": "minecraft:crafting_shapeless",
    "ingredients": [
        f"{MOD}:prosperity_gemstone",
        f"{MOD}:prudentium_essence",
        f"{MOD}:prudentium_essence",
    ],
    "result": {"id": f"{MOD}:prudentium_gemstone", "count": 1},
}

# The tertium growth accelerator (slice 47): ModBlocks.java:78
# `new GrowthAcceleratorBlock(27, CropTier.THREE.getTextColor())` - the same
# GrowthAcceleratorBlock class (the range 27 is the constructor's, kept in the
# Rust runtime, not in the content). The jar's data:
# recipe/tertium_growth_accelerator.json is ESE/SDS/ESE (E tertium essence,
# S c:stones, D tertium gemstone) -> 3, its loot table drops itself, and its
# centre item, tertium_gemstone, is the jar's shapeless
# prosperity gemstone + 2 tertium essence.
TERTIUM_GROWTH_ACCELERATOR_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["ESE", "SDS", "ESE"],
    "key": {
        "E": f"{MOD}:tertium_essence",
        "S": "#c:stones",
        "D": f"{MOD}:tertium_gemstone",
    },
    "result": {"id": f"{MOD}:tertium_growth_accelerator", "count": 3},
}

TERTIUM_GEMSTONE_RECIPE = {
    "type": "minecraft:crafting_shapeless",
    "ingredients": [
        f"{MOD}:prosperity_gemstone",
        f"{MOD}:tertium_essence",
        f"{MOD}:tertium_essence",
    ],
    "result": {"id": f"{MOD}:tertium_gemstone", "count": 1},
}


# The imperium growth accelerator (slice 48): ModBlocks.java:79
# `new GrowthAcceleratorBlock(36, CropTier.FOUR.getTextColor())` - the same
# GrowthAcceleratorBlock class (the range 36 lives in the Rust runtime, not in
# the content). The jar's data: recipe/imperium_growth_accelerator.json is
# ESE/SDS/ESE (E imperium essence, S c:stones, D imperium gemstone) -> 3, its
# loot table drops itself, and its centre item, imperium_gemstone, is the jar's
# shapeless prosperity gemstone + 2 imperium essence.
IMPERIUM_GROWTH_ACCELERATOR_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["ESE", "SDS", "ESE"],
    "key": {
        "E": f"{MOD}:imperium_essence",
        "S": "#c:stones",
        "D": f"{MOD}:imperium_gemstone",
    },
    "result": {"id": f"{MOD}:imperium_growth_accelerator", "count": 3},
}

IMPERIUM_GEMSTONE_RECIPE = {
    "type": "minecraft:crafting_shapeless",
    "ingredients": [
        f"{MOD}:prosperity_gemstone",
        f"{MOD}:imperium_essence",
        f"{MOD}:imperium_essence",
    ],
    "result": {"id": f"{MOD}:imperium_gemstone", "count": 1},
}

# The supremium growth accelerator (slice 49): ModBlocks.java:80
# `new GrowthAcceleratorBlock(45, CropTier.FIVE.getTextColor())` - the same
# GrowthAcceleratorBlock class (the range 45 lives in the Rust runtime, not in
# the content). The jar's data: recipe/supremium_growth_accelerator.json is
# ESE/SDS/ESE (E supremium essence, S c:stones, D supremium gemstone) -> 3, its
# loot table drops itself, and its centre item, supremium_gemstone, is the jar's
# shapeless prosperity gemstone + 2 supremium essence.
SUPREMIUM_GROWTH_ACCELERATOR_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "pattern": ["ESE", "SDS", "ESE"],
    "key": {
        "E": f"{MOD}:supremium_essence",
        "S": "#c:stones",
        "D": f"{MOD}:supremium_gemstone",
    },
    "result": {"id": f"{MOD}:supremium_growth_accelerator", "count": 3},
}

SUPREMIUM_GEMSTONE_RECIPE = {
    "type": "minecraft:crafting_shapeless",
    "ingredients": [
        f"{MOD}:prosperity_gemstone",
        f"{MOD}:supremium_essence",
        f"{MOD}:supremium_essence",
    ],
    "result": {"id": f"{MOD}:supremium_gemstone", "count": 1},
}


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
    files[f"data/{MOD}/horizon/block/dye_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/dye_agglomeratio.json"] = _json(DYE_AGGLOMERATIO_RECIPE)
    for colour, tag in DYE_TAGS.items():
        files[f"data/c/tags/item/dyes/{colour}.json"] = _json(tag)
    files[f"data/{MOD}/recipe/dye_seeds.json"] = _json(DYE_SEEDS_RECIPE)
    for product, pattern in DYE_ESSENCE_RECIPES.items():
        files[f"data/{MOD}/recipe/dye_essence_to_{product}.json"] = _json(
            {
                "type": "minecraft:crafting_shaped",
                "pattern": pattern,
                "key": {"E": f"{MOD}:dye_essence"},
                "result": {"id": f"minecraft:{product}", "count": 6},
            }
        )
    files[f"data/{MOD}/loot_table/blocks/dye_crop.json"] = _json(DYE_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/nether_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/nether_agglomeratio.json"] = _json(NETHER_AGGLOMERATIO_RECIPE)
    files[f"data/{MOD}/recipe/nether_seeds.json"] = _json(NETHER_SEEDS_RECIPE)
    for product, (pattern, count) in NETHER_ESSENCE_RECIPES.items():
        files[f"data/{MOD}/recipe/nether_essence_to_{product}.json"] = _json(
            {
                "type": "minecraft:crafting_shaped",
                "pattern": pattern,
                "key": {"E": f"{MOD}:nether_essence"},
                "result": {"id": f"minecraft:{product}", "count": count},
            }
        )
    files[f"data/{MOD}/recipe/nether_essence_to_nether_wart.json"] = _json(
        NETHER_WART_RECIPE
    )
    files[f"data/{MOD}/loot_table/blocks/nether_crop.json"] = _json(NETHER_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/coral_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/coral_agglomeratio.json"] = _json(CORAL_AGGLOMERATIO_RECIPE)
    files[f"data/{MOD}/recipe/coral_seeds.json"] = _json(CORAL_SEEDS_RECIPE)
    for product, (colour, pattern, count) in CORAL_ESSENCE_RECIPES.items():
        files[f"data/{MOD}/recipe/coral_essence_to_{product}.json"] = _json(
            {
                "type": "minecraft:crafting_shaped",
                "pattern": pattern,
                "key": {"E": f"{MOD}:coral_essence", "D": f"#c:dyes/{colour}"},
                "result": {"id": f"minecraft:{product}", "count": count},
            }
        )
    for colour, member in CORAL_DYE_TAGS.items():
        files[f"data/c/tags/item/dyes/{colour}.json"] = _json({"values": [member]})
    files[f"data/{MOD}/loot_table/blocks/coral_crop.json"] = _json(CORAL_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/honey_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/honey_agglomeratio.json"] = _json(HONEY_AGGLOMERATIO_RECIPE)
    files[f"data/{MOD}/recipe/honey_seeds.json"] = _json(HONEY_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/honey_essence_to_honeycomb.json"] = _json(HONEYCOMB_RECIPE)
    files[f"data/{MOD}/recipe/honey_essence_to_honey_bottle.json"] = _json(HONEY_BOTTLE_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/honey_crop.json"] = _json(HONEY_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/end_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/end_agglomeratio.json"] = _json(END_AGGLOMERATIO_RECIPE)
    files[f"data/{MOD}/recipe/end_seeds.json"] = _json(END_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/end_essence.json"] = _json(END_STONE_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/end_crop.json"] = _json(END_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/experience_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/experience_capsule.json"] = _json(EXPERIENCE_CAPSULE_RECIPE)
    files[f"data/{MOD}/recipe/experience_seeds.json"] = _json(EXPERIENCE_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/experience_droplet.json"] = _json(EXPERIENCE_DROPLET_RECIPE)
    files[f"data/{MOD}/recipe/experience_bottle.json"] = _json(EXPERIENCE_BOTTLE_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/experience_crop.json"] = _json(EXPERIENCE_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/air_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/air_agglomeratio.json"] = _json(AIR_AGGLOMERATIO_RECIPE)
    files[f"data/{MOD}/recipe/air_seeds.json"] = _json(AIR_SEEDS_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/air_crop.json"] = _json(AIR_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/earth_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/earth_agglomeratio.json"] = _json(EARTH_AGGLOMERATIO_RECIPE)
    files[f"data/{MOD}/recipe/earth_seeds.json"] = _json(EARTH_SEEDS_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/earth_crop.json"] = _json(EARTH_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/water_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/water_agglomeratio.json"] = _json(WATER_AGGLOMERATIO_RECIPE)
    files[f"data/{MOD}/recipe/water_seeds.json"] = _json(WATER_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/water_essence.json"] = _json(WATER_BUCKET_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/water_crop.json"] = _json(WATER_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/fire_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/fire_agglomeratio.json"] = _json(FIRE_AGGLOMERATIO_RECIPE)
    files[f"data/{MOD}/recipe/fire_seeds.json"] = _json(FIRE_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/fire_essence_to_lava_bucket.json"] = _json(FIRE_LAVA_BUCKET_RECIPE)
    files[f"data/{MOD}/recipe/fire_essence_to_sand.json"] = _json(FIRE_SAND_RECIPE)
    files[f"data/{MOD}/recipe/fire_essence_to_red_sand.json"] = _json(FIRE_RED_SAND_RECIPE)
    files[f"data/{MOD}/recipe/fire_essence_to_flint.json"] = _json(FIRE_FLINT_RECIPE)
    files[f"data/{MOD}/recipe/fire_essence_to_tuff.json"] = _json(FIRE_TUFF_RECIPE)
    files[f"data/{MOD}/recipe/fire_essence_to_soul_sand.json"] = _json(FIRE_SOUL_SAND_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/fire_crop.json"] = _json(FIRE_CROP_LOOT)
    files[f"data/{MOD}/horizon/block/soulium_crop.json"] = _json(CROP_BLOCK)
    files[f"data/{MOD}/recipe/soulium_seeds.json"] = _json(SOULIUM_SEEDS_RECIPE)
    files[f"data/{MOD}/recipe/soulium_dust.json"] = _json(SOULIUM_DUST_RECIPE)
    files[f"data/{MOD}/loot_table/blocks/soulium_crop.json"] = _json(SOULIUM_CROP_LOOT)
    # The capsule's base model only: the jar's model carries ten `fill`
    # overrides, and this pin's item models do not read legacy overrides (the
    # fill display is a recorded gap).
    files[f"assets/{MOD}/models/item/experience_capsule.json"] = _json(
        {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": f"{MOD}:item/experience_capsule"},
        }
    )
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
    # Soulium material family (slice 41): the four blocks, their block items
    # and the dust/ingot/gemstone/nugget chain.
    files[f"data/{MOD}/horizon/block/soulium_ore.json"] = _json(SOULIUM_ORE_BLOCK)
    files[f"data/{MOD}/loot_table/blocks/soulium_ore.json"] = _json(SOULIUM_ORE_LOOT)
    for name, (sounds, hardness) in SOULIUM_STORAGE_BLOCKS.items():
        files[f"data/{MOD}/horizon/block/{name}.json"] = _json(
            storage_block(sounds, hardness)
        )
        files[f"data/{MOD}/loot_table/blocks/{name}.json"] = _json(self_loot(name))
    for name in ("soulium_ore", *SOULIUM_STORAGE_BLOCKS):
        files[f"assets/{MOD}/items/{name}.json"] = _json(
            {"model": {"type": "minecraft:model", "model": f"{MOD}:item/{name}"}}
        )
    for name, recipe in SOULIUM_MATERIAL_RECIPES.items():
        files[f"data/{MOD}/recipe/{name}.json"] = _json(recipe)
    files[f"data/{MOD}/recipe/soulium_dust_smelted.json"] = _json(SOULIUM_DUST_SMELTING)
    for tag, members in SOULIUM_TAGS.items():
        files[tag] = _json({"replace": False, "values": members})
    # Prosperity material family (slice 42): the two ores, the three storage
    # blocks and the shard/nugget chain.
    files[f"data/{MOD}/horizon/block/prosperity_ore.json"] = _json(PROSPERITY_ORE_BLOCK)
    files[f"data/{MOD}/horizon/block/deepslate_prosperity_ore.json"] = _json(
        DEEPSLATE_PROSPERITY_ORE_BLOCK
    )
    files[f"data/{MOD}/loot_table/blocks/prosperity_ore.json"] = _json(
        PROSPERITY_ORE_LOOT
    )
    files[f"data/{MOD}/loot_table/blocks/deepslate_prosperity_ore.json"] = _json(
        DEEPSLATE_PROSPERITY_ORE_LOOT
    )
    for name, (sounds, hardness) in PROSPERITY_STORAGE_BLOCKS.items():
        files[f"data/{MOD}/horizon/block/{name}.json"] = _json(
            storage_block(sounds, hardness)
        )
        files[f"data/{MOD}/loot_table/blocks/{name}.json"] = _json(self_loot(name))
    for name in ("prosperity_ore", "deepslate_prosperity_ore", *PROSPERITY_STORAGE_BLOCKS):
        files[f"assets/{MOD}/items/{name}.json"] = _json(
            {"model": {"type": "minecraft:model", "model": f"{MOD}:item/{name}"}}
        )
    for name, recipe in PROSPERITY_MATERIAL_RECIPES.items():
        files[f"data/{MOD}/recipe/{name}.json"] = _json(recipe)
    files[f"data/{MOD}/recipe/prosperity_shard_smelted.json"] = _json(
        PROSPERITY_SHARD_SMELTING
    )
    for tag, members in PROSPERITY_TAGS.items():
        files[tag] = _json({"replace": False, "values": members})
    # Inferium ore pair (slice 43): the two ores, their carried tables, the
    # ores tag and the tag's furnace recipe.
    files[f"data/{MOD}/horizon/block/inferium_ore.json"] = _json(INFERIUM_ORE_BLOCK)
    files[f"data/{MOD}/horizon/block/deepslate_inferium_ore.json"] = _json(
        DEEPSLATE_INFERIUM_ORE_BLOCK
    )
    files[f"data/{MOD}/loot_table/blocks/inferium_ore.json"] = _json(
        INFERIUM_ORE_LOOT
    )
    files[f"data/{MOD}/loot_table/blocks/deepslate_inferium_ore.json"] = _json(
        DEEPSLATE_INFERIUM_ORE_LOOT
    )
    for name in ("inferium_ore", "deepslate_inferium_ore"):
        files[f"assets/{MOD}/items/{name}.json"] = _json(
            {"model": {"type": "minecraft:model", "model": f"{MOD}:item/{name}"}}
        )
    files[f"data/{MOD}/recipe/inferium_essence_smelted.json"] = _json(
        INFERIUM_ESSENCE_SMELTING
    )
    for tag, members in INFERIUM_ORE_TAGS.items():
        files[tag] = _json({"replace": False, "values": members})
    # Inferium material chain (slice 44): the three storage blocks with their
    # carried self-drop tables, the gemstone/nugget items and the jar's
    # storage/uncraft/recraft/gemstone recipes and conventional tags.
    for name, (sounds, hardness) in INFERIUM_STORAGE_BLOCKS.items():
        files[f"data/{MOD}/horizon/block/{name}.json"] = _json(
            storage_block(sounds, hardness)
        )
        files[f"data/{MOD}/loot_table/blocks/{name}.json"] = _json(self_loot(name))
        files[f"assets/{MOD}/items/{name}.json"] = _json(
            {"model": {"type": "minecraft:model", "model": f"{MOD}:item/{name}"}}
        )
    for name, recipe in INFERIUM_MATERIAL_RECIPES.items():
        files[f"data/{MOD}/recipe/{name}.json"] = _json(recipe)
    for tag, members in INFERIUM_MATERIAL_TAGS.items():
        files[tag] = _json({"replace": False, "values": members})
    for tag, members in MATERIAL_TOOL_TAGS.items():
        files[tag] = _json(
            {"replace": False, "values": [f"{MOD}:{name}" for name in members]}
        )
    # Growth accelerator (slice 45): the block, its item definition, the jar's
    # self-drop table and recipe, and the c:stones tag its recipe material reads.
    files[f"data/{MOD}/horizon/block/inferium_growth_accelerator.json"] = _json(
        GROWTH_ACCELERATOR_BLOCK
    )
    files[f"data/{MOD}/loot_table/blocks/inferium_growth_accelerator.json"] = _json(
        self_loot("inferium_growth_accelerator")
    )
    files[f"assets/{MOD}/items/inferium_growth_accelerator.json"] = _json(
        {
            "model": {
                "type": "minecraft:model",
                "model": f"{MOD}:item/inferium_growth_accelerator",
            }
        }
    )
    files[f"data/{MOD}/recipe/inferium_growth_accelerator.json"] = _json(
        GROWTH_ACCELERATOR_RECIPE
    )
    files["data/c/tags/item/stones.json"] = _json(GROWTH_ACCELERATOR_TAG)
    # Prudentium accelerator (slice 46): the same block declaration (one
    # GrowthAcceleratorBlock class), its self-drop, item definition and the jar's
    # two recipes (the accelerator, and the gemstone its centre reads).
    files[f"data/{MOD}/horizon/block/prudentium_growth_accelerator.json"] = _json(
        GROWTH_ACCELERATOR_BLOCK
    )
    files[f"data/{MOD}/loot_table/blocks/prudentium_growth_accelerator.json"] = _json(
        self_loot("prudentium_growth_accelerator")
    )
    files[f"assets/{MOD}/items/prudentium_growth_accelerator.json"] = _json(
        {
            "model": {
                "type": "minecraft:model",
                "model": f"{MOD}:item/prudentium_growth_accelerator",
            }
        }
    )
    files[f"data/{MOD}/recipe/prudentium_growth_accelerator.json"] = _json(
        PRUDENTIUM_GROWTH_ACCELERATOR_RECIPE
    )
    files[f"data/{MOD}/recipe/prudentium_gemstone.json"] = _json(
        PRUDENTIUM_GEMSTONE_RECIPE
    )
    # Tertium accelerator (slice 47): the same block declaration (one
    # GrowthAcceleratorBlock class), its self-drop, item definition and the jar's
    # two recipes (the accelerator, and the gemstone its centre reads).
    files[f"data/{MOD}/horizon/block/tertium_growth_accelerator.json"] = _json(
        GROWTH_ACCELERATOR_BLOCK
    )
    files[f"data/{MOD}/loot_table/blocks/tertium_growth_accelerator.json"] = _json(
        self_loot("tertium_growth_accelerator")
    )
    files[f"assets/{MOD}/items/tertium_growth_accelerator.json"] = _json(
        {
            "model": {
                "type": "minecraft:model",
                "model": f"{MOD}:item/tertium_growth_accelerator",
            }
        }
    )
    files[f"data/{MOD}/recipe/tertium_growth_accelerator.json"] = _json(
        TERTIUM_GROWTH_ACCELERATOR_RECIPE
    )
    files[f"data/{MOD}/recipe/tertium_gemstone.json"] = _json(
        TERTIUM_GEMSTONE_RECIPE
    )
    # Imperium accelerator (slice 48): the same block declaration (one
    # GrowthAcceleratorBlock class), its self-drop, item definition and the jar's
    # two recipes (the accelerator, and the gemstone its centre reads).
    files[f"data/{MOD}/horizon/block/imperium_growth_accelerator.json"] = _json(
        GROWTH_ACCELERATOR_BLOCK
    )
    files[f"data/{MOD}/loot_table/blocks/imperium_growth_accelerator.json"] = _json(
        self_loot("imperium_growth_accelerator")
    )
    files[f"assets/{MOD}/items/imperium_growth_accelerator.json"] = _json(
        {
            "model": {
                "type": "minecraft:model",
                "model": f"{MOD}:item/imperium_growth_accelerator",
            }
        }
    )
    files[f"data/{MOD}/recipe/imperium_growth_accelerator.json"] = _json(
        IMPERIUM_GROWTH_ACCELERATOR_RECIPE
    )
    files[f"data/{MOD}/recipe/imperium_gemstone.json"] = _json(
        IMPERIUM_GEMSTONE_RECIPE
    )
    # Supremium accelerator (slice 49): the same block declaration (one
    # GrowthAcceleratorBlock class), its self-drop, item definition and the jar's
    # two recipes (the accelerator, and the gemstone its centre reads).
    files[f"data/{MOD}/horizon/block/supremium_growth_accelerator.json"] = _json(
        GROWTH_ACCELERATOR_BLOCK
    )
    files[f"data/{MOD}/loot_table/blocks/supremium_growth_accelerator.json"] = _json(
        self_loot("supremium_growth_accelerator")
    )
    files[f"assets/{MOD}/items/supremium_growth_accelerator.json"] = _json(
        {
            "model": {
                "type": "minecraft:model",
                "model": f"{MOD}:item/supremium_growth_accelerator",
            }
        }
    )
    files[f"data/{MOD}/recipe/supremium_growth_accelerator.json"] = _json(
        SUPREMIUM_GROWTH_ACCELERATOR_RECIPE
    )
    files[f"data/{MOD}/recipe/supremium_gemstone.json"] = _json(
        SUPREMIUM_GEMSTONE_RECIPE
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
