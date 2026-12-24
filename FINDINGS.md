# Mystical Agriculture 8.0.29 — upstream findings (slice 1: inferium)

## Slice 43 — the inferium ore pair

`ModBlocks.java:84/85` register `inferium_ore` as
`BaseOreBlock(SoundType.STONE, 3.0F, 3.0F, 2, 5)` and `deepslate_inferium_ore`
as `BaseOreBlock(SoundType.DEEPSLATE, 4.5F, 3.0F, 2, 5)` (hardness, blast
resistance, then the 2..5 break-experience range). The jar's data files give
the rest: both `loot_table/blocks/*_inferium_ore.json` drop the ore itself
under a silk-touch `match_tool` predicate, else `inferium_essence` with a
uniform `set_count` **2..4**, `apply_bonus` fortune `ore_drops` and
`explosion_decay`; `recipe/inferium_essence_smelted.json` smelts the
`c:ores/inferium` tag to one essence (0.1 xp, 200 ticks);
`data/c/tags/{block,item}/ores/inferium.json` hold both ores; the ores are
`mineable/pickaxe` and `needs_stone_tool` members. The worldgen (a
`neoforge/biome_modifier` plus configured/placed features) stays a gap, and the
2..5 break experience is not expressible at this pin (name-based over vanilla
ids), exactly like the prosperity and soulium ores.

Read from `BlakeBr0/MysticalAgriculture`, branch `1.21`, commit
`f38a092852538905de72a999f462936b71181554` (`Release 8.0.29`). Behaviour only;
the Rust is a clean-room rewrite (see `notes.md`).

## The crop is a vanilla `CropBlock` with a custom drop table

`MysticalCropBlock extends CropBlock` and copies `Blocks.WHEAT`'s properties
(`block/MysticalCropBlock.java:33`), so it has the wheat template's
`age` 0..7, `getGrowthSpeed` (farmland moisture and neighbours), the light-9
`canSurvive`, and vanilla's random-tick growth. Its own `randomTick`
(`:44-49`) only asks `canGrow` and then calls `super.randomTick`; `canGrow`
(`:136-160`) checks, in order: a crux block two below (only some crops), the
tier's effective farmland when `requiresEffectiveFarmland` is on (and the crop
is not inferium), and required biomes. For **inferium** none of these applies
(no crux, the config defaults to `false`, no biomes), so its growth is exactly
vanilla wheat's crop random tick. `getShape` (`:52-54`) returns one 4-pixel-high
box for every age (`SHAPE`, `:30`), unlike wheat's age-dependent outline.

Bone meal: `isBonemealSuccess` returns **false** (`:39-41`) and
`isValidBonemealTarget` (`:114-121`) is `canGrow && super` — true for a young
crop. Vanilla therefore spends the meal and grows nothing.

## Harvest drops (`MysticalCropBlock.getDrops` :62-104, `InferiumCropBlock.getDrops` :21-50)

Read at the mature age (`age == 7`); any younger age drops one seed and no
essence.

`InferiumCropBlock` (the block this slice ships) overrides the essence count:

| block under the crop | essence | extra |
|---|---:|---|
| vanilla farmland / anything not an essence farmland | 1 | — |
| essence farmland tier 1 (inferium) | 1 | — |
| tier 2 (prudentium) | 1 | tier > 1 and even: +1 on a `random < 0.5` |
| tier 3 (tertium) | 2 | — |
| tier 4 (imperium) | 2 | +1 on a `random < 0.5` |
| tier 5 (supremium) | 3 | — |

Formula: `(int)(0.5 * tier + 0.5)`, then `tier > 1 && tier % 2 == 0 && Math.random() < 0.5`
adds one (`InferiumCropBlock.java:33-39`). This override does **not** drop
fertilized essence (the base class does).

Seeds: one, plus a second when `secondarySeedDrops` (default true,
`config/ModConfigs.java:49-51`) and `Math.random() < getSecondaryChance(below)`.
`Crop.getSecondaryChance` (`api/crop/Crop.java:404-414`) is the tier's 0.1 base
on an essence farmland plus 0.1 when it is the tier's own effective farmland;
tier 1's effective farmland is inferium farmland
(`lib/ModCorePlugin.java:41`), so inferium reaches **0.2 on inferium farmland
and 0.0 on plain farmland**. Draw order: the even-tier essence roll first, then
the seed roll.

## Content and recipes (the jar's own files)

- Block `mysticalagriculture:inferium_crop`: blockstate age 0..6 uses the shared
  `mystical_resource_crop_<age>` cross models; age 7 uses `inferium_crop`
  (`mystical_resource_crop_7` with `block/flower/inferium_flower`).
