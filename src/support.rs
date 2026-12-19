//! The game glue: the crops' bone-meal Part and the loot hook.
//!
//! Both read the block state the game hands them and call [`crate::runtime`]; no rule is
//! decided here. The Part is attached to this package's own crops (inferium, stone, dirt,
//! wood, ice, deepslate, coal, amethyst, copper, iron, obsidian, nether quartz,
//! glowstone, redstone, sculk, gold, lapis lazuli, diamond, emerald, netherite, prismarine, nature), so the game asks it only about them and no id check is needed inside it — the retired
//! bundle's global `is_valid_bonemeal_target`/`is_bonemeal_success` helpers had to compare
//! the state's name themselves.

use std::sync::OnceLock;

use mod_api::{
    self, BlockKey, BlockMetadata, BlockPart, BlockState, Host, HostBlockStates,
    IsBonemealSuccessEvent, IsValidBonemealTargetEvent, ItemKey, ItemStack, LevelHost,
    LevelRandomHost, LevelRef, LevelSide, LootDropsEvent, RandomSource, Registrar, ServerHost,
};

use crate::runtime::{self, Ground};

/// The state property the crop's age is read from (vanilla `CropBlock.AGE`).
const AGE: &str = "age";

/// The ids the rules compare, resolved once at registration.
///
/// The runtime names blocks and items by id (`mysticalagriculture:inferium_essence`) while
/// the API identifies them by key; this is the translation table.
struct Ids {
    crop: BlockKey,
    essence: ItemKey,
    seeds: ItemKey,
    stone_crop: BlockKey,
    stone_essence: ItemKey,
    stone_seeds: ItemKey,
    dirt_crop: BlockKey,
    dirt_essence: ItemKey,
    dirt_seeds: ItemKey,
    wood_crop: BlockKey,
    wood_essence: ItemKey,
    wood_seeds: ItemKey,
    ice_crop: BlockKey,
    ice_essence: ItemKey,
    ice_seeds: ItemKey,
    deepslate_crop: BlockKey,
    deepslate_essence: ItemKey,
    deepslate_seeds: ItemKey,
    coal_crop: BlockKey,
    coal_essence: ItemKey,
    coal_seeds: ItemKey,
    amethyst_crop: BlockKey,
    amethyst_essence: ItemKey,
    amethyst_seeds: ItemKey,
    copper_crop: BlockKey,
    copper_essence: ItemKey,
    copper_seeds: ItemKey,
    iron_crop: BlockKey,
    iron_essence: ItemKey,
    iron_seeds: ItemKey,
    obsidian_crop: BlockKey,
    obsidian_essence: ItemKey,
    obsidian_seeds: ItemKey,
    nether_quartz_crop: BlockKey,
    nether_quartz_essence: ItemKey,
    nether_quartz_seeds: ItemKey,
    glowstone_crop: BlockKey,
    glowstone_essence: ItemKey,
    glowstone_seeds: ItemKey,
    redstone_crop: BlockKey,
    redstone_essence: ItemKey,
    redstone_seeds: ItemKey,
    sculk_crop: BlockKey,
    sculk_essence: ItemKey,
    sculk_seeds: ItemKey,
    gold_crop: BlockKey,
    gold_essence: ItemKey,
    gold_seeds: ItemKey,
    lapis_lazuli_crop: BlockKey,
    lapis_lazuli_essence: ItemKey,
    lapis_lazuli_seeds: ItemKey,
    diamond_crop: BlockKey,
    diamond_essence: ItemKey,
    diamond_seeds: ItemKey,
    emerald_crop: BlockKey,
    emerald_essence: ItemKey,
    emerald_seeds: ItemKey,
    netherite_crop: BlockKey,
    netherite_essence: ItemKey,
    netherite_seeds: ItemKey,
    prismarine_crop: BlockKey,
    prismarine_essence: ItemKey,
    prismarine_seeds: ItemKey,
    nature_crop: BlockKey,
    nature_essence: ItemKey,
    nature_seeds: ItemKey,
}

static IDS: OnceLock<Ids> = OnceLock::new();

