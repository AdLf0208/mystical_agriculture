// The pure inferium crop/essence rules, read from Mystical Agriculture 8.0.29
// (`MysticalCropBlock.getDrops`, `InferiumCropBlock.getDrops`,
// `Crop.getSecondaryChance`, `CropTier`). This file is both the standalone
// Cargo library and the injected `game::mysticalagriculture` module; the game
// side glue lives in `support.rs`.

/// The inferium crop block this slice ships.
pub const CROP: &str = "mysticalagriculture:inferium_crop";
/// The essence the crop drops when ripe.
pub const ESSENCE: &str = "mysticalagriculture:inferium_essence";
/// The seed the crop drops at every age.
pub const SEEDS: &str = "mysticalagriculture:inferium_seeds";
/// The tier-1 stone crop block (`MysticalCropBlock`, not `InferiumCropBlock`).
pub const STONE_CROP: &str = "mysticalagriculture:stone_crop";
/// The stone crop's harvest item: its essence item, not its crafting material
/// (`minecraft:stone` is the material, `ModCrops.java:29`).
pub const STONE_ESSENCE: &str = "mysticalagriculture:stone_essence";
/// The stone crop's seed item.
pub const STONE_SEEDS: &str = "mysticalagriculture:stone_seeds";
/// The tier-1 dirt crop block (`MysticalCropBlock`, `ModCrops.java:30`).
pub const DIRT_CROP: &str = "mysticalagriculture:dirt_crop";
/// The dirt crop's harvest item: its essence item.
pub const DIRT_ESSENCE: &str = "mysticalagriculture:dirt_essence";
/// The dirt crop's seed item.
pub const DIRT_SEEDS: &str = "mysticalagriculture:dirt_seeds";
/// The tier-1 wood crop block (`MysticalCropBlock`, `ModCrops.java:31`).
pub const WOOD_CROP: &str = "mysticalagriculture:wood_crop";
/// The wood crop's harvest item: its essence item.
pub const WOOD_ESSENCE: &str = "mysticalagriculture:wood_essence";
/// The wood crop's seed item.
pub const WOOD_SEEDS: &str = "mysticalagriculture:wood_seeds";
/// The tier-1 ice crop block (`MysticalCropBlock`, `ModCrops.java:32`).
pub const ICE_CROP: &str = "mysticalagriculture:ice_crop";
/// The ice crop's harvest item: its essence item.
pub const ICE_ESSENCE: &str = "mysticalagriculture:ice_essence";
/// The ice crop's seed item.
pub const ICE_SEEDS: &str = "mysticalagriculture:ice_seeds";
/// The tier-1 deepslate crop block (`MysticalCropBlock`, `ModCrops.java:33`).
pub const DEEPSLATE_CROP: &str = "mysticalagriculture:deepslate_crop";
/// The deepslate crop's harvest item: its essence item.
pub const DEEPSLATE_ESSENCE: &str = "mysticalagriculture:deepslate_essence";
/// The deepslate crop's seed item.
pub const DEEPSLATE_SEEDS: &str = "mysticalagriculture:deepslate_seeds";
/// The tier-2 coal crop block (`MysticalCropBlock`, `ModCrops.java:38`).
pub const COAL_CROP: &str = "mysticalagriculture:coal_crop";
/// The coal crop's harvest item: its essence item.
pub const COAL_ESSENCE: &str = "mysticalagriculture:coal_essence";
/// The coal crop's seed item.
pub const COAL_SEEDS: &str = "mysticalagriculture:coal_seeds";
/// The tier-2 amethyst crop block (`MysticalCropBlock`, `ModCrops.java:41`).
pub const AMETHYST_CROP: &str = "mysticalagriculture:amethyst_crop";
/// The amethyst crop's harvest item: its essence item.
pub const AMETHYST_ESSENCE: &str = "mysticalagriculture:amethyst_essence";
/// The amethyst crop's seed item.
pub const AMETHYST_SEEDS: &str = "mysticalagriculture:amethyst_seeds";
/// The tier-3 copper crop block (`MysticalCropBlock`, `ModCrops.java:53`).
pub const COPPER_CROP: &str = "mysticalagriculture:copper_crop";
/// The copper crop's harvest item: its essence item.
pub const COPPER_ESSENCE: &str = "mysticalagriculture:copper_essence";
/// The copper crop's seed item.
pub const COPPER_SEEDS: &str = "mysticalagriculture:copper_seeds";
/// The tier-3 iron crop block (`MysticalCropBlock`, `ModCrops.java:52`).
pub const IRON_CROP: &str = "mysticalagriculture:iron_crop";
/// The iron crop's harvest item: its essence item.
pub const IRON_ESSENCE: &str = "mysticalagriculture:iron_essence";
/// The iron crop's seed item.
pub const IRON_SEEDS: &str = "mysticalagriculture:iron_seeds";
/// The tier-3 obsidian crop block (`MysticalCropBlock`, `ModCrops.java:57`).
pub const OBSIDIAN_CROP: &str = "mysticalagriculture:obsidian_crop";
/// The obsidian crop's harvest item: its essence item.
pub const OBSIDIAN_ESSENCE: &str = "mysticalagriculture:obsidian_essence";
/// The obsidian crop's seed item.
pub const OBSIDIAN_SEEDS: &str = "mysticalagriculture:obsidian_seeds";
/// The tier-3 nether quartz crop block (`MysticalCropBlock`, `ModCrops.java:54`).
pub const NETHER_QUARTZ_CROP: &str = "mysticalagriculture:nether_quartz_crop";
/// The nether quartz crop's harvest item: its essence item.
pub const NETHER_QUARTZ_ESSENCE: &str = "mysticalagriculture:nether_quartz_essence";
/// The nether quartz crop's seed item.
pub const NETHER_QUARTZ_SEEDS: &str = "mysticalagriculture:nether_quartz_seeds";
/// The tier-3 glowstone crop block (`MysticalCropBlock`, `ModCrops.java:55`).
pub const GLOWSTONE_CROP: &str = "mysticalagriculture:glowstone_crop";
/// The glowstone crop's harvest item: its essence item.
pub const GLOWSTONE_ESSENCE: &str = "mysticalagriculture:glowstone_essence";
/// The glowstone crop's seed item.
pub const GLOWSTONE_SEEDS: &str = "mysticalagriculture:glowstone_seeds";
/// The tier-3 redstone crop block (`MysticalCropBlock`, `ModCrops.java:56`).
pub const REDSTONE_CROP: &str = "mysticalagriculture:redstone_crop";
/// The redstone crop's harvest item: its essence item.
pub const REDSTONE_ESSENCE: &str = "mysticalagriculture:redstone_essence";
/// The redstone crop's seed item.
pub const REDSTONE_SEEDS: &str = "mysticalagriculture:redstone_seeds";
/// The tier-3 sculk crop block (`MysticalCropBlock`, `ModCrops.java:59`).
pub const SCULK_CROP: &str = "mysticalagriculture:sculk_crop";
/// The sculk crop's harvest item: its essence item.
pub const SCULK_ESSENCE: &str = "mysticalagriculture:sculk_essence";
/// The sculk crop's seed item.
pub const SCULK_SEEDS: &str = "mysticalagriculture:sculk_seeds";
/// The tier-4 gold crop block (`MysticalCropBlock`, `ModCrops.java:67`).
pub const GOLD_CROP: &str = "mysticalagriculture:gold_crop";
/// The gold crop's harvest item: its essence item.
pub const GOLD_ESSENCE: &str = "mysticalagriculture:gold_essence";
/// The gold crop's seed item.
pub const GOLD_SEEDS: &str = "mysticalagriculture:gold_seeds";
/// The tier-4 lapis lazuli crop block (`MysticalCropBlock`, `ModCrops.java:68`).
pub const LAPIS_LAZULI_CROP: &str = "mysticalagriculture:lapis_lazuli_crop";
/// The lapis lazuli crop's harvest item: its essence item.
pub const LAPIS_LAZULI_ESSENCE: &str = "mysticalagriculture:lapis_lazuli_essence";
/// The lapis lazuli crop's seed item.
pub const LAPIS_LAZULI_SEEDS: &str = "mysticalagriculture:lapis_lazuli_seeds";
/// The tier-5 diamond crop block (`MysticalCropBlock`, `ModCrops.java:76`).
pub const DIAMOND_CROP: &str = "mysticalagriculture:diamond_crop";
/// The diamond crop's harvest item: its essence item.
pub const DIAMOND_ESSENCE: &str = "mysticalagriculture:diamond_essence";
/// The diamond crop's seed item.
pub const DIAMOND_SEEDS: &str = "mysticalagriculture:diamond_seeds";
/// The tier-5 emerald crop block (`MysticalCropBlock`, `ModCrops.java:77`).
pub const EMERALD_CROP: &str = "mysticalagriculture:emerald_crop";
/// The emerald crop's harvest item: its essence item.
pub const EMERALD_ESSENCE: &str = "mysticalagriculture:emerald_essence";
/// The emerald crop's seed item.
pub const EMERALD_SEEDS: &str = "mysticalagriculture:emerald_seeds";
/// The tier-5 netherite crop block (`MysticalCropBlock`, `ModCrops.java:78`).
pub const NETHERITE_CROP: &str = "mysticalagriculture:netherite_crop";
/// The netherite crop's harvest item: its essence item.
pub const NETHERITE_ESSENCE: &str = "mysticalagriculture:netherite_essence";
/// The netherite crop's seed item.
pub const NETHERITE_SEEDS: &str = "mysticalagriculture:netherite_seeds";
/// The tier-3 prismarine crop block (`MysticalCropBlock`, `ModCrops.java:58`).
pub const PRISMARINE_CROP: &str = "mysticalagriculture:prismarine_crop";
/// The prismarine crop's harvest item: its essence item.
pub const PRISMARINE_ESSENCE: &str = "mysticalagriculture:prismarine_essence";
/// The prismarine crop's seed item.
pub const PRISMARINE_SEEDS: &str = "mysticalagriculture:prismarine_seeds";
/// The tier-2 nature crop block (`MysticalCropBlock`, `ModCrops.java:35`).
pub const NATURE_CROP: &str = "mysticalagriculture:nature_crop";
/// The nature crop's harvest item: its essence item.
pub const NATURE_ESSENCE: &str = "mysticalagriculture:nature_essence";
/// The nature crop's seed item.
pub const NATURE_SEEDS: &str = "mysticalagriculture:nature_seeds";
/// The tier-2 dye crop block (`MysticalCropBlock`, `ModCrops.java:36`).
pub const DYE_CROP: &str = "mysticalagriculture:dye_crop";
/// The dye crop's harvest item: its essence item.
pub const DYE_ESSENCE: &str = "mysticalagriculture:dye_essence";
/// The dye crop's seed item.
pub const DYE_SEEDS: &str = "mysticalagriculture:dye_seeds";
/// The tier-2 nether crop block (`MysticalCropBlock`, `ModCrops.java:37`).
pub const NETHER_CROP: &str = "mysticalagriculture:nether_crop";
/// The nether crop's harvest item: its essence item.
pub const NETHER_ESSENCE: &str = "mysticalagriculture:nether_essence";
/// The nether crop's seed item.
pub const NETHER_SEEDS: &str = "mysticalagriculture:nether_seeds";
/// The tier-2 coral crop block (`MysticalCropBlock`, `ModCrops.java:39`).
pub const CORAL_CROP: &str = "mysticalagriculture:coral_crop";
/// The coral crop's harvest item: its essence item.
pub const CORAL_ESSENCE: &str = "mysticalagriculture:coral_essence";
/// The coral crop's seed item.
pub const CORAL_SEEDS: &str = "mysticalagriculture:coral_seeds";
/// The tier-2 honey crop block (`MysticalCropBlock`, `ModCrops.java:40`).
pub const HONEY_CROP: &str = "mysticalagriculture:honey_crop";
/// The honey crop's harvest item: its essence item.
pub const HONEY_ESSENCE: &str = "mysticalagriculture:honey_essence";
/// The honey crop's seed item.
pub const HONEY_SEEDS: &str = "mysticalagriculture:honey_seeds";
/// The tier-4 end crop block (`MysticalCropBlock`, `ModCrops.java:69`).
pub const END_CROP: &str = "mysticalagriculture:end_crop";
/// The end crop's harvest item: its essence item.
pub const END_ESSENCE: &str = "mysticalagriculture:end_essence";
/// The end crop's seed item.
pub const END_SEEDS: &str = "mysticalagriculture:end_seeds";
/// The tier-4 experience crop block (`MysticalCropBlock`, `ModCrops.java:70`).
pub const EXPERIENCE_CROP: &str = "mysticalagriculture:experience_crop";
/// The experience crop's harvest item: its essence item.
pub const EXPERIENCE_ESSENCE: &str = "mysticalagriculture:experience_essence";
/// The experience crop's seed item.
pub const EXPERIENCE_SEEDS: &str = "mysticalagriculture:experience_seeds";
/// The tier-ELEMENTAL air crop block (`MysticalCropBlock`, `ModCrops.java:12`).
pub const AIR_CROP: &str = "mysticalagriculture:air_crop";
/// The air crop's harvest item: its essence item.
pub const AIR_ESSENCE: &str = "mysticalagriculture:air_essence";
/// The air crop's seed item.
pub const AIR_SEEDS: &str = "mysticalagriculture:air_seeds";
/// The tier-ELEMENTAL earth crop block (`MysticalCropBlock`, `ModCrops.java:13`).
pub const EARTH_CROP: &str = "mysticalagriculture:earth_crop";
/// The earth crop's harvest item: its essence item.
pub const EARTH_ESSENCE: &str = "mysticalagriculture:earth_essence";
/// The earth crop's seed item.
pub const EARTH_SEEDS: &str = "mysticalagriculture:earth_seeds";
/// The tier-ELEMENTAL water crop block (`MysticalCropBlock`, `ModCrops.java:14`).
pub const WATER_CROP: &str = "mysticalagriculture:water_crop";
/// The water crop's harvest item: its essence item.
pub const WATER_ESSENCE: &str = "mysticalagriculture:water_essence";
/// The water crop's seed item.
pub const WATER_SEEDS: &str = "mysticalagriculture:water_seeds";
/// The tier-ELEMENTAL fire crop block (`MysticalCropBlock`, `ModCrops.java:15`).
pub const FIRE_CROP: &str = "mysticalagriculture:fire_crop";
/// The fire crop's harvest item: its essence item.
pub const FIRE_ESSENCE: &str = "mysticalagriculture:fire_essence";
/// The fire crop's seed item.
pub const FIRE_SEEDS: &str = "mysticalagriculture:fire_seeds";
/// The tier-4 soulium crop block (`MysticalCropBlock`, `ModCrops.java:110`).
pub const SOULIUM_CROP: &str = "mysticalagriculture:soulium_crop";
/// The soulium crop's harvest item: its essence item, not its crafting
/// material (`mysticalagriculture:soulium_dust` is the material).
pub const SOULIUM_ESSENCE: &str = "mysticalagriculture:soulium_essence";
/// The soulium crop's seed item.
pub const SOULIUM_SEEDS: &str = "mysticalagriculture:soulium_seeds";
/// Vanilla `CropBlock.MAX_AGE` for the wheat template (8 ages, 0 through 7).
pub const MAX_AGE: u8 = 7;
/// Mystical Agriculture's `secondarySeedDrops` common-config default.
pub const SECONDARY_SEED_DROPS: bool = true;
/// `CropTier`'s base secondary-seed chance (`api/crop/CropTier.java:51`).
const SECONDARY_BASE_CHANCE: f64 = 0.1;
/// The extra chance a tier's own effective farmland adds (`Crop.getSecondaryChance`).
const EFFECTIVE_FARMLAND_BONUS: f64 = 0.1;
/// `InferiumCropBlock`'s extra-essence chance on an even tier above 1.
const EVEN_TIER_EXTRA_CHANCE: f64 = 0.5;

