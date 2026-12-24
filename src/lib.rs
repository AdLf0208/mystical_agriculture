//! Mystical Agriculture for Horizon — slice 1: the inferium crop, its drops and its
//! bone-meal refusal; slice 8 adds the tier-1 stone crop, slice 9 the tier-1 dirt
//! crop, slice 10 the tier-1 wood crop, slice 11 the tier-1 ice crop and slice 12 the
//! tier-1 deepslate crop, slice 13 the tier-2 coal crop, slice 14 the tier-2 amethyst
//! crop, slice 15 the tier-3 copper crop, slice 16
//! the tier-3 iron crop, slice 17 the tier-3 obsidian crop, slice 18 the tier-3 nether
//! quartz crop, slice 19 the tier-3 glowstone crop, slice 20 the tier-3 redstone crop
//! and slice 21 the tier-3 sculk crop (all the generic
//! `MysticalCropBlock` formula, [`runtime::harvest_resource`]); slice 29 adds the
//! tier-2 nature crop, slice 32 the tier-2 coral crop, slice 33 the tier-2
//! honey crop, slice 34 the tier-4 end crop, slice 35 the tier-4 experience
//! crop, slices 36–39 the four ELEMENTAL crops (air, earth, water, fire) and
//! slice 40 the tier-4 soulium crop. Slice 45 adds the inferium growth
//! accelerator, the port's first machine: a plain block with a self-rescheduling
//! scheduled tick (`GrowthAcceleratorBlock` has no block entity) that steps the
//! first bonemealable block in the column above it.
//!
//! Upstream (see `FINDINGS.md`) is `MysticalCropBlock`/`InferiumCropBlock`: a crop on the
//! wheat template whose `getDrops` rolls its own essence and seeds from the farmland under
//! it, and whose `isBonemealSuccess` always says no. The rules — the harvest formula, the
//! secondary-seed chance per farmland tier, ripeness — live in [`runtime`], a plain module
//! with no `mod_api` types, so `cargo test` exercises them without the game. [`support`] is
//! the glue: the block Part and the loot hook, through typed hosts and events.
//!
//! # Where the retired container's hooks went
//!
//! The 2026-11-17 mod-API merge (#16941, launcher ≥ 0.2.70) retired `.hnmod`: the plan, the
//! injection points and the per-hook helper files are gone, and a hook is a typed method or,
//! for a moment that belongs to one block, a Part. The mapping is:
//!
//! | `.hnmod` hook (API) | here |
//! |---|---|
//! | `loot_drops` (75) HEAD helper `loot_drops.rs` | [`Hooks::loot_drops`] — a global hook: the broken block is `event.context.block`, the dimension `event.context.dimension` |
//! | `is_valid_bonemeal_target` (72) HEAD helper `bonemeal_target.rs` | [`BlockPart::is_valid_bonemeal_target`](mod_api::BlockPart::is_valid_bonemeal_target) on the crop's own Part, so no id check |
//! | `is_bonemeal_success` (72) HEAD helper `bonemeal_success.rs` | [`BlockPart::is_bonemeal_success`](mod_api::BlockPart::is_bonemeal_success) on the same Part |
//! | the `content_root` injection and `embedded_content.rs` | gone: one flat `.hmod` carries `assets/` and `data/` itself |
//! | `[[module]] runtime` | `pub mod runtime` |
//! | `[[module]] state` (`support.rs`) | `mod support` |
//!
//! The carried content is declared by this same package, so `register` resolves the crop,
//! the essence and the seeds by id and attaches the Part; a missing id refuses the mod at
//! load instead of failing silently at the first break.
pub mod runtime;
mod support;

use mod_api::{
    self, ComponentTypesEvent, DataLoadContext, Hooks, IngredientEvent, IngredientTestEvent,
    LoopContext, LootDropsEvent, Registrar, RegistrationContext, ServerHost,
};

/// The mod has no settings: what it keeps is the content's own ids, resolved once.
#[derive(Default)]
struct Mod;

#[mod_api::horizon_mod]
impl Hooks for Mod {
    /// Resolve the ids the rules compare and attach the crop's bone-meal Part.
    fn register(&self, r: &mut dyn Registrar, _context: &RegistrationContext) {
        support::register(r);
    }

    /// Declare the experience capsule's XP component, `mysticalagriculture:experience_capsule`
    /// (an integer NBT component; upstream `ModDataComponentTypes.EXPERIENCE_CAPSULE`,
    /// `ExperienceCapsuleUtils.MAX_XP_POINTS` = 1200), so a capsule stack can carry it, the
    /// carried item declaration can default it to 0, and the carried seed recipe can match
    /// the 1200-XP capsule the crop's material is (`ModCrops.java:70`).
    fn component_types(&self, _context: &RegistrationContext, event: &mut ComponentTypesEvent<'_>) {
        event
            .types
            .push("mysticalagriculture:experience_capsule".to_owned());
    }

    /// The load-time half of the capsule ingredient: name the one item the
    /// EXPERIENCE crop's material can match.
    fn ingredient(&self, _context: &dyn DataLoadContext, event: &mut IngredientEvent<'_>) {
        support::on_ingredient(event);
    }

    /// The match-time half: accept only a capsule whose XP component equals the
    /// amount the recipe requires (upstream's `CropComponentIngredient`).
    fn ingredient_test(&self, _context: &dyn LoopContext, event: &mut IngredientTestEvent<'_>) {
        support::on_ingredient_test(event);
    }

    /// A block broke: an inferium crop drops the jar's essence and seeds, rolled from the
    /// farmland under it, not the plain-farmland table the content ships as a fallback.
    fn loot_drops(&self, host: &mut dyn ServerHost, event: &mut LootDropsEvent<'_>) {
        support::on_loot_drops(host, event);
    }
}