/// Resolve the content's ids and attach the crop's Part. Every id is declared by this same
/// package, and a requested key is checked after all declarations, so a missing one refuses
/// the mod at load instead of failing silently at the first harvest.
pub(super) fn register(r: &mut dyn Registrar) {
    let ids = Ids {
        crop: r.block_key(runtime::CROP),
        essence: r.item_key(runtime::ESSENCE),
        seeds: r.item_key(runtime::SEEDS),
        stone_crop: r.block_key(runtime::STONE_CROP),
        stone_essence: r.item_key(runtime::STONE_ESSENCE),
        stone_seeds: r.item_key(runtime::STONE_SEEDS),
        dirt_crop: r.block_key(runtime::DIRT_CROP),
        dirt_essence: r.item_key(runtime::DIRT_ESSENCE),
        dirt_seeds: r.item_key(runtime::DIRT_SEEDS),
        wood_crop: r.block_key(runtime::WOOD_CROP),
        wood_essence: r.item_key(runtime::WOOD_ESSENCE),
        wood_seeds: r.item_key(runtime::WOOD_SEEDS),
        ice_crop: r.block_key(runtime::ICE_CROP),
        ice_essence: r.item_key(runtime::ICE_ESSENCE),
        ice_seeds: r.item_key(runtime::ICE_SEEDS),
        deepslate_crop: r.block_key(runtime::DEEPSLATE_CROP),
        deepslate_essence: r.item_key(runtime::DEEPSLATE_ESSENCE),
        deepslate_seeds: r.item_key(runtime::DEEPSLATE_SEEDS),
        coal_crop: r.block_key(runtime::COAL_CROP),
        coal_essence: r.item_key(runtime::COAL_ESSENCE),
        coal_seeds: r.item_key(runtime::COAL_SEEDS),
        amethyst_crop: r.block_key(runtime::AMETHYST_CROP),
        amethyst_essence: r.item_key(runtime::AMETHYST_ESSENCE),
        amethyst_seeds: r.item_key(runtime::AMETHYST_SEEDS),
        copper_crop: r.block_key(runtime::COPPER_CROP),
        copper_essence: r.item_key(runtime::COPPER_ESSENCE),
        copper_seeds: r.item_key(runtime::COPPER_SEEDS),
        iron_crop: r.block_key(runtime::IRON_CROP),
        iron_essence: r.item_key(runtime::IRON_ESSENCE),
        iron_seeds: r.item_key(runtime::IRON_SEEDS),
        obsidian_crop: r.block_key(runtime::OBSIDIAN_CROP),
        obsidian_essence: r.item_key(runtime::OBSIDIAN_ESSENCE),
        obsidian_seeds: r.item_key(runtime::OBSIDIAN_SEEDS),
        nether_quartz_crop: r.block_key(runtime::NETHER_QUARTZ_CROP),
        nether_quartz_essence: r.item_key(runtime::NETHER_QUARTZ_ESSENCE),
        nether_quartz_seeds: r.item_key(runtime::NETHER_QUARTZ_SEEDS),
        glowstone_crop: r.block_key(runtime::GLOWSTONE_CROP),
        glowstone_essence: r.item_key(runtime::GLOWSTONE_ESSENCE),
        glowstone_seeds: r.item_key(runtime::GLOWSTONE_SEEDS),
        redstone_crop: r.block_key(runtime::REDSTONE_CROP),
        redstone_essence: r.item_key(runtime::REDSTONE_ESSENCE),
        redstone_seeds: r.item_key(runtime::REDSTONE_SEEDS),
        sculk_crop: r.block_key(runtime::SCULK_CROP),
        sculk_essence: r.item_key(runtime::SCULK_ESSENCE),
        sculk_seeds: r.item_key(runtime::SCULK_SEEDS),
        gold_crop: r.block_key(runtime::GOLD_CROP),
        gold_essence: r.item_key(runtime::GOLD_ESSENCE),
        gold_seeds: r.item_key(runtime::GOLD_SEEDS),
        lapis_lazuli_crop: r.block_key(runtime::LAPIS_LAZULI_CROP),
        lapis_lazuli_essence: r.item_key(runtime::LAPIS_LAZULI_ESSENCE),
        lapis_lazuli_seeds: r.item_key(runtime::LAPIS_LAZULI_SEEDS),
        diamond_crop: r.block_key(runtime::DIAMOND_CROP),
        diamond_essence: r.item_key(runtime::DIAMOND_ESSENCE),
        diamond_seeds: r.item_key(runtime::DIAMOND_SEEDS),
        emerald_crop: r.block_key(runtime::EMERALD_CROP),
        emerald_essence: r.item_key(runtime::EMERALD_ESSENCE),
        emerald_seeds: r.item_key(runtime::EMERALD_SEEDS),
        netherite_crop: r.block_key(runtime::NETHERITE_CROP),
        netherite_essence: r.item_key(runtime::NETHERITE_ESSENCE),
        netherite_seeds: r.item_key(runtime::NETHERITE_SEEDS),
        prismarine_crop: r.block_key(runtime::PRISMARINE_CROP),
        prismarine_essence: r.item_key(runtime::PRISMARINE_ESSENCE),
        prismarine_seeds: r.item_key(runtime::PRISMARINE_SEEDS),
        nature_crop: r.block_key(runtime::NATURE_CROP),
        nature_essence: r.item_key(runtime::NATURE_ESSENCE),
        nature_seeds: r.item_key(runtime::NATURE_SEEDS),
    };
    r.block_part(ids.crop, Crop);
    // The generic resource crops (stone, dirt, wood, ice, deepslate, coal, amethyst, copper, iron, obsidian, nether quartz, glowstone, redstone, sculk, gold, lapis lazuli, diamond, emerald, netherite, prismarine, nature)
    // are `MysticalCropBlock`: same bone-meal answers (no crux, no required biomes),
    // so the same Part serves them; `age_in` accepts any of the package's crop names.
    r.block_part(ids.stone_crop, Crop);
    r.block_part(ids.dirt_crop, Crop);
    r.block_part(ids.wood_crop, Crop);
    r.block_part(ids.ice_crop, Crop);
    r.block_part(ids.deepslate_crop, Crop);
    r.block_part(ids.coal_crop, Crop);
    r.block_part(ids.amethyst_crop, Crop);
    r.block_part(ids.copper_crop, Crop);
    r.block_part(ids.iron_crop, Crop);
    r.block_part(ids.obsidian_crop, Crop);
    r.block_part(ids.nether_quartz_crop, Crop);
    r.block_part(ids.glowstone_crop, Crop);
    r.block_part(ids.redstone_crop, Crop);
    r.block_part(ids.sculk_crop, Crop);
    r.block_part(ids.gold_crop, Crop);
    r.block_part(ids.lapis_lazuli_crop, Crop);
    r.block_part(ids.diamond_crop, Crop);
    r.block_part(ids.emerald_crop, Crop);
    r.block_part(ids.netherite_crop, Crop);
    r.block_part(ids.prismarine_crop, Crop);
    r.block_part(ids.nature_crop, Crop);
    let _ = IDS.set(ids);
}