/// What stands under the crop, as the drop rules read it.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Ground {
    /// Vanilla farmland, dirt, anything without an essence tier.
    Plain,
    /// An essence farmland of the given tier (1 inferium through 5 supremium).
    Essence { tier: u8 },
}

impl Ground {
    /// The ground an essence farmland block id names; every other block is plain.
    #[must_use]
    pub fn from_block(block: &str) -> Self {
        let tier = match block {
            "mysticalagriculture:inferium_farmland" => 1,
            "mysticalagriculture:prudentium_farmland" => 2,
            "mysticalagriculture:tertium_farmland" => 3,
            "mysticalagriculture:imperium_farmland" => 4,
            "mysticalagriculture:supremium_farmland" => 5,
            _ => return Self::Plain,
        };
        Self::Essence { tier }
    }

    /// `Crop.getSecondaryChance`: the tier's 0.1 base on an essence farmland,
    /// plus 0.1 when that farmland is the crop's own tier's effective
    /// farmland (`CropTier.isEffectiveFarmland`). Tier 1's effective farmland
    /// is inferium farmland, so a tier-1 crop reaches 0.2 there.
    fn secondary_chance(self, crop_tier: u8) -> f64 {
        match self {
            Self::Plain => 0.0,
            Self::Essence { tier } => {
                let mut chance = SECONDARY_BASE_CHANCE;
                if tier == crop_tier {
                    chance += EFFECTIVE_FARMLAND_BONUS;
                }
                chance
            }
        }
    }
}