- Items `inferium_seeds` (`item/seeds/inferium_seeds`), `inferium_essence`
  (`item/inferium_essence`), `inferium_ingot` (`item/inferium_ingot`).
- `inferium_seeds`: shaped `EEE/ESE/EEE` — 8 essence around a wheat seed.
- `inferium_ingot`: shapeless — one `prosperity_ingot` plus two essence.
  **The prosperity ingot is not craftable in this slice** (its recipe needs
  prosperity shards, whose ore/crop is a later slice), so the ingot item is
  carried as a prerequisite and given in the harness.
- No loot table JSON exists for the crop in the jar; drops are code.

Config defaults read but not carried (no config file system in this slice):
`secondarySeedDrops=true`, `fertilizedEssenceChance=0.1`,
`requiresEffectiveFarmland=false` (`config/ModConfigs.java:46-54`).

## Rest of the mod (next slices, not built)

Tiers 2–5 (essence, farmland, cruxes, seeds), the other ~120 crops and their
seed crafting, essence farmland blocks and their moisture/watering-can
behaviour, the machine set (growth accelerators, seed reprocessor, infuser,
reprocessor, soul jars), tools/armor/weapons, the infusion/enchantment system,
mob soul collection, ore worldgen, Patchouli guide, config, and the Jade/Curios
integrations. The jar also depends on BlakeBr0's `cucumber` library, which this
rewrite does not need.

## Slice 8 — the stone crop (generic resource crop)

Stone (`ModCrops.java:29`, tier ONE, material `minecraft:stone`) is registered
by `CropRegistry` as a plain `MysticalCropBlock` (`CropRegistry.java:126`),
unlike inferium's dedicated `InferiumCropBlock`. Its drops therefore follow
`MysticalCropBlock.getDrops` (`MysticalCropBlock.java:62-103`): ripe = 1
essence item (`stone_essence`) plus a second on the secondary chance
(`Crop.java:404-414`), 1 seed plus a second on the same chance (config
`secondarySeedDrops`, default true), and a 10% `fertilized_essence` we do not
yet carry. On plain farmland the chance is 0, so ripe stone deterministically
drops 1 `stone_essence` + 1 `stone_seeds`; `minecraft:stone` is only its
crafting material. Its seed recipe (`seed/crafting/stone.json`, `MEM/ESE/MEM`)
resolves through `CropComponentIngredient` to 4 tier essence
(`inferium_essence`), 4 material (`minecraft:stone`) and 1 type seed
(`prosperity_seed_base`).

## Slice 11 — the ice crop (generic resource crop)

Ice (`ModCrops.java:32`, tier ONE, material `LazyIngredient.item("minecraft:ice")`
— an **item**, unlike wood's `#minecraft:logs` tag) is registered by
`CropRegistry` as a plain `MysticalCropBlock` (`CropRegistry.java:126`), so its
drops follow the same generic formula as stone/dirt/wood: ripe = 1
`ice_essence` plus a second on the secondary chance, 1 `ice_seeds` plus a second
on the same chance; `minecraft:ice` is only its crafting material.

The jar's ice files (per-file inventory in the gate log): the crop blockstate and
mature model, the essence/seeds item models and textures, the flower texture,
`recipe/seed/crafting/ice.json` (`MEM/ESE/MEM`), and two essence conversions:
`recipe/essence/minecraft/ice.json` (`EEE/E E/EEE`, 8 essence -> 24 ice) and
`packed_ice.json` (full 3x3, 9 essence -> 20 packed ice). The seed recipe
resolves through `CropComponentIngredient` to 4 `inferium_essence` (:70), 4
`minecraft:ice` (:72) and 1 `prosperity_seed_base` (:71). The jar ships no
`ice_crop` loot table (drops are code), so the port generates the plain-farmland
fallback like the other crops'. The infusion and reprocessor seed recipes stay
`blocked(custom recipe type)` until the machines are ported.

## How the rewrite differs (and why)

- Growth is the pin's crop/wheat template random tick, not a native growth
  hook: the jar's inferium crop does nothing but call vanilla (above).
- The drop formula lives in `runtime.rs` and runs from `native_loot_drops`
  (API 75) so the farmland-dependent essence/seed counts are exact; the content
  loot table is the plain-farmland fallback (identical on vanilla farmland).
- The two draws use the server level's own random (`native_level_random`,
  API 43) instead of Java's `Math.random()`; the order is preserved.
- Bone meal is refused through API 72's three questions; `is_valid_bonemeal_target`
  must answer first or the template path runs and grows the crop (found in-game).
- The crop's 4-pixel outline is declared in content, with an explicit empty
  collision table (vanilla wheat's outline grows with age).