/// `MysticalCropBlock`'s two bone-meal answers, attached to the package's crops.
///
/// Horizon asks a mod block's own three questions ahead of the `BonemealableBlock` its
/// template would give it (`horizon-world/src/level/bonemeal.rs`, `grow_crop`), which is the
/// order the retired bundle injected at.
struct Crop;

#[mod_api::horizon_part]
impl BlockPart for Crop {
    /// `MysticalCropBlock.isValidBonemealTarget` (vanilla `CropBlock`'s `!isMaxAge`): a young
    /// crop takes the meal, a ripe one refuses it and the meal is kept. Asked on both sides,
    /// and the jar's answer does not depend on the side.
    fn is_valid_bonemeal_target(
        &self,
        level: LevelSide<'_>,
        event: &mut IsValidBonemealTargetEvent,
    ) -> Option<bool> {
        let age = age_of(level, event.state)?;
        Some(!runtime::is_ripe(age))
    }

    /// `MysticalCropBlock.isBonemealSuccess`: always false, so a meal spent on a young crop
    /// grows nothing, as in the jar.
    fn is_bonemeal_success(
        &self,
        _level: &mut dyn LevelRandomHost,
        event: &mut IsBonemealSuccessEvent,
    ) {
        event.success = false;
    }
}

/// The `age` of `state` when it is the inferium crop, else `None`.
///
/// The block's Part is only asked about this block, so the name check is a guard against a
/// state table that moved, not a decision.
fn age_of(level: LevelSide<'_>, state: BlockState) -> Option<u8> {
    let level: &dyn LevelHost = match level {
        LevelSide::Server(level) | LevelSide::Client(level) => level,
    };
    age_in(&level.state_string(state)?)
}