/// The stacks a broken crop leaves.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Harvest {
    /// The crop's own harvest item (inferium essence, stone essence), 0 below age 7.
    pub essence: u32,
    /// The crop's seeds, 1 or 2.
    pub seeds: u32,
}

/// Whether `age` is the ripe stage.
#[must_use]
pub fn is_ripe(age: u8) -> bool {
    age >= MAX_AGE
}

/// `MysticalCropBlock.getDrops` / `InferiumCropBlock.getDrops`, in the jar's
/// draw order: below age 7 one seed and no essence; at age 7 the essence from
/// the ground, then the secondary-seed roll when the config allows it.
pub fn harvest(
    age: u8,
    ground: Ground,
    secondary_seed_drops: bool,
    mut roll: impl FnMut() -> f64,
) -> Harvest {
    if !is_ripe(age) {
        return Harvest {
            essence: 0,
            seeds: 1,
        };
    }

    let essence = match ground {
        Ground::Plain => 1,
        Ground::Essence { tier } => {
            // `(int)(0.5 * tier + 0.5)`: the base yield, rounded up at the half.
            let mut essence = (0.5 * f64::from(tier) + 0.5) as u32;
            // InferiumCropBlock: a half chance of one more above tier 1 on an even tier.
            if tier > 1 && tier % 2 == 0 && roll() < EVEN_TIER_EXTRA_CHANCE {
                essence += 1;
            }
            essence
        }
    };

    let mut seeds = 1;
    // InferiumCropBlock is registered as CropTier.ONE (ModCrops.java INFERIUM).
    if secondary_seed_drops && roll() < ground.secondary_chance(1) {
        seeds = 2;
    }

    Harvest { essence, seeds }
}

/// `MysticalCropBlock.getDrops` for a generic resource crop (the stone crop,
/// slice 8): below age 7 one seed and no essence; at age 7 one essence, with
/// a second essence when the first roll beats the ground's secondary chance
/// for this crop's tier (that roll is *not* gated by the secondary-seed
/// config), then a second seed on the same chance when the config allows it.
/// This differs from [`harvest`]: the inferium override scales the essence by
/// the ground's tier instead. The jar's final fertilized-essence roll (10%) is
/// not drawn: this package does not carry `fertilized_essence` (recorded
/// deviation, as in the sibling `mysticalagradditions` port); being last, it
/// cannot change either count here. Draw order is the jar's: essence roll,
/// then seed roll.
pub fn harvest_resource(
    age: u8,
    ground: Ground,
    crop_tier: u8,
    secondary_seed_drops: bool,
    mut roll: impl FnMut() -> f64,
) -> Harvest {
    if !is_ripe(age) {
        return Harvest {
            essence: 0,
            seeds: 1,
        };
    }

    let chance = ground.secondary_chance(crop_tier);
    let mut essence = 1;
    if roll() < chance {
        essence = 2;
    }
    let mut seeds = 1;
    if secondary_seed_drops && roll() < chance {
        seeds = 2;
    }

    Harvest { essence, seeds }
}

/// The capsule ingredient's kind and component id: the mod's own namespaced
/// ingredient (`ModIngredientTypes.CROP_COMPONENT` in the jar) and the XP
/// component it matches (`ModDataComponentTypes.EXPERIENCE_CAPSULE`).
pub const CAPSULE_INGREDIENT: &str = "mysticalagriculture:experience_capsule";
/// The XP component the capsule stack carries, by the same id.
pub const CAPSULE_COMPONENT: &str = "mysticalagriculture:experience_capsule";
/// `ExperienceCapsuleUtils.MAX_XP_POINTS`: the most XP one capsule holds.
pub const CAPSULE_MAX_XP: i64 = 1200;
/// The field of the ingredient JSON naming the XP the material must carry.
pub const CAPSULE_XP: &str = "xp";

/// `CropComponentIngredient.testComponents` for the EXPERIENCE crop's material:
/// the capsule's XP component must equal the recipe's required amount exactly
/// (a 0-XP capsule is not the 1200-XP seed material), compared by value so the
/// NBT width of either side does not matter, and bounded by the jar's maximum.
#[must_use]
pub fn capsule_matches_xp(required: i64, carried: Option<i64>) -> bool {
    (0..=CAPSULE_MAX_XP).contains(&required) && carried == Some(required)
}

/// The inferium growth accelerator block (`ModBlocks.java:76`,
/// `new GrowthAcceleratorBlock(9, CropTier.ONE.getTextColor())`).
pub const GROWTH_ACCELERATOR: &str = "mysticalagriculture:inferium_growth_accelerator";
/// The inferium accelerator's range: `GrowthAcceleratorBlock(9, …)`'s first
/// argument (`ModBlocks.java:76`).
pub const GROWTH_ACCELERATOR_RANGE: i32 = 9;
/// `ModConfigs.GROWTH_ACCELERATOR_COOLDOWN`'s default, in seconds
/// (`common` config, `defineInRange("growthAcceleratorCooldown", 10, 1, …)`).
pub const GROWTH_ACCELERATOR_COOLDOWN: u32 = 10;