/// The `age` in a serialized state (`mysticalagriculture:inferium_crop[age=3]`).
fn age_in(text: &str) -> Option<u8> {
    let (name, properties) = text.split_once('[')?;
    if name != runtime::CROP
        && name != runtime::STONE_CROP
        && name != runtime::DIRT_CROP
        && name != runtime::WOOD_CROP
        && name != runtime::ICE_CROP
        && name != runtime::DEEPSLATE_CROP
        && name != runtime::COAL_CROP
        && name != runtime::AMETHYST_CROP
        && name != runtime::COPPER_CROP
        && name != runtime::IRON_CROP
        && name != runtime::OBSIDIAN_CROP
        && name != runtime::NETHER_QUARTZ_CROP
        && name != runtime::GLOWSTONE_CROP
        && name != runtime::REDSTONE_CROP
        && name != runtime::SCULK_CROP
        && name != runtime::GOLD_CROP
        && name != runtime::LAPIS_LAZULI_CROP
        && name != runtime::DIAMOND_CROP
        && name != runtime::EMERALD_CROP
        && name != runtime::NETHERITE_CROP
        && name != runtime::PRISMARINE_CROP
        && name != runtime::NATURE_CROP
    {
        return None;
    }
    properties
        .strip_suffix(']')?
        .split(',')
        .find_map(|entry| entry.strip_prefix("age="))
        .and_then(|age| age.parse().ok())
}

/// Which of this package's crops broke: the inferium crop rolls its own
/// override formula, the resource crops (stone, dirt, wood, ice, deepslate,
/// coal, amethyst, copper, iron, obsidian, nether quartz, glowstone, redstone, sculk, gold, lapis lazuli, diamond, emerald, netherite, prismarine, nature) the generic `MysticalCropBlock` formula with their own
/// essence/seed pair.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum BrokenCrop {
    Inferium,
    Resource { essence: ItemKey, seeds: ItemKey },
}

/// `InferiumCropBlock.getDrops` / `MysticalCropBlock.getDrops` for a broken crop: replace
/// the rolled list with the jar's own essence and seeds, read from the farmland under it
/// (the content's loot table is the plain-farmland fallback a game without this mod rolls).
pub(super) fn on_loot_drops(host: &mut dyn ServerHost, event: &mut LootDropsEvent<'_>) {
    let Some(ids) = IDS.get() else {
        return;
    };
    let Some((pos, state)) = event.context.block else {
        return;
    };
    let broken = if state.block() == ids.crop {
        BrokenCrop::Inferium
    } else if state.block() == ids.stone_crop {
        BrokenCrop::Resource {
            essence: ids.stone_essence,
            seeds: ids.stone_seeds,
        }
    } else if state.block() == ids.dirt_crop {
        BrokenCrop::Resource {
            essence: ids.dirt_essence,
            seeds: ids.dirt_seeds,
        }
    } else if state.block() == ids.wood_crop {
        BrokenCrop::Resource {
            essence: ids.wood_essence,
            seeds: ids.wood_seeds,
        }
    } else if state.block() == ids.ice_crop {
        BrokenCrop::Resource {
            essence: ids.ice_essence,
            seeds: ids.ice_seeds,
        }
    } else if state.block() == ids.deepslate_crop {
        BrokenCrop::Resource {
            essence: ids.deepslate_essence,
            seeds: ids.deepslate_seeds,
        }
    } else if state.block() == ids.coal_crop {
        BrokenCrop::Resource {
            essence: ids.coal_essence,
            seeds: ids.coal_seeds,
        }
    } else if state.block() == ids.amethyst_crop {
        BrokenCrop::Resource {
            essence: ids.amethyst_essence,
            seeds: ids.amethyst_seeds,
        }
    } else if state.block() == ids.copper_crop {
        BrokenCrop::Resource {
            essence: ids.copper_essence,
            seeds: ids.copper_seeds,
        }
    } else if state.block() == ids.iron_crop {
        BrokenCrop::Resource {
            essence: ids.iron_essence,
            seeds: ids.iron_seeds,
        }
    } else if state.block() == ids.obsidian_crop {
        BrokenCrop::Resource {
            essence: ids.obsidian_essence,
            seeds: ids.obsidian_seeds,
        }
    } else if state.block() == ids.nether_quartz_crop {
        BrokenCrop::Resource {
            essence: ids.nether_quartz_essence,
            seeds: ids.nether_quartz_seeds,
        }
    } else if state.block() == ids.glowstone_crop {
        BrokenCrop::Resource {
            essence: ids.glowstone_essence,
            seeds: ids.glowstone_seeds,
        }
    } else if state.block() == ids.redstone_crop {
        BrokenCrop::Resource {
            essence: ids.redstone_essence,
            seeds: ids.redstone_seeds,
        }
    } else if state.block() == ids.sculk_crop {
        BrokenCrop::Resource {
            essence: ids.sculk_essence,
            seeds: ids.sculk_seeds,
        }
    } else if state.block() == ids.gold_crop {
        BrokenCrop::Resource {
            essence: ids.gold_essence,
            seeds: ids.gold_seeds,
        }
    } else if state.block() == ids.lapis_lazuli_crop {
        BrokenCrop::Resource {
            essence: ids.lapis_lazuli_essence,
            seeds: ids.lapis_lazuli_seeds,
        }
    } else if state.block() == ids.diamond_crop {
        BrokenCrop::Resource {
            essence: ids.diamond_essence,
            seeds: ids.diamond_seeds,
        }
    } else if state.block() == ids.emerald_crop {
        BrokenCrop::Resource {
            essence: ids.emerald_essence,
            seeds: ids.emerald_seeds,
        }
    } else if state.block() == ids.netherite_crop {
        BrokenCrop::Resource {
            essence: ids.netherite_essence,
            seeds: ids.netherite_seeds,
        }
    } else if state.block() == ids.prismarine_crop {
        BrokenCrop::Resource {
            essence: ids.prismarine_essence,
            seeds: ids.prismarine_seeds,
        }
    } else if state.block() == ids.nature_crop {
        BrokenCrop::Resource {
            essence: ids.nature_essence,
            seeds: ids.nature_seeds,
        }
    } else {
        return;
    };
    let Some(age) = age_of_state(host, state) else {
        return;
    };
    let Some(level) = host.level(event.context.dimension) else {
        return;
    };
    let ground = ground_below(host, level, pos);
    // A young crop draws nothing (the jar returns before either roll), so the level's stream
    // is only drawn from when the jar would draw: the extra-essence roll, then the seed's.
    let harvest_of = |roll: &mut dyn FnMut() -> f64| match broken {
        BrokenCrop::Inferium => runtime::harvest(age, ground, runtime::SECONDARY_SEED_DROPS, roll),
        BrokenCrop::Resource { .. } => {
            runtime::harvest_resource(age, ground, runtime::SECONDARY_SEED_DROPS, roll)
        }
    };
    let harvest = if runtime::is_ripe(age) {
        let harvest = level.with_random(host, |random| {
            let mut roll = || random.next_double();
            harvest_of(&mut roll)
        });
        let Some(harvest) = harvest else {
            return;
        };
        harvest
    } else {
        harvest_of(&mut || 0.0)
    };

    let (essence_item, seeds_item) = match broken {
        BrokenCrop::Inferium => (ids.essence, ids.seeds),
        BrokenCrop::Resource { essence, seeds } => (essence, seeds),
    };
    let drops = &mut *event.drops;
    drops.clear();
    if harvest.essence > 0
        && let Some(stack) = ItemStack::new(essence_item, harvest.essence)
    {
        drops.push(stack);
    }
    if harvest.seeds > 0
        && let Some(stack) = ItemStack::new(seeds_item, harvest.seeds)
    {
        drops.push(stack);
    }
}

/// The crop's `age`, read from the host's own state table (the loot hook is given the state
/// itself, not a level to format it through).
fn age_of_state(host: &dyn Host, state: BlockState) -> Option<u8> {
    let metadata = host.block_states();
    let age = state.property(&metadata, AGE).ok().flatten()?;
    age.parse().ok()
}

/// The block under the crop, as the drop rules read it: an unloaded cell, an out-of-height
/// position or an unreadable state is plain ground.
fn ground_below(host: &dyn Host, level: LevelRef, [x, y, z]: [i32; 3]) -> Ground {
    let Some(state) = level.block_state(host, [x, y - 1, z]) else {
        return Ground::Plain;
    };
    let metadata = host.block_states();
    match metadata.name(state.block()) {
        Ok(name) => Ground::from_block(name),
        Err(_) => Ground::Plain,
    }
}