/// The prudentium growth accelerator block (`ModBlocks.java:77`,
/// `new GrowthAcceleratorBlock(18, CropTier.TWO.getTextColor())`).
pub const PRUDENTIUM_GROWTH_ACCELERATOR: &str = "mysticalagriculture:prudentium_growth_accelerator";
/// The prudentium accelerator's range: `GrowthAcceleratorBlock(18, …)`'s first
/// argument (`ModBlocks.java:77`).
pub const PRUDENTIUM_GROWTH_ACCELERATOR_RANGE: i32 = 18;

/// The tertium growth accelerator block (`ModBlocks.java:78`,
/// `new GrowthAcceleratorBlock(27, CropTier.THREE.getTextColor())`).
pub const TERTIUM_GROWTH_ACCELERATOR: &str = "mysticalagriculture:tertium_growth_accelerator";
/// The tertium accelerator's range: `GrowthAcceleratorBlock(27, …)`'s first
/// argument (`ModBlocks.java:78`).
pub const TERTIUM_GROWTH_ACCELERATOR_RANGE: i32 = 27;

pub const IMPERIUM_GROWTH_ACCELERATOR: &str = "mysticalagriculture:imperium_growth_accelerator";
/// The imperium accelerator's range: `GrowthAcceleratorBlock(36, …)`'s first
/// argument (`ModBlocks.java:79`).
pub const IMPERIUM_GROWTH_ACCELERATOR_RANGE: i32 = 36;

/// The supremium growth accelerator block (`ModBlocks.java:80`,
/// `new GrowthAcceleratorBlock(45, CropTier.FIVE.getTextColor())`).
pub const SUPREMIUM_GROWTH_ACCELERATOR: &str = "mysticalagriculture:supremium_growth_accelerator";
/// The supremium accelerator's range: `GrowthAcceleratorBlock(45, …)`'s first
/// argument (`ModBlocks.java:80`).
pub const SUPREMIUM_GROWTH_ACCELERATOR_RANGE: i32 = 45;

/// The scan range of a growth accelerator by its block id: upstream gives each
/// tier block its own constructor argument (9, 18, 27, 36, 45, 54), so the range
/// travels with the block, never as one shared constant. `None` for a block
/// that is not an accelerator.
#[must_use]
pub fn accelerator_range(block: &str) -> Option<i32> {
    match block {
        GROWTH_ACCELERATOR => Some(GROWTH_ACCELERATOR_RANGE),
        PRUDENTIUM_GROWTH_ACCELERATOR => Some(PRUDENTIUM_GROWTH_ACCELERATOR_RANGE),
        TERTIUM_GROWTH_ACCELERATOR => Some(TERTIUM_GROWTH_ACCELERATOR_RANGE),
        IMPERIUM_GROWTH_ACCELERATOR => Some(IMPERIUM_GROWTH_ACCELERATOR_RANGE),
        SUPREMIUM_GROWTH_ACCELERATOR => Some(SUPREMIUM_GROWTH_ACCELERATOR_RANGE),
        _ => None,
    }
}

/// The offsets above the accelerator that `GrowthAcceleratorBlock.tick` scans:
/// `BlockPos.betweenClosedStream(pos.above(2), pos.offset(0, range + 2, 0))`,
/// both ends included (a vertical column, not a radius).
#[must_use]
pub fn scan_offsets(range: i32) -> core::ops::RangeInclusive<i32> {
    2..=(range + 2)
}

/// `GrowthAcceleratorBlock.getTickRate`: `(int)(cooldown × variance) × 20` ticks,
/// with `variance = Math.random() × (1.1 - 0.9) + 0.9` - a 0.9..1.1 draw, so the
/// default cooldown 10 is 180 or 200 ticks (220 needs a draw of exactly 1.0).
/// The Java `(int)` cast truncates; `roll` is the port's level-random draw in
/// `[0, 1)`.
#[must_use]
pub fn tick_rate(cooldown: u32, roll: f64) -> i32 {
    let variance = 0.9 + roll * (1.1 - 0.9);
    (f64::from(cooldown) * variance) as i32 * 20
}

/// The first scanned offset (in [`scan_offsets`] order) whose block is
/// bonemealable - upstream's `findFirst` over the column.
#[must_use]
pub fn first_target(range: i32, mut bonemealable: impl FnMut(i32) -> bool) -> Option<i32> {
    scan_offsets(range).find(|offset| bonemealable(*offset))
}

/// One age step for the block the accelerator random-ticks, never past the
/// crops' maximum age 7 (`MAX_AGE`): `None` at a ripe crop.
#[must_use]
pub fn next_age(age: u8) -> Option<u8> {
    (age < MAX_AGE).then_some(age + 1)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn harvest_with(age: u8, ground: Ground, seed_drops: bool, values: &[f64]) -> Harvest {
        let queue = std::cell::RefCell::new(std::collections::VecDeque::from(values.to_vec()));
        harvest(age, ground, seed_drops, || {
            queue.borrow_mut().pop_front().unwrap_or(0.0)
        })
    }

    #[test]
    fn a_young_crop_drops_one_seed_and_no_essence() {
        for (age, ground) in [
            (0, Ground::Plain),
            (6, Ground::Plain),
            (6, Ground::Essence { tier: 5 }),
        ] {
            let mut draws = 0;
            let got = harvest(age, ground, SECONDARY_SEED_DROPS, || {
                draws += 1;
                0.0
            });
            assert_eq!(
                got,
                Harvest {
                    essence: 0,
                    seeds: 1
                },
                "age {age}"
            );
            assert_eq!(draws, 0, "age {age} must not draw");
        }
    }

    #[test]
    fn a_ripe_crop_on_plain_farmland_drops_one_essence_and_one_seed() {
        // Plain ground has no secondary chance, so even a 0.0 roll is not
        // below it and the seed count stays 1.
        assert_eq!(
            harvest_with(MAX_AGE, Ground::Plain, SECONDARY_SEED_DROPS, &[0.0, 0.0]),
            Harvest {
                essence: 1,
                seeds: 1
            }
        );
    }

    #[test]
    fn inferium_farmland_gives_a_fifth_chance_of_a_second_seed() {
        assert_eq!(
            harvest_with(MAX_AGE, Ground::Essence { tier: 1 }, true, &[0.19]),
            Harvest {
                essence: 1,
                seeds: 2
            }
        );
        assert_eq!(
            harvest_with(MAX_AGE, Ground::Essence { tier: 1 }, true, &[0.2]),
            Harvest {
                essence: 1,
                seeds: 1
            }
        );
    }

    #[test]
    fn the_secondary_seed_config_off_keeps_one_seed() {
        assert_eq!(
            harvest_with(MAX_AGE, Ground::Essence { tier: 1 }, false, &[0.0]),
            Harvest {
                essence: 1,
                seeds: 1
            }
        );
    }

    #[test]
    fn a_higher_essence_tier_raises_the_essence_yield() {
        // A 0.9 roll fails the even tier's extra-essence chance, so this is
        // the base yield: floor(0.5 * tier + 0.5).
        for (tier, want) in [(1, 1), (2, 1), (3, 2), (4, 2), (5, 3)] {
            assert_eq!(
                harvest_with(MAX_AGE, Ground::Essence { tier }, false, &[0.9]),
                Harvest {
                    essence: want,
                    seeds: 1
                },
                "tier {tier}"
            );
        }
    }

    #[test]
    fn an_even_tier_above_one_has_a_half_chance_of_one_more_essence() {
        assert_eq!(
            harvest_with(MAX_AGE, Ground::Essence { tier: 4 }, false, &[0.49]),
            Harvest {
                essence: 3,
                seeds: 1
            }
        );
        assert_eq!(
            harvest_with(MAX_AGE, Ground::Essence { tier: 4 }, false, &[0.5]),
            Harvest {
                essence: 2,
                seeds: 1
            }
        );
    }

    #[test]
    fn the_extra_essence_roll_precedes_the_seed_roll() {
        // Tier 4 on tier-4 farmland draws for the extra essence first, then
        // for the 0.1 secondary seed. With 0.9 then 0.05: no extra essence,
        // but a second seed. The reverse order would give 3 essence and 1 seed.
        assert_eq!(
            harvest_with(MAX_AGE, Ground::Essence { tier: 4 }, true, &[0.9, 0.05]),
            Harvest {
                essence: 2,
                seeds: 2
            }
        );
    }

    #[test]
    fn every_essence_farmland_id_maps_to_its_tier() {
        for (block, tier) in [
            ("mysticalagriculture:inferium_farmland", 1),
            ("mysticalagriculture:prudentium_farmland", 2),
            ("mysticalagriculture:tertium_farmland", 3),
            ("mysticalagriculture:imperium_farmland", 4),
            ("mysticalagriculture:supremium_farmland", 5),
        ] {
            assert_eq!(
                Ground::from_block(block),
                Ground::Essence { tier },
                "{block}"
            );
        }
        assert_eq!(Ground::from_block("minecraft:farmland"), Ground::Plain);
        assert_eq!(
            Ground::from_block("mysticalagriculture:inferium_block"),
            Ground::Plain
        );
    }

    #[test]
    fn only_age_seven_is_ripe() {
        assert!(!is_ripe(0));
        assert!(!is_ripe(6));
        assert!(is_ripe(7));
    }

    #[test]
    fn a_young_resource_crop_drops_one_seed_and_draws_nothing() {
        let mut draws = 0;
        let got = harvest_resource(6, Ground::Essence { tier: 1 }, 1, true, || {
            draws += 1;
            0.0
        });
        assert_eq!(
            got,
            Harvest {
                essence: 0,
                seeds: 1
            }
        );
        assert_eq!(draws, 0);
    }

    #[test]
    fn a_ripe_resource_crop_on_plain_farmland_drops_one_essence_and_one_seed() {
        // Plain ground's secondary chance is 0, so even a 0.0 roll is not below it.
        assert_eq!(
            harvest_resource(MAX_AGE, Ground::Plain, 1, SECONDARY_SEED_DROPS, || 0.0),
            Harvest {
                essence: 1,
                seeds: 1
            }
        );
    }

    #[test]
    fn a_resource_crop_on_its_effective_farmland_can_double_both_drops() {
        // Tier-1 ground is a tier-1 crop's effective farmland: chance 0.2.
        let queue = std::cell::RefCell::new(std::collections::VecDeque::from([0.19, 0.19]));
        assert_eq!(
            harvest_resource(MAX_AGE, Ground::Essence { tier: 1 }, 1, true, || {
                queue.borrow_mut().pop_front().unwrap_or(0.99)
            }),
            Harvest {
                essence: 2,
                seeds: 2
            }
        );
        assert_eq!(
            harvest_resource(MAX_AGE, Ground::Essence { tier: 1 }, 1, true, || 0.2),
            Harvest {
                essence: 1,
                seeds: 1
            }
        );
    }

    #[test]
    fn a_resource_crop_does_not_scale_essence_by_ground_tier() {
        // The generic formula, unlike the inferium override: tier-3 ground
        // gives chance 0.1, not the inferium base of 2 essence.
        assert_eq!(
            harvest_resource(MAX_AGE, Ground::Essence { tier: 3 }, 1, true, || 0.5),
            Harvest {
                essence: 1,
                seeds: 1
            }
        );
        assert_eq!(
            harvest_resource(MAX_AGE, Ground::Essence { tier: 3 }, 1, true, || 0.09),
            Harvest {
                essence: 2,
                seeds: 2
            }
        );
    }

    #[test]
    fn a_tier_five_resource_crop_draws_on_supremium_farmland() {
        // The tier-5 crops (diamond, emerald) share the generic formula:
        // supremium farmland is the tier-5 crop's own effective farmland, so
        // the secondary chance is 0.2 for both the essence and the seed roll:
        // 0.19 doubles both, 0.2 doubles neither.
        let queue = std::cell::RefCell::new(std::collections::VecDeque::from([0.19, 0.19]));
        assert_eq!(
            harvest_resource(MAX_AGE, Ground::Essence { tier: 5 }, 5, true, || {
                queue.borrow_mut().pop_front().unwrap_or(0.99)
            }),
            Harvest {
                essence: 2,
                seeds: 2
            }
        );
        assert_eq!(
            harvest_resource(MAX_AGE, Ground::Essence { tier: 5 }, 5, true, || 0.2),
            Harvest {
                essence: 1,
                seeds: 1
            }
        );
    }

    #[test]
    fn a_resource_crop_on_its_own_tier_farmland_gets_the_effective_bonus() {
        // Upstream Crop.getSecondaryChance adds 0.1 when the block below is the
        // crop's own tier's effective farmland (CropTier.isEffectiveFarmland):
        // a tier-2 crop on prudentium farmland has 0.2, so a 0.15 roll doubles
        // both drops. On tertium farmland the same crop has only the 0.1 base.
        assert_eq!(
            harvest_resource(MAX_AGE, Ground::Essence { tier: 2 }, 2, true, || 0.15),
            Harvest {
                essence: 2,
                seeds: 2
            }
        );
        assert_eq!(
            harvest_resource(MAX_AGE, Ground::Essence { tier: 3 }, 2, true, || 0.15),
            Harvest {
                essence: 1,
                seeds: 1
            }
        );
    }

    #[test]
    fn the_resource_essence_roll_is_not_gated_by_the_seed_config() {
        // Config off: the essence roll still draws (and can double the
        // essence), the seed roll does not draw at all.
        let mut draws = 0;
        let got = harvest_resource(MAX_AGE, Ground::Essence { tier: 1 }, 1, false, || {
            draws += 1;
            0.0
        });
        assert_eq!(
            got,
            Harvest {
                essence: 2,
                seeds: 1
            }
        );
        assert_eq!(draws, 1);
    }

    #[test]
    fn the_capsule_ingredient_matches_its_exact_xp_by_value() {
        // Upstream's CropComponentIngredient compares the DataComponentMap
        // entry by value: the 1200-XP capsule is the seed material and a 0-XP
        // one is not. The value is compared numerically, so the NBT width the
        // stack happens to use (Byte/Short/Int/Long) does not matter.
        assert!(capsule_matches_xp(1200, Some(1200)));
        assert!(!capsule_matches_xp(1200, Some(0)));
        assert!(!capsule_matches_xp(1200, Some(1199)));
        assert!(!capsule_matches_xp(1200, None));
        assert!(capsule_matches_xp(0, Some(0)));
        // The jar's MAX_XP_POINTS bounds what a capsule may require.
        assert!(!capsule_matches_xp(1201, Some(1201)));
        assert!(!capsule_matches_xp(-1, Some(-1)));
    }

    #[test]
    fn the_inferium_accelerator_scans_a_column_two_to_eleven_blocks_above() {
        // GrowthAcceleratorBlock.tick: betweenClosed(pos.above(2), pos.offset(0, range + 2, 0))
        // with inferium's range 9 -> a vertical column y+2 ..= y+11 (10 cells).
        let offsets = scan_offsets(GROWTH_ACCELERATOR_RANGE);
        assert_eq!(offsets, 2..=11);
        assert_eq!(offsets.count(), 10);
        // The range is the constructor's first argument, not a half-width.
        assert_eq!(scan_offsets(0), 2..=2);
        assert_eq!(scan_offsets(1), 2..=3);
    }

    #[test]
    fn the_tick_rate_is_the_cooldown_times_the_variance_times_twenty() {
        // getTickRate: (int)(10 * (0.9 + roll * 0.2)) * 20. The cast truncates, so
        // a draw below 0.5 gives 9 * 20 and one at or above 0.5 gives 10 * 20
        // (220 needs a draw of exactly 1.0, which the level random never makes).
        assert_eq!(tick_rate(10, 0.0), 180);
        assert_eq!(tick_rate(10, 0.499), 180);
        assert_eq!(tick_rate(10, 0.5), 200);
        assert_eq!(tick_rate(10, 0.999), 200);
        // The cast applies before the x20, so a cooldown of 20 spans 360..=400.
        assert_eq!(tick_rate(20, 0.0), 360);
        assert_eq!(tick_rate(20, 0.5), 400);
    }

    #[test]
    fn the_first_bonemealable_cell_of_the_column_is_the_target() {
        assert_eq!(first_target(9, |offset| offset == 4), Some(4));
        assert_eq!(first_target(9, |_| false), None);
        // Scan order: the nearest bonemealable cell wins, not the last.
        assert_eq!(
            first_target(9, |offset| offset == 3 || offset == 5),
            Some(3)
        );
        // Cells outside 2..=11 are never scanned.
        assert_eq!(first_target(9, |offset| offset == 12), None);
        assert_eq!(first_target(9, |offset| offset == 1), None);
    }

    #[test]
    fn one_acceleration_step_advances_an_age_but_not_past_seven() {
        assert_eq!(next_age(0), Some(1));
        assert_eq!(next_age(3), Some(4));
        assert_eq!(next_age(6), Some(7));
        assert_eq!(next_age(7), None);
    }

    #[test]
    fn the_prudentium_accelerator_scans_a_column_two_to_twenty_blocks_above() {
        // ModBlocks.java:77 GrowthAcceleratorBlock(18, …): betweenClosed(pos.above(2),
        // pos.offset(0, range + 2, 0)) -> a vertical column y+2 ..= y+20 (19 cells).
        let offsets = scan_offsets(PRUDENTIUM_GROWTH_ACCELERATOR_RANGE);
        assert_eq!(offsets.clone(), 2..=20);
        assert_eq!(offsets.count(), 19);
        // A crop at 20 is in range, one at 21 is not.
        assert_eq!(
            first_target(PRUDENTIUM_GROWTH_ACCELERATOR_RANGE, |offset| offset == 20),
            Some(20)
        );
        assert_eq!(
            first_target(PRUDENTIUM_GROWTH_ACCELERATOR_RANGE, |offset| offset == 21),
            None
        );
    }

    #[test]
    fn the_tertium_accelerator_scans_a_column_two_to_twenty_nine_blocks_above() {
        // ModBlocks.java:78 GrowthAcceleratorBlock(27, …): betweenClosed(pos.above(2),
        // pos.offset(0, range + 2, 0)) -> a vertical column y+2 ..= y+29 (28 cells).
        // The range is read back through the block table, as the ticking part does.
        let range = accelerator_range(TERTIUM_GROWTH_ACCELERATOR)
            .expect("the tertium accelerator block has a range");
        let offsets = scan_offsets(range);
        assert_eq!(offsets.clone(), 2..=29);
        assert_eq!(offsets.count(), 28);
        // A crop at 29 is in range, one at 30 is not.
        assert_eq!(first_target(range, |offset| offset == 29), Some(29));
        assert_eq!(first_target(range, |offset| offset == 30), None);
    }

    #[test]
    fn the_imperium_accelerator_scans_a_column_two_to_thirty_eight_blocks_above() {
        // ModBlocks.java:79 GrowthAcceleratorBlock(36, …): betweenClosed(pos.above(2),
        // pos.offset(0, range + 2, 0)) -> a vertical column y+2 ..= y+38 (37 cells).
        // The range is read back through the block table, as the ticking part does.
        let range = accelerator_range("mysticalagriculture:imperium_growth_accelerator")
            .expect("the imperium accelerator block has a range");
        let offsets = scan_offsets(range);
        assert_eq!(offsets.clone(), 2..=38);
        assert_eq!(offsets.count(), 37);
        // A crop at 38 is in range, one at 39 is not.
        assert_eq!(first_target(range, |offset| offset == 38), Some(38));
        assert_eq!(first_target(range, |offset| offset == 39), None);
    }

    #[test]
    fn the_supremium_accelerator_scans_a_column_two_to_forty_seven_blocks_above() {
        // ModBlocks.java:80 GrowthAcceleratorBlock(45, …): betweenClosed(pos.above(2),
        // pos.offset(0, range + 2, 0)) -> a vertical column y+2 ..= y+47 (46 cells).
        // The range is read back through the block table, as the ticking part does.
        let range = accelerator_range("mysticalagriculture:supremium_growth_accelerator")
            .expect("the supremium accelerator block has a range");
        let offsets = scan_offsets(range);
        assert_eq!(offsets.clone(), 2..=47);
        assert_eq!(offsets.count(), 46);
        // A crop at 47 is in range, one at 48 is not.
        assert_eq!(first_target(range, |offset| offset == 47), Some(47));
        assert_eq!(first_target(range, |offset| offset == 48), None);
    }

    #[test]
    fn each_accelerator_tier_reads_its_own_range() {
        // The range is the block's own constructor argument, not one shared constant.
        assert_eq!(
            accelerator_range(GROWTH_ACCELERATOR),
            Some(GROWTH_ACCELERATOR_RANGE)
        );
        assert_eq!(
            accelerator_range(PRUDENTIUM_GROWTH_ACCELERATOR),
            Some(PRUDENTIUM_GROWTH_ACCELERATOR_RANGE)
        );
        assert_eq!(
            accelerator_range(TERTIUM_GROWTH_ACCELERATOR),
            Some(TERTIUM_GROWTH_ACCELERATOR_RANGE)
        );
        assert_eq!(
            accelerator_range("mysticalagriculture:imperium_growth_accelerator"),
            Some(36)
        );
        assert_eq!(
            accelerator_range("mysticalagriculture:supremium_growth_accelerator"),
            Some(45)
        );
        assert_ne!(
            PRUDENTIUM_GROWTH_ACCELERATOR_RANGE,
            GROWTH_ACCELERATOR_RANGE
        );
        assert_ne!(
            TERTIUM_GROWTH_ACCELERATOR_RANGE,
            PRUDENTIUM_GROWTH_ACCELERATOR_RANGE
        );
        assert_eq!(accelerator_range("mysticalagriculture:inferium_crop"), None);
    }
}
