# Mystical Agriculture → Horizon

Ported from **Mystical Agriculture 1.21.1-8.0.29** (`BlakeBr0/MysticalAgriculture`,
MIT), Minecraft Java 1.21.1 NeoForge, read from
`ports/_shared/upstream/mysticalagriculture` at commit
`f38a092852538905de72a999f462936b71181554` (`Release 8.0.29`). The upstream
source and the jar were read for behaviour and assets only; the Rust is a
clean-room rewrite. Local-only until publishing is approved
(ARCHITECTURE.md §8).

**Licence: MIT** (`license="MIT"` in the jar's `META-INF/neoforge.mods.toml`;
MIT text © 2018 BlakeBr0 from the upstream `LICENSE`) → **rank 0, permissive**,
publishable under MIT with this source once the maintainer approves. `LICENSE`
(both copyright lines) and `LICENSE-NOTICE.md` (provenance) travel **inside** the
package and are carried into the `.hmod`.

**Format: the SDK package (2026-11-18), version 0.2.0.** This port was migrated
from the retired `.hnmod` container (0.1.0, PR **#886**) to the flat SDK package;
see [`## Migration to the SDK format`](#migration-to-the-sdk-format) for the
recipe, the file map and the traps. `src/runtime.rs` is **byte-identical** to the
retired `mixins/mysticalagriculture/runtime.rs` (sha256
`555e64425477fa8cb63a203aa95e5b80455d39d9ac53c3a2598274d250eaf6b9`), including
the file inside the package.

## Approach (from the pin's `docs/modpacks.md`)

- **Class `content`, tier `machines`** (`ports/ledger.csv` row 331; provenance
  `ports/_shared/source-map/atm10-sources.csv`). This job is **slice 1 of the
  `content` half**: carried-over content (the crop block, its stages, its
  textures/models, the items, the recipes) + the logic half its jar's code
  needs (the drop formula and the bone-meal refusal). No block entity, menu,
  screen or capability is built here — those belong to the mod's machines and
  are listed as gaps.
- **Why now:** rank 0, core parent of `mysticalagradditions` (one pending mod
  depends on it), #3 by dependency weight in `port_queue.py`'s licence-first
  order.
- **Carry-over vs agent port:** the crop's assets, models, blockstate, lang
  keys, item models and the two recipes are carried (byte-identical from the
  exact ATM10 jar, see `tools/carry_content.py`); the drop rules and the
  bone-meal answer are the agent port.

## Slice 1 — the inferium crop/essence loop

- `mysticalagriculture:inferium_crop` on the `minecraft:wheat` template:
  `age` 0..7, vanilla crop growth on farmland, the jar's 4-pixel outline
  (declared, with an explicit empty collision table), light-9 survival.
- `mysticalagriculture:inferium_seeds` plants the crop on farmland through the
  item's `block` declaration (the crop block has `item: false`).
- `mysticalagriculture:inferium_essence` and `inferium_ingot` items;
  `prosperity_ingot` is carried only as the ingot recipe's other ingredient.
- Recipes: seeds = 8 essence + 1 wheat seed (shaped); ingot = 1 prosperity
  ingot + 2 essence (shapeless).
- Drops (the jar's `InferiumCropBlock.getDrops`, in `runtime::harvest`): a
  young crop gives 1 seed; a ripe one gives 1..2 seeds (0.2 on inferium
  farmland, 0 on plain) and 1..3 essence by the essence farmland's tier. The
  content loot table is the plain-farmland fallback; `loot_drops` replaces it
  with the farmland-aware result.
- Bone meal: the crop's Part answers `Some(age < 7)` and `success = false`, so a
  meal is spent and the crop does not grow, as upstream.

### Hooks → methods (the whole behaviour's surface)

| `.hnmod` (retired) | SDK package |
|---|---|
| `[[module]] runtime` (`runtime.rs`) | `pub mod runtime` |
| `[[module]] state` (`support.rs`) | `mod support` |
| `[[injection]] hook = "loot_drops"`, kind HEAD, `loot_drops.rs` → `support::on_loot_drops(game, context, drops)` | [`Hooks::loot_drops`]: `event.context` (a `LootDrops`) + `event.drops` (`&mut Vec<ItemStack>`) |
| `[[injection]] hook = "is_valid_bonemeal_target"`, HEAD, `bonemeal_target.rs` | [`BlockPart::is_valid_bonemeal_target`] on the crop's Part → `Option<bool>` |
| `[[injection]] hook = "is_bonemeal_success"`, HEAD, `bonemeal_success.rs` | [`BlockPart::is_bonemeal_success`] on the same Part → sets `event.success` |
| `[[injection]] target = "horizon_client::game::mods::content_root"` + `embedded_content.rs` | **gone**: `assets/` + `data/` are in the package |
| `game.native_level_random(dimension)` | `LevelRef::with_random(host, …)` + `RandomSource::next_double` |
| `game.pack.assets.registry.state(..)` / `world.block(..)` | `BlockState::property(&host.block_states(), "age")`, `LevelRef::block_state(host, pos)` and `BlockMetadata::name` |

The rules (age/ripeness, the farmland tiers, the draw order) stay in
`src/runtime.rs`, unit-tested there; `src/lib.rs` is the `impl Hooks` and
`src/support.rs` is the glue, with no number of its own.

### Deliberate deviations

- Growth is the pin's wheat-template random tick, not a native growth hook:
  the jar's `MysticalCropBlock.randomTick` does nothing but call
  `super.randomTick` (its `canGrow` is always true for inferium). The e2e
  proves the stage advance is random-tick driven (speed 0 holds, then ages
  0→7).
- The two RNG draws come from the level's own random
  (`LevelRef::with_random`) instead of Java's `Math.random()`; the jar's draw
  order is preserved and a young crop draws nothing at all.
- The seed item uses a plain item template plus `block` instead of
  `ItemNameBlockItem`: no vanilla seed behaviour, and the crop is not in
  `minecraft:villager_plantable_seeds`, so farmers do not plant it (gap).
- No config file: `secondarySeedDrops` is the default `true`; the inferium
  crop never drops fertilized essence (the jar's own override) and
  `requiresEffectiveFarmland` cannot matter for inferium.
- The `inferium_crop` item does not exist (the jar's seed item is the block's
  item); the crop block is not in a creative tab in this slice.
- The ingot's prosperity-ingot prerequisite has no acquisition path here
  (prosperity ore/worldgen is a later slice); the item and the recipe are
  carried so the chain is exact, and the harness gives the ingot.

### Gaps (next slices)

- Cruxes, the remaining crops and their seed-crafting recipes.
  Tiers 1–5 essence/farmland are carried (slices 3–7), the tier-1 stone, dirt,
  wood, ice and deepslate crops (slices 8–12) and the tier-2 coal crop
  (slice 13); tiers 2–5 have no crops/seeds upstream beyond coal (see
  slice 4), and no essence crux exists in the jar for tier 5
  (gate-tier5.log; crux stays a next-row gap). The coal-essence conversions
  (stone 20, deepslate 20, charcoal 12, coal 12) are carried since slice 13;
  the infusion/reprocessor seed recipes stay blocked on their unported machines.
- Inferium farmland and essence farmland tiers (crafting, moisture,
  watering-can refill) — the drop formula already accepts them
  (`runtime::Ground`), and only the pure tests exercise the tiers today.
- Machines: growth accelerators, seed reprocessor, infuser, reprocessor, soul
  jars, essence vessel; their block entities, menus and screens.
- Tools/armor/weapons, infusion/enchantment, mob soul collection, ore
  worldgen, Patchouli guide, config, Jade/Curios integrations.
- No creative tab, no villager planting, no block-colour tint registration for
  the mature flower (the model's `tintindex` gets no mod colour).
- ~~**The in-game e2e has not been re-run in the SDK format**~~ — **closed in slice 2**: the
  launcher-built game at `0a875da` runs `tools/e2e.sh` (`PASS` + `EXIT:0`, `SELFTEST=1`
  `EXIT:1`), see §Slice 2. `horizon-launcher` is not on `PATH`; the campaign's
  `ports/tools/launcher-game.sh` installs 0.2.92 and builds/exports the game for the pin.
- The drop hook **replaces** the rolled list, so a third mod's addition to the
  same crop's drops (a loot modifier) is dropped too — the retired hook did the
  same and the jar has no such interaction to copy.

## Slice 2 — the carried loot table in 26.3's dialect, and the first SDK in-game leg

*Slice 2 of the port, version **0.2.1**, SDK nightly **`0a875da91dbb0fdcb7ba8c42c11341aa229af51a`**
(the campaign pin; 0.2.0 was built at `0b14f8a`), mixins `e59da9094f0c…`, game 26.3.*

**Why this slice.** Two lines drove it. The gap list said *"The in-game e2e has not been
re-run in the SDK format"*, and the 2026-11-20 parity ruling says *"every loot table /
tag / worldgen family is exercised"* — the carried `inferium_crop` table had never been
rolled in game, and it was written in 1.21.1's spelling: `"conditions": [ {…} ]` arrays
and `minecraft:block_state_property`. Nothing was invented: the family is the table the
jar's `getDrops` fallback already describes (`FINDINGS.md`), and it is content + a
harness, not a new machine — inside the tier.

### The red proof (data-dialect test, before the fix)

`tools/data_shape.py` is the family's unit test: it reads every carried recipe and loot
table and refuses 1.21.1's dialect. Against the shipped 0.2.0 tree
(`ports/_shared/evidence/mysticalagriculture/loot-red.log`, exit 1):

```
  ok   data/mysticalagriculture/recipe/inferium_ingot.json: crafting_shapeless, bare item/tag strings
  ok   data/mysticalagriculture/recipe/inferium_seeds.json: crafting_shaped, bare item/tag strings
  FAIL data/mysticalagriculture/loot_table/blocks/inferium_crop.json: 1.21.1 loot table — pool 0: "bonus_rolls": 0.0 (26.3 has no such key)
  FAIL data/mysticalagriculture/loot_table/blocks/inferium_crop.json: 1.21.1 loot table — pool 0: "rolls": 1.0 (26.3 spells an integral roll 1)
  FAIL data/mysticalagriculture/loot_table/blocks/inferium_crop.json: 1.21.1 loot table — pool 0.entries[0].children[0]: "conditions": [{"type": "minecraft:block_state_property", "block": "mysticalagriculture:inferium_crop", "properties": {"age": "7"}}] (26.3 uses "condition": {...})
  FAIL data/mysticalagriculture/loot_table/blocks/inferium_crop.json: 1.21.1 loot table — pool 1: "conditions": [{"type": "minecraft:block_state_property", "block": "mysticalagriculture:inferium_crop", "properties": {"age": "7"}}] (26.3 uses "condition": {...})
  FAIL data/mysticalagriculture/loot_table/blocks/inferium_crop.json: 1.21.1 loot table — pool 1: "bonus_rolls": 0.0 (26.3 has no such key)
  FAIL data/mysticalagriculture/loot_table/blocks/inferium_crop.json: 1.21.1 loot table — pool 1: "rolls": 1.0 (26.3 spells an integral roll 1)
data shape: 3 file(s) checked, 6 1.21.1 problem(s); the shape to copy is data/minecraft/loot_table/blocks/{acacia_button,wheat}.json in the prepared 26.3 resources
```

### The fix, and what 26.3's own tables say

`tools/carry_content.py`'s `CROP_LOOT` (the generator, so `--check` stays honest) now
emits the shape the prepared 26.3 resources use for all 1201 block tables, read from
`data/minecraft/loot_table/blocks/wheat.json` (the crop) and `acacia_button.json`
(a pool): a singular `"condition": {"type": "minecraft:match_block", "blocks": …,
"state": {"age": "7"}}` on the item entry and on the pool, no `bonus_rolls`, and an
integral `rolls: 1`. The sibling `ports/mysticalagradditions` uses the same shape for its
seven crops, and `horizon/docs/modpacks.md` §4 ("Loot registered in code") is the ruling:
a table carried for a code-registered drop is written **in 26.3's shape**, with vanilla's
`match_block` condition for a state-dependent entry. Green run (`loot-green.log`, exit 0),
and the carry still matches the jar
(`carry_content.py --check` → `40 files, 0 pending`, jar sha1 `4a774506…`):

```
  ok   data/mysticalagriculture/loot_table/blocks/inferium_crop.json: 26.3 loot table (singular condition, match_block, rolls 1)
  ok   data/mysticalagriculture/recipe/inferium_ingot.json: crafting_shapeless, bare item/tag strings
  ok   data/mysticalagriculture/recipe/inferium_seeds.json: crafting_shaped, bare item/tag strings
data shape: 3 recipe/loot file(s), every one in the 26.3 dialect
```

### The reported 0-drop did **not** reproduce at this pin (measured, not assumed)

The slice was briefed with a confirmed defect: *"`inferium_crop.json` uses the 1.21.1
array form … so that block/crop drops nothing"*. The data was converted, but the symptom
does not hold at `0a875da`, and the port records the measurement instead of repeating the
claim: **the legacy spelling still rolls correctly in this pin's own game.** The evidence
is `e2e-table-legacy-dialect.log` — the *published 0.2.0 package's* bytes
(sha256 `0d6c7606…caee`, data digest `60ea27b5…`), mounted content-only and broken in game:

```
{"scenario":"table age=7","block":"minecraft:air","block_before":"mysticalagriculture:inferium_crop[age=7]","drops":{"mysticalagriculture:inferium_essence":1,"mysticalagriculture:inferium_seeds":1}}
{"scenario":"table age=0","block":"minecraft:air","block_before":"mysticalagriculture:inferium_crop[age=0]","drops":{"mysticalagriculture:inferium_seeds":1}}
```

So at this pin the loot roller accepts `"conditions"` arrays and
`block_state_property` — measured in the pin's own game above, and matching the
campaign tree's reader (`crates/horizon-items/src/items.rs`, the `LootTable::conditions`
helper, which reads both `condition` and `conditions`). The conversion is therefore
**dialect parity with 26.3's own data**, not a behaviour repair: the table rolled 1
essence + 1 seed before and after. Whatever dropped 0 for `modularrouters` is not this
file's spelling; a table that carries a different key or a mod-kind condition is the
likelier cause and belongs to that port's evidence. The data-shape check stays in the
port so a future carry cannot reintroduce the 1.21.1 spelling unnoticed.

### How the table is rolled in game at all

A native package's `loot_drops` hook replaces the crop's rolled drops, and the pin
refuses a native package as a content candidate —
`horizon-mod-package/src/selection.rs`:

> Native packages are not content candidates, even through a development path: their
> canonical source and compiled identity are owned by the engine.

So the table can only be exercised with the code absent. `tools/e2e.sh`'s `TABLE=1` leg
stages a **content-only copy** of the delivered `.hmod` (`assets/` + `data/` verbatim,
`[native]` cut from the manifest) and mounts it with `--dev-mod` on the unmodded Nightly
(`CONTROL_GAME`). The staging compares every copied file with the tree's, so the claim is
about the delivered bytes:

```
bdb1fb31d9b6d5db40e8057626cfdd0541b01418ef7345be33badbce432e38d1  …/mysticalagriculture.hmod
content-only copy of …: 40 file(s), data sha256 2d205bd32caf5f93f43571fd93b86f20cbfed86c5d5178ec4c8cedfde699ed32
  the tree's data/ is the same 40 file(s): sha256 2d205bd32caf5f93f43571fd93b86f20cbfed86c5d5178ec4c8cedfde699ed32
```

### The legs (0.2.1, pin `0a875da`)

| Leg | Log | Result |
|---|---|---|
| native (the package compiled in) | `mysticalagriculture-e2e/e2e-default.log` | `PASS` + `EXIT:0` |
| native, `SELFTEST=1` (must fail) | `e2e-selftest.log` | `FAIL: the age-7 crop dropped 1 essence (selftest expects 0)` + `EXIT:1` |
| carried table, code absent (`TABLE=1`) | `e2e-table.log` | `PASS` + `EXIT:0` |
| carried table, `SELFTEST=1` (must fail) | `e2e-table-selftest.log` | `FAIL: the table's age-7 crop dropped 1 essence (selftest expects 0)` + `EXIT:1` |
| legacy dialect (the 0.2.0 package's bytes) | `e2e-table-legacy-dialect.log` | `PASS` + `EXIT:0` — the finding above |

Native transcript, 0.2.1 at `0a875da`:

```
crop PASS: ages 0..7 read back
seed planting PASS: inferium_crop[age=0] placed; a stick places nothing
control PASS: random_tick_speed 0 keeps ages 0 and 3 for 300 ticks
growth PASS after 20 ticks: age 0->3 and age 3->4
our crop PASS: age 0 after bone meal, meal 8 -> 7
wheat control PASS: bone meal grew vanilla wheat to age 5
{"scenario":"age=7","block":"minecraft:air","block_before":"mysticalagriculture:inferium_crop[age=7]","drops":{"mysticalagriculture:inferium_essence":1,"mysticalagriculture:inferium_seeds":1}}
{"scenario":"age=0","block":"minecraft:air","block_before":"mysticalagriculture:inferium_crop[age=0]","drops":{"mysticalagriculture:inferium_seeds":1}}
{"scenario":"wheat age=7","block":"minecraft:air","block_before":"minecraft:wheat[age=7]","drops":{"minecraft:wheat":1,"minecraft:wheat_seeds":3}}
loot PASS: age 7 -> 1 essence + 1 seeds; age 0 -> 0 essence + 1 seeds; wheat -> 1
8 essence + 1 wheat seed -> inferium_seeds -> {"count": 1, "item": "mysticalagriculture:inferium_seeds", "slot": 200}
8 essence + 1 stick -> nothing -> null
1 prosperity ingot + 2 essence -> inferium_ingot -> {"count": 1, "item": "mysticalagriculture:inferium_ingot", "slot": 200}
1 prosperity ingot + 2 wheat seeds -> nothing -> null
recipe PASS: inferium_seeds (shaped) and inferium_ingot (shapeless); wrong-ingredient controls stay empty
unknown ids refused
PASS: …
EXIT:0
```

The recipe assertion now also proves the **ingredients were consumed** (the parity rule's
other half): `craft_check.py` gives exactly the recipe's amounts and, after taking the
product, fails on any leftover of `consumed=()`.

### Coverage (this slice's families)

| Family | Status |
|---|---|
| crop block, ages 0..7 | tested — native leg, registry phase (setblock + read-back) |
| seeds item places the crop | tested — planting phase, plus the stick control |
| random-tick growth | tested — growth phase (`random_tick_speed 0` holds, 400 advances) |
| bone-meal refusal | tested — bone-meal phase + vanilla wheat differential |
| harvest drops via the hook | tested — harvest phase, ripe/young/vanilla |
| **the carried loot table, code absent** | tested — `TABLE=1` leg + its `SELFTEST=1` |
| the two recipes, output + consumption | tested — craft_check output, inventory take, no leftover |
| every block/item id round-trips; unknown ids refused | tested — controls phase |
| tiers 2–5, essence farmland, cruxes, ~120 crops | not ported — next slices (gap list above) |
| machines (infuser, reprocessor, growth accelerators, soul jars) | not ported — tier `machines` work not started |
| tools/armour, infusion, mob souls, ore worldgen, Patchouli, config | not ported |
| creative tab, villager planting, flower block tint | not ported — content/client follow-ups |

## Migration to the SDK format

*Pins for this migration: SDK nightly
**`0b14f8acfd97fa2c750e42795249dcc981178ca4`** (2026-11-18), mixins
**`e59da9094f0c2fdda6c627fe9eff22dec6a906f0`**, launcher 0.2.78,
`cargo-horizon-mod` from `horizon-rust/horizon@main` (`448cd693`). The recipe's
origin is `ports/imfast/notes.md`; this port follows it for a **content + code**
package, which imfast (code only) did not exercise.*

### Why

Horizon's mod-API merge (#16941, launcher ≥ 0.2.70) retired `.hnmod`; the
registry closed every `.hnmod` submission on 2026-11-18, #886 among them, and an
`.hnmod` no longer loads. The new unit is **one flat `.hmod`** that may carry
content, code, or both — so this port's split halves (a content `.hmod` embedded
inside an `.hnmod` through the AE2 `content_root` pattern) collapse into one
archive with `assets/` and `data/` at the root.

### The file map (what the package holds)

| Path | What it is |
|---|---|
| `horizon-mod.toml` | the only manifest and the only identity: `id`, `version = 0.2.0`, `api = "0.2"`, `side = "both"`, `capabilities = ["registries"]`, `[native]` with the three exact pins |
| `Cargo.toml` | one crate (`mysticalagriculture`, 0.2.0, edition 2024); its only dependency is `horizon-mod-api` from `.horizon/sdk/` |
| `src/lib.rs` | the one `#[mod_api::horizon_mod] impl Hooks`: `register` + `loot_drops`, and the retired-hook table in its docs |
| `src/support.rs` | the glue: the id table, the `Crop` `BlockPart` (both bone-meal answers), the loot hook body |
| `src/runtime.rs` | the pure rules, **copied byte-for-byte** (`cp`, then `cmp`), 9 tests |
| `assets/mysticalagriculture/` | 32 carried files: blockstate, 13 models (9 block + 4 item), 13 textures, 4 item definitions, lang |
| `data/mysticalagriculture/` | the block and item declarations, the two recipes, the fallback loot table |
| `LICENSE`, `LICENSE-NOTICE.md`, `README.md` | the notices the licence requires in a distributed copy (the packer takes root files with these prefixes) |
| `.gitignore` | `/target`, `/.horizon`, `/Cargo.lock` (trap 5) |
| `tools/e2e.sh`, `tools/carry_content.py`, `tools/craft_check.py` | the scenario, the jar carry (`--check`) and its crafting cases |
| `mysticalagriculture.hmod` | the deliverable, 30,169 B, sha256 `0d6c7606…caee` |

`assets/` and `data/` are the **same bytes** as the retired `content/` tree
(`carry_content.py --check` → `40 files, 0 pending`, jar sha1 `4a774506…`): the
carry script now writes at the package root and no longer generates a second
manifest.

### Manifest field map

| old (`horizon-mixin.toml` + `content/horizon-mod.toml`) | new (`horizon-mod.toml`) |
|---|---|
| two manifests (code + content) | one |
| `[mod] id` / content `id` | `id` (also the resource namespace) |
| `[mod] version = "0.1.0"` | `version = "0.2.0"` (a resubmission is always a new version) |
| `[mod] priority = 100` | gone; ordering is `#[listener(priority = …)]` per hook |
| `[compatibility] horizon_revision = 1d63e0a5…` | `[native] horizon = 0b14f8ac…` |
| the bundle's mixins revision `5a64af93…` | `[native] mixins = e59da9094f0c…` |
| content `api = "0.2"`, `side`, `capabilities` | the same three fields, now for one package |
| `[[module]]` × 2, `[[injection]]` × 4 | `src/`, one `impl Hooks`, one `BlockPart` |
| — | `[native] game = "26.3"`, `license`, `homepage`, `issues`, `authors` |

### Build and check (the ladder for an SDK package)

`build-slot.sh` speaks the retired `horizon.py` ladder and does not apply; every
step runs **directly in the port** with `CARGO_INCREMENTAL=0`, no staging and no
`--target-dir`:

```sh
CARGO_INCREMENTAL=0 cargo test                             # 9 passed
CARGO_INCREMENTAL=0 cargo clippy --all-targets -- -D warnings
cargo fmt --check                                          # not `--all`
rm -f Cargo.lock                                           # trap 5
CARGO_INCREMENTAL=0 cargo horizon-mod build                 # -> target/horizon-mod/<id>.hmod
cp target/horizon-mod/<id>.hmod ./<id>.hmod
cargo horizon-mod check <id>.hmod [--json]
cargo horizon-mod fits <id>.hmod --build nightly
sha256sum <id>.hmod
```

### Traps this migration hit (and the next one must know)

1. **A leftover old path refuses the package.** The packer walks every root
   directory and refuses any `.rs` or `.toml` outside `src/` (imfast hit
   `unexpected package path: mixins/imfast/runtime.rs`; read
   `horizon-mod-package/src/manifest.rs`, `directory_files`). So
   `mixins/mysticalagriculture/*.rs`, `horizon-mixin.toml` and
   `tools/audit/{Cargo.toml,src/main.rs}` **would** have failed, and all of them
   (plus the retired `tools/*.py`) were moved out *before* the first build.
   `tools/*.py` and `*.sh` are ignored by the walk; `.rs`/`.toml` are not.
2. **The content schema moved with the SDK: an item's `place_block` is now
   `block`.** `data/…/horizon/item/inferium_seeds.json` was green at
   `1d63e0a5` and refused here with `unknown field 'place_block', expected one
   of 'template', 'max_stack_size', 'rarity', 'components',
   'crafting_remainder', 'block', 'arm_pose'`. Both the carried file and
   `carry_content.py` now write `block`; a port migrating a `place_block` item
   must expect this.
3. **`cargo horizon-mod check` with no file checks wasm** (imfast trap 3): use
   `check <file.hmod>`, and `cargo check`/`cargo test` for the crate.
4. **`cargo fmt --all --check` reports the SDK's files** (it is a path
   dependency): use `cargo fmt --check`.
5. **`Cargo.lock` is packed and changes the artifact.** `cargo test`/`clippy`
   write one; `rm -f Cargo.lock` right before the build, and keep `/Cargo.lock`
   in `.gitignore`.
6. **`side` is the installation side**: `"both"`, because an integrated server
   belongs to the client installation and the crop must work in single player.
7. **`capabilities = ["registries"]` is a schema requirement**, not a claim that
   a mod without content may drop it.
8. **A block-scoped hook is a `BlockPart`, not a global `Hooks` method.** Both
   bone-meal hooks are `scope = "block"`: as `Hooks` methods they compile and are
   **never called**. Attach the Part to the block (`r.block_part(r.block_key(…),
   Crop)`) and the game asks it only about that block.
9. **`is_valid_bonemeal_target` returns `Option<bool>` and `LevelSide`, while
   `is_bonemeal_success` takes `&mut dyn LevelRandomHost`.** A Part is asked
   *ahead of* the template's own bonemeal behaviour
   (`horizon-world/src/level/bonemeal.rs`, `grow_crop`), which is what makes
   `Some(false)`/`success = false` reproduce the jar on a wheat-template crop.
10. **Reading a state's properties inside a Part needs `LevelHost`, not
    `Host`.** `LevelSide::Server(level) | LevelSide::Client(level) => level` gives
    the `&dyn LevelHost`, and `state_string(state)` is the readable form; the
    `BlockMetadata` path (`state.property(...)`) is for a `Host`.
11. **Trait imports that look unused are required**: `HostBlockStates` for
    `host.block_states()` and `BlockMetadata` for `metadata.name(..)`/
    `property(..)`; `RandomSource` for `next_double`. Without them the calls do
    not resolve (`E0599`).
12. **`Hooks` is `Any + Send + Sync`**: any session state goes in a `Mutex`
    field or a `OnceLock`/`Mutex` static (this port keeps the id table in a
    `OnceLock`, resolved once in `register`).
13. **`runtime.rs` as a module**: declare `pub mod runtime;` (a private module
    makes every `pub` item a `dead_code` warning). The file itself stays
    byte-identical — no `#[allow(...)]` inside it.
14. **No `rust-toolchain.toml`**: the pin (and the launcher) decide the
    toolchain. `sdk.json` declares rust 1.99.1; this crate compiles with the
    local 1.97.0, edition 2024.
15. **The content is at the package root now.** `assets/<id>/` and `data/<id>/`
    are packed by `cargo horizon-mod build`; `content/`, `mixins/*/data/` and
    the `content_root` injection exist only in the retired format.
16. **The e2e needs a launcher-built game.** `horizon-launcher` is not installed
    in this environment, so `tools/e2e.sh` (adapted: `GAME=` required, no
    `--dev-mod`, optional `STOCK=` counterfactual) has not been re-run. Do not
    claim `ported` from the 0.1.0 evidence alone.

### What was retired, and where

`ports/_shared/evidence/mysticalagriculture/retired-hnmod-0.1.0/` holds the
whole 0.1.0 tree as evidence: `mixins/mysticalagriculture/` (the plan,
`runtime.rs`, `support.rs`, the three helpers, `embedded_content.rs`, the
embedded content `.hmod`), `mysticalagriculture.hnmod` (18,729 B, sha256
`316a13e6…469e`), `compatibility.json`, `rust-toolchain.toml`, the old
`Cargo.toml`/`Cargo.lock`, `content/horizon-mod.toml` and
`content/mysticalagriculture.hmod` (15,741 B, sha256 `622c873e…b456`), and the
retired tooling (`tools/horizon.py`, `package.py`, `package.sh`,
`embed_ladder.sh`, `e2e_embedded.sh`, `test_stage.py`, `test_template.py`,
`add-notices.py`, `tools/audit/`). Deleted rather than archived: `content/target/`
and `target/` (disposable), the old `.hnmod` copy under `target/` (identical to
the archived one).

## Verification

Slice 2 (version **0.2.1**) was verified at the campaign pin — SDK nightly
`0a875da91dbb0fdcb7ba8c42c11341aa229af51a`, mixins
`e59da9094f0c2fdda6c627fe9eff22dec6a906f0`, game 26.3 — with every cargo step run
through `ports/tools/build-slot.sh run --job W1-mysticalagriculture --step …`
(`CARGO_INCREMENTAL=0`, no `--target-dir`) and every in-game leg through
`ports/tools/launcher-game.sh`'s exported game. The 0.2.0 rows that follow the
table are the migration's own record (pin `0b14f8a`); the 0.2.1 values are in it.
Evidence: [`../_shared/evidence/mysticalagriculture/`](../_shared/evidence/mysticalagriculture/)
(`sdk-*.log`, `sdk-uses.json`, `sdk-sha256.txt`, `loot-red/green.log`) and
[`../_shared/evidence/mysticalagriculture-e2e/`](../_shared/evidence/mysticalagriculture-e2e/)
(`e2e-default`, `e2e-selftest`, `e2e-table`, `e2e-table-selftest`,
`e2e-table-legacy-dialect`, `launcher-build`).

| Check | Command | Result |
|---|---|---|
| Runtime unit tests | `cargo test` | **9 passed**, 0 failed (`sdk-test.log`) |
| Lints | `cargo clippy --all-targets -- -D warnings` | exit 0, **0 warnings** (`sdk-clippy.log`) |
| Formatting | `cargo fmt --check` | clean (`sdk-fmt.log`) |
| Package (twice, `rm -f Cargo.lock` before each) | `cargo horizon-mod build` | `target/horizon-mod/mysticalagriculture.hmod`, EXIT 0, the two archives **`cmp`-identical** (`sdk-build-1/2.log`) |
| Registry check | `cargo horizon-mod check mysticalagriculture.hmod` | `mysticalagriculture 0.2.1 (native-mod, format native-1/0a875da…/e59da90…, for 26.3)`, **30,400 B**, sha256 `bdb1fb31…38d1`, **EXIT 0** (`sdk-check.log`) |
| Registry check, JSON | `cargo horizon-mod check … --json` | `{"ok":true,"report":{… "version":"0.2.1","size":30400,"sha256":"bdb1fb31…38d1"}}`, EXIT 0 (`sdk-check-json.log`) |
| Fits the pinned build | `cargo horizon-mod fits … --build 0a875da` | sha256 `bdb1fb31…38d1` printed, then `0a875da  made for`, EXIT 0 (`sdk-fits.log`) |
| Fits the previous build | `cargo horizon-mod fits … --build 0b14f8a` | sha256 `bdb1fb31…38d1` printed, then `0b14f8a  fits`, EXIT 0 (`sdk-fits-other.log`) |
| Package gate | `python3 ports/tools/verify-sdk-package.py mysticalagriculture` | **1/1**, 8 checks (`runtime.rs` byte-identical `555e6442…f6b9`, 49 entries, no `Cargo.lock`) |
| `runtime.rs` untouched | `unzip -p …hmod src/runtime.rs \| sha256sum` | `555e6442…f6b9` = the retired file, byte for byte |
| Carried content | `python3 tools/carry_content.py --check` | **40 files, 0 pending**, jar sha1 `4a774506…` |
| Data dialect | `python3 tools/data_shape.py --data data` | red 6 problems before, **green** after (`loot-red.log`, `loot-green.log`) |
| In-game, native leg | `tools/e2e.sh` (launcher game) | `PASS` + `EXIT:0` (`e2e-default.log`) |
| In-game, native selftest | `SELFTEST=1 tools/e2e.sh` | `FAIL: the age-7 crop dropped 1 essence (selftest expects 0)` + `EXIT:1` |
| In-game, carried table | `TABLE=1 tools/e2e.sh` | `PASS` + `EXIT:0` (`e2e-table.log`) |
| In-game, table selftest | `TABLE=1 SELFTEST=1 tools/e2e.sh` | `FAIL: … (selftest expects 0)` + `EXIT:1` |
| e2e logs | `python3 ports/tools/check-e2e-logs.py mysticalagriculture-e2e --strict` | 5 logs, **5 ok**, exit 0 |
| Skills line | `python3 ports/tools/check-skills.py --notes ports/mysticalagriculture --strict` | `Skills line present`, **SKILLS GATE: PASS** |

The package's 49 entries: `horizon-mod.toml`, `Cargo.toml`, `LICENSE`,
`LICENSE-NOTICE.md`, `README.md`, `src/{lib,runtime,support}.rs`, `uses.json`
and the 40 carried content files. No `Cargo.lock` is packed.

### The 0.2.0 rows (superseded, kept as the migration's record)

Pin `0b14f8a`, artifact 30,169 B sha256 `0d6c7606…caee`, 49 entries; `check`
naming `native-1/0b14f8a…` and `fits --build nightly` → `0b14f8a made for`. The
1.21.1-spelled loot table travelled in it (see §Slice 2 for the in-game
measurement of those bytes).

The 0.2.1 `check --json` (`sdk-check-json.log`) reports
`{"ok":true,"report":{"api":"native-1/0a875da…/e59da90…","game":"26.3",
"id":"mysticalagriculture","kind":"native-mod","sha256":"bdb1fb31…38d1",
"size":30400,"version":"0.2.1"}}` — the tool at this pin has no `--uses` flag;
the package's own `uses.json` is written by `build`.

### The 0.1.0 in-game evidence (still the behaviour's proof)

The retired run drove the same scenario through `horizon-ctl` on a game with the
content loaded as a dev mod; the transcript is in `e2e-default.log` and the
embedded one in `e2e-embedded.log`:

```
crop PASS: ages 0..7 read back
mysticalagriculture:inferium_seeds on farmland -> mysticalagriculture:inferium_crop[age=0]
seed planting PASS: inferium_crop[age=0] placed; a stick places nothing
control PASS: random_tick_speed 0 keeps ages 0 and 3 for 300 ticks
growth PASS after 60 ticks: age 0->1 and age 3->4
our crop PASS: age 0 after bone meal, meal 8 -> 7
wheat control PASS: bone meal grew vanilla wheat to age 4
{"scenario":"age=7","block_before":"mysticalagriculture:inferium_crop[age=7]","drops":{"mysticalagriculture:inferium_essence":1,"mysticalagriculture:inferium_seeds":1}}
{"scenario":"age=0","block_before":"mysticalagriculture:inferium_crop[age=0]","drops":{"mysticalagriculture:inferium_seeds":1}}
loot PASS: age 7 -> 1 essence + 1 seeds; age 0 -> 0 essence + 1 seeds; wheat -> 1
8 essence + 1 wheat seed -> inferium_seeds -> {"count": 1, "item": "mysticalagriculture:inferium_seeds", "slot": 200}
1 prosperity ingot + 2 essence -> inferium_ingot -> {"count": 1, "item": "mysticalagriculture:inferium_ingot", "slot": 200}
unknown ids refused
PASS: …
EXIT:0
```

Controls that make it fail-capable: the same crop with `random_tick_speed 0`
does not change; a stick on farmland places nothing; bone meal grows vanilla
wheat in the same plot but not ours; vanilla wheat drops its own loot; the
wrong-ingredient recipes stay empty; `NEGATIVE=1` (expecting essence from a
young crop) exits 1 and `SELFTEST=1` exits 1 on the ripe-crop assertion.

### Harness facts learned (useful for the next slice)

- A 4-pixel crop cannot be clicked through `ctl interact … up` reliably: the
  aim point is the block centre. `ctl look-at x y.1 z` + `ctl use-item` applies
  the meal; `ctl break` works (it tries every face).
- Horizon needs `is_valid_bonemeal_target` to answer before
  `is_bonemeal_success` is asked (the mod's three questions only run when the
  first answers).
- A stone-ringed water source at the farmland level keeps the 4-block water
  scan true, so random ticks never dry/revert the plot; `random_tick_speed 400`
  reaches age 7 in ~100 ticks at render distance 4.

Skills: superpowers/using-superpowers,brainstorming,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (loaded; slice 2 changed no Rust: the fix is carried data + the harness)

## Review repairs (PR #570)

- *"Include the upstream MIT copyright and license notices in the distributed
  bundle"* — `LICENSE` and `LICENSE-NOTICE.md` sit at the package root and are
  packed into the `.hmod` (root files with `LICENSE`/`NOTICE` prefixes are
  package paths), and both were already at the embedded content archive's root
  in the retired format.
- *"Align the PR-body artifact hash (`da887f…`) with
  `mods/mysticalagriculture.toml:34`"* — the body is the orchestrator's; the
  entry now carries the SHA-256 of this repackaged artifact.

### Verification after the repairs

- **0.2.0 artifact:** `mysticalagriculture.hmod`, 30,169 B, SHA-256
  `0d6c760670641b4d6aa84e122e82c62e571e85cfaa4cf6e99957452fbe3bcaee`
  (rebuilt twice — the archive is deterministic; 49 entries, no `Cargo.lock`).
- **0.1.0 artifact (retired, in evidence):** `mysticalagriculture.hnmod`,
  18,729 B, SHA-256 `316a13e6d3a07108bb5c44e49c1c5ba998e7f9b09f668577135291b82476469e`.
- `python3 ports/tools/check-skills.py --notes ports/mysticalagriculture` → exit 0.

## Changelog / supersede text (for the resubmission)

> **0.2.0 — SDK package (supersedes PR #886, closed 2026-11-18).**
> Horizon retired `.hnmod` (mod-API merge #16941, launcher ≥ 0.2.70) and closed
> every `.hnmod` submission, this one included. The port is republished as the
> flat SDK package the new API asks for: one `.hmod` with `horizon-mod.toml`
> (`api = "0.2"`, `[native]` pinned to Horizon `0b14f8a…` / mixins `e59da90…`),
> the Rust in `src/`, and the crop, its items, models, textures, recipes and
> loot at the package root, so one file installs both halves — no embedded
> `content_root` bundle any more.
> The behaviour is unchanged and its rules are the same byte-identical
> `src/runtime.rs` (9 tests): ages 0..7 on random ticks, the jar's
> farmland-aware harvest, and bone meal spent but refused on every Mystical
> Agriculture crop (now a `BlockPart` on the crop, which is the SDK's shape for
> a block-scoped hook). Content schema follow-ups: an item's `place_block` field
> is `block` at this SDK. Still slice 1 — tiers 2–5, the essence farmlands, the
> other crops and the machines remain recorded gaps.

## Slice 3 — re-cut at 7ec3f5b + tier-1 inferium farmland (0.2.2)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/gate-repop.log`).*
This port's notes carried **no** `## Next slice` heading (tail was the 0.2.0
changelog above), so the scoped goal came from the Gaps list, quoted:
"- Inferium farmland and essence farmland tiers (crafting, moisture,
watering-can refill) — the drop formula already accepts them
(`runtime::Ground`), and only the pure tests exercise the tiers today."
Licence: MIT rank 0 (`licence-gate` exit 0, dispatchable); `dispatch-gate`
exit 0: "OURS on main: publish an Update, never an Add". Manifest re-measured
at retired pin `0a875da…` v0.2.1 (30,400 B, sha256 `bdb1fb31…38d1`, identical
to registry main head) → recut required. Merge state: no open submit PR for
this id (only merged icons #1809); author repo `AdLf0208/mystical_agriculture`
exists. Baseline from slice 2: 9 runtime tests, e2e `PASS`+`EXIT:0` /
`SELFTEST=1` `EXIT:1` at `0a875da`.

*Recut.* `repin-port.sh mysticalagriculture --bump patch --apply`:
`horizon` `0a875da…` → `7ec3f5b46c…`, version 0.2.1 → **0.2.2** (verified
unused on registry main, whose head is 0.2.1), SDK staged at 7ec3f5b. No
pin-breakage fixes were needed (ladder green first hosted attempt's compile
legs; the one e2e failure was a harness cell, below).

*Subset carried: tier-1 `inferium_farmland` only*, following the sibling
port's proven `insanium_farmland` shape (`ports/mysticalagradditions`):
`minecraft:farmland` template + `item: true`, the jar's blockstate and
infused models verbatim (vanilla dirt/farmland textures only — no PNGs),
`supports_crops`/`grows_crops`/`mineable/shovel` tags, the shapeless
essence+farmland recipe, and the jar's drop rule as a 26.3 loot table
(silk touch → itself via `minecraft:tool/can_silk_touch`; otherwise dirt +
25% inferium essence). All files are generated by `tools/carry_content.py`
(red: `--check` exit 1, 12 pending, `carry-red.log`; green: 51 files,
0 pending; `tools/data_shape.py` 5/5 ok). No Rust changed: `support.rs`
already reads the block below through `runtime::Ground::from_block`, so a
crop on inferium farmland now actually occurs. Deviations inside the subset:
the jar's `fallOn` 1.0 damage, `isFertile` (moisture>0) override and tier
tooltip/tint are the template's behaviour, not asserted.

*Blocked / not ported parts of the same Gaps bullet:*
- `blocked(custom recipe type mysticalagriculture:farmland_till)` — the
  hoe+essence+dirt till conversion needs a mod-owned recipe type; at this pin
  `level.recipe_for` matches only vanilla types and mod-owned types return
  `RecipeLookupError::NotMatchable`
  (`horizon-mod-vocab/src/hooks/notes.rs:2221`). The shapeless craft above
  is the ported acquisition path.
- `blocked(watering_can)` — no watering-can item exists in the package
  (tools are a later gap); moisture refill by watering can is not ported.
- Tiers 2–5 essence farmland: not ported (subset boundary; same shape).

*Hosted proof (Tier G primary).* `gh-slice.sh route … --kind full` →
`ROUTE_DECISION backend=github kind=full` ("full: GH primary (GH core 91%,
Circle remaining 29631/30000)"). Run **49600370811** on
`test/github-actions-mysticalagriculture` @ `41b513e`, conclusion **success**:
fmt/unit/clippy/prepare/package-build/native-build all `EXIT:0`, unit
"9 passed; 0 failed". Default e2e `EXIT:0` with `farmland PASS: moisture=7
bound, crop planted, silk -> 1 farmland, plain -> dirt + 5 essence in 20`
(silk break drops `{"mysticalagriculture:inferium_farmland":1}`), recipe
`1 essence + 1 farmland -> inferium_farmland` with consumption asserted,
and every slice-1/2 headline leg green in the same run (crop ages, planting,
growth control, bone-meal refusal vs wheat, harvest drops, unknown ids).
Inverted SELFTEST leg `EXIT:1`: `FAIL: the age-7 crop dropped 1 essence
(selftest expects 0)`. First hosted attempt (run 49598346115) failed only at
the new silk break — `plant` had left a crop in the cell above the farmland;
clearing that cell fixed the harness, no product change. Screenshots: **no
`e2e-shots` artifact was exported (harness captured no frames)** — text-log
assertions only, no visual claim made. Mirrored logs:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-49600370811/`.

*Package duty.* `cargo horizon-mod build` twice byte-identical (`cmp`),
deployed to the port root: **0.2.2, 34,016 B, sha256
`65651a995e9ff33cefb2e05fd68353f57ac30ee973f0da9311731efe9e57e5bd`**;
`cargo horizon-mod check` EXIT 0 ("native-1/7ec3f5b…/e59da90…, for 26.3").

Coverage added by this slice: inferium farmland block/item tested
(farmland phase + recipe case); farmland loot table tested (silk/plain);
farmland_till `blocked(custom recipe type …)`; watering-can/tier-2–5
farmland not ported.

Skills: superpowers/using-superpowers,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 3 changed no Rust: recut + carried content + harness)

## Next slice

- **Family:** tier 2 — prudentium crop, essence, seeds and prudentium farmland.
- **Exact gap line:** "Tiers 2–5 (prudentium/tertium/imperium/supremium essence, essence farmland, cruxes, seeds), the remaining ~120 crops and their seed-crafting recipes." (`### Gaps (next slices)`, first bullet)
- **Tier fit:** `content`/`machines` — same shape now proven twice (inferium crop + inferium farmland): wheat/farmland templates, jar-carried assets via `carry_content.py`, `runtime::Ground` tier 2 already unit-tested.
- **In-game assertion:** plant `prudentium_seeds` on `prudentium_farmland[moisture=7]`, grow to age 7 under random ticks, break in survival and assert `prudentium_essence` ≥ 1 and `prudentium_seeds` ≥ 1 in the `ctl break` drops JSON; `SELFTEST=1` expects 0 essence and must fail `EXIT:1`.

## Slice 4 — tier-2 prudentium essence + farmland (0.2.3), prudentium crop/seeds do not exist upstream

*Gate (log: `ports/_shared/evidence/mysticalagriculture/gate-tier2.log`).*
The Next-slice proposal above assumed a prudentium crop. The jar gate
disproved it: the ATM10 jar contains **zero** `prudentium_crop` /
`prudentium_seeds` files, no lang keys for them, and `ModBlocks.java:120`
registers only `INFERIUM_CROP` as a tier crop block (other crops are
resource-named via CropRegistry). Tiers 2–5 are essences/farmlands/gear,
not crops. So the brief's literal assertion was not inventable content:
`blocked(prudentium_crop)`, `blocked(prudentium_seeds)` — absent upstream.

*Subset carried:* `prudentium_essence` item and `prudentium_farmland`
block (jar blockstate/item model/essence texture verbatim; infused
farmland models from slice 3), tags, the shapeless farmland recipe, the
essence uncraft recipe (1 → 4 inferium essence), and the farmland loot
table (silk → itself; else dirt + 25% prudentium essence). Generated by
`tools/carry_content.py` (red: `--check` exit 1, 15 pending,
`carry-tier2-red.log`; green: 62 files, 0 pending; data_shape 8/8).
No Rust change: `Ground::from_block` already maps tier 2 (unit-tested).
Blocked parts stand, re-quoted after surface-change greps at this pin:
`blocked(custom recipe type mysticalagriculture:farmland_till)`
(NotMatchable, notes.rs:2221); `blocked(watering_can)` (item not in
package); the forward essence craft `blocked(infusion_crystal item not
ported)` (its tag's items are not carried).

*Hosted proof.* `ROUTE_DECISION backend=github kind=full` ("GH primary
(GH core 97%, Circle remaining 29631/30000)"). Run **49608264922** success:
all ladder legs EXIT:0, 9 tests passed. `prudentium farmland PASS:
moisture=7 bound, crop planted+dropped, silk -> 1 farmland, plain ->
dirt + 9 prudentium essence in 20`; inferium crop on tier-2 ground age 7
dropped `{"mysticalagriculture:inferium_essence":2,...}` (tier-2 formula
in game); recipes `1 prudentium essence + 1 farmland ->
prudentium_farmland` and uncraft `1 prudentium essence -> 4 inferium
essence` with consumption asserted; tier-1 legs green same run. SELFTEST
inversion unchanged: `FAIL: the age-7 crop dropped 1 essence (selftest
expects 0)` EXIT:1. No e2e-shots artifact (no frames); text only.

*Package.* Built ×2 identical, deployed: **0.2.3, 37,680 B, sha256
`38447fdda0c78da50d41bc68b2538f9b9b459a1f6a15c89f916cbabebf9abf38`**;
check/fits EXIT:0 at 7ec3f5b. (0.2.2 is on manual PR #2366; 0.2.3 verified
unused on registry main.)

Coverage added: prudentium essence tested (farmland plain drops + uncraft
recipe); prudentium farmland tested (bind/plant/silk/plain + recipe);
prudentium crop/seeds `blocked(absent upstream)`; essence forward craft
`blocked(infusion_crystal)`; tiers 3–5 not ported.

Skills: superpowers/using-superpowers,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 4 changed no Rust: carried content + harness)

## Next slice

- **Family:** tier 3 — tertium essence + tertium farmland (same pattern; no tertium crop exists upstream either).
- **Exact gap line:** "Tiers 2–5 (prudentium/tertium/imperium/supremium essence, essence farmland, cruxes, seeds), the remaining ~120 crops and their seed-crafting recipes." — tiers 3–5 essence/farmland remainder after slice 4.
- **Tier fit:** content/machines — farmland template + jar carry proven at tiers 1–2; `Ground` tier 3 already unit-tested.
- **In-game assertion:** setblock `tertium_farmland[moisture=7]`, plant inferium seeds, break ripe inferium crop and assert `tertium` ground tier by essence count ≥ 2 possible (base (0.5*3+0.5)=2 on tier-3 ground, asserted ≥2... observed value read from `ctl break` drops JSON); survival-break tertium farmland plain over 20 asserts `tertium_essence` ≥ 1; SELFTEST=1 expects 0 essence and must fail EXIT:1.

## Slice 5 — tier-3 tertium essence + farmland (0.2.4)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/gate-tier3.log`).*
Tertium crop/seeds re-checked absent upstream (zero jar files/lang keys;
`blocked(tertium_crop)`, `blocked(tertium_seeds)` — do-not-invent rule from
slice 4 stands). Present and carried: `tertium_essence` item,
`tertium_farmland` block+tags+shapeless recipe+uncraft recipe+loot, all
jar-verbatim/generated by `carry_content.py` (red: `--check` exit 1, 15
pending, `carry-tier3-red.log`; green: 73 files, 0 pending; data_shape
11/11). No Rust change (`Ground` tier 3 unit-tested). Forward essence
craft `blocked(infusion_crystal)`; farmland_till/watering_can rows stand
(surface-change greps at unchanged pin).

*Hosted proof.* `ROUTE_DECISION backend=github kind=full` ("GH primary
(GH core 96%, Circle remaining 29631/30000)"), run **49621403803**
success: all ladder EXIT:0, 9 tests. `tertium farmland PASS: moisture=7
bound, crop planted+dropped >=2, silk -> 1 farmland, plain -> dirt + 3
tertium essence in 20`; inferium crop on tertium ground age 7 dropped
`2` inferium essence (tier-3 base, parsed); tertium farmland + uncraft
recipes crafted with consumption; tiers 1–2 legs green same run.
SELFTEST EXIT:1 as before. No e2e-shots frames; text only.

*Package.* ×2 identical, deployed: **0.2.4, 41,180 B, sha256
`757924c01be71304e206ed7ac808fe937c2e6583fb10ee860943bbba7aa27451`**;
check/fits EXIT:0. (0.2.3 rides open PR #2366; not duplicated.)

Coverage added: tertium essence tested (plain drops + uncraft); tertium
farmland tested (bind/plant/tier-3 crop drop/silk/plain + recipe);
tertium crop/seeds `blocked(absent upstream)`; tiers 4–5 not ported.

Skills: superpowers/using-superpowers,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 5 changed no Rust: carried content + harness)

## Slice 6 — tier-4 imperium essence + farmland (0.2.5)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/gate-tier4.log`).*
Gaps row quoted: "Tiers 2–5 (prudentium/tertium/imperium/supremium essence,
essence farmland, cruxes, seeds), the remaining ~120 crops and their
seed-crafting recipes." (tiers 4–5 remainder). Jar tier-4 inventory per file:
present — `blockstates/imperium_farmland.json` (sha256 prefix `37d56d36`),
`models/item/imperium_farmland.json` (`72932d3d`), `models/item/imperium_essence.json`
(`6af03f6a`), `textures/item/imperium_essence.png` (`9c0de2ec`),
`recipe/imperium_farmland.json` (`1805dd09`, shapeless imperium essence +
farmland), `recipe/imperium_essence_uncraft.json` (`15dd510a`, 1 imperium →
4 tertium essence); `ModBlocks.java:74` registers `IMPERIUM_FARMLAND`
(`InfusedFarmlandBlock(CropTier.FOUR)`), `ModItems.java:65` `IMPERIUM_ESSENCE`.
Absent — `imperium_crop`/`imperium_seeds`: zero jar files, no lang keys →
`blocked(imperium_crop)`, `blocked(imperium_seeds)` (do-not-invent; tiers 2–5
have no crops upstream, slice 4). Tier-base rule re-derived from the jar, not
assumed: `InferiumCropBlock.java:39` `crop = (int)(0.5*tier + 0.5)`, `:41`
tier>1 and even tier adds 1 at 50% — tier 4 base is **2** (may roll 3), so
asserting ≥2 is deterministic. `runtime.rs` harvest + `Ground` tier 4 already
unit-tested; no Rust change. Forward essence craft
`blocked(infusion_crystal)`; `farmland_till` `blocked(custom recipe type …)`
(NotMatchable at this pin, unchanged); `watering_can` `blocked(item not in
package)`. Merge state: PR #2366 was open at the gate and merged
2026-12-15T20:25:28Z retitled "Update mysticalagriculture 0.2.4"; registry
main head is 0.2.4 (sha256 `757924c0…aa27451`), so **0.2.5 was verified
unused** before the bump.

*Subset carried:* `imperium_essence` item + `imperium_farmland` block (jar
blockstate/item models/essence texture; infused farmland models from slice 3),
tags, shapeless farmland recipe, uncraft recipe, farmland loot table (silk →
itself; else dirt + 25% imperium essence) — the tier 1–3 generator pattern in
`tools/carry_content.py` (red: `--check` exit 1, 15 pending,
`carry-tier4-red.log`; green: 84 files, 0 pending, `carry-tier4-green.log`;
`tools/data_shape.py` 14/14 ok). Harness: imperium phase in `tools/e2e.sh`
plus the two recipe cases in `tools/craft_check.py`.

*Hosted proof (Tier G primary).* First attempt run **49624821863** failed at
`craft_check.py` ("no menu is open") after the imperium phase itself passed;
the harness was fixed and run **49630051047** succeeded. Resume re-dispatched
on the final bytes (one harness label corrected to "(tier 4)"): run
**49642522693** @ `e7a91fb`, `ROUTE_DECISION backend=github kind=full`
("GH primary (GH core 95%, Circle remaining 29631/30000)"), conclusion
success. Ladder all `EXIT:0` (fmt/unit 9 passed/clippy/package-build/
native-build). Exact parsed lines: `imperium_farmland ->
mysticalagriculture:imperium_farmland[moisture=7]`; crop break drops
`{"mysticalagriculture:inferium_essence":2,...}` with `tier4-ground PASS:
inferium crop on imperium farmland dropped 2 inferium essence (>=2)`;
`plain imperium farmland breaks: dirt=20 imperium_essence=3 in 20`;
recipes `1 imperium essence + 1 farmland -> imperium_farmland` and uncraft
`1 imperium essence -> 4 tertium essence` with consumption asserted; tiers
1–3 legs green in the same run. SELFTEST: `FAIL: the age-7 crop dropped 1
essence (selftest expects 0)` + `EXIT:1`. Screenshots: no `e2e-shots`
artifact exported (harness captured no frames) — text-log assertions only,
no visual claim. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-49642522693/`.

*Package.* Built ×2 byte-identical (`cmp`), deployed to the port root:
**0.2.5, 44,669 B, sha256
`6b2dfb1046094deeaa1f0cdf84662474344247fc0dc6e1a92a95985f3740645d`**;
`cargo horizon-mod check` EXIT:0, `fits --build 7ec3f5b` EXIT:0 ("made for")
(`fits --build nightly` exits 2: that channel carries no SDK — not a package
verdict).

Coverage added: imperium essence tested (plain drops + uncraft); imperium
farmland tested (bind/plant/tier-4 crop drop/silk/plain + recipe); imperium
crop/seeds `blocked(absent upstream)`; forward essence craft
`blocked(infusion_crystal)`; tier 5 not ported.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,verification-before-completion; BeautifulRust/rust-best-practices (slice 6 changed no Rust: carried content + harness; resume session completed the prior session's gate/carry/hosted work and re-verified on final bytes)

## Slice 7 — tier-5 supremium essence + farmland (0.2.6); tiers 1–5 complete

*Gate (log: `ports/_shared/evidence/mysticalagriculture/gate-tier5.log`).*
Gaps row quoted: "Tier 5 (supremium essence/farmland, cruxes), the remaining
~120 crops and their seed-crafting recipes." Jar tier-5 inventory per file:
present — `blockstates/supremium_farmland.json` (sha256 `37d56d36…a9c7`),
`models/item/supremium_farmland.json` (`72932d3d…e7fa88b1d`),
`models/item/supremium_essence.json` (`b4add3af…5d`), `textures/item/supremium_essence.png`
(`a7884335…551c7`), `recipe/supremium_farmland.json` (`164bc916…`, shapeless
supremium essence + farmland), `recipe/supremium_essence_uncraft.json`
(`97360438…`, 1 supremium → 4 imperium essence); `ModBlocks.java:75`
registers `SUPREMIUM_FARMLAND` (`InfusedFarmlandBlock(CropTier.FIVE)`),
`ModItems.java:66` `SUPREMIUM_ESSENCE`. Supremium crop/seeds existence
re-checked: **zero** jar files, no lang keys → `blocked(supremium_crop)`,
`blocked(supremium_seeds)` (do-not-invent; tiers 2–5 have no crops upstream,
slice 4). Tier-base formula re-derived from the jar, not assumed:
`InferiumCropBlock.java` `crop = (int)(0.5*tier + 0.5)`; even-tier extra only
if `tier>1 && tier%2==0` — tier 5 is odd, base **3**, no extra roll possible,
so ≥3 (exactly 3) is deterministic. `runtime.rs` `Ground::from_block`
supremium→5 and the tier table (5→3) were already unit-tested; no Rust
change. Forward essence craft `blocked(infusion_crystal)`;
`farmland_till` `blocked(custom recipe type …)` (NotMatchable at this pin,
unchanged); `watering_can` `blocked(item not in package)`. Cruxes gated
short: no crux supplier call exists in the base mod (`setCruxBlock` is
defined in `Crop.java:511` with no base caller; jar crux files are JEI/texture
only) and inferium's crux is null, so cruxes stay a next-slice row, not
carried. Merge state at gate: 0.2.5 on OPEN PR #2392 (main head 0.2.4,
sha256 `757924c0…aa27451`), so **0.2.6 verified unused** on main before bump.

*Subset carried:* `supremium_essence` item + `supremium_farmland` block
(jar blockstate/item models/essence texture; infused farmland models from
slice 3), tags, shapeless farmland recipe, uncraft recipe, farmland loot
table (silk → itself; else dirt + 25% supremium essence) — the tier 1–4
generator pattern in `tools/carry_content.py` (red: `--check` exit 1, 15
pending, `carry-tier5-red.log`; green: 95 files, 0 pending,
`carry-tier5-green.log`; `tools/data_shape.py` 17/17 ok). Harness: supremium
phase in `tools/e2e.sh` (x=39) plus the two recipe cases in
`tools/craft_check.py`; harness-only fixes during the run (one-retry on the
imperium/supremium plain-break `ctl` call after run 49647088544's transient
failure, and a corrected negative control in craft_check after run
49648957213 — tools are not packed, package bytes unchanged).

*Hosted proof (Tier G primary).* `ROUTE_DECISION backend=github kind=full`
("GH primary (GH core 84%, Circle remaining 29631/30000)"), run
**49654687951** @ `2c04cf0`, conclusion **success**. Ladder all `EXIT:0`
(fmt/unit 9 passed/clippy/package-build/native-build/prepare). Exact parsed
lines: `supremium farmland -> mysticalagriculture:supremium_farmland[moisture=7]`;
crop break drops `{"mysticalagriculture:inferium_essence":3,...}` with
`tier5-ground PASS: inferium crop on supremium farmland dropped 3 inferium essence (>=3)`;
`plain supremium farmland breaks: dirt=20 supremium_essence=4 in 20`;
recipes `1 supremium essence + 1 farmland -> supremium_farmland` and uncraft
`1 supremium essence -> 4 imperium essence` with consumption asserted; tiers
1–4 legs green in the same run. SELFTEST: `FAIL: the age-7 crop dropped 1
essence (selftest expects 0)` + `EXIT:1`. Screenshots: no `e2e-shots`
artifact exported (harness captured no frames) — text-log assertions only,
no visual claim. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-49654687951/`.
Earlier attempts kept as evidence: run 49647088544 failed at a transient
`ctl break` on plain imperium break 1 (product legs before it green); run
49648957213 proved tier-5 in game and failed only the new craft control
(imperium essence legitimately uncrafts to tertium — control corrected).

*Package.* Built ×2 byte-identical (`cmp`), deployed to the port root:
**0.2.6, 48,199 B, sha256
`d983df720c11f5a2bdb5cf406b2a74a3d1017fd2ee261a3c297eca97eb78173b`**;
`cargo horizon-mod check` EXIT:0, `fits --build 7ec3f5b` EXIT:0 ("made for");
`verify-sdk-package.py` 1/1 (104 entries).

Coverage added: supremium essence tested (plain drops + uncraft); supremium
farmland tested (bind/plant/tier-5 crop drop/silk/plain + recipe); supremium
crop/seeds `blocked(absent upstream)`; forward essence craft
`blocked(infusion_crystal)`; cruxes not ported (no base-mod surface — next
row); tiers 1–5 essence/farmland now complete.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 7 changed no Rust: carried content + harness)

## Slice 8 — tier-1 stone crop/essence/seeds (0.2.6 bytes, no bump: #2407 open)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/gate-stonecrop.log`).*
Gaps bullet quoted: "Cruxes, the remaining ~120 crops and their seed-crafting
recipes." (slice-7 update). Jar re-derivation corrected the brief's assumed
drop: stone is a generic `MysticalCropBlock` (`CropRegistry.java:126`), not
`InferiumCropBlock`, so its ripe harvest item is its essence item
`mysticalagriculture:stone_essence` (`MysticalCropBlock.java:94-95,132-134`),
count 1 plus a second on the ground's secondary chance (`Crop.java:404-414`:
0 plain, 0.1 other essence farmland, 0.2 inferium farmland) — not the
inferium tier-scaled count, and not `minecraft:stone` (its crafting
material, `ModCrops.java:29`). The 10% fertilized-essence roll is excluded
(item not carried; sibling-port precedent). Seed recipe resolved from
`seed/crafting/stone.json` via `CropComponentIngredient.java:70-72`: pattern
`MEM/ESE/MEM` = 4 `inferium_essence` + 4 `minecraft:stone` +
1 `prosperity_seed_base` (carried as a prerequisite item, given in the
harness like `prosperity_ingot`). Merge state: PR #2407 OPEN (mergedAt
null), registry main head 0.2.5 (`6b2dfb10…`), so 0.2.6 is not landed and
**0.2.7 was not bumped** (brief condition); manifest/Cargo stay 0.2.6 — the
orchestrator bumps/appends after #2407 merges.

*Subset carried:* `stone_crop` block (inferium crop's wheat-template decl),
`stone_seeds` (plants it) and `stone_essence` items, `prosperity_seed_base`
item, jar blockstate/mature model/item models/flower+essence+seed textures,
plain-farmland loot fallback, and the shaped stone-seeds recipe — generated
by `tools/carry_content.py` (red: `--check` exit 1, 19 pending,
`carry-stonecrop-red.log`; green: 113 files, 0 pending,
`carry-stonecrop-green.log`; `tools/data_shape.py` 19/19 ok). Rust changed
(gate proved it): `runtime::harvest_resource` (generic formula; 5 new tests,
14 total) and the stone branch of the loot hook + bone-meal Part on
`stone_crop` in `support.rs`. Blocked rows stand: cruxes (no base caller,
`Crop.java:511`), `farmland_till`, `watering_can`, `infusion_crystal`; the
stone essence conversion `blocked(coal_essence_not_ported)` and the
infusion/reprocessor seed recipes `blocked(custom recipe type)`.

*Hosted proof (Tier G primary).* `ROUTE_DECISION backend=github kind=full`
(run 49668767098 route line: GH core 96%). Run **49668767098** @ `6aa8a15`,
conclusion **success**: fmt/unit (14 passed)/clippy/package-build/
native-build/prepare all `EXIT:0`. Exact parsed lines:
`stone_seeds on farmland -> mysticalagriculture:stone_crop[age=0]`;
`stone growth PASS after 280 ticks: age 0->7`;
`{"scenario":"stone age=7",...,"drops":{"mysticalagriculture:stone_essence":1,"mysticalagriculture:stone_seeds":1}}`
with `stone loot PASS: age 7 -> 1 stone_essence + 1 stone_seeds, 0 minecraft:stone`;
young stone crop 0 essence + 1 seed; recipe
`4 inferium essence + 4 stone + 1 prosperity seed base -> stone_seeds`
(count 1, slot 200) with consumption asserted and the dirt-material control
empty; tiers 1–5 essence/farmland legs green in the same run. SELFTEST leg:
`FAIL: the stone age-7 crop dropped 1 stone_essence (selftest expects 0);
observed drops: {"mysticalagriculture:stone_essence":1,"mysticalagriculture:stone_seeds":1}`
+ `EXIT:1`. Earlier attempts kept as evidence: 49658813950 (fmt diff +
SELFTEST-leg stone growth flake, since hardened with replant-on-loss),
49661460285 (clippy redundant closure), 49662676125 (E0596 on `&mut roll`),
49663813649 (craft-menu timing flake), 49666047325 (transient imperium
plain-break flake) — harness/Rust fixes only, product legs green in each
after their fix. Screenshots: no `e2e-shots` artifact exported (harness
captured no frames) — text-log assertions only, no visual claim. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-49668767098/`.

*Package.* Built ×2 byte-identical (`cmp`), deployed to the port root:
**0.2.6 (unchanged version), 55,605 B, sha256
`58eb9f9bf556c600f031df2dbcdfd071d98a9d31ef61a96fb29c40879199c6df`** (122
entries); `cargo horizon-mod check` EXIT:0, `fits --build 7ec3f5b` EXIT:0
("made for"); `verify-sdk-package.py` 1/1. No changelog/version bump: the
0.2.7 condition (0.2.6 landed) is false while #2407 is open.

Coverage added by this slice: stone crop block tested (bind via ages/plant,
growth, ripe+young drops); stone essence tested (ripe drop); stone seeds
tested (planting + ripe/young drops + crafted); stone-seeds recipe tested
(output + consumption + dirt control); `prosperity_seed_base` item tested
(given/crafted ingredient); stone loot fallback table carried (native hook
authoritative, as inferium); fertilized essence drop `not ported` (item not
carried, deviation above); dirt/wood/ice/deepslate crops not ported — next
slices.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,verification-before-completion,systematic-debugging; BeautifulRust/rust-best-practices (slice 8 changed Rust: generic harvest + stone loot branch)

## Next slice

- **Family:** tier-1 dirt crop — `dirt_crop`/`dirt_essence`/`dirt_seeds` (same generic shape as stone).
- **Exact gap line:** "Cruxes, the remaining ~119 crops and their seed-crafting recipes." (Gaps bullet, updated by slice 8; stone carried.)
- **Tier fit:** content/machines; `ModCrops.java:30` dirt tier ONE RESOURCE material `minecraft:dirt` — gate must re-derive from the jar (crop ids, `MEM/ESE/MEM` seed recipe components, essence conversion) before carrying; `harvest_resource` already covers the drop formula.
- **In-game assertion:** plant `dirt_seeds` on `minecraft:farmland[moisture=7]`, grow to age 7, survival-break and assert parsed `ctl break` drops contain `mysticalagriculture:dirt_essence` ≥ 1 and `dirt_seeds` ≥ 1 (and 0 `minecraft:dirt`); craft the jar's dirt-seeds recipe (4 inferium essence + 4 dirt + 1 prosperity seed base, if the gate confirms the same components) with consumption asserted; `SELFTEST=1` expects 0 dirt essence and must fail EXIT:1 naming the observed drops. Bump only once the then-head version has landed verified on registry main.

## Slice 9 — tier-1 dirt crop/essence/seeds (0.2.7)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/gate-dirtcrop.log`).*
Scoped goal quoted from the tail `## Next slice` above (dirt crop family). Licence
MIT rank 0 (`licence-gate` exit 0); `dispatch-gate` exit 0 ("OURS on main:
publish an Update, never an Add"). Manifest already names the live pin
`7ec3f5b46c…` → **no recut** (Task 2's condition false). Merge state: PR #2407
("Update mysticalagriculture 0.2.6") **MERGED** 2026-12-15T22:00:04Z; registry
main head is 0.2.6 sha256 `d983df72…8173b`, while this tree's 0.2.6 bytes
(`58eb9f9b…c6df`, 55,605 B, slice 8) were never published → **0.2.7 verified
unused** before the bump. Author repo `AdLf0208/mystical_agriculture` (PUBLIC,
default `main`). Resume check: no git repo in the port, no in-flight run;
slice 8's run 49668767098 is the baseline (14 runtime tests).

*Jar re-derivation (do-not-invent rule).* `ModCrops.java:30`: `DIRT =
new Crop(..., CropTier.ONE, CropType.RESOURCE, LazyIngredient.item("minecraft:dirt"))`.
`CropRegistry.java:126` gives it the default `MysticalCropBlock` (generic
formula, like stone). `CropComponentIngredient` resolves the seed recipe's
components: E = the tier's essence (tier ONE → inferium), S =
`prosperity_seed_base` (`ModCorePlugin.java:47`), M = dirt. Jar files present
(per-file inventory in the gate log): `blockstates/dirt_crop.json`,
`models/block/dirt_crop.json` (parent `mystical_resource_crop_7`, dirt flower
texture), `models/item/{dirt_essence,dirt_seeds}.json`,
`textures/{block/flower/dirt_flower,item/essence/dirt_essence,item/seeds/dirt_seeds}.png`,
`recipe/seed/crafting/dirt.json` (MEM/ESE/MEM) and
`recipe/essence/minecraft/dirt.json` (8 dirt essence → 24 dirt). The jar ships
**no** `dirt_crop` loot table → the plain-farmland fallback is generated like
stone's (the native hook is authoritative). Blocked parts:
`blocked(custom recipe type mysticalagriculture:infusion)` and
`…:reprocessor` for the two dirt seed recipes (machines not ported); cruxes
unchanged (no base-mod caller).

*Subset carried:* `dirt_crop` block, `dirt_seeds`/`dirt_essence` items, the
flower/stem assets, the seed recipe and the essence conversion, all generated by
`tools/carry_content.py` (red: `--check` exit 1, 16 pending,
`carry-dirt-red.log`; green: 128 files, 0 pending, `carry-dirt-green.log`;
`tools/data_shape.py --data data` 22/22). Rust changed: `runtime` gained the
three id constants and `support.rs` routes `dirt_crop` through the generic
`harvest_resource` formula (`BrokenCrop::Resource { essence, seeds }`, shared
with stone) and attaches the bone-meal Part to it. No new rule: the formula and
its 14 runtime tests were already there (hosted `unit.log`: `14 passed; 0
failed`).

*Hosted proof (Tier G primary).* `gh-slice.sh route … --kind full` →
`ROUTE_DECISION backend=github kind=full`
(`ROUTE_RATIONALE=circle token invalid/suspended -> GH (probe /me failed; owner action to restore Circle account/token)`,
GH core 94%). Run **49804852148** on
`test/github-actions-mysticalagriculture` @ `a99688a`, conclusion **success**:
fmt/unit (14 passed)/clippy (0 warnings)/package-build/native-build/prepare all
`EXIT:0`. Exact parsed lines:
`dirt_seeds on farmland -> mysticalagriculture:dirt_crop[age=0]`;
`dirt growth PASS after 740 ticks: age 0->7`;
`{"scenario":"dirt age=7",...,"drops":{"mysticalagriculture:dirt_essence":1,"mysticalagriculture:dirt_seeds":1}}`
with `dirt loot PASS: age 7 -> 1 dirt_essence + 1 dirt_seeds, 0 minecraft:dirt`;
young crop `0 dirt_essence + 1 dirt_seeds`; recipes
`4 inferium essence + 4 dirt + 1 prosperity seed base -> dirt_seeds` and
`8 dirt essence -> 24 minecraft:dirt (essence conversion)` with consumption
asserted and controls empty; every earlier leg green in the same run. Inverted
SELFTEST leg (`e2e-selftest.log`, ✓) `EXIT:1`:
`FAIL: the stone age-7 crop dropped 1 stone_essence (selftest expects 0); observed drops: {"mysticalagriculture:stone_essence":1,"mysticalagriculture:stone_seeds":1}`
(the first inverted assertion; the dirt branch is the same harness shape).
First attempt **49802746841** failed only at the old stone-seeds control, which
used dirt as its wrong material — now a real dirt-seeds ingredient, so it
crafted `dirt_seeds`; the control is gravel/cobblestone now (harness only: tools
are not packed, package bytes unchanged). Screenshots: **no rendered output was
captured, so no `e2e-shots` frames exist** — text-log assertions only, no visual
claim. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-49804852148/`;
accepted logs also at
`ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/e2e-{default,selftest}-49804852148.log`
(`check-e2e-logs.py mysticalagriculture --strict`: 8 logs, 8 ok; `check-slice.py
mysticalagriculture --strict`: problems=0).

*Package duty.* `cargo horizon-mod build` twice byte-identical (`cmp`), deployed
to the port root: **0.2.7, 60,666 B, sha256
`06c8f4f6dd67b82d341d87234a56ea8ec47fa8785be565c610b817540f976ceb`**;
`cargo horizon-mod check` EXIT:0 ("native-1/7ec3f5b…/e59da90…, for 26.3"),
`fits --build 7ec3f5b` EXIT:0 ("made for"); `verify-sdk-package.py` 1/1;
`data_shape.py` on the package 22/22.

Coverage added: dirt crop block tested (planting, growth 0→7, ripe/young breaks);
dirt essence tested (ripe drop + conversion recipe); dirt seeds tested (planting,
ripe/young drops, crafted); dirt seed recipe tested (output + consumption +
controls); dirt essence conversion tested (24 dirt + consumption + control);
dirt loot fallback table carried (native hook authoritative, as inferium/stone);
infusion/reprocessor dirt seed recipes `blocked(custom recipe type)`; wood/ice/
deepslate crops not ported — next slices.

Changelog 0.2.7 (for the publication): the tier-1 dirt crop joins stone: dirt
seeds plant `mysticalagriculture:dirt_crop`, it grows on farmland through the
wheat template's ages, and a harvest drops the jar's dirt essence and seeds via
the generic resource-crop formula (the block under it decides the extras).
Carried: the dirt crop assets, its seed recipe (4 inferium essence + 4 dirt +
1 prosperity seed base) and the essence conversion (8 dirt essence -> 24 dirt).
Still not included: the infusion/reprocessor seed recipes, cruxes, the wood/
ice/deepslate crops and the machines.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 9 changed Rust glue only: dirt routing in support.rs, no new runtime rule)

## Next slice

- **Family:** tier-1 wood crop — `wood_crop`/`wood_essence`/`wood_seeds` (same generic shape as stone/dirt).
- **Exact gap line:** "Cruxes, the remaining ~118 crops and their seed-crafting recipes." (Gaps bullet, updated by slice 9; stone and dirt carried.)
- **Tier fit:** content/machines; `ModCrops.java:31` wood tier ONE RESOURCE material `#minecraft:logs` (a TAG, not an item) — gate must re-derive from the jar (crop ids, `MEM/ESE/MEM` seed recipe components, essence conversion) and check the content schema accepts a tag ingredient before carrying; `harvest_resource` already covers the drop formula.
- **In-game assertion:** plant `wood_seeds` on `minecraft:farmland[moisture=7]`, grow to age 7, survival-break and assert parsed `ctl break` drops contain `mysticalagriculture:wood_essence` ≥ 1 and `wood_seeds` ≥ 1 (and 0 log items); craft the seed recipe with a log as the tag material and assert consumption; `SELFTEST=1` expects 0 wood essence and must fail EXIT:1 naming the observed drops. Bump only once the then-head version has landed verified on registry main.


## Slice 10 - tier-1 wood crop/essence/seeds (0.2.8)

*Gate (logs: `ports/_shared/evidence/mysticalagriculture/gate-woodcrop.log` + `gate-topup-respawn.log`).*
Scoped goal quoted from the tail `## Next slice` above (wood crop family). Licence
MIT rank 0 (`licence-gate` exit 0); `dispatch-gate` exit 0 ("OURS on main:
publish an Update, never an Add"). Manifest already names the live pin
`7ec3f5b46c…` -> **no recut**. Merge state: registry `main` head 0.2.7 sha256
`06c8f4f6…6ceb`, **no open submit PR** -> **0.2.8 verified unused** before the
bump. Author repo `AdLf0208/mystical_agriculture` (PUBLIC, default `main`);
test branch `test/github-actions-mysticalagriculture`.

*Jar re-derivation (do-not-invent rule).* `ModCrops.java:31`: `WOOD = new
Crop(..., CropTier.ONE, CropType.RESOURCE, LazyIngredient.tag("minecraft:logs"))`
- a TAG, not an item. `CropRegistry` gives it the default `MysticalCropBlock`
(generic formula, like stone/dirt). `CropComponentIngredient.java:70-72` resolves
the seed recipe: E = the tier's essence (tier ONE -> inferium), S =
`prosperity_seed_base`, M = the tag's items. Jar files carried (per-file
inventory in the gate log): wood blockstate/mature model, essence/seeds item
models + textures, flower texture, `recipe/seed/crafting/wood.json`
(MEM/ESE/MEM) and **eight** `recipe/essence/minecraft/<log>.json` conversions
(3 wood essence -> 16 of each log, one pattern per log). The jar ships **no**
`wood_crop` loot table -> the plain-farmland fallback is generated like
stone's (the native hook is authoritative). The 26.3 content schema accepts a
bare `"#minecraft:logs"` ingredient (the pin's
`horizon-mod-vocab/src/item/crafting.rs:30` expands tags; `data_shape.py`
accepts it). Blocked parts: `blocked(custom recipe type
mysticalagriculture:infusion)` and `…:reprocessor` for the two wood seed
recipes (machines not ported); cruxes unchanged.

*Subset carried:* `wood_crop` block, `wood_seeds`/`wood_essence` items, the
flower/stem assets, the seed recipe with the tag and the eight log conversions,
all generated by `tools/carry_content.py` (red: `--check` exit 1,
`carry-wood-red.log`; green: 150 files, 0 pending, `carry-wood-green.log`;
`tools/data_shape.py --data data` 32/32). Rust changed: `runtime` gained the
three id constants and `support.rs` routes `wood_crop` through the generic
`harvest_resource` formula (`BrokenCrop::Resource { essence, seeds }`) and
attaches the bone-meal Part to it. No new rule: the formula and its 14 runtime
tests were already there (hosted `unit.log`: `14 passed; 0 failed`).

*Hosted proof (Tier G primary).* `ROUTE_DECISION backend=github kind=full`
(GitHub primary; queue order GH -> Cloudflare -> CircleCI). Run **49994609974**
on `test/github-actions-mysticalagriculture` @ `269a73c`, conclusion
**success**: fmt/unit (14 passed)/clippy (0 warnings)/package-build/native-build
all `EXIT:0`; default e2e `EXIT:0`. Exact parsed lines:
`wood_seeds on farmland -> mysticalagriculture:wood_crop[age=0]`;
`wood growth PASS after 360 ticks: age 0->7`;
`{"scenario":"wood age=7","block":"minecraft:air","block_before":"mysticalagriculture:wood_crop[age=7]","drops":{"mysticalagriculture:wood_essence":1,"mysticalagriculture:wood_seeds":1}}`
with `wood loot PASS: age 7 -> 1 wood_essence + 1 wood_seeds, 0 logs`; young
crop `0 wood_essence + 1 wood_seeds`; recipes
`4 inferium essence + 4 oak logs + 1 prosperity seed base -> wood_seeds`
(the tag admits a log), `3 wood essence -> 16 minecraft:<log>` for all eight
logs, and `3 wood essence off every log's pattern -> nothing` with controls
empty; `recipe PASS: ... wood_seeds (shaped, material #minecraft:logs) ...`.
Inverted SELFTEST leg `EXIT:1`:
`(selftest, must fail) (selftest: must fail) asserting the wood age-7 crop dropped no wood_essence`
then
`FAIL: the wood age-7 crop dropped 1 wood_essence (selftest expects 0); observed drops: {"mysticalagriculture:wood_essence":1,"mysticalagriculture:wood_seeds":1}`.

*Harness repairs found by the attempts (tools only; the package is unchanged).*
Run 49900205193 failed `cannot break the young wood crop`: the wood plot cell
x=48 lay outside the arena's 4-block water scan (water at 43 120 4), the
farmland dried to dirt and the crop above popped - the wood legs moved to x=45
inside the wet plot. Runs 49913258670/49922967160 then hit the hosted break
flakes and an Ender-Dragon death (`killed by Ender Dragon using magic`) that
left the player dead and, after respawn, in the Overworld while the arena is in
the End: `break_crop`/`break_farmland` now retry up to five times, keep the
failing reply, verify the block actually left (a break can answer ok and leave
it), respawn a dead player, return them to the End arena, and the arena grants
resistance and kills the dragon. Run 49933860307's craft control crafted cherry
logs: vanilla shaped matching tries both orientations, and the main diagonal is
cherry's mirror - the control is now 100/105/108, and the craft phase runs in
survival (creative does not consume the grid), draining any stale grid first
(run 49961795623). The essence loops break 30 times instead of 20 (a 0-in-20
flake, run 49952566898). The SELFTEST wrapper greps for the marker
`(selftest, must fail)` when `SELFTEST_NAME=1` and `(selftest: must fail)`
otherwise, so the inverted line prints both spellings. Run 49986038657 failed in
the Mojang library download (`IncompleteRead`) - infrastructure, not the port -
and 49994609974 was a manual re-dispatch on the same branch.

*Package duty.* `cargo horizon-mod build` twice (local 19:16 and again inside
the hosted workflow), byte-identical (`cmp`): deployed to the port root:
**0.2.8, 68,407 B, sha256
`a32ea30874c730fd12708ca429ecac1e2d13904fd475007df4531f5e4bc7081c`**;
`cargo horizon-mod check` EXIT:0 ("native-1/7ec3f5b…/e59da90…, for 26.3"),
`fits --build 7ec3f5b` EXIT:0 ("made for"); `verify-sdk-package.py` 1/1;
`data_shape.py` on the package 32/32 (159 entries).

Coverage added: wood crop block tested (planting on farmland, growth 0->7,
ripe/young survival breaks); wood essence tested (ripe drop + eight conversions);
wood seeds tested (planting, ripe/young drops, crafted with a tag member);
wood seed recipe tested (output + consumption + gravel control); eight wood
essence conversions tested (each log + the off-pattern control); wood loot
fallback table carried (native hook authoritative); infusion/reprocessor wood
seed recipes `blocked(custom recipe type)`; ice/deepslate crops not ported -
next slices.

Changelog 0.2.8 (for the publication): the tier-1 wood crop joins stone and
dirt: wood seeds plant `mysticalagriculture:wood_crop`, it grows on farmland
through the wheat template's ages, and a harvest drops the jar's wood essence
and seeds via the generic resource-crop formula. Carried: the wood crop assets,
its seed recipe (4 inferium essence + 4 logs of any kind + 1 prosperity seed
base - the material is the `#minecraft:logs` tag) and all eight wood-essence ->
16-log conversions. Still not included: the infusion/reprocessor seed recipes,
cruxes, the ice/deepslate crops and the machines.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 10 changed Rust glue only: wood routing in support.rs, no new runtime rule)

Visual: screenshots read-open 1 frame(s), sha256 215c027920a0af4df7a825a6e88ec4231e23154467fa144ea0f6f4b0600a5c5d, verdict recorded (pixel corroboration only - this runtime has no visual percept; green plant region above farmland matches the parsed wood_crop[age=7]), PNGs deleted

CI: backend=github (ROUTE_DECISION backend=github kind=full run=49994609974); single backend: no other backend tried

## Next slice

- **Family:** tier-1 ice crop - `ice_crop`/`ice_essence`/`ice_seeds` (same generic shape as stone/dirt/wood).
- **Exact gap line:** "Cruxes, the remaining ~118 crops and their seed-crafting recipes." (Gaps bullet, updated by slice 10; stone, dirt and wood carried.)
- **Tier fit:** content/machines; re-derive the ice material from the jar (`ModCrops.java`, the ICE crop line - the clone is deleted, so the gate must quote it from a fresh jar read; do not assume an item vs a tag), plus its seed recipe components and essence conversion; `harvest_resource` already covers the drop formula.
- **In-game assertion:** plant `ice_seeds` on `minecraft:farmland[moisture=7]` inside the watered plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain `mysticalagriculture:ice_essence` >= 1 and `ice_seeds` >= 1 (and 0 ice items); craft the seed recipe with the jar's ice material and assert consumption; `SELFTEST=1` expects 0 ice essence and must fail EXIT:1 naming the observed drops.

## Slice 11 - tier-1 ice crop/essence/seeds (0.2.9)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/gate-icecrop.log`).*
Scoped goal quoted from the tail `## Next slice` (ice crop family). Licence
MIT rank 0 (`licence-gate` exit 0); `dispatch-gate` exit 0 ("OURS on main:
publish an Update, never an Add"). Manifest already names the live pin
`7ec3f5b46c…` -> **no recut**. Merge state: registry `main` head 0.2.7 sha256
`06c8f4f6…6ceb`, PR **#2722** ("Update mysticalagriculture 0.2.8") **OPEN**
(mergedAt null) -> **0.2.9 verified unused** before the bump. Author repo
`AdLf0208/mystical_agriculture` (PUBLIC, default `main`); test branch
`test/github-actions-mysticalagriculture`.

*Jar re-derivation (do-not-invent rule).* `ModCrops.java:32`: `ICE = new
Crop(..., CropTier.ONE, CropType.RESOURCE, LazyIngredient.item("minecraft:ice"))`
- an **ITEM**, not a tag (wood's `minecraft:logs` is the tag; ice is not).
`CropRegistry.java:126` gives it the default `MysticalCropBlock` (generic
formula, like stone/dirt/wood). `CropComponentIngredient.java:70-72` resolves the
seed recipe: E = the tier's essence (tier ONE -> inferium), S =
`prosperity_seed_base`, M = the material's items (`minecraft:ice`). Jar files
carried (per-file inventory in the gate log): `blockstates/ice_crop.json`,
`models/block/ice_crop.json`, `models/item/{ice_essence,ice_seeds}.json`,
`textures/{block/flower/ice_flower,item/essence/ice_essence,item/seeds/ice_seeds}.png`,
`recipe/seed/crafting/ice.json` (MEM/ESE/MEM) and **two** essence conversions:
`recipe/essence/minecraft/ice.json` (EEE/E E/EEE -> 24 ice) and `packed_ice.json`
(3x3 -> 20 packed ice). The jar ships **no** `ice_crop` loot table (0 of its 68
loot-table entries name ice) -> the plain-farmland fallback is generated like
stone's (the native hook is authoritative). Blocked parts: `blocked(custom
recipe type mysticalagriculture:infusion)` and `…:reprocessor` for the two ice
seed recipes (machines not ported); cruxes unchanged.

*Subset carried:* `ice_crop` block, `ice_seeds`/`ice_essence` items, the
flower/stem assets, the seed recipe (material the item `minecraft:ice`) and the
two essence conversions, all generated by `tools/carry_content.py` (red:
`--check` exit 1, 17 pending; green: 166 files, 0 pending; `tools/data_shape.py
--data data` 36/36). Rust changed: `runtime` gained the three id constants and
`support.rs` routes `ice_crop` through the generic `harvest_resource` formula
(`BrokenCrop::Resource { essence, seeds }`, shared with stone/dirt/wood) and
attaches the bone-meal Part to it. No new rule: the formula and its 14 runtime
tests were already there (hosted `unit.log`: `14 passed; 0 failed`).

*Hosted proof (Tier G primary).* `gh-slice.sh route … --kind full` ->
`ROUTE_DECISION backend=github kind=full` ("github primary (pipeline order:
1 GitHub Actions, 2 Cloudflare Builds, 3 CircleCI; GH core 99%)"). Run
**50006788740** on `test/github-actions-mysticalagriculture` @ `4df3b09`,
conclusion **success**: fmt/unit (14 passed)/clippy/package-build/native-build/
prepare all `EXIT:0`. Exact parsed lines:
`ice_seeds on farmland -> mysticalagriculture:ice_crop[age=0]`;
`ice growth PASS after 940 ticks: age 0->7`;
`{"scenario":"ice age=7",...,"drops":{"mysticalagriculture:ice_essence":1,"mysticalagriculture:ice_seeds":1}}`
with `ice loot PASS: age 7 -> 1 ice_essence + 1 ice_seeds, 0 ice items`; young
crop `ice young PASS: age 0 -> 0 ice_essence + 1 ice_seeds`; recipes
`4 inferium essence + 4 ice + 1 prosperity seed base -> ice_seeds`,
`8 ice essence -> 24 minecraft:ice` and `9 ice essence -> 20 minecraft:packed_ice`
with consumption asserted and the packed-ice / short-grid controls empty;
`recipe PASS: … ice_seeds (shaped, material minecraft:ice), … ice essence ->
24 ice / 20 packed ice …`; every earlier leg green in the same run. Inverted
SELFTEST leg `EXIT:1` (the ice assertion is the first inverted one):
`FAIL: the ice age-7 crop dropped 1 ice_essence (selftest expects 0); observed
drops: {"mysticalagriculture:ice_essence":1,"mysticalagriculture:ice_seeds":1}`.
Screenshots: two frames were exported (`e2e-shots-50006788740`), mirrored and
read-open - see the `Visual:` line. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50006788740/`;
accepted logs at
`ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/e2e-{default,selftest}-50006788740.log`.

*Package duty.* `cargo horizon-mod build` twice byte-identical (`cmp`), deployed
to the port root: **0.2.9, 73,875 B, sha256
`b58e338d28f8e9fd59f635a01a9bd01c503472f361dd205dfa42a848ed1b2260`** (175
entries); `cargo horizon-mod check` EXIT:0 ("native-1/7ec3f5b…/e59da90…, for
26.3"), `fits --build 7ec3f5b` EXIT:0 ("made for"); `verify-sdk-package.py` 1/1;
`data_shape.py` on the package 36/36.

Coverage added: ice crop block tested (planting on farmland, growth 0->7,
ripe/young survival breaks); ice essence tested (ripe drop + the two
conversions); ice seeds tested (planting, ripe/young drops, crafted); ice seed
recipe tested (output + consumption + packed-ice control); ice essence
conversions tested (24 ice / 20 packed ice + the short control); ice loot
fallback table carried (native hook authoritative); infusion/reprocessor ice
seed recipes `blocked(custom recipe type)`; the deepslate crop not ported -
next slice.

Changelog 0.2.9 (for the publication): the tier-1 ice crop joins stone, dirt
and wood: ice seeds plant `mysticalagriculture:ice_crop`, it grows on farmland
through the wheat template's ages, and a harvest drops the jar's ice essence and
seeds via the generic resource-crop formula. Carried: the ice crop assets, its
seed recipe (4 inferium essence + 4 ice + 1 prosperity seed base) and both
ice-essence conversions (8 essence -> 24 ice, 9 -> 20 packed ice). Still not
included: the infusion/reprocessor seed recipes, cruxes, the deepslate crop and
the machines.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 11 changed Rust glue only: ice routing in support.rs, no new runtime rule)

Visual: screenshots read-open 2 frame(s), sha256 8abd57fe73c483573fb2ba15686ac5ecccaf640deafe45e0dc196564bdd6c6bb (ice-crop-age7.png), 7f1c3deb46893afca2f5487532f344a660afdd3ffee5528c51926b348bc87d1c (wood-crop-age7.png), verdict recorded (both frames show a small green crop standing on brown farmland under the glowstone ceiling of the End arena with the HUD present - consistent with the parsed ice_crop[age=7] / wood_crop[age=7] at their cells; the species is not distinguishable from the frame, so the frames corroborate and the parsed assertions remain primary), PNGs deleted

CI: backend=github (ROUTE_DECISION backend=github kind=full run=50006788740); single backend: no other backend tried

## Next slice

- **Family:** tier-1 deepslate crop - `deepslate_crop`/`deepslate_essence`/`deepslate_seeds` (the last tier-1 crop; same generic shape as stone/dirt/wood/ice).
- **Exact gap line:** "Cruxes, the remaining ~117 crops and their seed-crafting recipes." (Gaps bullet, updated by slice 11; stone, dirt, wood and ice carried.)
- **Tier fit:** content/machines; re-derive the deepslate material from the jar (`ModCrops.java:33` - the clone may be gone, so quote it from a fresh read; do not assume an item vs a tag), plus its seed recipe components and essence conversion; `harvest_resource` already covers the drop formula.
- **In-game assertion:** plant `deepslate_seeds` on `minecraft:farmland[moisture=7]` inside the watered plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain `mysticalagriculture:deepslate_essence` >= 1 and `deepslate_seeds` >= 1 (and 0 `minecraft:deepslate`); craft the seed recipe with the jar's deepslate material and assert consumption; `SELFTEST=1` expects 0 deepslate essence and must fail EXIT:1 naming the observed drops.

## Slice 12 - tier-1 deepslate crop/essence/seeds (0.2.10)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/gate-deepslatecrop.log`; the
brief on disk is `var/migration/brief-slice-mysticalagriculture-topup.md`, whose
scoped-goal text still describes the finished 0.2.9 ice slice - the notes tail
`## Next slice` and the dispatch both name the deepslate crop, which is followed).*
Scoped goal quoted from the tail `## Next slice`: "tier-1 deepslate crop -
`deepslate_crop`/`deepslate_essence`/`deepslate_seeds` (the last tier-1 crop; same
generic shape as stone/dirt/wood/ice)". Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT status=ported -> dispatchable"); `dispatch-gate` exit 0
("OURS on main (status=ported): publish an Update, never an Add"). Manifest already
names the live pin `7ec3f5b46c…` -> **no recut**. Merge state re-checked at the gate:
registry `main` head **0.2.7** (sha256 `06c8f4f6…6ceb`), PR **#2722** ("Update
mysticalagriculture 0.2.9", branch `submit/mysticalagriculture-0.2.8`) **OPEN**
(mergedAt null) carrying the 0.2.8 and 0.2.9 records -> **0.2.10 verified unused**
before the bump. Author repo `AdLf0208/mystical_agriculture` (PUBLIC, default
`main`); test branch `test/github-actions-mysticalagriculture` resolved (was
`4df3b09`, the 0.2.9 ice bytes).

*Jar re-derivation (do-not-invent rule).* The upstream clone had been deleted, so
it was re-cloned (`ports/_shared/upstream/mysticalagriculture`, branch `1.21`,
commit `ce1a5abae2e8484917194ba51bfa44031c87c8867`) and read fresh:
`ModCrops.java:33` `DEEPSLATE = new Crop(..., CropTier.ONE, CropType.RESOURCE,
LazyIngredient.item("minecraft:deepslate"))` - an **ITEM**, not a tag;
`CropRegistry.java:120-127` gives it the default `MysticalCropBlock` (generic
formula, like stone/dirt/wood/ice); `CropComponentIngredient.java:67-72` resolves
the seed recipe's components (ESSENCE -> the tier's essence, tier ONE -> inferium;
SEED -> the RESOURCE crafting seed `prosperity_seed_base`; MATERIAL -> the
material's items, `minecraft:deepslate`). Jar files present (per-file inventory in
the gate log): `blockstates/deepslate_crop.json` (732 B),
`models/block/deepslate_crop.json` (155 B), `models/item/{deepslate_essence,
deepslate_seeds}.json` (130/126 B), `textures/block/flower/deepslate_flower.png`
(473 B), `textures/item/essence/deepslate_essence.png` (311 B),
`textures/item/seeds/deepslate_seeds.png` (242 B),
`recipe/seed/crafting/deepslate.json` (MEM/ESE/MEM) and **two** essence
conversions: `recipe/essence/minecraft/deepslate.json` (`EEE/ECE/EEE`, 8
deepslate essence + 1 `coal_essence` -> 20 `minecraft:deepslate`) and
`cobbled_deepslate.json` (`EEE/E E/EEE`, 8 deepslate essence -> 24
`minecraft:cobbled_deepslate`). The jar ships **no** `deepslate_crop` loot table
(0 of its entries name it; only the deepslate ore tables exist) -> the
plain-farmland fallback is generated like stone's (the native hook is
authoritative). Blocked parts: `blocked(coal_essence_not_ported)` for the
essence->deepslate conversion (the coal crop is a later slice; stone's essence
recipe has the same gap), `blocked(custom recipe type
mysticalagriculture:infusion)` and `…:reprocessor` for the two deepslate seed
recipes (machines not ported), cruxes unchanged (no base-mod caller,
`Crop.java:511`). No upstream defect found in this family: the generic formula
and the two conversions are internally consistent.

*Subset carried:* `deepslate_crop` block, `deepslate_seeds`/`deepslate_essence`
items, the flower/stem assets, the seed recipe (material the item
`minecraft:deepslate`) and the cobbled-deepslate conversion, all generated by
`tools/carry_content.py` (red: `--check` exit 1, 16 pending,
`carry-deepslate-red.log`; green: 181 files, 0 pending, `carry-deepslate-green.log`;
`tools/data_shape.py --data data` 39/39). Rust changed (glue only): `runtime`
gained the three id constants (`DEEPSLATE_CROP`/`_ESSENCE`/`_SEEDS`) and
`support.rs` routes `deepslate_crop` through the generic `harvest_resource`
formula (`BrokenCrop::Resource { essence, seeds }`, shared with stone/dirt/wood/
ice) and attaches the bone-meal Part to it. No new rule: the formula and its 14
runtime tests were already there (hosted `unit.log`: `14 passed; 0 failed`;
local `cargo test`: 14 passed).

*Hosted proof (Tier G primary).* `gh-slice.sh route … --kind full` ->
`ROUTE_BACKEND=github ROUTE_KIND=full`
("github primary (pipeline order: 1 GitHub Actions, 2 Cloudflare Builds, 3
CircleCI; GH core 87%)"), and the dispatch printed `ROUTE_DECISION
backend=github kind=full`. First dispatch attempt hit GitHub's API rate limit
(`API rate limit exceeded for user ID 107615167`, reset 09:38:18Z - the branch
existed per `git ls-remote`); backed off to the reset, then dispatched. Run
**50018072716** on `test/github-actions-mysticalagriculture` @ `28566a9`,
conclusion **success**: fmt/unit (14 passed)/clippy/package-build/native-build/
prepare all `EXIT:0`. Exact parsed lines:
`deepslate_seeds on farmland -> mysticalagriculture:deepslate_crop[age=0]`;
`deepslate growth PASS after 500 ticks: age 0->7`;
`{"scenario":"deepslate age=7","block":"minecraft:air","block_before":"mysticalagriculture:deepslate_crop[age=7]","drops":{"mysticalagriculture:deepslate_essence":1,"mysticalagriculture:deepslate_seeds":1}}`
with `deepslate loot PASS: age 7 -> 1 deepslate_essence + 1 deepslate_seeds, 0 deepslate items`;
young crop `{"scenario":"deepslate age=0",...,"drops":{"mysticalagriculture:deepslate_seeds":1}}`
with `deepslate young PASS: age 0 -> 0 deepslate_essence + 1 deepslate_seeds`;
recipes `4 inferium essence + 4 deepslate + 1 prosperity seed base ->
deepslate_seeds`, `4 inferium essence + 4 cobbled deepslate + 1 prosperity seed
base -> nothing (not deepslate)`, `8 deepslate essence -> 24
minecraft:cobbled_deepslate (essence conversion)` and `7 deepslate essence
(short ring) -> nothing`; `recipe PASS: … deepslate_seeds (shaped, material
minecraft:deepslate), … deepslate essence -> 24 cobbled deepslate …`; every
earlier leg green in the same run. Inverted SELFTEST leg `EXIT:1` (the deepslate
assertion is the first inverted one):
`(selftest, must fail) (selftest: must fail) asserting the deepslate age-7 crop
dropped no deepslate_essence` then
`FAIL: the deepslate age-7 crop dropped 1 deepslate_essence (selftest expects 0);
observed drops: {"mysticalagriculture:deepslate_essence":1,"mysticalagriculture:deepslate_seeds":1}`.
Screenshots: the run exported `e2e-shots-50018072716` (three frames); the
deepslate one was read-open - see the `Visual:` line. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50018072716/`;
accepted logs at
`ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/e2e-{default,selftest}-50018072716.log`.

*Package duty.* `cargo horizon-mod build` twice byte-identical (`cmp`), deployed
to the port root: **0.2.10, 79,565 B, sha256
`c30be3e250a8cbe7479740fcadbd447f2b259d5f1631089f6bd11fc6cf84b9ea`** (190
entries). *Top-up 2026-12-17:* the first 0.2.10 build had `horizon-mod.toml`
still at `version = "0.2.9"` inside the archive (the manifest bump had been
missed; `Cargo.toml` was already 0.2.10); the manifest was bumped to 0.2.10,
the package rebuilt twice byte-identically (inner `horizon-mod.toml` and
`Cargo.toml` both say 0.2.10; log
`ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/package-build-0.2.10.log`)
and the hash above supersedes the earlier `8ac97193…` pre-bump package.
`cargo horizon-mod check` EXIT:0 ("native-1/7ec3f5b…/e59da90…, for
26.3"), `fits --build 7ec3f5b` EXIT:0 ("made for"); `verify-sdk-package.py` 1/1;
`data_shape.py` on the package 39/39.

Coverage added: deepslate crop block tested (planting on farmland, growth 0->7,
ripe/young survival breaks); deepslate essence tested (ripe drop + the
cobbled-deepslate conversion); deepslate seeds tested (planting, ripe/young
drops, crafted); deepslate seed recipe tested (output + consumption + cobbled
control); deepslate essence conversion tested (24 cobbled deepslate + short-ring
control); the 8+coal-essence -> 20 deepslate conversion
`blocked(coal_essence_not_ported)`; infusion/reprocessor deepslate seed recipes
`blocked(custom recipe type)`; deepslate loot fallback table carried (native hook
authoritative). Tier-1 crop set (stone, dirt, wood, ice, deepslate) is now
complete.

Changelog 0.2.10 (for the publication): the tier-1 deepslate crop completes the
tier-1 set: deepslate seeds plant `mysticalagriculture:deepslate_crop`, it grows
on farmland through the wheat template's ages, and a harvest drops the jar's
deepslate essence and seeds via the generic resource-crop formula. Carried: the
deepslate crop assets, its seed recipe (4 inferium essence + 4 deepslate + 1
prosperity seed base) and the deepslate-essence conversion to 24 cobbled
deepslate. Still not included: the infusion/reprocessor seed recipes, the
deepslate conversion that needs coal essence, cruxes and the machines.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 12 changed Rust glue only: deepslate routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 1 frame(s), sha256 067c56e0e8a8346450a308af993943c39d570770ceb04f06e195e21a7f4eadea, verdict recorded (this runtime has no visual percept: the read-open returned the frame and a pixel sample counts 77 green-ish vs 17,132 brown-ish points - a small plant over farmland, consistent with the parsed deepslate_crop[age=7]; the exported file is the SELFTEST leg's later capture of the same filename, 331,243 B, while the default leg's 628,353 B capture was overwritten), PNGs deleted

CI: backend=github (ROUTE_DECISION backend=github kind=full run=50018072716); single backend: no other backend tried

## Slice 13 - tier-2 coal crop/essence/seeds (0.2.11)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/gate-coalcrop.log`; the
brief on disk `var/migration/brief-slice-mysticalagriculture-topup.md` was rewritten for this
slice and passes `check-skills.py --brief` - the previous text still described the finished
0.2.9 ice slice).*
Scoped goal quoted from the dispatch (the notes tail `## Next slice` at the gate still named the
finished 0.2.10 deepslate crop, so the dispatch supersedes it): "tier-2 coal crop
(coal_crop/coal_seeds/coal_essence; jar files present) - unblocks carried-but-blocked essence
conversions needing coal_essence (deepslate 20-deepslate and stone)". Licence MIT rank 0
(`licence-gate` exit 0: "mysticalagriculture: MIT  status=ported -> dispatchable");
`dispatch-gate` exit 0 ("mysticalagriculture: registry -> OURS on main (status=ported):
publish an Update, never an Add"). Manifest already names the live pin
`7ec3f5b46c…`/`e59da909…` -> **no recut**; delivered package at the gate: 0.2.10,
79,565 B, sha256 `c30be3e2…b9ea`. Merge state re-checked at the gate with `gh`:
registry `main` entry head **0.2.7** (sha256 `06c8f4f6…6ceb`), PR **#2722**
("Update mysticalagriculture 0.2.10", branch `submit/mysticalagriculture-0.2.8`)
**OPEN**, `mergedAt` **null** -> **0.2.11 verified unused** before the bump.
Author repo `AdLf0208/mystical_agriculture` (PUBLIC, default `main`); test branch
`test/github-actions-mysticalagriculture` resolved at `28566a9` (the 0.2.10 deepslate bytes),
re-prepared to `9b98074` for this slice's bytes.

*Jar re-derivation (do-not-invent rule).* The upstream clone was re-cloned
(`ports/_shared/upstream/mysticalagriculture`, branch `1.21`, commit
`ce1a5aba2e8484917194ba51bfa44031c87c8867`) and read fresh:
`ModCrops.java:38` `COAL = new Crop(..., CropTier.TWO, CropType.RESOURCE,
LazyIngredient.item("minecraft:coal"))` - an **ITEM**, and the crop is **tier TWO**;
`CropRegistry.java:120-127` gives it the default `MysticalCropBlock` (generic formula, like
stone/dirt/wood/ice/deepslate); `CropComponentIngredient.java:67-72` resolves the seed
recipe's components (ESSENCE -> the tier's essence, SEED -> the RESOURCE crafting seed
`prosperity_seed_base`, MATERIAL -> the material's items, `minecraft:coal`), and
`ModCorePlugin.java:42` pins `CropTier.TWO` to **`prudentium_essence`** (not inferium - the
first crop whose seed recipe is not tier 1). Jar files present (per-file inventory in the
gate log): `blockstates/coal_crop.json` (727 B), `models/block/coal_crop.json` (150 B),
`models/item/{coal_essence,coal_seeds}.json` (125/121 B),
`textures/block/flower/coal_flower.png` (222 B), `textures/item/essence/coal_essence.png`
(179 B), `textures/item/seeds/coal_seeds.png` (154 B), `recipe/seed/crafting/coal.json`
(MEM/ESE/MEM) and **four** coal-essence conversions: `recipe/essence/minecraft/coal.json`
(`EEE/E E/EEE`, 8 coal essence -> 12 `minecraft:coal`), `charcoal.json` (`EEE/ECE/EEE`, 8
wood essence + 1 coal essence -> 12 `minecraft:charcoal`), `stone.json` (8 stone essence +
1 coal essence -> 20 `minecraft:stone`) and `deepslate.json` (8 deepslate essence + 1 coal
essence -> 20 `minecraft:deepslate`) - the last three were carried-but-blocked until this
slice. The jar ships **no** `coal_crop` loot table (all 68 of its loot tables were listed, none
names it) -> the plain-farmland fallback is generated (the native hook is authoritative).
Still blocked: the infusion/reprocessor coal seed recipes and the soul-extraction recipe
(`mysticalagriculture:infusion` / `:reprocessor` / `:soul_extraction` custom types; machines not
ported); cruxes unchanged (no base-mod caller). No upstream defect found in this family: the
tier-2 essence resolution, the generic drop formula and the four conversions are internally
consistent.

*Subset carried:* `coal_crop` block, `coal_seeds`/`coal_essence` items, the flower/stem assets,
the seed recipe (material the item `minecraft:coal`, E `prudentium_essence`), the four
coal-essence conversions and the fallback loot table, all generated by `tools/carry_content.py`
(red: `--check` exit 1, 19 pending, `carry-coal-red.log`; green: 199 files, 0 pending,
`carry-coal-green.log`; `tools/data_shape.py --data data` 45/45). Rust changed (glue only):
`runtime` gained the three id constants (`COAL_CROP`/`_ESSENCE`/`_SEEDS`) and `support.rs`
routes `coal_crop` through the generic `harvest_resource` formula (shared with
stone/dirt/wood/ice/deepslate) and attaches the bone-meal Part to it. No new rule: the formula
and its 14 runtime tests were already there (hosted `unit.log`: `14 passed; 0 failed`).

*Hosted proof (Tier G primary).* `gh-slice.sh route … --kind full` -> `ROUTE_BACKEND=github`
("github primary (pipeline order: 1 GitHub Actions, 2 Cloudflare Builds, 3 CircleCI; GH core
87%)"), and the dispatch printed `ROUTE_DECISION backend=github kind=full` then
`ROUTE_DECISION backend=github kind=full run=50029907148`. The first dispatch attempt hit an
API 403 rate limit (recorded; backed off to the reset at 10:38:21Z), then dispatched. Run
**50029907148** on `test/github-actions-mysticalagriculture` @ `9b98074`, conclusion
**success**: fmt/clippy/unit (14 passed)/package-build/native-build/prepare all `EXIT:0`.
Exact parsed lines: `coal_seeds on farmland -> mysticalagriculture:coal_crop[age=0]`;
`coal growth PASS after 460 ticks: age 0->7`;
`{"scenario":"coal age=7","block":"minecraft:air","block_before":"mysticalagriculture:coal_crop[age=7]","drops":{"mysticalagriculture:coal_essence":1,"mysticalagriculture:coal_seeds":1}}`
with `coal loot PASS: age 7 -> 1 coal_essence + 1 coal_seeds, 0 coal items`; young crop
`{"scenario":"coal age=0",...,"drops":{"mysticalagriculture:coal_seeds":1}}` with
`coal young PASS: age 0 -> 0 coal_essence + 1 coal_seeds`; recipes
`4 prudentium essence + 4 coal + 1 prosperity seed base -> coal_seeds`,
`4 prudentium essence + 4 charcoal + 1 prosperity seed base -> nothing (not coal)`,
`8 coal essence -> 12 minecraft:coal (essence conversion)`,
`7 coal essence (short ring) -> nothing`,
`8 stone_essence + 1 coal essence -> 20 minecraft:stone (centred conversion)`,
`8 deepslate_essence + 1 coal essence -> 20 minecraft:deepslate (centred conversion)`,
`8 wood_essence + 1 coal essence -> 12 minecraft:charcoal (centred conversion)`, each wrong-centre
control `-> null`; `recipe PASS: … coal_seeds (shaped, material minecraft:coal, tier-2 E
prudentium_essence), … coal essence -> 12 coal, and the coal-centred stone/charcoal/deepslate
conversions (20 stone / 12 charcoal / 20 deepslate) …`. Earlier legs all green in the same run.
Inverted SELFTEST leg `EXIT:1` (the coal assertion is the first inverted one):
`(selftest, must fail) (selftest: must fail) asserting the coal age-7 crop dropped no coal_essence`
then `FAIL: the coal age-7 crop dropped 1 coal_essence (selftest expects 0); observed drops:
{"mysticalagriculture:coal_essence":1,"mysticalagriculture:coal_seeds":1}`.
Screenshots: the run exported `e2e-shots-50029907148` (four frames: coal, deepslate, ice, wood);
the coal one was read-open - see the `Visual:` line. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50029907148/`; accepted
logs at `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/e2e-{default,selftest}-50029907148.log`.

*Package duty.* Version bumped to **0.2.11** in `horizon-mod.toml` and `Cargo.toml`;
`cargo horizon-mod build` twice byte-identical (`cmp`), deployed to the port root:
**0.2.11, 85,670 B, sha256 `b3e5480011440355f2548be71ea74f5116668f87aa1723e5b642d60010241877`**
(208 entries; the archive's inner `horizon-mod.toml` says 0.2.11, matching the bump).
`cargo horizon-mod check` EXIT:0 ("native-1/7ec3f5b…/e59da90…, for 26.3"),
`fits --build 7ec3f5b` EXIT:0 ("made for"); `verify-sdk-package.py` 1/1; `data_shape.py` on the
package 45/45.

Coverage added: coal crop block tested (planting on farmland[moisture=7], growth 0->7,
ripe/young survival breaks); coal essence tested (ripe drop + the 12-coal ring); coal seeds
tested (planting, ripe/young drops, crafted with prudentium essence); coal seed recipe tested
(output + consumption + charcoal control); the four coal-essence conversions tested (12 coal;
20 stone; 20 deepslate; 12 charcoal; each with a wrong-centre control); infusion/reprocessor
coal seed recipes and soul extraction `blocked(custom recipe type)`; coal loot fallback table
carried (native hook authoritative).

Changelog 0.2.11 (for the publication): the first tier-2 crop - coal - lands: coal seeds
plant `mysticalagriculture:coal_crop`, grow on farmland through the wheat template's ages and
drop the jar's coal essence and seeds. Its seed recipe uses prudentium essence (tier 2), and
carrying coal essence completes the four coal-centred conversions: coal essence -> 12 coal,
and stone/deepslate/charcoal from their essence plus coal essence.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 13 changed Rust glue only: coal routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 1 frame(s), sha256 ccd1298d36084d06742c4a52825252b0a29ac9e29083d0adad8d0dcff4e0b16a, verdict recorded (this runtime has no visual percept: the read-open returned the frame and a pixel sample counts 9,021 green-ish vs 74,563 brown-ish points in the lower-middle of the 1280x720 frame - a small plant over farmland, consistent with the parsed coal_crop[age=7]; the mirrored file is the SELFTEST leg's later capture of the same filename, 434,673 B, while the default leg's 432,922 B capture was overwritten), PNGs deleted

CI: backend=github (ROUTE_DECISION backend=github kind=full run=50029907148); single backend: no other backend tried

## Next slice

- **Family:** the next tier-2 resource crop with a plain item material: `amethyst_crop`/`amethyst_essence`/`amethyst_seeds` (`ModCrops.java:41` `AMETHYST`, tier TWO, `LazyIngredient.item("minecraft:amethyst_shard")`) - same generic shape as coal; its seed recipe also uses prudentium essence.
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet, updated by slice 13; seven crops carried.)
- **Tier fit:** content/machines; re-derive the amethyst material, tier and recipe set from the jar at the gate (do not assume item vs tag), plus its essence conversions; `harvest_resource` already covers the drop formula.
- **In-game assertion:** plant `amethyst_seeds` on `minecraft:farmland[moisture=7]` inside the watered plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain `mysticalagriculture:amethyst_essence` >= 1 and `amethyst_seeds` >= 1 (and 0 `minecraft:amethyst_shard`); craft the seed recipe (prudentium essence + amethyst shard + prosperity seed base) and assert consumption; `SELFTEST=1` expects 0 amethyst essence and must fail EXIT:1 naming the observed drops.

## Slice 14 - tier-2 amethyst crop/essence/seeds (0.2.12)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/gate-amethystcrop.log`).*
Scoped goal quoted from the dispatch (the notes tail `## Next slice` at the gate named the same
family): "amethyst_crop/amethyst_essence/amethyst_seeds (ModCrops.java:41 tier TWO item
minecraft:amethyst_shard)". Licence MIT rank 0 (`licence-gate` exit 0: "mysticalagriculture: MIT
status=ported -> dispatchable"); `dispatch-gate` exit 0 ("OURS on main (status=ported): publish an
Update, never an Add"). Manifest already names the live pin `7ec3f5b46c…`/`e59da909…` -> **no
recut**; delivered package at the gate: 0.2.11, 85,670 B, sha256 `b3e54800…1877`. Merge state
re-checked at the gate with `gh`: registry `main` entry head **0.2.7** (sha256 `06c8f4f6…6ceb`),
PR **#2722** ("Update mysticalagriculture 0.2.11", branch `submit/mysticalagriculture-0.2.8`)
**OPEN**, `mergedAt` **null**, and 0.2.12 is absent from `main` -> **0.2.12 verified unused**
before the bump. Author repo `AdLf0208/mystical_agriculture` (PUBLIC, default `main`); test branch
`test/github-actions-mysticalagriculture` resolved at `9b98074` (the 0.2.11 coal bytes).

*Jar re-derivation (do-not-invent rule).* The upstream clone had been deleted, so it was re-cloned
(`ports/_shared/upstream/mysticalagriculture`, branch `1.21`, commit
`ce1a5aba2e8484917194ba51bfa44031c87c8867`) and read fresh:
`ModCrops.java:41` `AMETHYST = new Crop(..., CropTier.TWO, CropType.RESOURCE,
LazyIngredient.item("minecraft:amethyst_shard"))` - an **ITEM**, and the crop is **tier TWO**;
`CropRegistry.java:120-127` gives it the default `MysticalCropBlock` (generic formula, like
stone/dirt/wood/ice/deepslate/coal); `CropComponentIngredient.java:67-72` resolves the seed
recipe's components (ESSENCE -> the tier's essence, SEED -> the RESOURCE crafting seed
`prosperity_seed_base`, MATERIAL -> the material's items, `minecraft:amethyst_shard`), and
`ModCorePlugin.java:42` pins `CropTier.TWO` to **`prudentium_essence`**. Jar files present
(per-file inventory in the gate log): `blockstates/amethyst_crop.json` (731 B),
`models/block/amethyst_crop.json` (154 B), `models/item/{amethyst_essence,amethyst_seeds}.json`
(129/125 B), `textures/block/flower/amethyst_flower.png` (475 B),
`textures/item/essence/amethyst_essence.png` (331 B), `textures/item/seeds/amethyst_seeds.png`
(234 B), `recipe/seed/crafting/amethyst.json` (MEM/ESE/MEM) and
`recipe/essence/minecraft/amethyst.json` (a ring of 8 -> 20 `minecraft:amethyst_shard`). The jar
ships **no** `amethyst_crop` loot table (0 of its 68 loot-table entries name it) -> the
plain-farmland fallback is generated (the native hook is authoritative). Still blocked: the
infusion/reprocessor amethyst seed recipes (`mysticalagriculture:infusion` / `:reprocessor`
custom types; machines not ported); cruxes unchanged (no base-mod caller). No upstream defect
found in this family: the tier-2 essence resolution, the generic drop formula and the ring
conversion are internally consistent.

*Subset carried:* `amethyst_crop` block, `amethyst_seeds`/`amethyst_essence` items, the
flower/stem assets, the seed recipe (material the item `minecraft:amethyst_shard`, E
`prudentium_essence`) and the amethyst-essence ring, all generated by `tools/carry_content.py`
(red: `--check` exit 1, 16 pending, `carry-amethyst-red.log`; green: 214 files, 0 pending,
`carry-amethyst-green.log`; `tools/data_shape.py --data data` 48/48). Rust changed (glue only):
`runtime` gained the three id constants (`AMETHYST_CROP`/`_ESSENCE`/`_SEEDS`) and `support.rs`
routes `amethyst_crop` through the generic `harvest_resource` formula (shared with
stone/dirt/wood/ice/deepslate/coal) and attaches the bone-meal Part to it. No new rule: the
formula and its 14 runtime tests were already there (local `cargo test`: 14 passed; `sdk-test-0.2.12.log`).

*Hosted proof (Tier G primary).* `gh-slice.sh route … --kind full` -> `ROUTE_BACKEND=github
ROUTE_KIND=full` ("github primary (pipeline order: 1 GitHub Actions, 2 Cloudflare Builds, 3
CircleCI; GH core 83%)"). A first `gh api` burst answered a secondary rate limit (403,
request ids A3A8…/C85C…/C9B2…/AB8A…/B7DA…/CA6E…); after backing off to the reset the dispatch
succeeded: `ROUTE_DECISION backend=github kind=full run=50040803800` (`GH_ACTIVE_RUNS=12
GH_ACTIVE_JOBS=23 GH_CONCURRENT_LIMIT=20` at dispatch; the concurrency-aware rationale recorded
"GH queued: active 23 >= limit 20; Cloudflare ineligible …; CircleCI token invalid/suspended" -
GitHub stayed primary per the queue order). Run **50040803800** on
`test/github-actions-mysticalagriculture` @ `0a09ad4`, conclusion **success**: fmt/clippy/unit
(14 passed)/package-build/native-build/prepare all `EXIT:0`. Exact parsed lines:
`amethyst_seeds on farmland -> mysticalagriculture:amethyst_crop[age=0]`;
`amethyst growth PASS after 540 ticks: age 0->7`;
`{"scenario":"amethyst age=7","block":"minecraft:air","block_before":"mysticalagriculture:amethyst_crop[age=7]","drops":{"mysticalagriculture:amethyst_essence":1,"mysticalagriculture:amethyst_seeds":1}}`
with `amethyst loot PASS: age 7 -> 1 amethyst_essence + 1 amethyst_seeds, 0 amethyst shards`;
young crop `{"scenario":"amethyst age=0",...,"drops":{"mysticalagriculture:amethyst_seeds":1}}`
with `amethyst young PASS: age 0 -> 0 amethyst_essence + 1 amethyst_seeds`; recipes
`4 prudentium essence + 4 amethyst shard + 1 prosperity seed base -> amethyst_seeds`,
`4 prudentium essence + 4 amethyst block + 1 prosperity seed base -> nothing (not amethyst
shard)`, `8 amethyst essence -> 20 minecraft:amethyst_shard (essence conversion)` and
`7 amethyst essence (short ring) -> nothing`; `recipe PASS: … amethyst_seeds (shaped, material
minecraft:amethyst_shard, tier-2 E prudentium_essence), … amethyst essence -> 20 amethyst
shards …`. Every earlier leg green in the same run. Inverted SELFTEST leg `EXIT:1` (the
amethyst assertion is the first inverted one): `(selftest, must fail) (selftest: must fail)
asserting the amethyst age-7 crop dropped no amethyst_essence` then `FAIL: the amethyst age-7
crop dropped 1 amethyst_essence (selftest expects 0); observed drops:
{"mysticalagriculture:amethyst_essence":1,"mysticalagriculture:amethyst_seeds":1}`.
Screenshots: the run exported `e2e-shots-50040803800` (five frames: amethyst, coal, deepslate,
ice, wood); all five were read-open - see the `Visual:` line. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50040803800/`; accepted
logs at `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/e2e-{default,selftest}-50040803800.log`.

*Package duty.* Version bumped to **0.2.12** in `horizon-mod.toml` and `Cargo.toml` before the
hosted run; `cargo horizon-mod build` twice byte-identical (`cmp`), deployed to the port root:
**0.2.12, 91,306 B, sha256
`b118966aa1c5ff56f0eb2ca28c61eed7f6074b0c6bcd462f4e4e33d73d648010`** (223 entries; the archive's
inner `horizon-mod.toml` and `Cargo.toml` both say 0.2.12, matching the bump). The final rebuild
came after the README prose edit (README is a packed root file): the hosted run's package differed
from the delivered one only in `README.md` - `src/`, `assets/` and `data/` are the same bytes the
run exercised - and the final archive was rebuilt twice (`package-build-0.2.12-final-{1,2}.log`,
`cmp` identical) so the deliverable matches the tree exactly (`verify-sdk-package` re-passed).
`cargo horizon-mod check` EXIT:0 ("native-1/7ec3f5b…/e59da90…, for 26.3"),
`fits --build 7ec3f5b` EXIT:0 ("made for"); `verify-sdk-package.py` 1/1; `data_shape.py` on the
package 48/48.

Coverage added: amethyst crop block tested (planting on farmland[moisture=7], growth 0->7,
ripe/young survival breaks); amethyst essence tested (ripe drop + the 20-shard ring); amethyst
seeds tested (planting, ripe/young drops, crafted with prudentium essence); amethyst seed
recipe tested (output + consumption + amethyst-block control); the amethyst-essence conversion
tested (20 shards + short-ring control); infusion/reprocessor amethyst seed recipes
`blocked(custom recipe type)`; amethyst loot fallback table carried (native hook authoritative).

Changelog 0.2.12 (for the publication): the second tier-2 crop - amethyst - lands: amethyst
seeds plant `mysticalagriculture:amethyst_crop`, grow on farmland through the wheat template's
ages and drop the jar's amethyst essence and seeds. Its seed recipe uses prudentium essence
(tier 2) with amethyst shards as the material, and 8 amethyst essence convert to 20 amethyst
shards.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 14 changed Rust glue only: amethyst routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 5 frame(s), sha256 8b96414b286944cfd538547754bfdddd29fb272cce9a4660c5c47e5e96b4c3ed, 7939918f1beda2a3cab2ecc8ab939d0b792faa7096e47e4fd7a9f4a42e33ddc6, 3a78f70116dd00650bdd2e1314ef0a582354ff4a44735648dd9ec266750cb93c, 9ac8610f7f306edf0c22a12cbe4dfaf4ad043e3b40bcba781b420c2e085ee270, 372104ada80e420de9cbcf54d4f798636e0d76a45dfcabc7bd8862f4b75aaa13, verdict recorded (amethyst/coal/deepslate/ice/wood-crop-age7.png: each frame is a first-person End-arena view - glowstone ceiling, wet-farmland plot, a small green crop standing at age 7 and the HUD - consistent with the parsed `<crop>[age=7]` and drop lines; the species is not distinguishable from the frame, so the frames corroborate and the parsed assertions remain primary), PNGs deleted

CI: backend=github (ROUTE_DECISION backend=github kind=full run=50040803800); single backend: no other backend tried

## Next slice

- **Family:** the tier-3 copper crop - `copper_crop`/`copper_essence`/`copper_seeds` (`ModCrops.java` `COPPER`, tier THREE, `LazyIngredient.item("minecraft:copper_ingot")`, re-derived at the gate) - the first tier-3 crop, same generic `MysticalCropBlock` shape; its seed recipe's E is `tertium_essence` (tier 3, `ModCorePlugin`), already carried.
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet, updated by slice 14; eight crops carried.)
- **Tier fit:** content/machines; `harvest_resource` already covers the drop formula, tiers 1-3 essence and farmlands are carried, so only the crop assets, its seed recipe and its essence conversion are new; a tag-vs-item read is the gate's first question.
- **In-game assertion:** plant `copper_seeds` on `minecraft:farmland[moisture=7]` inside the watered plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain `mysticalagriculture:copper_essence` >= 1 and `copper_seeds` >= 1 (and 0 `minecraft:copper_ingot`); craft the seed recipe (4 tertium essence + 4 copper ingots + 1 prosperity seed base) with consumption asserted and a wrong-material control empty; `SELFTEST=1` expects 0 copper essence and must fail EXIT:1 naming the observed drops.

## Slice 15 - tier-3 copper crop/essence/seeds (0.2.13)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/gate-coppercrop.log`).*
Scoped goal quoted from the dispatch (the notes tail `## Next slice` at the gate named the same
family): "tier-3 copper crop (copper_crop/copper_essence/copper_seeds, ModCrops.java COPPER tier
THREE item minecraft:copper_ingot; seed E = tertium_essence); re-derive jar material/tier/recipes
at gate; ... do not redo amethyst 0.2.12 or coal 0.2.11." Licence MIT rank 0 (`licence-gate` exit
0: "mysticalagriculture: MIT status=ported -> dispatchable"); `dispatch-gate` exit 0 ("OURS on
main (status=ported): publish an Update, never an Add"). Manifest already names the live pin
`7ec3f5b46c…`/`e59da909…` -> **no recut**; delivered package at the gate: 0.2.12, 91,306 B, sha256
`b118966a…8010`. Merge state re-checked at the gate with `gh`: registry `main` entry head **0.2.7**
(sha256 `06c8f4f6…6ceb`), PR **#2722** ("Update mysticalagriculture 0.2.12", branch
`submit/mysticalagriculture-0.2.8`) **OPEN**, `mergedAt` **null**, and 0.2.13 is absent from `main`
-> **0.2.13 verified unused** before the bump. Author repo `AdLf0208/mystical_agriculture`
(PUBLIC, default `main`); test branch `test/github-actions-mysticalagriculture` resolved at
`0a09ad4` (the 0.2.12 amethyst bytes), re-prepared to `8861428` for this slice's bytes.

*Jar re-derivation (do-not-invent rule).* The upstream clone was re-cloned
(`ports/_shared/upstream/mysticalagriculture`, branch `1.21`, commit
`ce1a5aba2e8484917194ba51bfa44031c87c8867`) and read fresh:
`ModCrops.java:53` `COPPER = new Crop(..., CropTier.THREE, CropType.RESOURCE,
LazyIngredient.item("minecraft:copper_ingot"))` - an **ITEM**, and the crop is **tier THREE**;
`CropRegistry.java:124-127` gives it the default `MysticalCropBlock` (generic formula, like
stone/dirt/wood/ice/deepslate/coal/amethyst); `CropComponentIngredient.java:67-72` resolves the
seed recipe's components (ESSENCE -> the tier's essence, SEED -> the RESOURCE crafting seed
`prosperity_seed_base`, MATERIAL -> the material's items, `minecraft:copper_ingot`), and
`ModCorePlugin.java:43` pins `CropTier.THREE` to **`tertium_essence`** (the first crop whose E is
tertium). Jar files present (per-file inventory in the gate log): `blockstates/copper_crop.json`
(729 B), `models/block/copper_crop.json` (152 B), `models/item/{copper_essence,copper_seeds}.json`
(127/123 B), `textures/block/flower/copper_flower.png` (1,747 B),
`textures/item/essence/copper_essence.png` (1,656 B), `textures/item/seeds/copper_seeds.png`
(1,595 B), `recipe/seed/crafting/copper.json` (MEM/ESE/MEM) and
`recipe/essence/minecraft/copper_ingot.json` (a ring of 8 -> 6 `minecraft:copper_ingot`). The jar
ships **no** `copper_crop` loot table (0 of its loot-table entries name it) -> the plain-farmland
fallback is generated (the native hook is authoritative). Still blocked:
`blocked(custom recipe type mysticalagriculture:infusion)` and `…:reprocessor` for the two copper
seed recipes (machines not ported); cruxes unchanged (no base-mod caller). No upstream defect
found in this family: the tier-3 essence resolution, the generic drop formula and the ring
conversion are internally consistent.

*Subset carried:* `copper_crop` block, `copper_seeds`/`copper_essence` items, the flower/stem
assets, the seed recipe (material the item `minecraft:copper_ingot`, E `tertium_essence`) and the
copper-essence ring, all generated by `tools/carry_content.py` (red: `--check` exit 1, 16 pending,
`carry-copper-red.log`; green: 229 files, 0 pending, `carry-copper-green.log`;
`tools/data_shape.py --data data` 51/51). Rust changed (glue only): `runtime` gained the three id
constants (`COPPER_CROP`/`_ESSENCE`/`_SEEDS`) and `support.rs` routes `copper_crop` through the
generic `harvest_resource` formula (shared with stone/dirt/wood/ice/deepslate/coal/amethyst) and
attaches the bone-meal Part to it. No new rule: the formula and its 14 runtime tests were already
there (hosted `unit.log`: `14 passed; 0 failed`).

*Hosted proof.* `gh-slice.sh route … --kind full` -> `ROUTE_BACKEND=sengi`
("sengi third (pipeline order: 1 GitHub Actions, 2 Cloudflare Builds, 3 Sengi, 4 Groundbox, 5
CircleCI; active 53 >= limit 20; Cloudflare ineligible (platform boundary: cannot run cargo
ladder/Minecraft e2e), unavailable (CLOUDFLARE_API_TOKEN unset); Sengi third ready (managed GH
runner label sengi-basic-4-ubuntu-2404)"), and the dispatch printed `ROUTE_DECISION backend=sengi
kind=full runner_label=sengi-basic-4-ubuntu-2404`. A first dispatch attempt hit a GitHub API rate
limit on the branch lookup (recorded; backed off, then re-dispatched). Run **50054675349** on
`test/github-actions-mysticalagriculture` @ `8861428`, conclusion **success**: fmt/clippy/unit
(14 passed)/package-build/package-2/check/fits/native-build all `EXIT:0`; `package-manifest.txt`
records `BUILD_CMP=identical` (both builds sha256 `e250e5d3…`), `SDK_PIN=7ec3f5b…`,
`CHECK_EXIT=0`, `FITS_EXIT=0`. Exact parsed lines:
`copper_seeds on farmland -> mysticalagriculture:copper_crop[age=0]`;
`copper growth PASS after 320 ticks: age 0->7`;
`{"scenario":"copper age=7","block":"minecraft:air","block_before":"mysticalagriculture:copper_crop[age=7]","drops":{"mysticalagriculture:copper_essence":1,"mysticalagriculture:copper_seeds":1}}`
with `copper loot PASS: age 7 -> 1 copper_essence + 1 copper_seeds, 0 copper ingots`; young crop
`{"scenario":"copper age=0",...,"drops":{"mysticalagriculture:copper_seeds":1}}` with
`copper young PASS: age 0 -> 0 copper_essence + 1 copper_seeds`; recipes
`4 tertium essence + 4 copper ingot + 1 prosperity seed base -> copper_seeds`,
`4 tertium essence + 4 copper block + 1 prosperity seed base -> nothing (not copper ingot)`,
`8 copper essence -> 6 minecraft:copper_ingot (essence conversion)` and
`7 copper essence (short ring) -> nothing`; `recipe PASS: … copper_seeds (shaped, material
minecraft:copper_ingot, tier-3 E tertium_essence), copper essence -> 6 copper ingots …`. Every
earlier leg green in the same run. Inverted SELFTEST leg `EXIT:1` (the copper assertion is the
first inverted one): `(selftest, must fail) (selftest: must fail) asserting the copper age-7 crop
dropped no copper_essence` then `FAIL: the copper age-7 crop dropped 1 copper_essence (selftest
expects 0); observed drops: {"mysticalagriculture:copper_essence":1,"mysticalagriculture:copper_seeds":1}`.
Screenshots: the run exported `e2e-shots-50054675349` (six frames: copper, coal, deepslate, ice,
wood, amethyst); all six were read-open - see the `Visual:` line. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50054675349/`; accepted
logs at `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/e2e-{default,selftest}-50054675349.log`.

*Package duty.* The hosted workflow built the package twice byte-identically (`BUILD_CMP=identical`,
both sha256 `e250e5d3…`, SDK pin `7ec3f5b…`) and `gh-slice.sh mirror` deployed that verified artifact
to the port root: **0.2.13, 98,836 B, sha256
`e250e5d3fb1e8020233201de4b607bcc774d923b031bd67dac3d3c398a43e3e7`**; its inner
`horizon-mod.toml` and `Cargo.toml` both say 0.2.13, and
`cargo horizon-mod check`/`fits` are the hosted `EXIT:0` lines above. The archive differs from the
port tree in exactly one file, `README.md`: the test branch carries the author repository's README
(`prepare` copies only manifest/src/assets/data/tools), which is older than the port's - the same
README-only delta slice 14 recorded. The local pre-run build (99,000 B, `5cbf8613…`) carries the
tree's README and was superseded by the mirrored hosted artifact.

Coverage added: copper crop block tested (planting on farmland[moisture=7], growth 0->7,
ripe/young survival breaks); copper essence tested (ripe drop + the 6-ingot ring); copper seeds
tested (planting, ripe/young drops, crafted with tertium essence); copper seed recipe tested
(output + consumption + copper-block control); the copper-essence conversion tested (6 ingots +
short-ring control); infusion/reprocessor copper seed recipes `blocked(custom recipe type)`;
copper loot fallback table carried (native hook authoritative).

Changelog 0.2.13 (for the publication): the first tier-3 crop - copper - lands: copper seeds
plant `mysticalagriculture:copper_crop`, grow on farmland through the wheat template's ages and
drop the jar's copper essence and seeds. Its seed recipe uses tertium essence (tier 3) with copper
ingots as the material, and 8 copper essence convert to 6 copper ingots.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 15 changed Rust glue only: copper routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 6 frame(s), sha256 67c180986b5d343c1a9f01f66a3b9439261080eb9df99fb1f412ef5b0222a1bf (copper-crop-age7.png), 5862b7ad0386b0ce12d2bf353a7231d5254b3cb499144d618bf66ed7f716f7db (coal-crop-age7.png), 5bbd0ff72a559c75d6749edc5847f4ab20e304e8c63493e3041ccc8d7d494f98 (deepslate-crop-age7.png), 46a73183a4799194e9d5d2f9f1207cdec1c2fbb67d732b8d8cb743930df3f855 (ice-crop-age7.png), 2b43a874fb298a5d37f5211453db60b4d282e982b05ab0433d53b2e91a80826d (wood-crop-age7.png), 5bce22adf823e91eca04c4cb36aa1614ba1ca0c4d36542f615f7b0a7b18b52ec (amethyst-crop-age7.png), verdict recorded (each frame is a first-person End-arena view - glowstone ceiling, wet-farmland plot, a small green crop standing at age 7 and the HUD - consistent with the parsed `<crop>[age=7]` and drop lines; the species is not distinguishable from the frame, so the frames corroborate and the parsed assertions remain primary), PNGs deleted

CI: backend=sengi (ROUTE_DECISION backend=sengi kind=full run=50054675349); single backend: no other backend tried

## Next slice

- **Family:** the next tier-3 crop in `ModCrops` order - `iron_crop`/`iron_essence`/`iron_seeds`
  (`ModCrops.java:52` `IRON`, tier THREE, `LazyIngredient.tag("c:ingots/iron")`) - same generic
  `MysticalCropBlock` shape as copper; its seed recipe's E is `tertium_essence`, already carried.
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet,
  updated by slice 15; nine crops carried.)
- **Tier fit:** content/machines; `harvest_resource` already covers the drop formula, tiers 1-3
  essence and farmlands are carried, so only the crop assets, its seed recipe and its essence
  conversion are new. **Gate question first:** `IRON`'s material is a TAG (`c:ingots/iron`) and
  26.3 ships no `c:` tags - the gate must decide whether the package declares the tag itself (as
  `dyenamics` did for `c:dyes`) or whether the family is `blocked(c-tag)`; the same read applies to
  nether_quartz/glowstone/redstone, while `OBSIDIAN` is the next plain-item tier-3 crop.
- **In-game assertion:** plant `iron_seeds` on `minecraft:farmland[moisture=7]` inside the watered
  plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain
  `mysticalagriculture:iron_essence` >= 1 and `iron_seeds` >= 1 (and 0 iron ingots); craft the seed
  recipe (4 tertium essence + 4 iron ingots + 1 prosperity seed base) with consumption asserted and
  a wrong-material control empty; `SELFTEST=1` expects 0 iron essence and must fail EXIT:1 naming
  the observed drops.

## Slice 16 - tier-3 iron crop/essence/seeds (0.2.14)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/gate-ironcrop.log`).*
Scoped goal quoted from the dispatch (the notes tail `## Next slice` at the gate named the same
family): "tier-3 iron crop - gate must first decide the c:ingots/iron tag question (26.3 ships
no c: tags; either declare the tag like dyenamics did for c:dyes or record blocked(c-tag);
OBSIDIAN is next plain-item tier-3 crop); then plant iron_seeds on farmland[moisture=7], grow
0->7, break and assert iron_essence >=1 + iron_seeds >=1 (0 iron ingots), craft seed recipe with
tertium essence, invert under SELFTEST=1 EXIT:1 naming observed drops; re-derive jar at gate; do
not redo copper 0.2.13 or amethyst 0.2.12." Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT status=ported -> dispatchable"); `dispatch-gate` exit 0 ("OURS on
main (status=ported): publish an Update, never an Add"). Manifest already names the live pin
`7ec3f5b46c…`/`e59da909…` -> **no recut**; delivered package at the gate: 0.2.13, 99,000 B, sha256
`5cbf8613…74c5`. Merge state re-checked at the gate with `gh`: registry `main` entry head **0.2.7**
(sha256 `06c8f4f6…6ceb`), PR **#2722** ("Update mysticalagriculture 0.2.13", branch
`submit/mysticalagriculture-0.2.8`) **OPEN**, `mergedAt` **null**, and 0.2.14 is absent from `main`
-> **0.2.14 verified unused** before the bump. Author repo `AdLf0208/mystical_agriculture`
(PUBLIC, default `main`); test branch `test/github-actions-mysticalagriculture` resolved at
`8861428` (the 0.2.13 copper bytes), re-prepared to `9e67de7` for this slice's bytes. No other
live session owned the port (the gh-slice active registry and `ps` have no entry for it).

*Jar re-derivation (do-not-invent rule).* The upstream clone was re-cloned
(`ports/_shared/upstream/mysticalagriculture`, branch `1.21`, commit
`ce1a5aba2e8484917194ba51bfa44031c87c8867`) and read fresh:
`ModCrops.java:52` `IRON = new Crop(..., CropTier.THREE, CropType.RESOURCE,
LazyIngredient.tag("c:ingots/iron"))` - a **TAG**, and the crop is **tier THREE**;
`CropRegistry.java:124-127` gives it the default `MysticalCropBlock` (generic formula, like
stone/dirt/wood/ice/deepslate/coal/amethyst/copper); `CropComponentIngredient.java:67-72`
resolves the seed recipe's components (ESSENCE -> the tier's essence, SEED -> the RESOURCE
crafting seed `prosperity_seed_base`, MATERIAL -> the material's items, here the tag's members),
and `ModCorePlugin.java:43` pins `CropTier.THREE` to **`tertium_essence`**. Jar files present:
`blockstates/iron_crop.json` (727 B), `models/block/iron_crop.json` (150 B),
`models/item/{iron_essence,iron_seeds}.json` (125/121 B),
`textures/block/flower/iron_flower.png` (206 B), `textures/item/essence/iron_essence.png` (180 B),
`textures/item/seeds/iron_seeds.png` (154 B), `recipe/seed/crafting/iron.json` (MEM/ESE/MEM,
M = `c:ingots/iron`, E = tier essence, S = prosperity seed base) and
`recipe/essence/minecraft/iron_ingot.json` (a ring of 8 -> 6 `minecraft:iron_ingot`). The jar
ships **no** `iron_crop` loot table -> the plain-farmland fallback is generated (the native hook
is authoritative). Still blocked: `blocked(custom recipe type mysticalagriculture:infusion)` and
`…:reprocessor` for the two iron seed recipes (machines not ported); cruxes unchanged.

*Tag decision: DECLARE `c:ingots/iron` (not `blocked(c-tag)`).* The prepared 26.3 resources ship
**zero** `c` namespace tags. Precedent: `dyenamics` supplies `c:dyes/*` and `c:dusts/glowstone`
in its own data pack, and this port's recipes already read tags (`#minecraft:logs`). So the
package ships `data/c/tags/item/ingots/iron.json` = `{"values": ["minecraft:iron_ingot"]}` and the
seed recipe's M is `#c:ingots/iron`, exactly as the jar's ingredient resolves in ATM10. No
upstream defect found in this family.

*Subset carried:* `iron_crop` block, `iron_seeds`/`iron_essence` items, the flower/stem assets,
the seed recipe (material the tag `c:ingots/iron`, E `tertium_essence`) and the iron-essence ring,
all generated by `tools/carry_content.py` (red: `--check` exit 1, 17 pending,
`carry-iron-red.log`; green: 245 files, 0 pending, `carry-iron-green.log`;
`tools/data_shape.py --data data` 54/54). Rust changed (glue only): `runtime` gained the three id
constants (`IRON_CROP`/`_ESSENCE`/`_SEEDS`) and `support.rs` routes `iron_crop` through the
generic `harvest_resource` formula (shared with stone/dirt/wood/ice/deepslate/coal/amethyst/copper)
and attaches the bone-meal Part to it. No new rule: the formula and its 14 runtime tests were
already there (hosted `unit.log`: `14 passed; 0 failed`).

*Hosted proof.* The first dispatch (run 50068144229) was cancelled: it asked for the BuildPulse
4x runner label that is not configured. The routing was fixed upstream and the slice re-dispatched
on the same branch: `ROUTE_DECISION backend=buildpulse kind=full
runner_label=bp-ubuntu-latest-x64-2x` (queue order GH -> Cloudflare -> Sengi -> Groundbox ->
BuildPulse; GH hosted at its 20-job cap, Sengi 9/8 and Groundbox 5/4 at capacity, Cloudflare
ineligible for a cargo/Minecraft slice). Run **50071350410** on
`test/github-actions-mysticalagriculture` @ `9e67de7`, conclusion **success**: fmt `EXIT:0`,
clippy `EXIT:0`, unit `EXIT:0` (`14 passed; 0 failed`), package-build `EXIT:0`, package-2
`EXIT:0`, package-check `EXIT:0`, package-fits `EXIT:0`, native-build `EXIT:0`,
e2e-package-build `EXIT:0`; `package-manifest.txt` records `BUILD_CMP=identical` (both sha256
`8e423e16…`), `SDK_PIN=7ec3f5b…`, `CHECK_EXIT=0`, `FITS_EXIT=0`. Exact parsed lines:
`iron_seeds on farmland -> mysticalagriculture:iron_crop[age=0]`;
`iron growth PASS after 380 ticks: age 0->7` (default leg; the 600-tick line is the selftest leg);
`{"scenario":"iron age=7","block":"minecraft:air","block_before":"mysticalagriculture:iron_crop[age=7]","drops":{"mysticalagriculture:iron_essence":1,"mysticalagriculture:iron_seeds":1}}`
with `iron loot PASS: age 7 -> 1 iron_essence + 1 iron_seeds, 0 iron ingots`; young crop
`{"scenario":"iron age=0",...,"drops":{"mysticalagriculture:iron_seeds":1}}` with
`iron young PASS: age 0 -> 0 iron_essence + 1 iron_seeds`; recipes
`4 tertium essence + 4 iron ingot + 1 prosperity seed base -> iron_seeds`,
`4 tertium essence + 4 iron block + 1 prosperity seed base -> nothing (not iron ingot)`,
`8 iron essence -> 6 minecraft:iron_ingot (essence conversion)` and
`7 iron essence (short ring) -> nothing`; `recipe PASS: … iron_seeds (shaped, material
#c:ingots/iron, tier-3 E tertium_essence), iron essence -> 6 iron ingots …`. Every earlier leg
green in the same run. Inverted SELFTEST leg `EXIT:1` (the iron assertion is the first inverted
one): `(selftest, must fail) (selftest: must fail) asserting the iron age-7 crop dropped no
iron_essence` then `FAIL: the iron age-7 crop dropped 1 iron_essence (selftest expects 0);
observed drops: {"mysticalagriculture:iron_essence":1,"mysticalagriculture:iron_seeds":1}`.
Screenshots: the run exported `e2e-shots-50071350410` (seven frames: amethyst, coal, copper,
deepslate, ice, iron, wood); all seven were read-open - see the `Visual:` line. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50071350410/`; accepted
logs at `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/e2e-{default,selftest}-50071350410.log`.

*Package duty.* The hosted workflow built the package twice byte-identically (`BUILD_CMP=identical`,
both sha256 `8e423e16…`, SDK pin `7ec3f5b…`) and `gh-slice.sh mirror` deployed that verified artifact
to the port root: 104,018 B, inner `horizon-mod.toml`/`Cargo.toml` both 0.2.14, hosted check/fits
`EXIT:0`. **README drift** (slices 14/15 precedent): the test branch carries the author repository's
README (3,289 B), `prepare` copies only manifest/src/assets/data/tools, and this job never writes
`main`, so the hosted archive differs from the port tree in exactly one file, `README.md`
(hosted 3,289 B vs tree 3,799 B; the other 253 entries byte-identical). `verify-sdk-package`
requires the delivered package to match the tree, so - `LOCAL-FALLBACK-LICENSED: package rebuild
from the final tree (README-only hosted artifact drift, the brief's licensed exception)` - the
package was rebuilt locally twice from the final tree (`package-build-0.2.14-final-{1,2}.log`,
`cmp`-identical) and deployed: **0.2.14, 104,231 B, sha256
`7dfd61fa8a1a0c6b72fe3e0dc1fcd1453f7ecabcc47169b20a1821702a3ec476`** (inner versions 0.2.14;
`cargo horizon-mod check`/`fits --build 7ec3f5b` `EXIT:0`, `sdk-check-0.2.14-final.log` /
`sdk-fits-0.2.14-final.log`). The hosted artifact stays as evidence; the two archives differ only
in `README.md`. `verify-sdk-package.py` -> `1/1 package(s) verified`: it binds the delivered bytes
to the recorded local provenance (ignoring the newer mismatching hosted run as an
intermediate/old build) and its `tests` row reads the older `sdk-test.log` (9 passed) by the
tool's exact-name preference while the current hosted `unit.log` is `14 passed`.

Coverage added: iron crop block tested (planting on farmland[moisture=7], growth 0->7, ripe/young
survival breaks); iron essence tested (ripe drop + the 6-ingot ring); iron seeds tested (planting,
ripe/young drops, crafted with tertium essence through the declared `c:ingots/iron` tag); iron seed
recipe tested (output + consumption + iron-block control); the iron-essence conversion tested
(6 ingots + short-ring control); infusion/reprocessor iron seed recipes `blocked(custom recipe
type)`; iron loot fallback table carried (native hook authoritative).

Changelog 0.2.14 (for the publication): the second tier-3 crop - iron - lands: iron seeds plant
`mysticalagriculture:iron_crop`, grow on farmland through the wheat template's ages and drop the
jar's iron essence and seeds. Its seed recipe uses tertium essence (tier 3) with iron ingots as the
material (the `c:ingots/iron` tag, declared by the package because 26.3 ships no `c` tags), and
8 iron essence convert to 6 iron ingots.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 16 changed Rust glue only: iron routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 7 frame(s), sha256 3bd8f7abe77b721fefe8a5061c758901b1141030d5602e25f14366dbee735994 (iron-crop-age7.png), 0ddee55d5252d65edf27b006f71b92fff5eb05540d4d4da49c7a2f2cf514eb49 (amethyst-crop-age7.png), b1481e09786827a0110b5428095dc914d8ca1dcde1aa731652997c412ad62bd7 (coal-crop-age7.png), 60c6236908f22f66df6dbed04a67e63d1285b2a66bd58aa23939285be48d0b02 (copper-crop-age7.png), ef21eaac8ef73d5a2900983fdaa3ed32de57955f9ca96fa69a9bfa203f7dc821 (deepslate-crop-age7.png), b5bc34b63f08b036e0310e8ae78f590d23c83bc896499232e619938952212493 (ice-crop-age7.png), 03287dbc61595c3ff949dad5cd7b80811836cfedc66e6caf8cee19fa50021960 (wood-crop-age7.png), verdict recorded (each frame is a first-person End-arena view - glowstone ceiling, wet-farmland plot, a small green crop standing at age 7 and the HUD - consistent with the parsed `<crop>[age=7]` and drop lines; the species is not distinguishable from the frame, so the frames corroborate and the parsed assertions remain primary), PNGs deleted

CI: backend=buildpulse (ROUTE_DECISION backend=buildpulse kind=full runner_label=bp-ubuntu-latest-x64-2x run=50071350410); single backend: no other backend tried (the first dispatch run=50068144229 was cancelled on the unconfigured BuildPulse 4x runner label and re-dispatched on the same backend after the label fix)

## Next slice

- **Family:** the next tier-3 crop in `ModCrops` order - `obsidian_crop`/`obsidian_essence`/
  `obsidian_seeds` (`ModCrops.java:57` `OBSIDIAN`, tier THREE,
  `LazyIngredient.item("minecraft:obsidian")`) - same generic `MysticalCropBlock` shape as iron;
  its seed recipe's E is `tertium_essence`, already carried.
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet,
  updated by slice 16; ten crops carried.)
- **Tier fit:** content/machines; `harvest_resource` already covers the drop formula, tiers 1-3
  essence and farmlands are carried, so only the crop assets, its seed recipe and its essence
  conversion are new. The tag precedent is now proven in game (`#c:ingots/iron` declared by the
  package), so the remaining tag-material crops (nether_quartz/glowstone/redstone) are unblocked
  the same way.
- **In-game assertion:** plant `obsidian_seeds` on `minecraft:farmland[moisture=7]` inside the
  watered plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain
  `mysticalagriculture:obsidian_essence` >= 1 and `obsidian_seeds` >= 1 (and 0
  `minecraft:obsidian`); craft the seed recipe (4 tertium essence + 4 obsidian + 1 prosperity seed
  base) with consumption asserted and a wrong-material control empty; `SELFTEST=1` expects 0
  obsidian essence and must fail EXIT:1 naming the observed drops.

## Slice 17 - tier-3 obsidian crop/essence/seeds (0.2.15)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/gate-obsidiancrop.log`).*
Scoped goal quoted from the dispatch (the notes tail `## Next slice` at the gate named the same
family): "obsidian_crop/obsidian_essence/obsidian_seeds (ModCrops.java:57 OBSIDIAN tier THREE
LazyIngredient.item minecraft:obsidian generic MysticalCropBlock E tertium_essence already carried)
... do not redo iron 0.2.14 or copper 0.2.13". Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0 ("OURS on main
(status=ported): publish an Update, never an Add"). Manifest already names the live pin
`7ec3f5b46c…`/`e59da909…` -> **no recut**; delivered package at the gate: 0.2.14, 104,231 B, sha256
`7dfd61fa…76`. Merge state re-checked at the gate with `gh`: registry `main` entry head **0.2.7**
(sha256 `06c8f4f6…6ceb`), PR **#2722** ("Update mysticalagriculture 0.2.14", branch
`submit/mysticalagriculture-0.2.8`, head repository `AdLf0208/horizon-mods`, head `ecbd9f70`) **OPEN**,
`mergedAt` **null**, and its branch carries the 0.2.8-0.2.14 records -> **0.2.15 verified unused**
before the bump. Author repo `AdLf0208/mystical_agriculture` (PUBLIC, default `main`); test branch
resolved at `9e67de7` (the 0.2.14 iron bytes), re-prepared for this slice. No other live session
owned the port (the session registry's only entry is this session).

*Jar re-derivation (do-not-invent rule).* The upstream clone was re-cloned
(`ports/_shared/upstream/mysticalagriculture`, branch `1.21`, commit
`ce1a5aba2e8484917194ba51bfa44031c87c8867`) and read fresh: `ModCrops.java:57`
`OBSIDIAN = new Crop(..., CropTier.THREE, CropType.RESOURCE, LazyIngredient.item("minecraft:obsidian"))`
- an **ITEM**, and the crop is **tier THREE**; `CropRegistry.onRegisterBlocks` gives it the default
`MysticalCropBlock` (generic formula, like stone/dirt/wood/ice/deepslate/coal/amethyst/copper/iron);
`CropComponentIngredient.initMatchingStacks` resolves the seed recipe's components (ESSENCE -> the
tier's essence, and `ModCorePlugin.java:43` pins `CropTier.THREE` to **`tertium_essence`**; SEED ->
`prosperity_seed_base`; MATERIAL -> the material's items, `minecraft:obsidian`). Jar files present
(per-file inventory in the gate log): `blockstates/obsidian_crop.json` (731 B),
`models/block/obsidian_crop.json` (154 B), `models/item/{obsidian_essence,obsidian_seeds}.json`
(129/125 B), `textures/block/flower/obsidian_flower.png` (463 B),
`textures/item/essence/obsidian_essence.png` (303 B), `textures/item/seeds/obsidian_seeds.png`
(229 B), `recipe/seed/crafting/obsidian.json` (MEM/ESE/MEM) and `recipe/essence/minecraft/
obsidian.json` (`EEE/E E/EEE` -> 8 `minecraft:obsidian`). The jar ships **no** `obsidian_crop` loot
table -> the plain-farmland fallback is generated (the native hook is authoritative). Still blocked:
`blocked(custom recipe type mysticalagriculture:infusion)` and `…:reprocessor` for the two obsidian
seed recipes (machines not ported); cruxes unchanged (no base-mod caller). No upstream defect found
in this family: the tier-3 essence resolution, the generic drop formula and the ring conversion
(the jar's 8 obsidian, unlike the 6 ingots of copper/iron) are internally consistent.

*Subset carried:* `obsidian_crop` block, `obsidian_seeds`/`obsidian_essence` items, the flower/stem
assets, the seed recipe (material the item `minecraft:obsidian`, E `tertium_essence`) and the
obsidian-essence ring, all generated by `tools/carry_content.py` (red: `--check` exit 1, 16 pending,
`carry-obsidian-red.log`; green: 260 files, 0 pending, `carry-obsidian-green.log`;
`tools/data_shape.py --data data` 57/57, `data_shape-obsidian.log`). Rust changed (glue only):
`runtime` gained the three id constants (`OBSIDIAN_CROP`/`_ESSENCE`/`_SEEDS`) and `support.rs`
routes `obsidian_crop` through the generic `harvest_resource` formula (shared with
stone/dirt/wood/ice/deepslate/coal/amethyst/copper/iron) and attaches the bone-meal Part to it. No
new rule: the formula and its 14 runtime tests were already there (hosted `unit.log`: `14 passed;
0 failed`).

*Hosted proof (Tier G primary).* `gh-slice.sh route … --kind full` -> `ROUTE_BACKEND=github`,
`ROUTE_RATIONALE` "GH queued: active 26 >= limit 20; Cloudflare ineligible (platform boundary:
cannot run cargo ladder/Minecraft e2e); Sengi at capacity (active 10/8); Groundbox at capacity
(active 6/4); BuildPulse fifth unavailable (API status probe failed (HTTP 401)); CircleCI token
invalid/suspended", and the dispatch printed `ROUTE_DECISION backend=github kind=full
runner_label=ubuntu-24.04`. First run **50087081980** **failed** at `craft_check.py` ("no menu is
open after 12 interacts") *after the obsidian legs themselves passed*; diagnosed from the log, not
guessed: the player stood at y=111 while breaking farmland at y=120 - below the End arena's floor,
i.e. no longer in the End (a respawn can leave the player in the Overworld) - and the craft retries
kept teleporting within the wrong dimension. Harness fix only (tools are not packed): `tools/e2e.sh`
forces `execute in minecraft:the_end run tp` before the craft phase and `tools/craft_check.py`'s
per-attempt tp is End-forced too. Re-prepared (`9c6fe0e`) and re-dispatched: run **50092434044** on
`test/github-actions-mysticalagriculture`, conclusion **success**: fmt/unit (14 passed)/clippy/
package-build/package-2/check/fits/native-build all `EXIT:0`; `package-manifest.txt` records
`BUILD_CMP=identical` (both sha256 `620488a2…`), `SDK_PIN=7ec3f5b…`, `CHECK_EXIT=0`, `FITS_EXIT=0`.
Exact parsed lines: `obsidian_seeds on farmland -> mysticalagriculture:obsidian_crop[age=0]`;
`obsidian growth PASS after 360 ticks: age 0->7`;
`{"scenario":"obsidian age=7",...,"drops":{"mysticalagriculture:obsidian_essence":1,"mysticalagriculture:obsidian_seeds":1}}`
with `obsidian loot PASS: age 7 -> 1 obsidian_essence + 1 obsidian_seeds, 0 obsidian items`;
`{"scenario":"obsidian age=0",...,"drops":{"mysticalagriculture:obsidian_seeds":1}}` with
`obsidian young PASS: age 0 -> 0 obsidian_essence + 1 obsidian_seeds`; recipes
`4 tertium essence + 4 obsidian + 1 prosperity seed base -> obsidian_seeds`,
`4 tertium essence + 4 crying obsidian + 1 prosperity seed base -> nothing (not obsidian)`,
`8 obsidian essence -> 8 minecraft:obsidian (essence conversion)` and
`7 obsidian essence (short ring) -> nothing`; `recipe PASS: … obsidian_seeds (shaped, material
minecraft:obsidian, tier-3 E tertium_essence), obsidian essence -> 8 obsidian …`. Every earlier leg
green in the same run. Inverted SELFTEST leg `EXIT:1` (the obsidian assertion is the first inverted
one): `(selftest, must fail) (selftest: must fail) asserting the obsidian age-7 crop dropped no
obsidian_essence` then `FAIL: the obsidian age-7 crop dropped 1 obsidian_essence (selftest expects
0); observed drops: {"mysticalagriculture:obsidian_essence":1,"mysticalagriculture:obsidian_seeds":1}`.
Screenshots: the run exported `e2e-shots-50092434044` (8 frames); all were read-open - see the
`Visual:` line. Mirrored: `ports/_shared/evidence/github-actions-probes/mysticalagriculture/
run-50092434044/`; accepted logs at `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/
e2e-{default,selftest}-50092434044.log`.

*Package duty.* The hosted workflow built the package twice byte-identically (`BUILD_CMP=identical`,
both sha256 `620488a2…`, SDK pin `7ec3f5b…`) and `gh-slice.sh mirror` deployed that verified artifact
to the port root: 0.2.15, 109,569 B (inner `horizon-mod.toml` and `Cargo.toml` both 0.2.15; hosted
check/fits `EXIT:0`). **README drift** (slices 14-16 precedent): the test branch carries the author
repository's README while this port's README was updated for the slice, so `verify-sdk-package`
flagged "package matches the tree differs: README.md - rebuild from the final tree".
`LOCAL-FALLBACK-LICENSED: package rebuild from the final tree (README-only hosted artifact drift)`:
rebuilt twice from the final tree (`package-build-0.2.15-final-{1,2}.log`, `cmp`-identical) and
deployed: **0.2.15, 109,788 B, sha256
`eac4782561cccdb8b5bd4ae389150b8352c646e28fcc6fee996fd5d0d9c069b6`**; `cargo horizon-mod check`
EXIT:0 and `fits --build 7ec3f5b` EXIT:0 ("made for") (`sdk-check-0.2.15-final.log` /
`sdk-fits-0.2.15-final.log`); `verify-sdk-package.py` 1/1 (269 entries; its `tests` row reads the
older exact-name `sdk-test.log` 9 passed and its `clippy` row an older run's log, the same tool
behaviour slice 16 recorded, while the current hosted `unit.log` is 14 passed and `clippy.log` 0
warnings). The test branch's `.circleci/config.yml` is the current Tier G Circle template
(33,231 B) written by `gh-slice prepare`; README, VALIDATION and this notes section were updated
in the port.

Coverage added: obsidian crop block tested (planting on farmland[moisture=7], growth 0->7,
ripe/young survival breaks); obsidian essence tested (ripe drop + the 8-obsidian ring); obsidian
seeds tested (planting, ripe/young drops, crafted with tertium essence); obsidian seed recipe
tested (output + consumption + crying-obsidian control); the obsidian-essence conversion tested
(8 obsidian + short-ring control); infusion/reprocessor obsidian seed recipes `blocked(custom
recipe type)`; obsidian loot fallback table carried (native hook authoritative).

Changelog 0.2.15 (for the publication): the third tier-3 crop - obsidian - lands: obsidian seeds
plant `mysticalagriculture:obsidian_crop`, grow on farmland through the wheat template's ages and
drop the jar's obsidian essence and seeds. Its seed recipe uses tertium essence (tier 3) with
obsidian as the material, and 8 obsidian essence convert to 8 obsidian.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 17 changed Rust glue only: obsidian routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 8 frame(s), sha256 e23966e0a85b653cf00214f443b421dac60c1128916f1c1318988fe32862fab8 (amethyst), df275277648d7d87f32c0934351cf18d142d5d990c04a26622ad6b98493513ff (coal), bf9e6924f1e79c7308765e81fd5c6edc5f6883998c599e7aefdfbada3dbf6a0c (copper), a0fcfa37ba7b02649963bca3795a6da8b419de3eddbb7fada2c4e119d1470785 (deepslate), fb0b25db8c3b649ed41f8f4a2b1b58971b5d29f351c0f0da5fc87178f8bfb4d2 (ice), c6a6765b909363ae46e03c88be98df4242d0df58121ee973785c0093bc3ccce7 (iron), 5cf1624b574f8ac590e9de68ad5be004f09faaa8c9cae0a901227267338a248d (obsidian), c98ff2ebfb172389a3a4a931681b095f6340ea4f612434ff81b0178ba776e9cd (wood), verdict recorded (each frame is a first-person End-arena view - glowstone ceiling, wet-farmland plot, a small green crop standing at age 7 and the HUD - consistent with the parsed <crop>[age=7] and drop lines; this runtime has no visual percept, corroborated by a pixel sample: obsidian-crop-age7.png 1280x720, 14,960 green-ish vs 418,474 brown-ish points; the species is not distinguishable from the frame, so the frames corroborate and the parsed assertions remain primary), PNGs deleted

CI: backend=github (ROUTE_DECISION backend=github kind=full run=50092434044); single backend: no other backend tried (the first run 50087081980 on the same backend failed in the harness, not the backend)

## Next slice

- **Family:** the next tier-3 crop in `ModCrops` order - `nether_quartz_crop`/`nether_quartz_essence`/`nether_quartz_seeds` (`ModCrops.java` `NETHER_QUARTZ`, tier THREE, `LazyIngredient.tag("c:gems/quartz")`) - same generic `MysticalCropBlock` shape as obsidian; its seed recipe's E is `tertium_essence`, already carried, and the `c:`-tag precedent (`#c:ingots/iron`, declared by the package) is proven in game.
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet, updated by slice 17; eleven crops carried.)
- **Tier fit:** content/machines; `harvest_resource` already covers the drop formula, tiers 1-3 essence and farmlands are carried, so only the crop assets, its seed recipe and its essence conversion are new; the gate must re-derive the material (tag vs item) from the jar before carrying.
- **In-game assertion:** plant `nether_quartz_seeds` on `minecraft:farmland[moisture=7]` inside the watered plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain `mysticalagriculture:nether_quartz_essence` >= 1 and `nether_quartz_seeds` >= 1 (and 0 `minecraft:quartz`); craft the seed recipe (4 tertium essence + 4 quartz of the declared tag + 1 prosperity seed base) with consumption asserted and a wrong-material control empty; `SELFTEST=1` expects 0 nether quartz essence and must fail EXIT:1 naming the observed drops.

## Slice 18 - tier-3 nether quartz crop/essence/seeds (0.2.16)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/gate-netherquartzcrop.log`).*
Scoped goal quoted from the dispatch (the notes tail `## Next slice` at the gate named the same
family): "nether_quartz_crop/nether_quartz_essence/nether_quartz_seeds (NETHER_QUARTZ tier THREE
LazyIngredient.tag c:gems/quartz; E tertium essence carried; c: tag precedent proven) ... do not redo
obsidian 0.2.15 or iron 0.2.14". Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0 ("OURS on main
(status=ported): publish an Update, never an Add"). Manifest already names the live pin
`7ec3f5b46c…`/`e59da909…` -> **no recut**; delivered package at the gate: 0.2.15, 109,788 B, sha256
`eac47825…76`. Merge state re-checked at the gate with `gh`: registry `main` entry head **0.2.7**
(`06c8f4f6…6ceb`), PR **#2722** ("Update mysticalagriculture 0.2.15", branch
`submit/mysticalagriculture-0.2.8`, head repository `AdLf0208/horizon-mods`, head `98c812f0`) **OPEN**,
`mergedAt` **null**, and its branch carries the 0.2.8-0.2.15 records -> **0.2.16 verified unused**
before the bump. Author repo `AdLf0208/mystical_agriculture` (PUBLIC, default `main`); test branch
resolved at `9c6fe0e` (the 0.2.15 obsidian bytes), re-prepared for this slice. No other live session
owned the port.

*Jar re-derivation (do-not-invent rule).* The upstream clone was re-cloned
(`ports/_shared/upstream/mysticalagriculture`, branch `1.21`, commit
`ce1a5aba2e8484917194ba51bfa44031c87c8867`) and read fresh: `ModCrops.java:54` `NETHER_QUARTZ = new
Crop(..., CropTier.THREE, CropType.RESOURCE, LazyIngredient.tag("c:gems/quartz"))` - a **TAG**, and the
crop is **tier THREE**; `CropRegistry.onRegisterBlocks` gives it the default `MysticalCropBlock`
(generic formula); `CropComponentIngredient.initMatchingStacks` resolves the seed recipe's components
(ESSENCE -> the tier's essence, and `ModCorePlugin.java:43` pins `CropTier.THREE` to
**`tertium_essence`**; SEED -> `prosperity_seed_base`; MATERIAL -> the material's items, the
`c:gems/quartz` members). Jar files present (per-file inventory in the gate log):
`blockstates/nether_quartz_crop.json` (736 B), `models/block/nether_quartz_crop.json` (159 B),
`models/item/{nether_quartz_essence,nether_quartz_seeds}.json` (134/130 B),
`textures/block/flower/nether_quartz_flower.png` (225 B),
`textures/item/essence/nether_quartz_essence.png` (178 B),
`textures/item/seeds/nether_quartz_seeds.png` (154 B), `recipe/seed/crafting/nether_quartz.json`
(MEM/ESE/MEM) and `recipe/essence/minecraft/quartz.json` (`EEE/E E/EEE` -> 12 `minecraft:quartz`).
The jar ships **no** `nether_quartz_crop` loot table -> the plain-farmland fallback is generated (the
native hook is authoritative). Still blocked: `blocked(custom recipe type
mysticalagriculture:infusion)` and `…:reprocessor` for the two nether quartz seed recipes (machines
not ported); cruxes unchanged (no base-mod caller). No upstream defect found in this family: the
tier-3 essence resolution, the generic drop formula and the ring conversion (12 quartz) are
internally consistent.

*Subset carried:* `nether_quartz_crop` block, `nether_quartz_seeds`/`nether_quartz_essence` items, the
flower/stem assets, the seed recipe (material the tag `#c:gems/quartz`, E `tertium_essence`), the
nether-quartz-essence ring and the `data/c/tags/item/gems/quartz.json` tag (`minecraft:quartz`), all
generated by `tools/carry_content.py` (red: `--check` exit 1, 17 pending,
`carry-netherquartz-red.log`; green: 276 files, 0 pending, `carry-netherquartz-green.log`;
`tools/data_shape.py --data data` 60/60, `data_shape-netherquartz.log`). Rust changed (glue only):
`runtime` gained the three id constants (`NETHER_QUARTZ_CROP`/`_ESSENCE`/`_SEEDS`) and `support.rs`
routes `nether_quartz_crop` through the generic `harvest_resource` formula (shared with
stone/dirt/wood/ice/deepslate/coal/amethyst/copper/iron/obsidian) and attaches the bone-meal Part to
it. No new rule: the formula and its 14 runtime tests were already there (hosted `unit.log`: `14
passed; 0 failed`).

*Hosted proof (Tier G primary).* `gh-slice.sh route … --kind full` -> `ROUTE_BACKEND=github`,
`ROUTE_RATIONALE` "GH queued: active 42 >= limit 20; Cloudflare ineligible (platform boundary:
cannot run cargo ladder/Minecraft e2e); Sengi at capacity (active 11/8); Groundbox at capacity
(active 5/4); BuildPulse fifth unavailable (API status probe failed (HTTP 401)); CircleCI token
invalid/suspended", and the dispatch printed `ROUTE_DECISION backend=github kind=full
runner_label=ubuntu-24.04`. Run **50105819724** conclusion **success**: fmt/unit (14 passed)/clippy/
package-build/package-2/check/fits/native-build all `EXIT:0`; `package-manifest.txt` records
`BUILD_CMP=identical` (both sha256 `8d078133…`), `SDK_PIN=7ec3f5b…`, `CHECK_EXIT=0`, `FITS_EXIT=0`.
Exact parsed lines: `nether_quartz_seeds on farmland -> mysticalagriculture:nether_quartz_crop[age=0]`;
`nether quartz growth PASS after 680 ticks: age 0->7`;
`{"scenario":"nether_quartz age=7",...,"drops":{"mysticalagriculture:nether_quartz_essence":1,"mysticalagriculture:nether_quartz_seeds":1}}`
with `nether quartz loot PASS: age 7 -> 1 nether_quartz_essence + 1 nether_quartz_seeds, 0 quartz items`;
`{"scenario":"nether_quartz age=0",...,"drops":{"mysticalagriculture:nether_quartz_seeds":1}}` with
`nether quartz young PASS: age 0 -> 0 nether_quartz_essence + 1 nether_quartz_seeds`; recipes
`4 tertium essence + 4 quartz + 1 prosperity seed base -> nether_quartz_seeds`,
`4 tertium essence + 4 quartz block + 1 prosperity seed base -> nothing (not quartz)`,
`8 nether quartz essence -> 12 minecraft:quartz (essence conversion)` and
`7 nether quartz essence (short ring) -> nothing`; `recipe PASS: … nether_quartz_seeds (shaped,
material #c:gems/quartz, tier-3 E tertium_essence), nether quartz essence -> 12 quartz …`. Every
earlier leg green in the same run. Inverted SELFTEST leg `EXIT:1` (the nether quartz assertion is the
first inverted one): `(selftest, must fail) (selftest: must fail) asserting the nether quartz age-7
crop dropped no nether_quartz_essence` then `FAIL: the nether quartz age-7 crop dropped 1
nether_quartz_essence (selftest expects 0); observed drops:
{"mysticalagriculture:nether_quartz_essence":1,"mysticalagriculture:nether_quartz_seeds":1}`.
Screenshots: the run exported `e2e-shots-50105819724` (9 frames); all were read-open - see the
`Visual:` line. Mirrored: `ports/_shared/evidence/github-actions-probes/mysticalagriculture/
run-50105819724/`; accepted logs at `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/
e2e-{default,selftest}-50105819724.log`.

*Package duty.* The hosted workflow built the package twice byte-identically (`BUILD_CMP=identical`,
both sha256 `8d078133…`, SDK pin `7ec3f5b…`) and `gh-slice.sh mirror` deployed that verified artifact
to the port root: 0.2.16, 115,164 B (inner `horizon-mod.toml` and `Cargo.toml` both 0.2.16; hosted
check/fits `EXIT:0`). **README drift** (slices 14-17 precedent): the test branch carries the author
repository's README while this port's README was updated for the slice, so `verify-sdk-package`
flagged "package matches the tree differs: README.md - rebuild from the final tree".
`LOCAL-FALLBACK-LICENSED: package rebuild from the final tree (README-only hosted artifact drift)`:
rebuilt twice from the final tree (`package-build-0.2.16-final-{1,2}.log`, `cmp`-identical) and
deployed: **0.2.16, 115,396 B, sha256
`e09dad85f473c09bfda701ade82f274fe59304c632af924986060077efaf9eb4`**; `cargo horizon-mod check`
EXIT:0 and `fits --build 7ec3f5b` EXIT:0 ("made for") (`sdk-check-0.2.16-final.log` /
`sdk-fits-0.2.16-final.log`); `verify-sdk-package.py` 1/1 (285 entries; its `tests` row reads the
older exact-name `sdk-test.log` 9 passed and its `clippy` row an older run's log, the same tool
behaviour slice 17 recorded, while the current hosted `unit.log` is 14 passed and `clippy.log` 0
warnings). The test branch's `.circleci/config.yml` is the current Tier G Circle template
(33,231 B) written by `gh-slice prepare`; README and VALIDATION were updated in the port.

Coverage added: nether quartz crop block tested (planting on farmland[moisture=7], growth 0->7,
ripe/young survival breaks); nether quartz essence tested (ripe drop + the 12-quartz ring);
nether quartz seeds tested (planting, ripe/young drops, crafted with tertium essence); nether
quartz seed recipe tested (output + consumption + quartz-block control); the nether-quartz-essence
conversion tested (12 quartz + short-ring control); infusion/reprocessor nether quartz seed recipes
`blocked(custom recipe type)`; nether quartz loot fallback table carried (native hook
authoritative).

Changelog 0.2.16 (for the publication): the fourth tier-3 crop - nether quartz - lands: nether
quartz seeds plant `mysticalagriculture:nether_quartz_crop`, grow on farmland through the wheat
template's ages and drop the jar's nether quartz essence and seeds. Its seed recipe uses tertium
essence (tier 3) with quartz (the `c:gems/quartz` tag, declared by the package) as the material, and
8 nether quartz essence convert to 12 quartz.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,verification-before-completion; BeautifulRust/rust-best-practices (slice 18 changed Rust glue only: nether quartz routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 9 frame(s), sha256 1a2e3085f0e8646a0fbd8f31eba606d9231da629a62e2e9cfc80348cbb53e056 (amethyst), 86d7efae91db386f85ed9bad0e2eac3d7c65ec0a4336c3c421eaf4ea88050668 (coal), fa8ddbd4be5b44720e222ac383c768650bd3b839366f4c303a2d083f12eea16b (copper), e0ac9c4218f07d3ccb0033b6ad1a8f9ee8699a701965074a031bbf92c3b3f5e0 (deepslate), b31402e9988e11d3e7c688b23a213dafce45ef4a59cb92383f6c95b7a09877a4 (ice), 135b1a4448adc5ff2dd5786e65461af9e104ddfb585fba9279b37eb077397546 (iron), d08651d2c2f73a730ebc71b3b228c4d7a4a4f2e1741d3772c06de7a9275bba9c (nether_quartz), ee4f88ebf863ccc5c0f2d0efcdc99bbf0b329f295e72f8b9430fdb805d710ec8 (obsidian), e9ce76fee668c5f940e057c3858834bfdc98c0bfd29ec094eccae3c485b27f69 (wood), verdict recorded (each frame is a first-person End-arena view - glowstone ceiling, wet-farmland plot, a small green crop standing at age 7 and the HUD - consistent with the parsed <crop>[age=7] and drop lines; this runtime has no visual percept, so the frames corroborate and the parsed assertions remain primary), PNGs deleted

CI: backend=github (ROUTE_DECISION backend=github kind=full run=50105819724); single backend: no other backend tried

## Next slice

- **Family:** the next tier-3 crop in `ModCrops` order - `glowstone_crop`/`glowstone_essence`/`glowstone_seeds` (`ModCrops.java:55` `GLOWSTONE`, tier THREE, `LazyIngredient.tag("c:dusts/glowstone")`) - same generic `MysticalCropBlock` shape as nether quartz; its seed recipe's E is `tertium_essence`, already carried, and the `c:`-tag precedent (`#c:gems/quartz`, `#c:ingots/iron`, both declared by the package) is proven in game.
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet, updated by slice 18; twelve crops carried.)
- **Tier fit:** content/machines; `harvest_resource` already covers the drop formula, tiers 1-3 essence and farmlands are carried, so only the crop assets, its seed recipe, its essence conversion and the `data/c/tags/item/dusts/glowstone.json` tag are new; the gate must re-derive the material (tag vs item) from the jar before carrying.
- **In-game assertion:** plant `glowstone_seeds` on `minecraft:farmland[moisture=7]` inside the watered plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain `mysticalagriculture:glowstone_essence` >= 1 and `glowstone_seeds` >= 1 (and 0 `minecraft:glowstone_dust`); craft the seed recipe (4 tertium essence + 4 glowstone dust of the declared tag + 1 prosperity seed base) with consumption asserted and a wrong-material control empty; `SELFTEST=1` expects 0 glowstone essence and must fail EXIT:1 naming the observed drops.

## Slice 19 - tier-3 glowstone crop/essence/seeds (0.2.17)

*Gate re-check (2026-12-17).* The dispatch's scoped line (quoted): "next tier-3 crop in ModCrops
order - glowstone_crop/glowstone_essence/glowstone_seeds (ModCrops.java:55 GLOWSTONE tier THREE
LazyIngredient.tag c:dusts/glowstone), E tertium_essence already carried; ... do not redo nether
quartz 0.2.16". The notes tail had named the same family: "the next tier-3 crop in ModCrops order -
glowstone_crop/glowstone_essence/glowstone_seeds (ModCrops.java:55 GLOWSTONE, tier THREE,
LazyIngredient.tag(\"c:dusts/glowstone\"); E tertium essence carried; c: tag precedent proven) ... do
not redo obsidian 0.2.15 or iron 0.2.14". Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0 ("OURS on main
(status=ported): publish an Update, never an Add"). Manifest already names the live pin
`7ec3f5b46c…`/`e59da909…` -> **no recut**; delivered package at the gate: 0.2.16, 115,396 B, sha256
`e09dad85f473c09bfda701ade82f274fe59304c632af924986060077efaf9eb4`. Merge state re-checked at the
gate with `gh`: registry `main` entry head **0.2.16** (the `[[versions]]` head record's sha equals the
deployed package's), PR **#2722** ("Update mysticalagriculture 0.2.16", branch
`submit/mysticalagriculture-0.2.8`) **MERGED** at 2026-12-17T18:18:34Z, and **no open PR** exists for
the id -> **0.2.17 verified unused** before the bump. Author repo `AdLf0208/mystical_agriculture`
(PUBLIC, default `main`); test branch `test/github-actions-mysticalagriculture` re-prepared
(`gh-slice.sh prepare`, BRANCH_SHA `d4b0ef5`), then a docs-only commit `139a226` synced
README/VALIDATION/notes onto the branch before dispatch so the hosted package's README matches the
tree (the README-drift precedent, fixed per the 2026-12-17 owner ruling instead of a host rebuild).
No other live session owned the port.

*Jar re-derivation (do-not-invent rule).* The upstream clone was re-cloned
(`ports/_shared/upstream/mysticalagriculture`, branch `1.21`, commit
`ce1a5aba2e8484917194ba51bfa44031c87c8867`) and read fresh: `ModCrops.java:55` `GLOWSTONE = new
Crop(..., CropTier.THREE, CropType.RESOURCE, LazyIngredient.tag("c:dusts/glowstone"))` - a **TAG**,
and the crop is **tier THREE**; `CropRegistry.onRegisterBlocks` gives it the default
`MysticalCropBlock` (`CropRegistry.java:126`); `CropComponentIngredient.initMatchingStacks`
resolves the seed recipe's components (ESSENCE -> the tier's essence, and `ModCorePlugin.java:43`
pins `CropTier.THREE` to **`tertium_essence`**; SEED -> `prosperity_seed_base`; MATERIAL -> the
material's items, the `c:dusts/glowstone` members). Jar files present: `blockstates/glowstone_crop.json`
(732 B), `models/block/glowstone_crop.json` (155 B), `models/item/{glowstone_essence,glowstone_seeds}.json`
(130/126 B), `textures/block/flower/glowstone_flower.png` (207 B),
`textures/item/essence/glowstone_essence.png` (188 B), `textures/item/seeds/glowstone_seeds.png` (154 B),
`recipe/seed/crafting/glowstone.json` (MEM/ESE/MEM) and `recipe/essence/minecraft/glowstone_dust.json`
(`EEE/E E/EEE` -> 12 `minecraft:glowstone_dust`). The jar ships **no** `glowstone_crop` loot table ->
the plain-farmland fallback is generated (the native hook is authoritative). Still blocked:
`blocked(custom recipe type mysticalagriculture:infusion)` and `…:reprocessor` for the glowstone
seed recipes (machines not ported); cruxes unchanged (no base-mod caller). No upstream defect found
in this family: the tier-3 essence resolution, the generic drop formula and the 12-dust ring are
internally consistent.

*Subset carried:* `glowstone_crop` block, `glowstone_seeds`/`glowstone_essence` items, the
flower/stem assets, the seed recipe (material the tag `#c:dusts/glowstone`, E `tertium_essence`), the
glowstone-essence ring and the `data/c/tags/item/dusts/glowstone.json` tag (`minecraft:glowstone_dust`),
all generated by `tools/carry_content.py` (red: `--check` exit 1, 17 pending,
`carry-glowstone-red.log`; green: 292 files, 0 pending, `carry-glowstone-green.log`;
`tools/data_shape.py --data data` 63/63, `data_shape-glowstone.log`). Rust changed (glue only):
`runtime` gained the three id constants (`GLOWSTONE_CROP`/`_ESSENCE`/`_SEEDS`) and `support.rs`
routes `glowstone_crop` through the generic `harvest_resource` formula (shared with
stone/dirt/wood/ice/deepslate/coal/amethyst/copper/iron/obsidian/nether quartz) and attaches the
bone-meal Part to it. No new rule: the formula and its 14 runtime tests were already there (hosted
`unit.log`: `14 passed; 0 failed`).

*Hosted proof (Tier G primary).* `gh-slice.sh dispatch mysticalagriculture --kind full` printed
`ROUTE_DECISION backend=github kind=full runner_label=ubuntu-24.04` with the rationale "GH queued:
active 38 >= limit 20; Cloudflare ineligible (platform boundary: cannot run cargo
ladder/Minecraft e2e); Sengi at capacity (active 8/8); Groundbox at capacity (active 4/4);
BuildPulse fifth unavailable (API status probe failed (HTTP 401)); CircleCI token
invalid/suspended" (`route-decision.txt` mirrored). Run **50141949222** conclusion **success**:
fmt/unit (14 passed)/clippy/package-build/package-2/check/fits/native-build all `EXIT:0`;
`package-manifest.txt` records `BUILD_CMP=identical` (both sha256 `05a1dd05…`), `SDK_PIN=7ec3f5b…`,
`CHECK_EXIT=0`, `FITS_EXIT=0`. Exact parsed lines: `glowstone growth PASS after 460 ticks: age
0->7`; `{"scenario":"glowstone age=7",...,"drops":{"mysticalagriculture:glowstone_essence":1,"mysticalagriculture:glowstone_seeds":1}}`
with `glowstone loot PASS: age 7 -> 1 glowstone_essence + 1 glowstone_seeds, 0 glowstone dust
items`; `{"scenario":"glowstone age=0",...,"drops":{"mysticalagriculture:glowstone_seeds":1}}` with
`glowstone young PASS: age 0 -> 0 glowstone_essence + 1 glowstone_seeds`; recipes
`4 tertium essence + 4 glowstone dust + 1 prosperity seed base -> glowstone_seeds`,
`4 tertium essence + 4 glowstone block + 1 prosperity seed base -> nothing (not glowstone)`,
`8 glowstone essence -> 12 minecraft:glowstone_dust (essence conversion)` and
`7 glowstone essence (short ring) -> nothing`; `recipe PASS: … glowstone_seeds (shaped, material
#c:dusts/glowstone, tier-3 E tertium_essence), glowstone essence -> 12 glowstone dust …`. Every
earlier leg green in the same run. Inverted SELFTEST leg `EXIT:1` (the glowstone assertion is the
first inverted one): `(selftest, must fail) (selftest: must fail) asserting the glowstone age-7 crop
dropped no glowstone_essence` then `FAIL: the glowstone age-7 crop dropped 1 glowstone_essence
(selftest expects 0); observed drops:
{"mysticalagriculture:glowstone_essence":1,"mysticalagriculture:glowstone_seeds":1}`.
Screenshots: the run exported `e2e-shots-50141949222` (10 frames); all were read-open - see the
`Visual:` line. Mirrored: `ports/_shared/evidence/github-actions-probes/mysticalagriculture/
run-50141949222/`; accepted logs at `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/
e2e-{default,selftest}-50141949222.log`.

*Package duty.* The hosted workflow built the package twice byte-identically (`BUILD_CMP=identical`,
both sha256 `05a1dd05…`, SDK pin `7ec3f5b…`) and `gh-slice.sh mirror` deployed that verified artifact
to the port root: **0.2.17, 120,782 B, sha256
`05a1dd05e443193635ca42cff8fe67ad06a9bd29ba61146579ffb0d59d0bacdf`**, 301 entries (inner
`horizon-mod.toml` and `Cargo.toml` both 0.2.17; hosted check/fits `EXIT:0`). No README drift this
time: the branch README was synced before dispatch and the packaged README's sha256
`3be4e2372d128cdce1f287e697598ae78eae3ca149ac557b88e218ae1682b026` equals the tree's, so
`verify-sdk-package.py` reads a package that matches the tree.

Coverage added: glowstone crop block tested (planting on farmland[moisture=7], growth 0->7,
ripe/young survival breaks); glowstone essence tested (ripe drop + the 12-dust ring); glowstone seeds
tested (planting, ripe/young drops, crafted with tertium essence); glowstone seed recipe tested
(output + consumption + glowstone-block control); the glowstone-essence conversion tested (12 dust +
short-ring control); infusion/reprocessor glowstone seed recipes `blocked(custom recipe type)`;
glowstone loot fallback table carried (native hook authoritative).

Changelog 0.2.17 (for the publication): the fifth tier-3 crop - glowstone - lands: glowstone seeds
plant `mysticalagriculture:glowstone_crop`, grow on farmland through the wheat template's ages and
drop the jar's glowstone essence and seeds. Its seed recipe uses tertium essence (tier 3) with
glowstone dust (the `c:dusts/glowstone` tag, declared by the package) as the material, and 8
glowstone essence convert to 12 glowstone dust.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,verification-before-completion; BeautifulRust/rust-best-practices (slice 19 changed Rust glue only: glowstone routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 10 frame(s), sha256 982df80a6b03161b58741ee4275857351988135e633e36d73425250f805ceb04 (glowstone), e15cc5a3c0ea566daf3ba061733888ad4348e3938a911e2bde583ce532366593 (amethyst), cd100d2d55787db94c4f3f564a9dd4bab1f803e307a73c6d742d9eae03d0e853 (coal), a0c47a3996b7c75d2aee1c8b9eed70da15237adb964598bd6660b967f64fbde7 (copper), 47ffae3ae29e222c1f8679aeefec5e13f09803eda87ed8b062edbd76234f0b52 (deepslate), d60cdd7f4e36a5a5e90d9d9944a397844166b076bacd6022235ef193a38a36ed (ice), 8e3842b952b0f777177c7fcf6f2ee1479dc667915b1e10b47916c266ee0d54c6 (iron), f806383428b9f4373d14f362ae84e5bfa3435eb2b66287eea33387c607b3fb34 (nether_quartz), 6d75232a7caa5e9a81b586b50d1d9856c5f08495662053968c98633c0e099fc5 (obsidian), eaf2fca224a8c580f2c1a3f79bda551f580366359086643f7b0b4991a33595b4 (wood), verdict recorded (each frame is a first-person End-arena view - wet-farmland plot, a mature crop standing at age 7 with its own flower geometry, the HUD and the setblock/random-tick command feedback - consistent with the parsed <crop>[age=7] and drop lines; this runtime has no visual percept, so the frames corroborate and the parsed assertions remain primary), PNGs deleted

CI: backend=github (ROUTE_DECISION backend=github kind=full run=50141949222); single backend: no other backend tried

## Next slice

- **Family:** the next tier-3 crop in `ModCrops` order - `redstone_crop`/`redstone_essence`/`redstone_seeds` (`ModCrops.java:56` `REDSTONE`, tier THREE, `LazyIngredient.tag("c:dusts/redstone")`) - same generic `MysticalCropBlock` shape as glowstone; its seed recipe's E is `tertium_essence`, already carried, and the `c:`-tag precedent (`#c:dusts/glowstone`, `#c:gems/quartz`, `#c:ingots/iron`, all declared by the package) is proven in game.
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet, updated by slice 19; thirteen crops carried.)
- **Tier fit:** content/machines; `harvest_resource` already covers the drop formula, tiers 1-3 essence and farmlands are carried, so only the crop assets, its seed recipe, its essence conversion and the `data/c/tags/item/dusts/redstone.json` tag are new; the gate must re-derive the material (tag vs item) from the jar before carrying.
- **In-game assertion:** plant `redstone_seeds` on `minecraft:farmland[moisture=7]` inside the watered plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain `mysticalagriculture:redstone_essence` >= 1 and `redstone_seeds` >= 1 (and 0 `minecraft:redstone`); craft the seed recipe (4 tertium essence + 4 redstone of the declared tag + 1 prosperity seed base) with consumption asserted and a wrong-material control (`minecraft:redstone_block`) empty; the redstone-essence ring (8 -> 12 `minecraft:redstone`, read from the jar's `recipe/essence/minecraft/redstone.json`) with a short-ring control; `SELFTEST=1` expects 0 redstone essence and must fail EXIT:1 naming the observed drops.

## Slice 20 - tier-3 redstone crop/essence/seeds (0.2.18)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/gate-redstonecrop.log`).*
Scoped goal quoted from the dispatch (the notes tail `## Next slice` at the gate named the same
family): "redstone_crop/redstone_essence/redstone_seeds (ModCrops.java:56 tier THREE
LazyIngredient.tag c:dusts/redstone, E tertium_essence, ring 8->12 redstone) ... do not redo
glowstone 0.2.17 or nether quartz 0.2.16". Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0 ("OURS on main
(status=ported): publish an Update, never an Add"). Manifest already names the live pin
`7ec3f5b46c…`/`e59da909…` -> **no recut**; delivered package at the gate: 0.2.17, 120,782 B, sha256
`05a1dd05e443193635ca42cff8fe67ad06a9bd29ba61146579ffb0d59d0bacdf`. Merge state re-checked at the
gate with `gh`: registry `main` entry head **0.2.16** (`e09dad85…9eb4`), PR **#2722** ("Update
mysticalagriculture 0.2.16") **MERGED** at 2026-12-17T18:18:34Z, PR **#2763** ("Update
mysticalagriculture 0.2.17") **OPEN** at the first read and **MERGED** at 2026-12-17T21:00:57Z
during the gate -> `main` head **0.2.17** (`05a1dd05…`), no open PR; **0.2.18 verified unused** on
main and on #2763's branch before the bump. Author repo `AdLf0208/mystical_agriculture` (PUBLIC,
default `main`); test branch `test/github-actions-mysticalagriculture` resolved at `a6fd5d0`
(glowstone bytes), re-prepared to `1c85081`, then a docs-only commit `9068257` synced
README/VALIDATION/notes onto the branch before dispatch so the hosted package's README matches the
tree (the README-drift precedent, fixed per the 2026-12-17 owner ruling instead of a host rebuild).
No other live session owned the port.

*Jar re-derivation (do-not-invent rule).* The upstream clone was re-cloned
(`ports/_shared/upstream/mysticalagriculture`, branch `1.21`, commit
`ce1a5aba2e8484917194ba51bfa44031c87c8867`) and read fresh: `ModCrops.java:56` `REDSTONE = new
Crop(..., CropTier.THREE, CropType.RESOURCE, LazyIngredient.tag("c:dusts/redstone"))` - a **TAG**,
and the crop is **tier THREE**; `CropRegistry.java:126` gives it the default `MysticalCropBlock`
(generic formula, like stone/dirt/wood/ice/deepslate/coal/amethyst/copper/iron/obsidian/nether
quartz/glowstone); `CropComponentIngredient.java:70-72` resolves the seed recipe's components
(ESSENCE -> the tier's essence, and `ModCorePlugin.java:43` pins `CropTier.THREE` to
**`tertium_essence`**; SEED -> `prosperity_seed_base`; MATERIAL -> the material's items, the
`c:dusts/redstone` members). Jar files present (per-file inventory in the gate log):
`blockstates/redstone_crop.json` (731 B), `models/block/redstone_crop.json` (154 B),
`models/item/{redstone_essence,redstone_seeds}.json` (129/125 B),
`textures/block/flower/redstone_flower.png` (196 B),
`textures/item/essence/redstone_essence.png` (188 B), `textures/item/seeds/redstone_seeds.png`
(154 B), `recipe/seed/crafting/redstone.json` (MEM/ESE/MEM) and
`recipe/essence/minecraft/redstone.json` (`EEE/E E/EEE` -> 12 `minecraft:redstone`). The jar ships
**no** `redstone_crop` loot table (all 68 of its loot-table entries were listed, none names it) ->
the plain-farmland fallback is generated (the native hook is authoritative). Still blocked:
`blocked(custom recipe type mysticalagriculture:infusion)` and `…:reprocessor` for the two redstone
seed recipes (machines not ported); cruxes unchanged (no base-mod caller). No upstream defect
found in this family: the tier-3 essence resolution, the generic drop formula and the 12-redstone
ring are internally consistent.

*Subset carried:* `redstone_crop` block, `redstone_seeds`/`redstone_essence` items, the flower/stem
assets, the seed recipe (material the tag `#c:dusts/redstone`, E `tertium_essence`), the
redstone-essence ring and the `data/c/tags/item/dusts/redstone.json` tag (`minecraft:redstone`),
all generated by `tools/carry_content.py` (red: `--check` exit 1, 17 pending; green: 308 files, 0
pending, jar sha1 `4a774506…`; `tools/data_shape.py --data data` 66/66). Rust changed (glue only):
`runtime` gained the three id constants (`REDSTONE_CROP`/`_ESSENCE`/`_SEEDS`) and `support.rs`
routes `redstone_crop` through the generic `harvest_resource` formula (shared with
stone/dirt/wood/ice/deepslate/coal/amethyst/copper/iron/obsidian/nether quartz/glowstone) and
attaches the bone-meal Part to it. No new rule: the formula and its 14 runtime tests were already
there (hosted `unit.log`: `14 passed; 0 failed`).

*Hosted proof.* `gh-slice.sh dispatch mysticalagriculture` printed `ROUTE_DECISION backend=github
kind=full runner_label=ubuntu-24.04` (queue order GH -> Cloudflare -> Sengi -> Groundbox ->
BuildPulse -> CircleCI; GH active 56 runs / 57 jobs at dispatch). Run **50158436523** on
`test/github-actions-mysticalagriculture` @ `9068257`, conclusion **success**: fmt/unit (14
passed)/clippy/package-build/package-2/check/fits/native-build all `EXIT:0`;
`package-manifest.txt` records `BUILD_CMP=identical` (both sha256 `c2e6622a…`), `SDK_PIN=7ec3f5b…`,
`CHECK_EXIT=0`, `FITS_EXIT=0`. Exact parsed lines: `redstone_seeds on farmland ->
mysticalagriculture:redstone_crop[age=0]`; `redstone growth PASS after 380 ticks: age 0->7`;
`{"scenario":"redstone age=7","block":"minecraft:air","block_before":"mysticalagriculture:redstone_crop[age=7]","drops":{"mysticalagriculture:redstone_essence":1,"mysticalagriculture:redstone_seeds":1}}`
with `redstone loot PASS: age 7 -> 1 redstone_essence + 1 redstone_seeds, 0 redstone dust
items`; `{"scenario":"redstone age=0",...,"drops":{"mysticalagriculture:redstone_seeds":1}}` with
`redstone young PASS: age 0 -> 0 redstone_essence + 1 redstone_seeds`; recipes
`4 tertium essence + 4 redstone + 1 prosperity seed base -> redstone_seeds`,
`4 tertium essence + 4 redstone block + 1 prosperity seed base -> nothing (not redstone)`,
`8 redstone essence -> 12 minecraft:redstone (essence conversion)` and
`7 redstone essence (short ring) -> nothing`; `recipe PASS: … redstone_seeds (shaped, material
#c:dusts/redstone, tier-3 E tertium_essence), redstone essence -> 12 redstone …`. Every earlier leg
green in the same run. Inverted SELFTEST leg `EXIT:1` (the redstone assertion is the first inverted
one): `(selftest, must fail) (selftest: must fail) asserting the redstone age-7 crop dropped no
redstone_essence` then `FAIL: the redstone age-7 crop dropped 1 redstone_essence (selftest expects
0); observed drops: {"mysticalagriculture:redstone_essence":1,"mysticalagriculture:redstone_seeds":1}`.
Screenshots: the run exported `e2e-shots-50158436523` (11 frames); all were read-open - see the
`Visual:` line. Mirrored: `ports/_shared/evidence/github-actions-probes/mysticalagriculture/
run-50158436523/`; accepted logs at `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/
e2e-{default,selftest}-50158436523.log` (`check-e2e-logs.py --strict`: 28 logs, 28 ok).

*Package duty.* The hosted workflow built the package twice byte-identically
(`BUILD_CMP=identical`, both sha256 `c2e6622a…`, SDK pin `7ec3f5b…`) and `gh-slice.sh mirror`
deployed that verified artifact to the port root: **0.2.18, 126,091 B, sha256
`c2e6622a7b476c37b26a4ff4286d4d9482754dd60820b20c513180b4ea46523f`** (317 entries; inner
`horizon-mod.toml` and `Cargo.toml` both 0.2.18; hosted check/fits `EXIT:0`). No README drift this
time: the branch README was synced before dispatch, so `verify-sdk-package.py` reads "package
matches the tree - every packed file is the tree's bytes" (1/1, 14 tests, clippy 0 warnings).

Coverage added: redstone crop block tested (planting on farmland[moisture=7], growth 0->7,
ripe/young survival breaks); redstone essence tested (ripe drop + the 12-redstone ring); redstone
seeds tested (planting, ripe/young drops, crafted with tertium essence); redstone seed recipe
tested (output + consumption + redstone-block control); the redstone-essence conversion tested (12
redstone + short-ring control); infusion/reprocessor redstone seed recipes `blocked(custom recipe
type)`; redstone loot fallback table carried (native hook authoritative).

Changelog 0.2.18 (for the publication): the sixth tier-3 crop - redstone - lands: redstone seeds
plant `mysticalagriculture:redstone_crop`, grow on farmland through the wheat template's ages and
drop the jar's redstone essence and seeds. Its seed recipe uses tertium essence (tier 3) with
redstone (the `c:dusts/redstone` tag, declared by the package) as the material, and 8 redstone
essence convert to 12 redstone.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,verification-before-completion; BeautifulRust/rust-best-practices (slice 20 changed Rust glue only: redstone routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 11 frame(s), sha256 1d5e757655670a7e7d6d40ae57319d5e0ce9ae42d2560bbfef1896ad837fa329 (redstone), a121e3a5f8c12a17135dfbcccd0b7170ba7420ea938a19ec327f2dadf9d1c8f6 (amethyst), b88d6b7ddb2a463a4cc22d6cd58ff7e0f0ff64ef4aeff3bc2ca1bfba700fe610 (coal), c16bf9c3f7281923375637fe1170f6edb567dc7d76f7c5b3b01506af2d229bed (copper), e1eeb66a474b5643a158687781a25deb0d5d0a39bc802235711d6b95191b281c (deepslate), b5705c54157954a745991d8a81f923b583dab0651afbb8c4a3b831de50ca23d8 (glowstone), adee39f6756c9e95e8a5459b3c57d8c938f7ac922b0f5a93906b61e28a371652 (ice), 30fc305053553be381a1b3f7c0c8c36106a10116706afda96f09c6056ef7426a (iron), 9f98663a72e21b2e5a6c6eb2cb2fd5d2fe2274c577dda5e9ea9fba8c807811af (nether quartz), a0df4326d6230597ce4906ea2d3033800e433a2bd5f1fe7ac4e7b03d387145e7 (obsidian), 96a90f6f6888b547a2806f7cb110950dc6facd82b8bc43287d1791fb1e31c9c2 (wood), verdict recorded (each frame was read-open and shows a first-person End-arena view: hydrated farmland plot, one mature Mystical Agriculture crop standing at age 7 with its own flower geometry and green stem, the HUD and the harness command feedback - consistent with the parsed <crop>[age=7] and drop lines; the redstone frame's dark red flower is the strongest species-level match, the other species are told apart by flower colour but the parsed assertions remain primary), PNGs deleted

CI: backend=github (ROUTE_DECISION backend=github kind=full run=50158436523); single backend: no other backend tried

## Next slice

- **Family:** the next plain-item tier-3 crop after obsidian - `sculk_crop`/`sculk_essence`/`sculk_seeds`
  (`ModCrops.java` `SCULK`, tier THREE, `LazyIngredient.item("minecraft:sculk")`) - same generic
  `MysticalCropBlock` shape as obsidian; its seed recipe's E is `tertium_essence`, already carried.
  (The next row in `ModCrops` order is `PRISMARINE`, whose material is
  `mysticalagriculture:prismarine_agglomeratio` - an item this package does not carry yet; its
  agglomeratio item and recipe would be the gate's first question if prismarine is chosen instead.)
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet,
  updated by slice 20; fourteen crops carried.)
- **Tier fit:** content/machines; `harvest_resource` already covers the drop formula, tiers 1-3
  essence and farmlands are carried, so only the crop assets, its seed recipe and its essence
  conversion are new; the gate must re-derive the material (tag vs item) from the jar before carrying.
- **In-game assertion:** plant `sculk_seeds` on `minecraft:farmland[moisture=7]` inside the watered
  plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain
  `mysticalagriculture:sculk_essence` >= 1 and `sculk_seeds` >= 1 (and 0 `minecraft:sculk`); craft
  the seed recipe (4 tertium essence + 4 sculk + 1 prosperity seed base) with consumption asserted
  and a wrong-material control empty; `SELFTEST=1` expects 0 sculk essence and must fail EXIT:1
  naming the observed drops.

## Slice 21 - tier-3 sculk crop/essence/seeds (0.2.19)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/gate-sculkcrop.log`).*
Scoped goal quoted from the notes tail `## Next slice` (the dispatch and the brief
`var/migration/brief-slice-mysticalagriculture-topup.md` name the same family): "the next
plain-item tier-3 crop after obsidian - `sculk_crop`/`sculk_essence`/`sculk_seeds` (`ModCrops.java`
`SCULK`, tier THREE, `LazyIngredient.item("minecraft:sculk")`) ... do not redo redstone 0.2.18 or
glowstone 0.2.17". Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0 ("OURS on main
(status=ported): publish an Update, never an Add"). Manifest already names the live pin
`7ec3f5b46c…`/`e59da909…` -> **no recut**; delivered package at the gate: 0.2.18, 126,091 B, sha256
`c2e6622a…523f`. Merge state re-checked at the gate with `gh`: registry `main` entry head
**0.2.18** (`c2e6622a…523f`; the brief's "main 0.2.17, PR #2790 open" state was stale - main has
moved and **no open PR** exists for the id), and 0.2.19 is absent from `main` -> **0.2.19 verified
unused** before the bump. Author repo `AdLf0208/mystical_agriculture` (PUBLIC, default `main`);
test branch `test/github-actions-mysticalagriculture`. No other live session owned the port. This
slice resumed an interrupted earlier attempt: its carry, Rust glue and harness legs were already
in the tree (manifest already 0.2.19) with nothing recorded, so every leg below is this session's
re-run on the final bytes.

*Jar re-derivation (do-not-invent rule).* The upstream clone
(`ports/_shared/upstream/mysticalagriculture`, branch `1.21`, commit
`ce1a5aba2e8484917194ba51bfa44031c87c8867`) was read fresh: `ModCrops.java:59` `SCULK = new
Crop(..., CropTier.THREE, CropType.RESOURCE, LazyIngredient.item("minecraft:sculk"))` - an
**ITEM**, and the crop is **tier THREE**; `CropRegistry.java:126` gives it the default
`MysticalCropBlock` (generic formula, like stone/dirt/wood/ice/deepslate/coal/amethyst/copper/
iron/obsidian/nether quartz/glowstone/redstone); `CropComponentIngredient.java:67-72` resolves the
seed recipe's components (ESSENCE -> the tier's essence, and `ModCorePlugin.java:43` pins
`CropTier.THREE` to **`tertium_essence`**; SEED -> `prosperity_seed_base`; MATERIAL -> the
material's items, `minecraft:sculk`). Jar files present (the jar's 15 sculk entries; per-file
inventory in the gate log): `blockstates/sculk_crop.json` (728 B), `models/block/sculk_crop.json`
(151 B), `models/item/{sculk_essence,sculk_seeds}.json` (126/122 B),
`textures/block/flower/sculk_flower.png` (438 B), `textures/item/essence/sculk_essence.png` (335
B), `textures/item/seeds/sculk_seeds.png` (244 B), `recipe/seed/crafting/sculk.json` (MEM/ESE/MEM)
and the five essence conversions `recipe/essence/minecraft/sculk*.json` (3 middle row -> 16
sculk, 8-ring -> 3 sculk catalyst, `EEE/ E /EEE` -> 2 sculk sensor, `E E/EEE/E E` -> 2 sculk
shrieker, vertical 3 -> 12 sculk vein). The jar ships **no** `sculk_crop` loot table -> the
plain-farmland fallback is generated (the native hook is authoritative). Still blocked:
`blocked(custom recipe type mysticalagriculture:infusion)` and `…:reprocessor` for the two sculk
seed recipes (machines not ported); cruxes unchanged (no base-mod caller). No upstream defect
found in this family: the tier-3 essence resolution, the generic drop formula and the five
conversions are internally consistent.

*Subset carried:* `sculk_crop` block, `sculk_seeds`/`sculk_essence` items, the flower/stem assets,
the seed recipe (material the item `minecraft:sculk`, E `tertium_essence`), the five
sculk-essence conversions and the fallback loot table, all generated by `tools/carry_content.py`
(red: `--check` exit 1, `carry-sculk-red.log`; green: 327 files, 0 pending, jar sha1 `4a774506…`,
`carry-sculk-green.log`; `tools/data_shape.py --data data` 73/73). Rust changed (glue only):
`runtime` gained the three id constants (`SCULK_CROP`/`_ESSENCE`/`_SEEDS`) and `support.rs` routes
`sculk_crop` through the generic `harvest_resource` formula (shared with the other fourteen
resource crops) and attaches the bone-meal Part to it. No new rule: the formula and its 14
runtime tests were already there (hosted `unit.log`: `14 passed; 0 failed`).

*Hosted proof (Tier G primary).* `gh-slice.sh dispatch mysticalagriculture` printed
`ROUTE_DECISION backend=groundbox kind=full runner_label=groundbox-2vcpu-ubuntu-2404`
(`ROUTE_RATIONALE`: active 25 >= limit 20; Cloudflare ineligible (platform boundary: cannot run
cargo ladder/Minecraft e2e); Sengi at capacity 48/8; Groundbox at capacity 15/4 -> groundbox
chosen by lower utilization ratio). Run **50214816978** on
`test/github-actions-mysticalagriculture` @ `7fa6bb03`, conclusion **success**:
fmt/unit (14 passed)/clippy/package-build/package-2/check/fits/native-build all `EXIT:0`;
`package-manifest.txt` records `BUILD_CMP=identical` (both sha256 `626b37e7…`), `SDK_PIN=7ec3f5b…`,
`CHECK_EXIT=0`, `FITS_EXIT=0`. Exact parsed lines:
`sculk_seeds on farmland -> mysticalagriculture:sculk_crop[age=0]`;
`sculk growth PASS after 160 ticks: age 0->7`;
`{"scenario":"sculk age=7","block":"minecraft:air","block_before":"mysticalagriculture:sculk_crop[age=7]","drops":{"mysticalagriculture:sculk_essence":1,"mysticalagriculture:sculk_seeds":1}}`
with `sculk loot PASS: age 7 -> 1 sculk_essence + 1 sculk_seeds, 0 minecraft:sculk`;
`{"scenario":"sculk age=0",...,"drops":{"mysticalagriculture:sculk_seeds":1}}` with
`sculk young PASS: age 0 -> 0 sculk_essence + 1 sculk_seeds`; recipes
`4 tertium essence + 4 sculk + 1 prosperity seed base -> sculk_seeds`,
`4 tertium essence + 4 sculk catalyst + 1 prosperity seed base -> nothing (not sculk)`,
`3 sculk essence (middle row) -> 16 minecraft:sculk`, `2 sculk essence -> nothing`,
`8 sculk essence -> 3 minecraft:sculk_catalyst`, `7 sculk essence (EEE/ E /EEE) -> 2
minecraft:sculk_sensor`, `7 sculk essence (E E/EEE/E E) -> 2 minecraft:sculk_shrieker`,
`6 sculk essence (two rows, no centre) -> nothing`, `3 sculk essence (vertical) -> 12
minecraft:sculk_vein` and `3 sculk essence (diagonal) -> nothing (the vein pattern is vertical)`;
`recipe PASS: … sculk_seeds (shaped, material minecraft:sculk, tier-3 E tertium_essence), sculk
essence -> 16 sculk / 3 sculk catalyst / 2 sculk sensor / 2 sculk shrieker / 12 sculk vein …`.
Every earlier leg green in the same run. Inverted SELFTEST leg `EXIT:1` (the sculk assertion is
the first inverted one): `(selftest, must fail) (selftest: must fail) asserting the sculk age-7
crop dropped no sculk_essence` then `FAIL: the sculk age-7 crop dropped 1 sculk_essence (selftest
expects 0); observed drops: {"mysticalagriculture:sculk_essence":1,"mysticalagriculture:sculk_seeds":1}`.
Screenshots: the run exported `e2e-shots-50214816978` (12 frames); all were read-open - see the
`Visual:` line. Mirrored: `ports/_shared/evidence/github-actions-probes/mysticalagriculture/
run-50214816978/`; accepted logs at `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/
e2e-{default,selftest}-50214816978.log` (`check-e2e-logs.py --strict`: 30 logs, 30 ok).
Earlier attempts kept as evidence: run 50203907990 failed at an amethyst planting flake (the
`plant` retry was added); runs 50205638052 and 50210608793 proved the sculk legs green
(`sculk growth/loot/young PASS`) and failed only at the craft table, where a missing End-arena
floor left the player falling below reach (the `floor` heal and the standing-block assertion were
added; the second also hit a type error in that new assertion, fixed).

*Package duty.* The hosted workflow built the package twice byte-identically
(`BUILD_CMP=identical`, both sha256 `626b37e7…`, SDK pin `7ec3f5b…`) and `gh-slice.sh mirror`
deployed that verified artifact to the port root: **0.2.19, 133,084 B, sha256
`626b37e7a16f567ed439b70960d31ad31d508f4217b80dc7a43fd3d77163e9f0`** (336 entries; inner
`horizon-mod.toml` and `Cargo.toml` both 0.2.19; hosted check/fits `EXIT:0`). No README drift: the
port README was synced to the branch as a docs commit (`7fa6bb03`) before dispatch (the 2026-12-17
owner ruling: push README, never rebuild on the host), so `verify-sdk-package.py` reads 1/1
(package matches the tree, 14 tests, clippy 0 warnings).

Coverage added: sculk crop block tested (planting on farmland[moisture=7], growth 0->7,
ripe/young survival breaks); sculk essence tested (ripe drop + the five conversions); sculk seeds
tested (planting, ripe/young drops, crafted with tertium essence); sculk seed recipe tested
(output + consumption + sculk-catalyst control); the five sculk-essence conversions tested (16
sculk / 3 catalyst / 2 sensor / 2 shrieker / 12 vein + the 2-essence, no-centre and diagonal
controls); infusion/reprocessor sculk seed recipes `blocked(custom recipe type)`; sculk loot
fallback table carried (native hook authoritative).

Changelog 0.2.19 (for the publication): the seventh tier-3 crop - sculk - lands: sculk seeds
plant `mysticalagriculture:sculk_crop`, grow on farmland through the wheat template's ages and
drop the jar's sculk essence and seeds. Its seed recipe uses tertium essence (tier 3) with sculk
as the material, and sculk essence converts into sculk (16), sculk catalyst (3), sculk sensor
(2), sculk shrieker (2) and sculk vein (12).

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,verification-before-completion,systematic-debugging; BeautifulRust/rust-best-practices (slice 21 changed Rust glue only: sculk routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 12 frame(s), sha256 96dcdcac26e0f7523469b0e6b3a60613dafb0245d4fa26984d7f30f4ec4f08cd (sculk-crop-age7.png), 1f4c362c39935b313a586d2cfeae42dea2382f9c5e925c3e2e8fe8f87a1481fd (redstone), 7b5c6a15c904994586baee3b37e5eb35d1b9883f517228f8038b5055e6315711 (glowstone), b6b06722d7e53958c233bd2d09848919f602b2e9c3491dfa123cbdf3a8cac2a4 (nether_quartz), 818d6b18e32b4491bb632ba7765709ba6b54121912c65271bcf5eaf2fe0d8dd5 (obsidian), 6872b278e87b3d5dfadc959f578e80dc41ecf70acaecc7e8874bb4610e277389 (iron), e148e527c1479ff5fc4259ac77392dc5d0f2ff5b37b9c78b1710fc605a96d37f (copper), ed721eb6019cd754ed94e6ca6af77beda9597e1585857113782f56ea083029ff (amethyst), 18f2132b5422a346bfb4d5247f10a515f80bf5189fb2a6892b4f20bfe7444f09 (coal), f021be29112fa904201cb2e94ac4e03e873762a7cc106538967aebebb39bafef (deepslate), bb21b83684a71676fa8b905383d8d945893aafa2559bd929eda9f18b56b80af5 (ice), 0904e13fd213d74ef311685df71e3db2bb410fa7256285b2846b7f1ee538a9ca (wood), verdict recorded (each frame shows a first-person End-arena view: the hydrated farmland plot, one mature Mystical Agriculture crop standing at age 7 with its own flower geometry over a green stem, the HUD, the Ender Dragon boss bar and the harness command feedback - consistent with the parsed `<crop>[age=7]` lines and the drop assertions. The species are distinguishable by flower colour: sculk dark blue-green, redstone dark red, glowstone yellow-brown, nether quartz pale white, obsidian dark purple, iron pale grey, copper salmon, amethyst light purple, coal black, deepslate dark grey, ice pale blue, wood brown-gold; the magenta clouds in the iron/copper frames are the dragon's particles, not missing textures. The frames corroborate the parsed assertions, which remain primary), PNGs deleted

CI: backend=groundbox (ROUTE_DECISION backend=groundbox kind=full runner_label=groundbox-2vcpu-ubuntu-2404 run=50214816978); single backend: no other backend tried (earlier runs on the same backend failed in the harness, not in the backend)

## Next slice

- **Family:** the next tier-4 resource crop with a tag material - `gold_crop`/`gold_essence`/`gold_seeds`
  (`ModCrops.java` `GOLD`, tier FOUR, `LazyIngredient.tag("c:ingots/gold")`) - same generic
  `MysticalCropBlock` shape as sculk; its seed recipe's E is `imperium_essence` (tier 4,
  `ModCorePlugin.java:43`, already carried) and the `c:`-tag precedent (`#c:ingots/iron`,
  `#c:gems/quartz`, `#c:dusts/glowstone`, `#c:dusts/redstone`, all declared by the package) is
  proven in game. The tier-3 MOB crops before it in `ModCrops` order need `mysticalagriculture:soul_jar`,
  which the package does not carry.
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet,
  updated by slice 21; fifteen crops carried.)
- **Tier fit:** content/machines; `harvest_resource` already covers the drop formula, tiers 1-4
  essence and farmlands are carried, so only the crop assets, its seed recipe, its essence
  conversion and the `data/c/tags/item/ingots/gold.json` tag are new; the gate must re-derive the
  material (tag vs item) from the jar before carrying.
- **In-game assertion:** plant `gold_seeds` on `minecraft:farmland[moisture=7]` inside the watered
  plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain
  `mysticalagriculture:gold_essence` >= 1 and `gold_seeds` >= 1 (and 0 gold ingots); craft the seed
  recipe (4 imperium essence + 4 gold ingots of the declared tag + 1 prosperity seed base) with
  consumption asserted and a wrong-material control (`minecraft:gold_block`) empty; the
  gold-essence conversion read from the jar's `recipe/essence/minecraft/gold_ingot.json` with its
  short-ring control; `SELFTEST=1` expects 0 gold essence and must fail EXIT:1 naming the observed
  drops.

## Slice 22 - tier-4 gold crop/essence/seeds (0.2.20)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/gate-goldcrop.log`).*
Scoped goal quoted from the notes tail `## Next slice` (the brief
`var/migration/brief-slice-mysticalagriculture-topup.md` names the same family): "the next tier-4
resource crop with a tag material - `gold_crop`/`gold_essence`/`gold_seeds` (`ModCrops.java` `GOLD`,
tier FOUR, `LazyIngredient.tag("c:ingots/gold")`)". Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0 ("OURS on main
(status=ported): publish an Update, never an Add"). Manifest already names the live pin
`7ec3f5b46c…`/`e59da909…` -> **no recut**; delivered package at the gate: 0.2.19, 133,084 B, sha256
`626b37e7…e9f0`. Merge state re-checked at the gate with `gh`: registry `main` entry head **0.2.19**
(sha256 `626b37e7…e9f0`, the delivered bytes) and **no open PR** for the id -> **0.2.20 verified
unused** before the bump. Author repo `AdLf0208/mystical_agriculture` (PUBLIC, default `main`); test
branch `test/github-actions-mysticalagriculture` resolved at `7fa6bb0` (the 0.2.19 sculk bytes),
re-prepared for this slice. No other live session owned the port.

*Jar re-derivation (do-not-invent rule).* The upstream clone was re-cloned
(`ports/_shared/upstream/mysticalagriculture`, branch `1.21`, commit
`ce1a5aba2e8484917194ba51bfa44031c87c8867`) and read fresh: `ModCrops.java:67` `GOLD = new
Crop(MysticalAgriculture.resource("gold"), CropTier.FOUR, CropType.RESOURCE,
LazyIngredient.tag("c:ingots/gold"))` - a **TAG**, and the crop is **tier FOUR**;
`CropRegistry.onRegisterBlocks` gives it the default `MysticalCropBlock` (generic formula, like
stone/dirt/wood/ice/deepslate/coal/amethyst/copper/iron/obsidian/nether quartz/glowstone/redstone/
sculk); `CropComponentIngredient.initMatchingStacks` resolves the seed recipe's components (ESSENCE
-> the tier's essence, and `ModCorePlugin.java:43` pins `CropTier.FOUR` to **`imperium_essence`**;
SEED -> `prosperity_seed_base`; MATERIAL -> the material's items, the `c:ingots/gold` members). Jar
files present: `blockstates/gold_crop.json` (727 B), `models/block/gold_crop.json` (150 B),
`models/item/{gold_essence,gold_seeds}.json` (125/121 B), `textures/block/flower/gold_flower.png`
(196 B), `textures/item/essence/gold_essence.png` (180 B),
`textures/item/seeds/gold_seeds.png` (154 B), `recipe/seed/crafting/gold.json` (MEM/ESE/MEM) and
`recipe/essence/minecraft/gold_ingot.json` (`EEE/E E/EEE` -> 4 `minecraft:gold_ingot`). The jar ships
**no** `gold_crop` loot table -> the plain-farmland fallback is generated (the native hook is
authoritative). Still blocked: `blocked(custom recipe type mysticalagriculture:infusion)` and
`…:reprocessor` for the two gold seed recipes (machines not ported); cruxes unchanged (no base-mod
caller, `Crop.java:511`).

*Subset carried:* `gold_crop` block, `gold_seeds`/`gold_essence` items, the flower/stem assets, the
seed recipe (material the tag `#c:ingots/gold`, E `imperium_essence`), the gold-essence ring and the
`data/c/tags/item/ingots/gold.json` tag (`minecraft:gold_ingot`), all generated by
`tools/carry_content.py` (red: `--check` exit 1, 17 pending, `carry-gold-red.log`; green: 343 files,
0 pending, `carry-gold-green.log`; `tools/data_shape.py --data data` 76/76, `data_shape-gold.log`).
Rust changed (glue only): `runtime` gained the three id constants (`GOLD_CROP`/`_ESSENCE`/`_SEEDS`)
and `support.rs` routes `gold_crop` through the generic `harvest_resource` formula (shared with the
other fifteen resource crops) and attaches the bone-meal Part to it. No new rule: the formula and
its 14 runtime tests were already there (hosted `unit.log`: `14 passed; 0 failed`).

*Hosted proof.* The shared queue was saturated. The first dispatch (run **50271534047**,
`backend=sengi`) stayed **queued ~90 minutes** with no runner start and was cancelled; the
final-bytes dispatch (run **50286292309**, `backend=sengi`) sat **queued ~2.7 hours** (Sengi runs
from 3+ hours earlier were still queued in the same pool) and was cancelled too. The slice was then
dispatched on GitHub-hosted with `gh-slice.sh dispatch mysticalagriculture --backend github`:
`ROUTE_DECISION backend=github kind=full override=--backend (route said sengi)` then
`ROUTE_DECISION backend=github kind=full run=50368059098 runner_label=ubuntu-24.04` (the route
itself had said sengi: "active 44 >= limit 20; … Sengi third at capacity (active 30/8); Groundbox
fourth at capacity (active 18/4)"). The first GitHub-hosted run **50312978817** had the ladder
`EXIT:0` but failed in the harness at `craft_check.py` ("no menu is open: {'buttons': [],
'screen': 'playing'}" after the glowstone conversion - the table menu closed mid-case, the known
hosted flake); `craft_check.py` now retries a whole case up to 3 times when the menu closes
(`run_case`), a tools-only change (tools are not packed). Re-prepared and re-dispatched: run
**50368059098** on `test/github-actions-mysticalagriculture` @ `14880a3`, conclusion **success**:
fmt/unit (14 passed)/clippy/package-build/package-2/check/fits/native-build all `EXIT:0`;
`package-manifest.txt` records `BUILD_CMP=identical` (both sha256 `f89db0f8…`), `SDK_PIN=7ec3f5b…`,
`CHECK_EXIT=0`, `FITS_EXIT=0`. Exact parsed lines: `gold_seeds on farmland ->
mysticalagriculture:gold_crop[age=0]`; `gold growth PASS after 380 ticks: age 0->7`;
`{"scenario":"gold age=7","block":"minecraft:air","block_before":"mysticalagriculture:gold_crop[age=7]","drops":{"mysticalagriculture:gold_essence":1,"mysticalagriculture:gold_seeds":1}}`
with `gold loot PASS: age 7 -> 1 gold_essence + 1 gold_seeds, 0 gold ingots`;
`{"scenario":"gold age=0",...,"drops":{"mysticalagriculture:gold_seeds":1}}` with
`gold young PASS: age 0 -> 0 gold_essence + 1 gold_seeds`; recipes `4 imperium essence + 4 gold
ingot + 1 prosperity seed base -> gold_seeds`, `4 imperium essence + 4 gold block + 1 prosperity
seed base -> nothing (not gold ingot)`, `8 gold essence -> 4 minecraft:gold_ingot (essence
conversion)` and `7 gold essence (short ring) -> nothing`; `recipe PASS: … gold_seeds (shaped,
material #c:ingots/gold, tier-4 E imperium_essence), gold essence -> 4 gold ingots …`. Every
earlier leg green in the same run. Inverted SELFTEST leg `EXIT:1` (the gold assertion is the first
inverted one): `(selftest, must fail) (selftest: must fail) asserting the gold age-7 crop dropped
no gold_essence` then `FAIL: the gold age-7 crop dropped 1 gold_essence (selftest expects 0);
observed drops: {"mysticalagriculture:gold_essence":1,"mysticalagriculture:gold_seeds":1}`.
Screenshots: the run exported `e2e-shots-50368059098` (13 frames); all were read-open - see the
`Visual:` line. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50368059098/`; accepted logs
at `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/e2e-{default,selftest}-50368059098.log`
(`check-e2e-logs.py mysticalagriculture --strict`: 32 logs, 32 ok).

*Package duty.* The hosted workflow built the package twice byte-identically
(`BUILD_CMP=identical`, both sha256 `f89db0f8…`, SDK pin `7ec3f5b…`) and `gh-slice.sh mirror`
deployed that verified artifact to the port root: **0.2.20, 138,259 B, sha256
`f89db0f831ae6d1037e76283e85620dab60708a7d01e1b30ca85a7446cc30045`** (inner
`horizon-mod.toml` and `Cargo.toml` both 0.2.20; hosted check/fits `EXIT:0`). No README drift: the
port README was synced to the branch as a docs commit before dispatch (the 2026-12-17 owner ruling:
push README, never rebuild on the host), so `verify-sdk-package.py` reads a package that matches the
tree.

Coverage added: gold crop block tested (planting on farmland[moisture=7], growth 0->7, ripe/young
survival breaks); gold essence tested (ripe drop + the 4-ingot ring); gold seeds tested (planting,
ripe/young drops, crafted with imperium essence through the declared `c:ingots/gold` tag); gold
seed recipe tested (output + consumption + gold-block control); the gold-essence conversion tested
(4 gold ingots + short-ring control); infusion/reprocessor gold seed recipes `blocked(custom
recipe type)`; gold loot fallback table carried (native hook authoritative). Sixteen resource
crops carried now (stone, dirt, wood, ice, deepslate, coal, amethyst, copper, iron, obsidian,
nether quartz, glowstone, redstone, sculk, gold).

Changelog 0.2.20 (for the publication): the first tier-4 crop - gold - lands: gold seeds plant
`mysticalagriculture:gold_crop`, grow on farmland through the wheat template's ages and drop the
jar's gold essence and seeds. Its seed recipe uses imperium essence (tier 4) with gold ingots as
the material (the `c:ingots/gold` tag, declared by the package because 26.3 ships no `c` tags), and
8 gold essence convert to 4 gold ingots.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 22 changed Rust glue only: gold routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 13 frame(s), sha256 f429687c6fc7be34da36e89c2b84932d8f5c75237a81d35aa9aa756a65ea4627 (amethyst), 59500ff33a6355f3587b396163ab4438a02154cb5fc4598b686025f24bdc773a (coal), d841b5d51f48f197f443be809e209cb459f898ea3d5741df6977961233a103e9 (copper), 7a9bb68dcf1d264f574950e27459721b1b86082051cb06022125c61c9985f1cf (deepslate), 109855c12d40dff9e1b4a9081248059053ea8dbaececcd96b464d673b747143f (glowstone), 89d394220bd080e82cdc78ccb11389169f653386e6e2e35872837fd162e34ddf (gold), 482519ec8fe652d71e01c7c799c10f18571491fcf9ecc3d0542f342544920e4c (ice), e3aea20f0a8235628774785b5be729b24e82802bc009e96980af32e5709fe1e0 (iron), a3d999506941c8bc009782663f22f54effffc5bae5ec097fceb404fda81c60bb (nether quartz), c1462d75e48cfb51386a8867e690ef114800b0af756a619d7693b15785ee916d (obsidian), e7f6f9a0421c6d19553297105aedb56e66e59a9feb558e076af97f6af893c77e (redstone), 0374bdb7dfa4911526a52ea287faf120e7b7cc9f6d76c858ad77ed1fc79fb36d (sculk), e4d278a10212cbd3bcae07d4a5081e87e5415639becfd1a11f717b90b369ca77 (wood), verdict recorded (each frame is a first-person End-arena view: the hydrated farmland plot, one mature Mystical Agriculture crop standing at age 7 with its own flower geometry over a green stem, the HUD, and the harness command feedback - consistent with the parsed `<crop>[age=7]` lines and the drop assertions. The species are told apart by flower colour: gold golden-yellow, sculk dark blue-green, redstone dark red, glowstone yellow-brown, nether quartz pale white, obsidian dark purple, iron pale grey, copper salmon, amethyst light purple, coal black, deepslate dark grey, ice pale blue, wood brown-gold. The frames corroborate the parsed assertions, which remain primary), PNGs deleted

CI: backend=github (ROUTE_DECISION backend=github kind=full override=--backend run=50368059098 runner_label=ubuntu-24.04); first tried sengi -> failed: queued ~2.7 h with no runner start on the saturated shared Sengi pool (run 50286292309 cancelled); fallback github (run 50312978817 failed in the harness craft-menu flake, fixed; re-run 50368059098 green)

## Next slice

- **Family:** the next tier-4 resource crop in `ModCrops` order - `lapis_lazuli_crop`/`lapis_lazuli_essence`/`lapis_lazuli_seeds` (`ModCrops.java:68` `LAPIS_LAZULI`, tier FOUR, `LazyIngredient.tag("c:gems/lapis")`) - same generic `MysticalCropBlock` shape as gold; its seed recipe's E is `imperium_essence`, already carried, and the `c:`-tag precedent (`#c:ingots/gold`, `#c:dusts/redstone`, `#c:dusts/glowstone`, `#c:gems/quartz`, `#c:ingots/iron`, all declared by the package) is proven in game.
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet, updated by slice 22; sixteen crops carried.)
- **Tier fit:** content/machines; `harvest_resource` already covers the drop formula, tiers 1-4 essence and farmlands are carried, so only the crop assets, its seed recipe, its essence conversion and the `data/c/tags/item/gems/lapis.json` tag are new; the gate must re-derive the material (tag vs item) and the conversion from the jar before carrying.
- **In-game assertion:** plant `lapis_lazuli_seeds` on `minecraft:farmland[moisture=7]` inside the watered plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain `mysticalagriculture:lapis_lazuli_essence` >= 1 and `lapis_lazuli_seeds` >= 1 (and 0 `minecraft:lapis_lazuli`); craft the seed recipe (4 imperium essence + 4 lapis of the declared tag + 1 prosperity seed base) with consumption asserted and a wrong-material control (`minecraft:lapis_block`) empty; the lapis-essence conversion read from the jar's `recipe/essence/minecraft/lapis_lazuli.json` with its short-ring control; `SELFTEST=1` expects 0 lapis essence and must fail EXIT:1 naming the observed drops.

## Slice 23 - tier-4 lapis lazuli crop/essence/seeds (0.2.21)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/gate-lapiscrop.log`).*
Scoped goal quoted from the notes tail `## Next slice` (the dispatch and the brief
`var/migration/brief-slice-mysticalagriculture-topup.md` name the same family): "the next tier-4
resource crop in `ModCrops` order - `lapis_lazuli_crop`/`lapis_lazuli_essence`/`lapis_lazuli_seeds`
(`ModCrops.java:68` `LAPIS_LAZULI`, tier FOUR, `LazyIngredient.tag("c:gems/lapis")`)". Licence MIT
rank 0 (`licence-gate` exit 0: "mysticalagriculture: MIT  status=ported -> dispatchable");
`dispatch-gate` exit 0 ("OURS on main (status=ported): publish an Update, never an Add"). Manifest
already names the live pin `7ec3f5b46c…`/`e59da909…` -> **no recut**; delivered package at the gate:
0.2.20, 138,259 B, sha256 `f89db0f8…0045`. Merge state re-checked at the gate with `gh`: registry
`main` entry head **0.2.19** (sha256 `626b37e7…e9f0`) and **no open PR** for the id -> **0.2.21
verified unused** before the bump (0.2.20 was never published). Author repo
`AdLf0208/mystical_agriculture` (PUBLIC, default `main`); test branch
`test/github-actions-mysticalagriculture` resolved at `14880a3` (the 0.2.20 gold bytes),
re-prepared for this slice. No other live session owned the port.

*Jar re-derivation (do-not-invent rule).* The upstream clone
(`ports/_shared/upstream/mysticalagriculture`, branch `1.21`, commit
`ce1a5aba2e8484917194ba51bfa44031c87c8867`) was read fresh: `ModCrops.java:68` `LAPIS_LAZULI = new
Crop(MysticalAgriculture.resource("lapis_lazuli"), CropTier.FOUR, CropType.RESOURCE,
LazyIngredient.tag("c:gems/lapis"))` - a **TAG**, and the crop is **tier FOUR**;
`CropRegistry.java:114-127` gives it the default `MysticalCropBlock` (generic formula, like
stone/dirt/wood/ice/deepslate/coal/amethyst/copper/iron/obsidian/nether quartz/glowstone/redstone/
sculk/gold); `CropComponentIngredient` resolves the seed recipe's components (ESSENCE -> the tier's
essence, and `ModCorePlugin.java:44` pins `CropTier.FOUR` to **`imperium_essence`**; SEED ->
`prosperity_seed_base`; MATERIAL -> the material's items, the `c:gems/lapis` members). Jar files
present (verified in this session): `blockstates/lapis_lazuli_crop.json` (735 B), `models/block/
lapis_lazuli_crop.json` (158 B), `models/item/{lapis_lazuli_essence,lapis_lazuli_seeds}.json`
(133/129 B), `textures/block/flower/lapis_lazuli_flower.png` (206 B),
`textures/item/essence/lapis_lazuli_essence.png` (182 B),
`textures/item/seeds/lapis_lazuli_seeds.png` (154 B), `recipe/seed/crafting/lapis_lazuli.json`
(MEM/ESE/MEM) and `recipe/essence/minecraft/lapis_lazuli.json` (a ring of eight -> 12
`minecraft:lapis_lazuli`). The jar ships **no** `lapis_lazuli_crop` loot table (its 68 loot-table
entries were listed, none names lapis) -> the plain-farmland fallback is generated (the native hook
is authoritative). Still blocked: `blocked(custom recipe type mysticalagriculture:infusion)` and
`…:reprocessor` for the two lapis seed recipes (machines not ported); cruxes unchanged (no
base-mod caller, `Crop.java:511`). No upstream defect found in this family: the tier-4 essence
resolution, the generic drop formula and the 12-lapis ring are internally consistent.

*Subset carried:* `lapis_lazuli_crop` block, `lapis_lazuli_seeds`/`lapis_lazuli_essence` items, the
flower/stem assets, the seed recipe (material the tag `#c:gems/lapis`, E `imperium_essence`), the
lapis-essence ring and the `data/c/tags/item/gems/lapis.json` tag (`minecraft:lapis_lazuli`), all
generated by `tools/carry_content.py` (red: `--check` exit 1, 17 pending; green: 359 files, 0
pending, jar sha1 `4a774506…`; `tools/data_shape.py --data data` 79/79). Rust changed (glue only):
`runtime` gained the three id constants (`LAPIS_LAZULI_CROP`/`_ESSENCE`/`_SEEDS`) and `support.rs`
routes `lapis_lazuli_crop` through the generic `harvest_resource` formula (shared with the other
sixteen resource crops) and attaches the bone-meal Part to it. No new rule: the formula and its 14
runtime tests were already there.

*Hosted proof (Tier G primary; red then green).* `gh-slice.sh dispatch mysticalagriculture` printed
`ROUTE_DECISION backend=github kind=full runner_label=ubuntu-24.04` (`GH_ACTIVE_JOBS=16
GH_CONCURRENT_LIMIT=20`, admission `github-ok`).
- **Red (harness first, before any product change):** run **50415881269** @ `f0fbf10` on the
  branch carrying only the new lapis e2e phase and craft cases, conclusion **failure**: the
  ladder was green (`unit.log` 14 passed) and the e2e failed exactly at the new phase -
  `FAIL: cannot give mysticalagriculture:lapis_lazuli_seeds` + `EXIT:1` - with every earlier
  phase green. This is the TDD red: the new test failed for the missing feature, not for an
  unrelated leg.
- **Green:** run **50417218584** @ `b08a7d6` (the prepared tree plus a docs commit syncing
  README/VALIDATION), conclusion **success**: fmt/unit (14 passed)/clippy/package-build/
  package-2/check/fits/native-build all `EXIT:0`; `package-manifest.txt` records
  `BUILD_CMP=identical` (both sha256 `b82967c8…`), `SDK_PIN=7ec3f5b…`, `CHECK_EXIT=0`,
  `FITS_EXIT=0`. Exact parsed lines: `lapis_lazuli_seeds on farmland ->
  mysticalagriculture:lapis_lazuli_crop[age=0]`; `lapis growth PASS after 640 ticks: age 0->7`;
  `{"scenario":"lapis_lazuli age=7","block":"minecraft:air","block_before":"mysticalagriculture:lapis_lazuli_crop[age=7]","drops":{"mysticalagriculture:lapis_lazuli_essence":1,"mysticalagriculture:lapis_lazuli_seeds":1}}`
  with `lapis loot PASS: age 7 -> 1 lapis_lazuli_essence + 1 lapis_lazuli_seeds, 0 lapis items`;
  `{"scenario":"lapis_lazuli age=0",...,"drops":{"mysticalagriculture:lapis_lazuli_seeds":1}}` with
  `lapis young PASS: age 0 -> 0 lapis_lazuli_essence + 1 lapis_lazuli_seeds`; recipes
  `4 imperium essence + 4 lapis lazuli + 1 prosperity seed base -> lapis_lazuli_seeds`,
  `4 imperium essence + 4 lapis block + 1 prosperity seed base -> nothing (not lapis lazuli)`,
  `8 lapis essence -> 12 minecraft:lapis_lazuli (essence conversion)` and
  `7 lapis essence (short ring) -> nothing`; `recipe PASS: … lapis_lazuli_seeds (shaped, material
  #c:gems/lapis, tier-4 E imperium_essence), lapis essence -> 12 lapis lazuli …`. Every earlier leg
  green in the same run. Inverted SELFTEST leg `EXIT:1` (the lapis assertion is the first inverted
  one): `(selftest, must fail) (selftest: must fail) asserting the lapis age-7 crop dropped no
  lapis_lazuli_essence` then `FAIL: the lapis age-7 crop dropped 1 lapis_lazuli_essence (selftest
  expects 0); observed drops: {"mysticalagriculture:lapis_lazuli_essence":1,"mysticalagriculture:lapis_lazuli_seeds":1}`.
  Screenshots: the run exported `e2e-shots-50417218584` (14 frames); all were downloaded and
  read-open - see the `Visual:` line. Mirrored:
  `ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50417218584/`.

*Package duty.* The hosted workflow built the package twice byte-identically (`BUILD_CMP=identical`,
both sha256 `b82967c8…`, SDK pin `7ec3f5b…`) and `gh-slice.sh mirror` deployed that verified artifact
to the port root: **0.2.21, 143,773 B, sha256
`b82967c84aadd465f57bdd9493fe61772d92c6235bffe6b1ae2b012aa18537f1`** (368 entries; inner
`horizon-mod.toml` and `Cargo.toml` both 0.2.21; hosted check/fits `EXIT:0`). No README drift: the
port README was synced to the branch as a docs commit before dispatch (the 2026-12-17 owner ruling:
push README, never rebuild on the host), so `verify-sdk-package.py` reads 1/1 (package matches the
tree, 14 tests, clippy 0 warnings).

Coverage added: lapis lazuli crop block tested (planting on farmland[moisture=7], growth 0->7,
ripe/young survival breaks); lapis lazuli essence tested (ripe drop + the 12-lapis ring); lapis
lazuli seeds tested (planting, ripe/young drops, crafted with imperium essence through the declared
`c:gems/lapis` tag); lapis seed recipe tested (output + consumption + lapis-block control); the
lapis-essence conversion tested (12 lapis + short-ring control); infusion/reprocessor lapis seed
recipes `blocked(custom recipe type)`; lapis loot fallback table carried (native hook
authoritative). Seventeen resource crops carried now.

Changelog 0.2.21 (for the publication): the second tier-4 crop - lapis lazuli - lands: lapis
lazuli seeds plant `mysticalagriculture:lapis_lazuli_crop`, grow on farmland through the wheat
template's ages and drop the jar's lapis lazuli essence and seeds. Its seed recipe uses imperium
essence (tier 4) with lapis lazuli as the material (the `c:gems/lapis` tag, declared by the package
because 26.3 ships no `c` tags), and 8 lapis essence convert to 12 lapis lazuli.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 23 changed Rust glue only: lapis routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 14 frame(s), sha256 19a5be7a1de7415a8d05048393d0fc96404b3bc07916b3e21d523b88e0f937d0 (lapis), ec30b5f7a1324802aca650f41b9757c0109610db43d001256102ed1433258b95 (gold), 2ce8b0ec06eeb8db11ef9d6c4c029ca122108058fd5a074f1c4343b1a2480578 (sculk), e44b4a988e7285147b94b5a0aea0e6b39444123d5895f0cec7de411a51a9d2da (redstone), 4c2235897cbc8d5e579d1cee3ef397b6860860d64603e0ef178d6355fcbfe5a4 (glowstone), 27198c9db19586efa3116cfad1f832d5ffe13b73fc209d1f9e85abea6579a3d6 (nether_quartz), dbf4daa5c7ff22cb9b93a1d6a7c57386c7afd6f3062fed3282ed8b447258f951 (obsidian), 4e61da4f7ccc46d380d83075d60e91051535823658de7abc4b53019fa764c9c1 (iron), 9e078f824d8d56356d8caafdc1e022427cf8e7c710c10a4360b37d92e0edbc45 (copper), b158a6c6f7b51873d42fa95863af35fad5782f5615c364dcf88d9b9bdb2fbd65 (amethyst), d15caeb350a7c2d76661e139f0bcf8328ea9da919fcd9f811519a795e3715664 (coal), 9c465968a03cd1a052092ceb02b54bd7273d68e5a77916df4c43104b32c5cb86 (deepslate), 35ffc290874fcc52daf2a8d0b6cab4236abbebf352800bf20e1f79a5d435ba8c (ice), 3382581e4149ef0772633fa163542e3cf435e6bad23de3cf91d0b42de7e9aa92 (wood), verdict recorded (each frame is a first-person End-arena view: the hydrated farmland plot, one mature Mystical Agriculture crop standing at age 7 with its own flower geometry over a green stem, the HUD, the Ender Dragon boss bar and the harness command feedback - consistent with the parsed `<crop>[age=7]` lines and the drop assertions. The species are told apart by flower colour: lapis blue, gold golden-yellow, sculk dark blue-green, redstone dark red, glowstone yellow-brown, nether quartz pale white, obsidian dark purple, iron pale grey, copper salmon, amethyst light purple, coal black, deepslate dark grey, ice pale blue, wood brown-gold. The frames corroborate the parsed assertions, which remain primary), PNGs deleted

CI: backend=github (ROUTE_DECISION backend=github kind=full runner_label=ubuntu-24.04 run=50417218584); single backend: no other backend tried

## Next slice

- **Family:** the next resource crop whose prerequisites this package already carries - `diamond_crop`/`diamond_essence`/`diamond_seeds` (`ModCrops.java` `DIAMOND`, tier FIVE, `LazyIngredient.tag("c:gems/diamond")`) - same generic `MysticalCropBlock` shape as lapis; its seed recipe's E is `supremium_essence` (tier 5, already carried) and the `c:`-tag precedent is proven in game. The entries between lapis and diamond are not skipped silently: `END`/`EXPERIENCE` need `end_agglomeratio`/`experience_capsule` (not carried) and the tier-4 MOB crops need `soul_jar` (not carried), so they stay gap rows until their prerequisite items are ported.
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet, updated by slice 23; seventeen crops carried.)
- **Tier fit:** content/machines; `harvest_resource` already covers the drop formula, tier-5 essence and farmland are carried, so only the crop assets, its seed recipe and its essence conversion are new; the gate must re-derive the material (tag vs item) and the conversion from the jar before carrying.
- **In-game assertion:** plant `diamond_seeds` on `minecraft:farmland[moisture=7]` inside the watered plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain `mysticalagriculture:diamond_essence` >= 1 and `diamond_seeds` >= 1 (and 0 `minecraft:diamond`); craft the seed recipe (4 supremium essence + 4 diamonds of the declared tag + 1 prosperity seed base) with consumption asserted and a wrong-material control (`minecraft:diamond_block`) empty; the diamond-essence conversion read from the jar's `recipe/essence/minecraft/diamond.json` with its short-ring control; `SELFTEST=1` expects 0 diamond essence and must fail EXIT:1 naming the observed drops.

## Slice 24 - tier-5 diamond crop/essence/seeds (0.2.22)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/gate-diamondcrop.log`).*
Scoped goal quoted from the notes tail `## Next slice` (the dispatch and the brief
`var/migration/brief-slice-mysticalagriculture-topup.md` name the same family): "the next resource
crop whose prerequisites this package already carries - `diamond_crop`/`diamond_essence`/`diamond_seeds`
(`ModCrops.java` `DIAMOND`, tier FIVE, `LazyIngredient.tag("c:gems/diamond")`)". Licence MIT rank 0
(`licence-gate` exit 0: "mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate`
exit 0 ("OURS on main (status=ported): publish an Update, never an Add"). Manifest already names the
live pin `7ec3f5b46c…`/`e59da909…` -> **no recut**; delivered package at the gate: 0.2.21, 143,773 B,
sha256 `b82967c8…37f1`. Merge state re-checked at the gate with `gh`: registry `main` entry head
**0.2.21** (the lapis record, sha256 `b82967c8…37f1`) and **no open PR** for the id -> **0.2.22
verified unused** before the bump. Author repo `AdLf0208/mystical_agriculture` (PUBLIC, default
`main`); test branch `test/github-actions-mysticalagriculture` re-prepared from the 0.2.21 head. No
other live session owned the port.

*Jar re-derivation (do-not-invent rule).* The upstream clone
(`ports/_shared/upstream/mysticalagriculture`, branch `1.21`, commit
`ce1a5aba2e8484917194ba51bfa44031c87c8867`) was read fresh: `ModCrops.java:76` `DIAMOND = new
Crop(MysticalAgriculture.resource("diamond"), CropTier.FIVE, CropType.RESOURCE,
LazyIngredient.tag("c:gems/diamond"))` - a **TAG** and tier **FIVE**; `CropRegistry.java:126-128`
gives it the default `MysticalCropBlock` (generic formula, like the other resource crops);
`ModCorePlugin.java:45` pins `CropTier.FIVE` to **`supremium_essence`** (and supremium farmland), and
`CropComponentIngredient:70` resolves the seed recipe's ESSENCE component to it; SEED ->
`prosperity_seed_base`; MATERIAL -> the tag's members. Jar files present: `blockstates/diamond_crop.json`
(730 B), `models/block/diamond_crop.json` (153 B), `models/item/{diamond_essence,diamond_seeds}.json`
(128/124 B), `textures/block/flower/diamond_flower.png` (222 B),
`textures/item/essence/diamond_essence.png` (186 B), `textures/item/seeds/diamond_seeds.png` (154 B),
`recipe/seed/crafting/diamond.json` (MEM/ESE/MEM) and `recipe/essence/minecraft/diamond.json` (a
**full 3x3 of nine** -> 1 `minecraft:diamond` - unlike the eight-essence rings of the lower tiers,
so its control is one cell short, not a ring). The jar ships **no** `diamond_crop` loot table (its 68
loot-table entries were listed, none names diamond) -> the plain-farmland fallback is generated (the
native hook is authoritative). The jar also has no `c:gems/diamond` tag (`data/c/tags/item/gems.json`
lists only the mod's own gem tags) -> declared by the package with `minecraft:diamond`. Still blocked:
`blocked(custom recipe type mysticalagriculture:infusion)` and `…:reprocessor` for the two diamond
seed recipes (machines not ported); cruxes unchanged (no base-mod caller, `Crop.java:511`). No
upstream defect found in this family: the tier-5 essence resolution, the generic drop formula and
the 9 -> 1 diamond conversion are internally consistent.

*Subset carried:* `diamond_crop` block, `diamond_seeds`/`diamond_essence` items, the flower/stem
assets, the seed recipe (material the tag `#c:gems/diamond`, E `supremium_essence`), the
diamond-essence 3x3 conversion and the `data/c/tags/item/gems/diamond.json` tag (`minecraft:diamond`),
all generated by `tools/carry_content.py` (red: `--check` exit 1, 17 pending; green: 375 files, 0
pending, jar sha1 `4a774506…`, logs `carry-diamond-{red,green}.log`; `tools/data_shape.py --data data`
82/82, `data_shape-diamond.log`). Rust changed (glue only): `runtime` gained the three id constants
(`DIAMOND_CROP`/`_ESSENCE`/`_SEEDS`) and `support.rs` routes `diamond_crop` through the generic
`harvest_resource` formula (shared with the other seventeen resource crops) and attaches the
bone-meal Part to it. No new rule: the formula and its 14 runtime tests were already there.

*Harness repairs found by the hosted runs (recorded, not silent).* Two pre-existing legs flaked
before the green run, both on the groundbox 2-vCPU runner:
- run **50425660221**: the player fell below the y=119 arena floor during the inferium farmland
  plain-break loop and every `ctl break` answered "out of reach". `break_farmland` now re-asserts the
  floor and teleports a fallen-but-alive player back to the arena anchor before retrying (the same
  recovery `break_crop` already had for a dead player).
- run **50427928638**: the ripe deepslate crop vanished between its growth check and its break.
  Root cause: the plot refills (`fill 40 120 2 46 120 6 farmland`) overwrote the arena's
  stone-ringed water source, so the farmland was dry and a random tick could revert it to dirt and
  pop the crop. A `hydrate` helper now restores the water and its ring after every refill.
Neither failure is in the diamond family: the diamond phase passed in both runs (growth, loot 1
essence + 1 seed).

*Hosted proof (red then green).*
- **Red (harness first, before any product change):** run **50424157608** @ `62ef29a`, conclusion
  **failure**: the ladder was green (`unit.log` 14 passed) and the e2e failed exactly at the new
  phase - `FAIL: cannot give mysticalagriculture:diamond_seeds` + `EXIT:1` - with every earlier
  phase green. This is the TDD red: the new test failed for the missing feature, not for an
  unrelated leg.
- **Green:** run **50430713615** @ `1337dc1`, conclusion **success**: fmt/unit (14
  passed)/clippy/package-build/package-2/check/fits/native-build all `EXIT:0`;
  `package-manifest.txt` records `BUILD_CMP=identical` (both sha256 `445415bc…`), `SDK_PIN=7ec3f5b…`,
  `CHECK_EXIT=0`, `FITS_EXIT=0`. Exact parsed lines: `diamond_seeds on farmland ->
  mysticalagriculture:diamond_crop[age=0]`; `diamond growth PASS after 420 ticks: age 0->7`;
  `{"scenario":"diamond age=7","block":"minecraft:air","block_before":"mysticalagriculture:diamond_crop[age=7]","drops":{"mysticalagriculture:diamond_essence":1,"mysticalagriculture:diamond_seeds":1}}`
  with `diamond loot PASS: age 7 -> 1 diamond_essence + 1 diamond_seeds, 0 diamond items`;
  `{"scenario":"diamond age=0",...,"drops":{"mysticalagriculture:diamond_seeds":1}}` with
  `diamond young PASS: age 0 -> 0 diamond_essence + 1 diamond_seeds`; recipes `4 supremium essence +
  4 diamonds + 1 prosperity seed base -> diamond_seeds`, `4 supremium essence + 4 diamond blocks +
  1 prosperity seed base -> nothing (not diamond)`, `9 diamond essence -> 1 minecraft:diamond
  (essence conversion)` and `8 diamond essence (one cell short) -> nothing`; `recipe PASS: …
  diamond_seeds (shaped, material #c:gems/diamond, tier-5 E supremium_essence), diamond essence -> 1
  diamond …`. Every earlier leg green in the same run. Inverted SELFTEST leg `EXIT:1` (the diamond
  assertion is the first inverted one): `(selftest, must fail) (selftest: must fail) asserting the
  diamond age-7 crop dropped no diamond_essence` then `FAIL: the diamond age-7 crop dropped 1
  diamond_essence (selftest expects 0); observed drops:
  {"mysticalagriculture:diamond_essence":1,"mysticalagriculture:diamond_seeds":1}`. Screenshots: the
  run exported `e2e-shots-50430713615` (15 frames); all were read-open - see the `Visual:` line.
  Mirrored: `ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50430713615/`;
  accepted logs at
  `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/e2e-{default,selftest}-50430713615.log`.

*Package duty.* The hosted workflow built the package twice byte-identically (`BUILD_CMP=identical`,
both sha256 `445415bc…`, SDK pin `7ec3f5b…`) and `gh-slice.sh mirror` deployed that verified artifact
to the port root: **0.2.22, 149,126 B, sha256
`445415bca03907de1dae7e810e44598066eee7eda29921fd206bcd75c04c4fca`** (inner `horizon-mod.toml` and
`Cargo.toml` both 0.2.22; hosted check/fits `EXIT:0`). No README drift: the port README/VALIDATION
were synced to the branch as a docs commit before every dispatch, so `verify-sdk-package.py` reads a
package that matches the tree.

Coverage added: diamond crop block tested (planting on farmland[moisture=7], growth 0->7,
ripe/young survival breaks); diamond essence tested (ripe drop + the 9 -> 1 diamond conversion);
diamond seeds tested (planting, ripe/young drops, crafted with supremium essence through the
declared `c:gems/diamond` tag); diamond seed recipe tested (output + consumption + diamond-block
control); the diamond-essence conversion tested (1 diamond + one-cell-short control);
infusion/reprocessor diamond seed recipes `blocked(custom recipe type)`; diamond loot fallback
table carried (native hook authoritative). Eighteen resource crops carried now.

Changelog 0.2.22 (for the publication): the first tier-5 crop - diamond - lands: diamond seeds
plant `mysticalagriculture:diamond_crop`, grow on farmland through the wheat template's ages and
drop the jar's diamond essence and seeds. Its seed recipe uses supremium essence (tier 5) with
diamonds as the material (the `c:gems/diamond` tag, declared by the package because 26.3 ships no
`c` tags), and 9 diamond essence convert to 1 diamond.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 24 changed Rust glue only: diamond routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 15 frame(s), sha256 941894fe492005daf69062c0d9f9fc311ea73a1b71c0002467d4ff219c858dae (amethyst), 8b2a6415ec72ca5b69b36c44e18e5dafad065ca2c1fa127c5a71b42e3664875c (coal), 926d9f92cdcf3ca19d585c213f814b3b5fcd45cf6aedfd0fe53ec07dbf9d035b (copper), 4253f0942883487af838d16049cc28d3439c2b56a39c23ec3d1cd82b9d76776e (deepslate), e56c3ad73acb9cb343bd396b0a8decea448fc6f97b083edda892bfc370fb510b (diamond), 21c9249ff20bd8e496480445f5bfef834bf1bd4f955ef3596182b13b78010c37 (glowstone), 91ece4481af57488f87527abaf44a769874fb4d3a570e496b366e8704d4674cd (gold), c26cacc20bc1ee1bfbd35f3e94c11dfc642fe0f20176ab27c3e4222f147f1ae5 (ice), 8e9084aafeb52e6fab396b11cb723c0042fc660395b1ed1d74f69e6717ca2069 (iron), ee6ac3e9d0486f8e9dd51764d8db891b9e853a19993b2451d3936b27f692cec9 (lapis), d85f991da896ee4d0240f0271c8c6a2d96d5eb5b7012886dec69faca8da9c38d (nether-quartz), 06c1c46288ffcc10076f96a629a3508471cfa9ff73838112db3022d1ec4ba258 (obsidian), 0181ebfd9368c1eb8f54720a9a9a7fe99b7f6a8af5ce93fdc532b5ed3353995d (redstone), 710d2b88c0d11cbf65a0af776ec10463d8d9703e839a8c98216babb97df91c6d (sculk), 7181a56625578be50799b64ade868a2a1eb2158b8b9c4448967bce0952c476d1 (wood), verdict recorded (each frame is a first-person End-arena view: the farmland plot, one mature Mystical Agriculture crop standing at age 7 with its own flower geometry over a green stem, the HUD, the Ender Dragon boss bar and the harness command feedback - consistent with the parsed `<crop>[age=7]` lines and the drop assertions. The species are told apart by flower colour: diamond cyan-teal, lapis blue, gold golden-yellow, sculk dark blue-green, amethyst light purple, coal black, copper salmon, deepslate dark grey, glowstone yellow-brown, ice pale blue, iron pale grey, nether quartz pale white, obsidian dark purple, redstone dark red, wood brown-gold. Two frames (iron, obsidian) render the background as the magenta missing-texture placeholder - a renderer artifact; the crop geometry itself is intact. The diamond frame was captured by the selftest leg, which overwrites the default leg's file of the same name; both legs assert the same crop. The frames corroborate the parsed assertions, which remain primary), PNGs deleted

CI: backend=groundbox (ROUTE_DECISION backend=groundbox kind=full runner_label=groundbox-2vcpu-ubuntu-2404 run=50430713615); first tried github -> failed: queue backlog at cap (running 12/20 queued 22/20, admission refused; the bypassed queued run 50427928638 then failed in the harness, fixed); sengi unavailable (credits exhausted) and circle dispatch 403; fallback groundbox

## Next slice

- **Family:** the next tier-5 resource crop in `ModCrops` order - `emerald_crop`/`emerald_essence`/`emerald_seeds` (`ModCrops.java:77` `EMERALD`, tier FIVE, `LazyIngredient.tag("c:gems/emerald")`) - same generic `MysticalCropBlock` shape as diamond; its seed recipe's E is `supremium_essence`, already carried, and the `c:`-tag precedent is proven in game.
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet, updated by slice 24; eighteen crops carried.)
- **Tier fit:** content/machines; `harvest_resource` already covers the drop formula, tier-5 essence and farmland are carried, so only the crop assets, its seed recipe, its essence conversion and the `data/c/tags/item/gems/emerald.json` tag are new; the gate must re-derive the material (tag vs item) and the conversion from the jar before carrying.
- **In-game assertion:** plant `emerald_seeds` on `minecraft:farmland[moisture=7]` inside the watered plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain `mysticalagriculture:emerald_essence` >= 1 and `emerald_seeds` >= 1 (and 0 `minecraft:emerald`); craft the seed recipe (4 supremium essence + 4 emeralds of the declared tag + 1 prosperity seed base) with consumption asserted and a wrong-material control (`minecraft:emerald_block`) empty; the emerald-essence conversion read from the jar's `recipe/essence/minecraft/emerald.json` (the full 3x3 -> 1 emerald, its one-cell-short control) ; `SELFTEST=1` expects 0 emerald essence and must fail EXIT:1 naming the observed drops.

## Slice 25 - tier-5 emerald crop/essence/seeds (0.2.23)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/gate-emeraldcrop.log`).*
Scoped goal quoted from the notes tail `## Next slice` (the dispatch and the brief
`var/migration/brief-slice-mysticalagriculture-topup.md` name the same family): "`emerald_crop`/`emerald_essence`/`emerald_seeds`
(`ModCrops.java:77` `EMERALD`, tier FIVE, `LazyIngredient.tag("c:gems/emerald")`), the next tier-5 resource crop".
Licence MIT rank 0 (`licence-gate` exit 0: "mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate`
exit 0 ("OURS on main (status=ported): publish an Update, never an Add"). Registry `main` head at the gate: **0.2.21**
(the lapis record) and **#2959 open** for 0.2.22 (`submit/mysticalagriculture-0.2.22`) -> **0.2.23 verified unused**
before the bump. Delivered package at the gate: 0.2.22, 149,126 B, sha256 `445415bca03907de1dae7e810e44598066eee7eda29921fd206bcd75c04c4fca`; manifest already named the live pin
`7ec3f5b46c…`/`e59da909…` -> **no recut**. No other live session owned the port (the running job list's only
mysticalagriculture entry was this slice).

*Jar re-derivation (do-not-invent rule).* The upstream clone (`ports/_shared/upstream/mysticalagriculture`, branch `1.21`,
commit `ce1a5aba2e8484917194ba51bfa44031c87c8867`) was read fresh: `ModCrops.java:77` `EMERALD = new Crop(MysticalAgriculture.resource("emerald"), CropTier.FIVE, CropType.RESOURCE, LazyIngredient.tag("c:gems/emerald"))` -
a **TAG** and tier **FIVE**; `CropRegistry.java:126-128` gives it the default `MysticalCropBlock` (generic formula);
`ModCorePlugin.java:45` pins `CropTier.FIVE` to **`supremium_essence`** (and supremium farmland), and
`CropComponentIngredient:70` resolves the seed recipe's ESSENCE component to it; SEED -> `prosperity_seed_base`;
MATERIAL -> the tag's members. Jar files present: `blockstates/emerald_crop.json` (730 B), `models/block/emerald_crop.json`
(153 B), `models/item/{emerald_essence,emerald_seeds}.json` (128/124 B), `textures/block/flower/emerald_flower.png`
(222 B), `textures/item/essence/emerald_essence.png` (184 B), `textures/item/seeds/emerald_seeds.png` (154 B),
`recipe/seed/crafting/emerald.json` (MEM/ESE/MEM) and `recipe/essence/minecraft/emerald.json` (a **full 3x3 of nine** -> 1
`minecraft:emerald`, like diamond, so its control is one cell short). The jar ships **no** `emerald_crop` loot table ->
the plain-farmland fallback is generated (the native hook is authoritative). The jar also has no `c:gems/emerald` tag
(`data/c/tags/item/gems.json` lists only the mod's own gem tags) -> declared by the package with `minecraft:emerald`.
Still blocked: `blocked(custom recipe type mysticalagriculture:infusion)` and `…:reprocessor` for the two emerald seed
recipes (machines not ported); cruxes unchanged. No upstream defect found in this family.

*Subset carried:* `emerald_crop` block, `emerald_seeds`/`emerald_essence` items, the flower/stem assets, the seed recipe
(material the tag `#c:gems/emerald`, E `supremium_essence`), the emerald-essence 3x3 conversion and
`data/c/tags/item/gems/emerald.json` (`minecraft:emerald`), all generated by `tools/carry_content.py` (red: `--check`
exit 1, 17 pending; green: 391 files, 0 pending, jar sha1 `4a774506…`; `tools/data_shape.py --data data` 85/85).
Rust changed (glue only): `runtime` gained the three id constants (`EMERALD_CROP`/`_ESSENCE`/`_SEEDS`) and one
pinning test for the tier-5 draw values (`a_tier_five_resource_crop_draws_on_supremium_farmland`, 15 tests total);
`support.rs` routes `emerald_crop` through the generic `harvest_resource` formula and attaches the bone-meal Part to
it. No new runtime rule: the family reuses the formula slice 8 established. Versions 0.2.22 -> 0.2.23 in
`horizon-mod.toml` and `Cargo.toml`; README updated (slices 3-25, 15 tests).

*Harness repairs found by the hosted runs (recorded, not silent).*
- run **50441442077**: the emerald family passed (growth 240 ticks, loot 1 essence + 1 seed, young 1 seed), then the
  plain imperium farmland loop failed after five retries - every break left `minecraft:water[level=7]` in the cell.
  Root cause: the arena water can escape while a plot refill briefly overwrites its stone ring, and the escaped flow
  creeps outward until it pools beside the farmland test cells at 38,120,6. Fix: drain the y=120 layer once before
  the farmland legs (every growth leg is done by then; the farmland and crafting legs set their own blocks).
- run **50443462259** (GitHub-hosted): the e2e job failed immediately at `missing manifest:
  /home/adlf/Desktop/all_the_mods_10_rust_rewrite/ports/mysticalagriculture/horizon-mod.toml` - `tools/e2e.sh`
  hardcoded the campaign path, which exists only where the campaign tree is mounted. Fix: `PORT` is resolved from
  the script's own location and `CLONE` from its parent, so a hosted checkout of the port's repo works too.

*Hosted proof (Tier G primary; red then green).*
- **Red (harness first, before any product change):** run **50437563065** @ `5b01f8e` (groundbox), conclusion
  **failure**: the ladder was green (`unit.log` 14 passed) and the e2e failed exactly at the new phase -
  `FAIL: cannot give mysticalagriculture:emerald_seeds` + `EXIT:1` - with every earlier phase green. This is the
  TDD red: the new phase failed for the missing feature, not for an unrelated leg.
- **Green:** run **50446256220** @ `cb975a9` (groundbox-2vcpu-ubuntu-2404), conclusion **success**: fmt/unit
  (15 passed)/clippy (0 warnings)/package-build/package-2/check/fits/native-build all `EXIT:0`;
  `package-manifest.txt` records `BUILD_CMP=identical` (both sha256 `1259ecfd…`), `SDK_PIN=7ec3f5b…`,
  `CHECK_EXIT=0`, `FITS_EXIT=0`. Exact parsed lines: `emerald_seeds on farmland ->
  mysticalagriculture:emerald_crop[age=0]`; `emerald growth PASS after 300 ticks: age 0->7`;
  `{"scenario":"emerald age=7","block":"minecraft:air","block_before":"mysticalagriculture:emerald_crop[age=7]","drops":{"mysticalagriculture:emerald_essence":1,"mysticalagriculture:emerald_seeds":1}}`
  with `emerald loot PASS: age 7 -> 1 emerald_essence + 1 emerald_seeds, 0 emerald items`;
  `{"scenario":"emerald age=0",...,"drops":{"mysticalagriculture:emerald_seeds":1}}` with
  `emerald young PASS: age 0 -> 0 emerald_essence + 1 emerald_seeds`; recipes `4 supremium essence +
  4 emeralds + 1 prosperity seed base -> emerald_seeds`, `4 supremium essence + 4 emerald blocks +
  1 prosperity seed base -> nothing (not emerald)`, `9 emerald essence -> 1 minecraft:emerald
  (essence conversion)` and `8 emerald essence (one cell short) -> nothing`; `recipe PASS: … 
  emerald_seeds (shaped, material #c:gems/emerald, tier-5 E supremium_essence), emerald essence -> 1
  emerald …`; final `PASS:` + `EXIT:0`. Inverted SELFTEST leg `EXIT:1` (the emerald assertion is the first
  inverted one): `(selftest, must fail) (selftest: must fail) asserting the emerald age-7 crop dropped no
  emerald_essence` then `FAIL: the emerald age-7 crop dropped 1 emerald_essence (selftest expects 0); observed drops:
  {"mysticalagriculture:emerald_essence":1,"mysticalagriculture:emerald_seeds":1}`. Screenshots: the run exported
  `e2e-shots-50446256220` (16 frames); all were read-open - see the `Visual:` line. Mirrored:
  `ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50446256220/`; accepted logs at
  `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/e2e-{default,selftest}-50446256220.log`.

*Package duty.* The hosted workflow built the package twice byte-identically (`BUILD_CMP=identical`, both sha256
`1259ecfd…`, SDK pin `7ec3f5b…`) and `gh-slice.sh mirror` deployed that verified artifact to the port root:
**0.2.23, 154,508 B, sha256 `1259ecfd27b96c3e356f7a580cccd3c9237e49f5af330e5d06708756a6c7ff28`** (inner
`horizon-mod.toml` and `Cargo.toml` both 0.2.23; hosted check/fits `EXIT:0`).

Coverage added: emerald crop block tested (planting on farmland[moisture=7], growth 0->7, ripe/young survival
breaks); emerald essence tested (ripe drop + the 9 -> 1 emerald conversion); emerald seeds tested (planting,
ripe/young drops, crafted with supremium essence through the declared `c:gems/emerald` tag); emerald seed recipe
tested (output + consumption + emerald-block control); the emerald-essence conversion tested (1 emerald +
one-cell-short control); infusion/reprocessor emerald seed recipes `blocked(custom recipe type)`; emerald loot
fallback table carried (native hook authoritative). Nineteen resource crops carried now.

Changelog 0.2.23 (for the publication): the second tier-5 crop - emerald - lands: emerald seeds plant
`mysticalagriculture:emerald_crop`, grow on farmland through the wheat template's ages and drop the jar's emerald
essence and seeds. Its seed recipe uses supremium essence (tier 5) with emeralds as the material (the
`c:gems/emerald` tag, declared by the package because 26.3 ships no `c` tags), and 9 emerald essence convert to 1
emerald.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 25 changed Rust glue only: emerald routing in support.rs + id constants and one pinning test in runtime.rs, no new runtime rule)

Visual: screenshots read-open 16 frame(s), sha256 7c2ba270f1fa13971398baddee94eca516e65762c63e09b06dc2d47d681d461d (emerald), 5a3699ed70c183a210050ca23f5f98da9c2f782df6095f14857cba55d1d36490 (diamond), eb834748c9fd8f1b61f2df2efa12d5f4b2819be9589a0eeadac0090ec23aa6b8 (lapis), 375aa2a779b61937dd4852f615a8902c86975cee3b51ebf5cb9d197277a02298 (gold), 552acd47af6a68bdc427a42cf6675853a67e1141d77a469728616bfcd3edcbcf (amethyst), cfadc6d6f68e5ef9db6e0e06eac2340e7fab8efe7f92884a94747850a27d85fd (coal), ed42a3441c87464b9f95a09060f9048058b0f4fd3eac1927a652db10917f180f (copper), 80a3a155a27a6f1c5fab09af7ccb77cd6e3a10e1fdc170e2a5dc594e556ac2e4 (deepslate), d734065ac547e134a02ecae78aef1397a2546e1a43d45f6635157c778fb7215f (glowstone), e94e6eca69e95770eacc32e9c9fc4392a2669de5a6ed8e6dd486f5d4d4e2194e (ice), 1667ff8bc48ca1800d57bb677541eda28bd4b1c2cb181feb3f5db32360b65164 (iron), 08d7db07aaa927a4feef3d6acd4817fe718af7d3f2eedd34ede5955ced57aba8 (nether-quartz), 54c37ce739c1ace50035a7dac76dac66e2a8f8999f1f4a2e11ca2b10d8a2fc66 (obsidian), 132e344850294c7b1fee27bc2f9a7da428891866c5eca78019a4cab312c7efaa (redstone), 8ed8ccf4ba8fc74125eb4e25864e7c5063e72cecc7661660a6531b273bdd1b48 (sculk), b532e1b7239661f627942bc0134731d22d334005da73afeb8720273982b65ddb (wood), verdict recorded (each frame is a first-person End-arena view: the farmland plot, one mature Mystical Agriculture crop standing at age 7 with its own flower geometry over a green stem, the HUD, the Ender Dragon boss bar and the harness command feedback - consistent with the parsed `<crop>[age=7]` lines and the drop assertions. The species are told apart by flower colour: emerald green, diamond cyan-teal, lapis blue, gold golden-yellow, amethyst light purple (its frame is veiled by magenta missing-texture particles - a renderer artifact; the crop geometry is intact), coal black, copper salmon (its flower sits partly outside the frame), deepslate dark grey, glowstone yellow-brown, ice pale blue, iron pale grey, nether quartz white, obsidian dark purple, redstone dark red, sculk dark blue-green, wood brown-gold. The emerald frame was captured by the selftest leg, which overwrites the default leg's file of the same name; both legs assert the same crop. The frames corroborate the parsed assertions, which remain primary), PNGs deleted

CI: backend=groundbox (ROUTE_DECISION backend=groundbox kind=full override=--backend run=50446256220); first tried github -> failed: queue-stalled run 50438254213 (34m queued) and run 50443462259 failed in the e2e job at the hardcoded campaign path; sengi unavailable (credits exhausted), circle token invalid; fallback groundbox

## Next slice

- **Family:** the next tier-5 resource crop in `ModCrops` order - `netherite_crop`/`netherite_essence`/`netherite_seeds` (`ModCrops.java:78` `NETHERITE`, tier FIVE, `LazyIngredient.item("minecraft:netherite_ingot")` - an ITEM, not a tag, so no new `c:` tag is needed); the seed recipe's E is `supremium_essence` (carried).
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (nineteen crops carried after slice 25.)
- **Tier fit:** content/machines; `harvest_resource` covers the drop formula and tier-5 essence/farmland are carried, so only the crop assets, its seed recipe, its essence conversion and the netherite-ingot material are new; the gate must re-derive the material (item vs tag) and the conversion from the jar before carrying.
- **In-game assertion:** plant `netherite_seeds` on `minecraft:farmland[moisture=7]` inside the watered plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain `mysticalagriculture:netherite_essence` >= 1 and `netherite_seeds` >= 1 (and 0 netherite items); craft the seed recipe (4 supremium essence + 4 `minecraft:netherite_ingot` + 1 prosperity seed base) with consumption asserted and a netherite-block control empty; the netherite-essence conversion read from the jar's `recipe/essence/minecraft/netherite_ingot.json` (the 8-essence ring -> 1 netherite ingot, and its short-ring control); `SELFTEST=1` expects 0 netherite essence and must fail EXIT:1 naming the observed drops.

## Slice 26 - tier-5 netherite crop/essence/seeds (0.2.24)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/gate-netheritecrop.log`).*
Scoped goal quoted from the notes tail `## Next slice` (the dispatch and the brief
`var/migration/brief-slice-mysticalagriculture-topup.md` name the same family): "`netherite_crop`/
`netherite_essence`/`netherite_seeds` (`ModCrops.java:78` `NETHERITE`, tier FIVE,
`LazyIngredient.item("minecraft:netherite_ingot")` - an ITEM, so no new `c:` tag)". Licence MIT rank 0
(`licence-gate` exit 0: "mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate`
exit 0 ("OURS on main (status=ported): publish an Update, never an Add"). Registry `main` head at the
gate: **0.2.21** (the lapis record) and **#2959 open** ("Update mysticalagriculture 0.2.23",
`submit/mysticalagriculture-0.2.22`) carrying 0.2.22/0.2.23 -> **0.2.24 verified unused** before the
bump. Delivered package at the gate: 0.2.23, 154,508 B, sha256
`1259ecfd27b96c3e356f7a580cccd3c9237e49f5af330e5d06708756a6c7ff28`; manifest already named the live
pin `7ec3f5b46c…`/`e59da909…` -> **no recut**. No other live session owned the port (the running job
list's only mysticalagriculture entry was this slice).

*Jar re-derivation (do-not-invent rule).* The upstream clone (`ports/_shared/upstream/mysticalagriculture`,
branch `1.21`, commit `ce1a5aba2e8484917194ba51bfa44031c87c8867`) and the ATM10 jar were read fresh:
`ModCrops.java:78` `NETHERITE = new Crop(MysticalAgriculture.resource("netherite"), CropTier.FIVE,
CropType.RESOURCE, LazyIngredient.item("minecraft:netherite_ingot"))` - the material is an **ITEM**,
not a tag, so no `c:` tag is declared; `CropRegistry.java:126` gives it the default `MysticalCropBlock`
(generic formula); `ModCorePlugin.java:45` pins `CropTier.FIVE` to **`supremium_essence`** (and
supremium farmland), and `CropComponentIngredient:70` resolves the seed recipe's ESSENCE component to
it; SEED -> `prosperity_seed_base` (:71); MATERIAL -> the item. Jar files present: `blockstates/
netherite_crop.json` (732 B), `models/block/netherite_crop.json` (155 B), `models/item/{netherite_essence,
netherite_seeds}.json` (130/126 B), `textures/block/flower/netherite_flower.png` (343 B), `textures/item/
essence/netherite_essence.png` (235 B), `textures/item/seeds/netherite_seeds.png` (201 B),
`recipe/seed/crafting/netherite.json` (MEM/ESE/MEM) and `recipe/essence/minecraft/netherite_ingot.json`
(the **eight-essence ring** `EEE/E E/EEE` -> 1 `minecraft:netherite_ingot`, unlike diamond/emerald's
full 3x3). The jar ships **no** `netherite_crop` loot table -> the plain-farmland fallback is generated
(the native hook is authoritative). Still blocked: `blocked(custom recipe type
mysticalagriculture:infusion)` and `…:reprocessor` for the two netherite seed recipes (machines not
ported); cruxes unchanged (no base-mod caller, `Crop.java:511`). No upstream defect found in this
family: the tier-5 essence resolution, the generic drop formula and the 8 -> 1 conversion are
internally consistent.

*Subset carried:* `netherite_crop` block, `netherite_seeds`/`netherite_essence` items, the flower/stem
assets, the seed recipe (material the ITEM `minecraft:netherite_ingot`, E `supremium_essence`), the
netherite-essence eight-essence ring conversion and the plain-farmland fallback loot table, all
generated by `tools/carry_content.py` (red: `--check` exit 1, 16 pending, `carry-netherite-red.log`;
green: 406 files, 0 pending, `carry-netherite-green.log`; `tools/data_shape.py --data data` 88/88,
`data_shape-netherite.log`). Rust changed (glue only): `runtime` gained the three id constants
(`NETHERITE_CROP`/`_ESSENCE`/`_SEEDS`) and `support.rs` routes `netherite_crop` through the generic
`harvest_resource` formula (shared with the other nineteen resource crops) and attaches the bone-meal
Part to it. **No new runtime rule**: the formula and its 15 tests were already there (`unit.log`:
`15 passed; 0 failed`); the family's red proof is the in-game phase below, the same shape slice 25
recorded.

*Hosted proof (Tier G primary; red then green).*
- **Red (harness first, before any product change):** the push-triggered run **50450773220** on
  `test/github-actions-mysticalagriculture` @ `6a5c75b` (ubuntu-24.04), conclusion **failure**: the
  ladder was green and the e2e failed exactly at the new phase -
  `FAIL: cannot give mysticalagriculture:netherite_seeds` + `EXIT:1` - with every earlier phase green.
  This is the TDD red: the new phase failed for the missing feature, not an unrelated leg.
- **Green:** run **50453842102** @ `152e665` on groundbox-2vcpu-ubuntu-2404
  (`ROUTE_DECISION backend=groundbox kind=full`), conclusion **success**: fmt/unit (15 passed)/clippy
  (0 warnings)/package-build/package-2/check/fits/native-build all `EXIT:0`;
  `package-manifest.txt` records `BUILD_CMP=identical` (both sha256 `a6cc4a3b…`), `SDK_PIN=7ec3f5b…`,
  `CHECK_EXIT=0`, `FITS_EXIT=0`. Exact parsed lines: `netherite_seeds on farmland ->
  mysticalagriculture:netherite_crop[age=0]`; `netherite growth PASS after 380 ticks: age 0->7`;
  `{"scenario":"netherite age=7","block":"minecraft:air","block_before":"mysticalagriculture:netherite_crop[age=7]","drops":{"mysticalagriculture:netherite_essence":1,"mysticalagriculture:netherite_seeds":1}}`
  with `netherite loot PASS: age 7 -> 1 netherite_essence + 1 netherite_seeds, 0 netherite items`;
  `{"scenario":"netherite age=0",...}` with `netherite young PASS: age 0 -> 0 netherite_essence + 1
  netherite_seeds`; recipes `4 supremium essence + 4 netherite ingots + 1 prosperity seed base ->
  netherite_seeds`, `4 supremium essence + 4 netherite blocks + 1 prosperity seed base -> nothing (not
  netherite)`, `8 netherite essence -> 1 minecraft:netherite_ingot (essence conversion)` and `7
  netherite essence (one cell short) -> nothing`; `recipe PASS: … netherite_seeds (shaped, material
  minecraft:netherite_ingot, tier-5 E supremium_essence), netherite essence -> 1 netherite ingot …`;
  final `PASS:` + `EXIT:0`. Inverted SELFTEST leg `EXIT:1` (the netherite assertion is the first
  inverted one): `(selftest, must fail) (selftest: must fail) asserting the netherite age-7 crop dropped
  no netherite_essence` then `FAIL: the netherite age-7 crop dropped 1 netherite_essence (selftest
  expects 0); observed drops:
  {"mysticalagriculture:netherite_essence":1,"mysticalagriculture:netherite_seeds":1}`. Screenshots:
  the run exported `e2e-shots-50453842102` (17 frames); all were read-open - see the `Visual:` line.
  Mirrored: `ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50453842102/`;
  accepted logs also at
  `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/e2e-{default,selftest}-50453842102.log`.

*Package duty.* The hosted workflow built the package twice byte-identically (`BUILD_CMP=identical`,
both sha256 `a6cc4a3b…`, SDK pin `7ec3f5b…`) and `gh-slice.sh mirror` deployed that verified artifact to
the port root: **0.2.24, 159,936 B, sha256
`a6cc4a3bac505eec0e279ca1f73c60845be46961efde8cde5e2009e7e3759ee2`** (inner `horizon-mod.toml` and
`Cargo.toml` both 0.2.24; hosted check/fits `EXIT:0`). The branch README was synced by a docs commit
(`152e665`) before the dispatch, so the delivered package and the tree agree.

Coverage added: netherite crop block tested (planting on farmland[moisture=7], growth 0->7, ripe/young
survival breaks); netherite essence tested (ripe drop + the eight-essence ring -> 1 netherite ingot);
netherite seeds tested (planting, ripe/young drops, crafted with supremium essence through the item
material); netherite seed recipe tested (output + consumption + netherite-block control); the
netherite-essence conversion tested (1 ingot + one-cell-short control); infusion/reprocessor netherite
seed recipes `blocked(custom recipe type)`; netherite loot fallback table carried (native hook
authoritative). Twenty resource crops carried now.

Changelog 0.2.24 (for the publication): the third tier-5 crop - netherite - lands: netherite seeds
plant `mysticalagriculture:netherite_crop`, grow on farmland through the wheat template's ages and drop
the jar's netherite essence and seeds. Its seed recipe uses supremium essence (tier 5) with netherite
ingots as the material (a plain item, so no `c:` tag is declared), and 8 netherite essence convert to 1
netherite ingot.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 26 changed Rust glue only: netherite routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 17 frame(s), sha256 e3f438ce74b5f2a721cd219b0c064f197e7ba29a9a00d75704aeb626215aa801 (netherite), 404110c3328e5b36a6a833c310322478afc5a417fc0fc88af6da0df41e5b70cd (amethyst), bfc8cd5514b8f79bce47d3f200a5a7b2c20f8777cf3a34898a17cdbc0f79de52 (coal), b72409f106a58b14f64a95ced20f201a8425be4f0a31d89ed6c7689e50891467 (copper), d6fc4fd9acb17022a04a04ac551f8511266419ae9b897425082082dc47e62750 (deepslate), 3332daf08b4a0098018c7d3bd84febd6f0905ac3d5f12fb114baa8765c6f337c (diamond), 7864f9d7a982d575632b57fc8cb8721457e7341151aba5c345d7071623796a42 (emerald), 47d954c3eb9b22e8d42bfe86bba1a8347617139711c4109ffdf8b548c71062d9 (glowstone), f06135a6b2a777bfc975256b26cf76be811adc1e624058b92ccdba985bc4a08b (gold), c499858cf6328eb5ab51bee796a29e4d60e9d1371f600d95b75ac218fc68c6d0 (ice), 3b4918e5efb9bfe55219d39af79da5d9f8b138c463457b26ccef25058c27735f (iron), f7419e39d573e0c848b05e9ae01b8e31009ec60882a34a380a263f7118411793 (lapis), 3d8eea0678d02bf9351c5b1667a4ec3e8d58d33c13fdc6bf79a83c65ed273a58 (nether-quartz), 87728122b2bf2d18fa7ea55fc474573dc269892e085c855cb4e8eddcb212b286 (obsidian), e3459cf50f9eb05c62815d542061233dcdc8757131505917a44f35fb7d6abfb0 (redstone), f3692752997efd46fc7dc81ab96bb967095147e9a9a9dabce16a0890aa2e9d76 (sculk), 95dba282421db44034f05a7e556001819b096a9f869513fe77382aaff97a9610 (wood), verdict recorded (each frame is a first-person End-arena view: the farmland plot, one mature Mystical Agriculture crop at age 7 with its own flower geometry over a green stem, the HUD, the Ender Dragon boss bar and harness command feedback - consistent with the parsed `<crop>[age=7]` lines and the drop assertions. Species by flower colour: netherite (the newest crop; its flower head reads dark against the stem in this frame), amethyst light purple, coal black, copper salmon, deepslate dark grey, diamond cyan-teal, emerald green, glowstone yellow-brown, gold golden-yellow, ice pale blue, iron pale grey, lapis blue, nether quartz white, obsidian dark purple, redstone dark red, sculk dark blue-green, wood brown-gold. Frames corroborate the parsed assertions, which remain primary), PNGs deleted

CI: backend=groundbox (ROUTE_DECISION backend=groundbox kind=full run=50453842102 runner_label=groundbox-2vcpu-ubuntu-2404); first tried github -> failed: dispatch admission refused, circuit-open queue-stalled (run 50447946210, cooldown); fallback groundbox (the red run 50450773220 ran on the push-triggered github-hosted twin)

## Next slice

- **Family:** the next RESOURCE crop in `ModCrops` order - `rubber_crop`/`rubber_essence`/`rubber_seeds` (`ModCrops.java` COMMON section `RUBBER`, tier TWO, `LazyIngredient.tag("c:rubber")`); the tier-5 resource set is now complete (diamond, emerald, netherite) and the entry between netherite and rubber is `WITHER_SKELETON`, a MOB crop that needs the unported soul-jar machinery. Same generic `MysticalCropBlock` shape; its seed recipe's E is `prudentium_essence` (tier TWO, carried).
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet, updated by slice 26; twenty resource crops carried.)
- **Tier fit:** content/machines; `harvest_resource` already covers the drop formula and tier-2 essence/farmland are carried, so only the crop assets, its seed recipe, its essence conversion and a `c:rubber` tag declaration are new - but 26.3 ships no `c` tags and has no vanilla rubber item, so **the gate must first find a member for `c:rubber`** in the jar/pack; if none exists, record `blocked(c:rubber has no member)` honestly instead of inventing one.
- **In-game assertion:** plant `rubber_seeds` on `minecraft:farmland[moisture=7]` inside the watered plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain `mysticalagriculture:rubber_essence` >= 1 and `rubber_seeds` >= 1 (and 0 rubber items); craft the seed recipe (4 prudentium essence + 4 of the declared `#c:rubber` member + 1 prosperity seed base) with consumption asserted and a wrong-material control empty; the rubber-essence conversion read from the jar's `recipe/essence/minecraft/<material>.json` with its short-ring control; `SELFTEST=1` expects 0 rubber essence and must fail EXIT:1 naming the observed drops.

## Slice 27 - rubber crop gate: blocked(c:rubber has no member), no version change

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/gate-rubbercrop.log`).*
Scoped goal quoted from the notes tail `## Next slice` (the brief
`var/migration/brief-slice-mysticalagriculture-topup.md` names the same family): "the next RESOURCE
crop in `ModCrops` order - `rubber_crop`/`rubber_essence`/`rubber_seeds` (`ModCrops.java` COMMON
`RUBBER`, tier TWO, `LazyIngredient.tag("c:rubber")`)". Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0 ("OURS on main
(status=ported): publish an Update, never an Add"). Manifest already names the live pin
`7ec3f5b46c…`/`e59da909…` -> **no recut**; delivered package at the gate: 0.2.24, 159,936 B, sha256
`a6cc4a3bac505eec0e279ca1f73c60845be46961efde8cde5e2009e7e3759ee2`. Merge state re-checked with
`gh`: registry `main` entry head **0.2.21** (`b82967c8…37f1`), PR **#2959** ("Update
mysticalagriculture 0.2.24", `submit/mysticalagriculture-0.2.22`) **OPEN**, `mergedAt` **null** -
0.2.25 would be unused, but no bump is made (below). No other live session owned the port.

*Jar re-derivation (do-not-invent rule).* `ModCrops.java:82` `RUBBER = new Crop(MysticalAgriculture.resource("rubber"), CropTier.TWO, CropType.RESOURCE, LazyIngredient.tag("c:rubber"))`
- a **TAG** and tier **TWO**; the default `MysticalCropBlock` (generic formula; `harvest_resource`
already covers it); `ModCorePlugin` pins `CropTier.TWO` to `prudentium_essence`. Jar files present
(11 rubber entries; per-file inventory in the gate log): blockstate, mature block model,
essence/seeds item models, flower/essence/seeds textures, `recipe/seed/crafting/rubber.json`
(MEM/ESE/MEM, keys are `crop_component` essence/material/seed), `recipe/seed/infusion|reprocessor/
rubber.json` (blocked: machines not ported) and `recipe/essence/common/rubber.json` - a
`cucumber:shaped_tag` whose result is the **tag** `c:rubbers`, count 8, from 3 `rubber_essence` in
the top row.

*The gate question: a member for `c:rubber`.* The jar ships **no** `c:rubber` (nor `c:rubbers`) tag
file, and the mod registers no rubber item of its own (only `rubber_essence`/`rubber_seeds`): the
material is expected from another mod in the pack. This port's game loads only this package (a
native `.hmod` is compiled in by the launcher; `tools/e2e.sh` has no `--dev-mod` path for it), and
neither the prepared 26.3 resources nor `26.3.zip` contain an item named rubber, so the tag would
be empty in every in-game assertion. Declaring a member anyway (a pack item that is not installed,
or an unrelated vanilla item) would be inventing one, and the seed recipe would be uncraftable
where it is tested. Verdict: **`blocked(c:rubber has no member)`**. The crop family is not
carried: rubber seeds have no other acquisition path (the jar's crafting recipe is itself disabled
by its `tag_empty` condition without a member, and the infusion/reprocessor machines are not
ported), so a carried crop would be unobtainable dead content. No version bump; **0.2.24 stays
delivered** (the 0.2.24 bytes above). A member from the pack can be reconsidered when the pack's
provider is carried by this package or the e2e can install it.

Coverage: rubber crop block/seeds/essence `blocked(c:rubber has no member)`; the rubber seed recipe
and the `c:rubbers` essence conversion `blocked(c:rubber has no member)`; the infusion/reprocessor
rubber seed recipes `blocked(custom recipe type)` (machines not ported, unchanged).

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (loaded; this slice changed no Rust and no product bytes)

Visual: headless (no in-game leg was run: the gate is blocked before any e2e dispatch, so no frame exists to read), no frames, no visual claim

CI: backend=none (no CI dispatch: gate-only blocked result, no product change, no hosted run was made; the delivered 0.2.24 package is unchanged)

## Slice 28 - tier-3 prismarine crop/essence/seeds (0.2.25)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/gate-prismarinecrop.log`).*
Scoped goal quoted from the brief `var/migration/brief-slice-mysticalagriculture-topup.md`
(rewritten 2026-12-18; the notes tail at the gate was slice 27's rubber gate, which recorded
`blocked(c:rubber has no member)` and named no successor): "the next resource crop whose
prerequisites this package already carries - `prismarine_crop`/`prismarine_essence`/
`prismarine_seeds` (`ModCrops` `PRISMARINE`, tier THREE, material
`mysticalagriculture:prismarine_agglomeratio`, E `tertium_essence` already carried)". Licence
MIT rank 0 (`licence-gate` exit 0: "mysticalagriculture: MIT  status=ported -> dispatchable");
`dispatch-gate` exit 0 ("OURS on main (status=ported): publish an Update, never an Add").
Manifest already names the live pin `7ec3f5b46c…`/`e59da909…` -> **no recut**; delivered package
at the gate: 0.2.24, 159,936 B, sha256 `a6cc4a3bac505eec0e279ca1f73c60845be46961efde8cde5e2009e7e3759ee2`.
Merge state re-checked with `gh`: registry `main` entry head **0.2.21** (`b82967c8…37f1`), PR
**#2959** ("Update mysticalagriculture 0.2.24", `submit/mysticalagriculture-0.2.22`) **OPEN**,
`mergedAt` **null** -> **0.2.25 verified unused** before the bump. Author repo
`AdLf0208/mystical_agriculture` (PUBLIC, default `main`); test branch
`test/github-actions-mysticalagriculture` resolved at `152e665` (the 0.2.24 netherite bytes).
No other live session owned the port.

*Jar re-derivation (do-not-invent rule).* The upstream clone
(`ports/_shared/upstream/mysticalagriculture`, branch `1.21`, commit
`ce1a5aba2e8484917194ba51bfa44031c87c8867`) was read fresh: `ModCrops.java:58` `PRISMARINE = new
Crop(MysticalAgriculture.resource("prismarine"), CropTier.THREE, CropType.RESOURCE,
LazyIngredient.item("mysticalagriculture:prismarine_agglomeratio"))` - the material is the
mod's **OWN item**, and the crop is **tier THREE**; `CropRegistry.java:120-127` gives it the
default `MysticalCropBlock` (generic formula, like the other resource crops);
`CropComponentIngredient.java:67-72` resolves the seed recipe's components (ESSENCE -> the
tier's essence, and `ModCorePlugin.java:43` pins `CropTier.THREE` to **`tertium_essence`**;
SEED -> `prosperity_seed_base`; MATERIAL -> the agglomeratio item), and `ModItems.java:114`
registers `prismarine_agglomeratio` as a plain item. Jar files present: `prismarine_crop`
blockstate (733 B) + block model (156 B), the essence/seeds/agglomeratio item models, the
prismarine flower/essence/seeds/agglomeratio textures, `recipe/seed/crafting/prismarine.json`
(MEM/ESE/MEM), `recipe/prismarine_agglomeratio.json` (**2 prismarine crystals + 2 prismarine
shards, the 2x2 CS/SC** - both vanilla items, so the gate's first question is answered:
**not blocked**), and the two essence conversions `essence/minecraft/prismarine_crystals.json`
(a diagonal of 3 -> 8 crystals) and `prismarine_shard.json` (the top row of 3 -> 8 shards).
The jar ships **no** `prismarine_crop` loot table -> the plain-farmland fallback is generated
(the native hook is authoritative). Still blocked: `blocked(custom recipe type
mysticalagriculture:infusion)` and `…:reprocessor` for the two prismarine seed recipes
(machines not ported); cruxes unchanged (no base-mod caller, `Crop.java:511`). No upstream
defect found in this family: the tier-3 essence resolution, the generic drop formula and both
conversions are internally consistent.

*Subset carried:* `prismarine_crop` block, `prismarine_seeds`/`prismarine_essence`/
`prismarine_agglomeratio` items, the flower/stem assets, the agglomeratio craft, the seed
recipe (material the mod's own `mysticalagriculture:prismarine_agglomeratio`, E
`tertium_essence`) and the two essence conversions, all generated by `tools/carry_content.py`
(red: `--check` exit 1, 22 pending, `carry-prismarine-red.log`; green: 427 files, 0 pending,
jar sha1 `4a774506…`, `carry-prismarine-green.log`; `tools/data_shape.py --data data` 93/93).
Rust changed (glue only): `runtime` gained the three id constants (`PRISMARINE_CROP`/
`_ESSENCE`/`_SEEDS`) and `support.rs` routes `prismarine_crop` through the generic
`harvest_resource` formula (shared with the other twenty resource crops) and attaches the
bone-meal Part to it. No new rule: the formula and its 15 runtime tests were already there
(hosted `unit.log`: `15 passed; 0 failed`).

*Hosted proof (Tier G primary; red then green).*
- **Red (harness first, before any product change):** run **50461183033** @ `64eb9ef`
  (push-triggered, ubuntu-24.04), conclusion **failure**: the ladder was green (`unit.log` 15
  passed; fmt/clippy/package-build/package-2/check/fits/native-build all `EXIT:0`) and the e2e
  failed exactly at the new phase - `FAIL: cannot give mysticalagriculture:prismarine_seeds` +
  `EXIT:1` - with every earlier phase green (`wheat control PASS` last). This is the TDD red:
  the new phase failed for the missing feature, not an unrelated leg.
- **Green:** run **50462924249** @ `8c48698`, conclusion **success**: fmt/unit (15 passed)/
  clippy/package-build/package-2/check/fits/native-build all `EXIT:0`; `package-manifest.txt`
  records `BUILD_CMP=identical` (both sha256 `c18cc3c1…`), `SDK_PIN=7ec3f5b…`, `CHECK_EXIT=0`,
  `FITS_EXIT=0`. Exact parsed lines: `prismarine_seeds on farmland ->
  mysticalagriculture:prismarine_crop[age=0]`; `prismarine growth PASS after 400 ticks: age
  0->7`; `{"scenario":"prismarine age=7","block":"minecraft:air","block_before":"mysticalagriculture:prismarine_crop[age=7]","drops":{"mysticalagriculture:prismarine_essence":1,"mysticalagriculture:prismarine_seeds":1}}`
  with `prismarine loot PASS: age 7 -> 1 prismarine_essence + 1 prismarine_seeds, 0
  prismarine shards`; `{"scenario":"prismarine age=0",...,"drops":{"mysticalagriculture:prismarine_seeds":1}}`
  with `prismarine young PASS: age 0 -> 0 prismarine_essence + 1 prismarine_seeds`; recipes
  `2 prismarine crystals + 2 prismarine shards -> prismarine_agglomeratio`,
  `2 prismarine crystals + 2 prismarine blocks -> nothing (not the shard)`,
  `4 tertium essence + 4 prismarine_agglomeratio + 1 prosperity seed base ->
  prismarine_seeds`, `4 tertium essence + 4 prismarine shards + 1 prosperity seed base ->
  nothing (not the agglomeratio)`, `3 prismarine essence (diagonal) -> 8
  minecraft:prismarine_crystals (essence conversion)`, `2 prismarine essence (short diagonal)
  -> nothing`, `3 prismarine essence (top row) -> 8 minecraft:prismarine_shard (essence
  conversion)` and `2 prismarine essence (short row) -> nothing`; `recipe PASS: …
  prismarine_agglomeratio (2 crystals + 2 shards), prismarine_seeds (shaped, material
  mysticalagriculture:prismarine_agglomeratio, tier-3 E tertium_essence), prismarine essence
  -> 8 prismarine crystals / 8 prismarine shards …`; final `PASS:` + `EXIT:0`. Every earlier
  leg green in the same run. Inverted SELFTEST leg `EXIT:1` (the prismarine assertion is the
  first inverted one): `(selftest, must fail) (selftest: must fail) asserting the prismarine
  age-7 crop dropped no prismarine_essence` then `FAIL: the prismarine age-7 crop dropped 1
  prismarine_essence (selftest expects 0); observed drops:
  {"mysticalagriculture:prismarine_essence":1,"mysticalagriculture:prismarine_seeds":1}`.
  Screenshots: the run exported `e2e-shots-50462924249` (18 frames); all were read-open - see
  the `Visual:` line. Mirrored:
  `ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50462924249/`.

*Package duty.* The hosted workflow built the package twice byte-identically
(`BUILD_CMP=identical`, both sha256 `c18cc3c1…`, SDK pin `7ec3f5b…`) and `gh-slice.sh mirror`
deployed that verified artifact to the port root: **0.2.25, 167,289 B, sha256
`c18cc3c19be04d5f8969019646bd91768f6e7a23fed30037468e8f588c8cb842`** (inner `horizon-mod.toml`
and `Cargo.toml` both 0.2.25; hosted check/fits `EXIT:0`). The port README was synced to the
branch as a docs commit (`8c48698`) before the run (the 2026-12-17 owner ruling: push README,
never rebuild on the host), so `verify-sdk-package.py` reads a package that matches the tree.
Side note: the red run's own package artifact (159,640 B, sha256 `c2eab982…`) was also deployed
by `mirror` over the gate's 0.2.24 deliverable (it differs from it only in the branch README);
the green 0.2.25 deployment above superseded it. One intermediate run (`50462892867` on
`ab6e3db`) was cancelled by the workflow's concurrency group when the README docs commit was
pushed; it is not counted.

Coverage added: prismarine crop block tested (planting on farmland[moisture=7], growth 0->7,
ripe/young survival breaks); prismarine essence tested (ripe drop + the two conversions);
prismarine seeds tested (planting, ripe/young drops, crafted with tertium essence); prismarine
agglomeratio item tested (crafted from vanilla crystals + shards, consumed); prismarine seed
recipe tested (output + consumption + prismarine-shard control); both prismarine-essence
conversions tested (8 crystals / 8 shards + short-pattern controls);
infusion/reprocessor prismarine seed recipes `blocked(custom recipe type)`; prismarine loot
fallback table carried (native hook authoritative).

Changelog 0.2.25 (for the publication): the eighth tier-3 crop - prismarine - lands: prismarine
seeds plant `mysticalagriculture:prismarine_crop`, grow on farmland through the wheat
template's ages and drop the jar's prismarine essence and seeds. Its material is the mod's own
prismarine agglomeratio (2 prismarine crystals + 2 prismarine shards), its seed recipe uses
tertium essence (tier 3), and prismarine essence converts to 8 prismarine crystals (diagonal)
or 8 prismarine shards (top row).

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,verification-before-completion; BeautifulRust/rust-best-practices (slice 28 changed Rust glue only: prismarine routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 18 frame(s), sha256 54bf07529676ec9acfa88650a93e2964e17bd4ad9a7d90f0cc9a9df1281ed2f8 (prismarine), 5c3c88eb5e6c0a9545f7f7931c213466f94abe45daba6d641fe0e77737c5351b (netherite), 6df3791a84a3a573e554c760e297623081fe14dca26b50cca3b996831e7468cf (emerald), 029af669252b8dfa4545b3a51fb0e0b2f6566137745f7888075bfb879b021619 (diamond), f6a374d328f5dd4c127fd9b9b0b4438becf98576e475c739f7815814fa972210 (lapis), 1f5c24e1707e356d98912f4ac68520f5263cdd94aa345c35ca136989f1210b85 (gold), 712407c32878b2ba25139d0925cceab155adbcc4859fd07a2d37cc881c27aa75 (sculk), 35f68103ec1f3d6eaf90c64c4253a71e69a8a6b69ed52bab6efd5706ea64962e (redstone), f2e082545e0fae843c120a4e93010bf43fa65af3d606dc04147fdb6468a9873b (glowstone), f948780f6f19e80358c8d1c94c54798791fa24adcd688c39f29352ada62d99b4 (nether-quartz), 5d6d290a2a5b879f2ac9fdc89f0a2c9cf72c12efb17642540c178156578823aa (obsidian), 605b746e834c48b1667671b25dafc6b878a55635b9e9b7b89fc3103860ea2c8c (iron), 558d9948a48903291e4d90e5a88d6590eb51de6fb38613c9fa718392282c99ca (copper), 5ddabc49fbfbd5e41baa612e2b5bb5f1d0529a788a4e67141b6c1761c17168ae (amethyst), 3d110bf79f689f1b7d14b43e49c97233785c73784d7194dd9cb0ae466cfd400d (coal), 1be7963d2e9a168cf758741012275c99e07fc8c42e4c303c0a67bffb09ff960f (deepslate), a34cd5c052064cf8355176ba46bddd3439019364cb78dfacdf3ccc11f02cacf4 (ice), 979cac3b37662972ac100bbb9dd67d76297a18898d42f54eacedc367d06a6a85 (wood), verdict recorded (each frame was read-open: a first-person End-arena view with the hydrated farmland plot, one mature Mystical Agriculture crop standing at age 7 with its own flower geometry over a green stem, the HUD and the Ender Dragon boss bar - consistent with the parsed `<crop>[age=7]` lines and the drop assertions. Species by flower colour: prismarine pale teal-green, netherite dark, emerald green, diamond cyan-teal, lapis blue, gold golden-yellow, sculk dark blue-green, redstone dark red, glowstone yellow-brown, nether quartz white, obsidian dark purple, iron pale grey, copper salmon, amethyst light purple, coal black, deepslate dark grey, ice pale blue, wood brown-gold. The species is not distinguishable from the frame alone, so the frames corroborate and the parsed assertions remain primary. The red "Could not set the block" chat lines are the harness's plot-refill attempts against occupied cells, not an assertion failure), PNGs deleted

CI: backend=github (push-triggered run=50462924249 on ubuntu-24.04; a push trigger has no ROUTE_DECISION line - the watcher status records backend=github); single backend: no other backend tried

## Slice 29 - tier-2 nature crop/essence/seeds (0.2.26)

*Gate (evidence: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/`).*
Scoped goal quoted from the brief `var/migration/brief-slice-mysticalagriculture-topup.md`
(rewritten 2026-12-18): "the tier-2 `nature` crop - `nature_crop`/`nature_essence`/`nature_seeds`
(`ModCrops.java:35` `NATURE`, tier TWO, material `mysticalagriculture:nature_agglomeratio`)". Licence
MIT rank 0 (`licence-gate` exit 0: "mysticalagriculture: MIT  status=ported -> dispatchable");
`dispatch-gate` exit 0 ("OURS on main (status=ported): publish an Update, never an Add"). Manifest
already names the live pin `7ec3f5b46c…`/`e59da909…` -> **no recut**; delivered package at the gate:
0.2.25, 167,289 B, sha256 `c18cc3c19be04d5f8969019646bd91768f6e7a23fed30037468e8f588c8cb842`.
Merge state re-checked with `gh`: registry `main` entry head **0.2.21** (`b82967c8…37f1`), PR
**#2959** ("Update mysticalagriculture 0.2.25", `submit/mysticalagriculture-0.2.22`) **OPEN**,
`mergedAt` null -> **0.2.26 verified unused** on main and on the PR's branch before the bump. No
other live session owned the port (no `active-jobs` registry entry for it).

*Jar re-derivation (do-not-invent rule).* The upstream clone
(`ports/_shared/upstream/mysticalagriculture`, branch `1.21`, commit
`ce1a5aba2e8484917194ba51bfa44031c87c8867`) and the ATM10 jar were read fresh: `ModCrops.java:35`
`NATURE = new Crop(MysticalAgriculture.resource("nature"), CropTier.TWO, CropType.RESOURCE,
LazyIngredient.item("mysticalagriculture:nature_agglomeratio"))` - the material is the mod's **OWN
item**, and the crop is **tier TWO**; `CropRegistry` gives it the default `MysticalCropBlock`
(generic formula); `CropComponentIngredient` resolves the seed recipe's components (ESSENCE ->
the tier's essence, and `ModCorePlugin.java:42` pins `CropTier.TWO` to **`prudentium_essence`**;
SEED -> `prosperity_seed_base`; MATERIAL -> the agglomeratio item). Jar files present: nature
crop blockstate + mature block model, nature essence/seeds/agglomeratio item models, the flower/
essence/seeds/agglomeratio textures, `recipe/nature_agglomeratio.json` (the 2x2 `PO/CS` =
pumpkin, potato, cactus, sugar cane - all vanilla items), `recipe/seed/crafting/nature.json`
(`MEM/ESE/MEM`) and the nature-only essence conversions under `recipe/essence/minecraft/`
(apple, bamboo, beetroot, cactus, carrot, cocoa beans, lily pad, melon, potato, pumpkin, sugar
cane, vine, wheat, poisonous potato; each pattern and count read from the jar). The jar ships
**no** `nature_crop` loot table (its 68 loot tables were listed, none names it) -> the
plain-farmland fallback is generated (the native hook is authoritative). Blocked / not ported
parts of the same family: `blocked(custom recipe type mysticalagriculture:infusion)` and
`…:reprocessor` for the two nature seed recipes (machines not ported); the 13 cross-essence
conversions that combine nature with wood or dirt essence are `not ported` this slice (a cross-
family slice owns them); the 8 conversions whose other essence is not carried
(nether/water/end/menril) are `blocked(<essence> not ported)`; cruxes unchanged (no base-mod
caller, `Crop.java:511`). No upstream defect found in this family: the tier-2 essence
resolution, the generic drop formula and the agglomeratio craft are internally consistent.

*Port defect found at the gate (recorded, not fixed).* `runtime::Ground::secondary_chance`
grants the +0.1 effective-farmland bonus only on tier-1 ground, while upstream
`Crop.getSecondaryChance` (`api/crop/Crop.java:404-414`) adds it whenever the ground is the
*crop's own* tier farmland (`CropTier.isEffectiveFarmland`, `CropTier.java:133`). A tier>=2 crop
standing on its matching farmland therefore rolls 0.1 instead of 0.2 in this port. The in-game
drop assertions only require >=1 essence, so they are unaffected; the fix needs the crop's tier
in `harvest_resource` and its own unit-test red, so it is left as the next-row gap (below) rather
than folded into this family slice.

*Subset carried:* `nature_crop` block, `nature_seeds`/`nature_essence`/`nature_agglomeratio`
items, the flower/stem assets, the agglomeratio craft, the seed recipe (material the mod's own
`mysticalagriculture:nature_agglomeratio`, E `prudentium_essence`) and the 14 nature-only essence
conversions, all generated by `tools/carry_content.py` (the carry wrote 34 new files - the red
state - then `--check`: 460 files, 0 pending, jar sha1 `4a774506…`; `tools/data_shape.py --data
data` 110/110). Rust changed (glue only): `runtime` gained the three id constants
(`NATURE_CROP`/`_ESSENCE`/`_SEEDS`) and `support.rs` routes `nature_crop` through the generic
`harvest_resource` formula (shared with the other twenty-one resource crops) and attaches the
bone-meal Part to it. No new rule: the formula and its 15 runtime tests were already there
(hosted `unit.log`: `15 passed; 0 failed`).

*Hosted proof (Tier G primary; red then green).*
- **Red (harness first, before any product change):** the prepared branch's push-triggered run
  **50471114217** @ `9b2118d` (ubuntu-24.04), conclusion **failure**: the ladder was green
  (`unit.log` 15 passed) and the e2e failed exactly at the new phase -
  `FAIL: cannot give mysticalagriculture:nature_seeds` + `EXIT:1` - with every earlier phase
  green. This is the TDD red: the new phase failed for the missing feature, not an unrelated leg.
- **Green:** run **50476585184** @ `1a92da6` (push-triggered; the docs commit that synced
  README/VALIDATION onto the branch), conclusion **success**: fmt/unit (15 passed)/clippy/
  package-build/package-2/check/fits/native-build all `EXIT:0`; `package-manifest.txt` records
  `BUILD_CMP=identical` (both sha256 `62b7505b…`), `SDK_PIN=7ec3f5b…`, `CHECK_EXIT=0`,
  `FITS_EXIT=0`. Exact parsed lines: `nature_seeds on farmland ->
  mysticalagriculture:nature_crop[age=0]`; `nature growth PASS after 280 ticks: age 0->7`;
  `{"scenario":"nature age=7","block":"minecraft:air","block_before":"mysticalagriculture:nature_crop[age=7]","drops":{"mysticalagriculture:nature_essence":1,"mysticalagriculture:nature_seeds":1}}`
  with `nature loot PASS: age 7 -> 1 nature_essence + 1 nature_seeds, 0 agglomeratio`;
  `{"scenario":"nature age=0",...}` with `nature young PASS: age 0 -> 0 nature_essence + 1
  nature_seeds`; recipes `1 pumpkin + 1 potato + 1 cactus + 1 sugar cane -> nature_agglomeratio`,
  `4 prudentium essence + 4 nature_agglomeratio + 1 prosperity seed base -> nature_seeds`, and
  every carried nature conversion (apple 8, bamboo 12, beetroot 8, cactus 16, carrot 8, cocoa
  beans 8, lily pad 8, melon 16, potato 8, pumpkin 16, sugar cane 16, vine 12, wheat 8, poisonous
  potato 1) with their short-pattern controls empty; final `PASS:` + `EXIT:0`. Inverted SELFTEST
  leg `EXIT:1` (the nature assertion is the first inverted one): `(selftest, must fail)
  (selftest: must fail) asserting the nature age-7 crop dropped no nature_essence` then `FAIL:
  the nature age-7 crop dropped 1 nature_essence (selftest expects 0); observed drops:
  {"mysticalagriculture:nature_essence":1,"mysticalagriculture:nature_seeds":1}`.
- **First green attempt failed in the harness, not the family:** run **50473977078** @
  `5c3c851` had its nature legs green and failed only at a pre-existing tertium plain-break
  (`FAIL: plain tertium break 25 dropped 0 dirt`). Harness fix (tools are not packed):
  `break_plain_farmland` re-places and re-breaks up to five times when a plain break answers ok
  with no dirt drop.

*Package duty.* The hosted workflow built the package twice byte-identically
(`BUILD_CMP=identical`, both sha256 `62b7505b…`, SDK pin `7ec3f5b…`) and `gh-slice.sh mirror`
deployed that verified artifact to the port root: **0.2.26, 178,571 B, sha256
`62b7505bb709c0ef39237e5eaec6050f1867fdf0150a0ebbe1b2cd2ee5403781`** (469 entries; inner
`horizon-mod.toml` and `Cargo.toml` both 0.2.26; hosted check/fits `EXIT:0`). No README drift:
the README/VALIDATION docs commit `1a92da6` was pushed before the run, so
`verify-sdk-package.py` reads "package matches the tree - every packed file is the tree's
bytes" (1/1, 15 tests, clippy 0 warnings).

Coverage added: nature crop block tested (planting on farmland[moisture=7], growth 0->7,
ripe/young survival breaks); nature essence tested (ripe drop + the 14 conversions); nature
seeds tested (planting, ripe/young drops, crafted with prudentium essence); nature agglomeratio
item tested (crafted from vanilla pumpkin/potato/cactus/sugar cane, consumed); nature seed
recipe tested (output + consumption + prismarine-agglomeratio control); the 14 nature-only
conversions tested (each product + short-pattern controls); nature loot fallback table carried
(native hook authoritative); infusion/reprocessor nature seed recipes `blocked(custom recipe
type)`; the 13 cross-essence conversions `not ported` (cross-family slice); the 8 conversions
needing uncarried essences `blocked(<essence> not ported)`.

Changelog 0.2.26 (for the publication): the tier-2 nature crop lands: nature seeds plant
`mysticalagriculture:nature_crop`, grow on farmland through the wheat template's ages and drop
the jar's nature essence and seeds. Its material is the mod's own nature agglomeratio (pumpkin,
potato, cactus, sugar cane), its seed recipe uses prudentium essence (tier 2), and nature essence
converts into 14 vanilla plants and foods (apple, bamboo, beetroot, cactus, carrot, cocoa beans,
lily pad, melon, potato, pumpkin, sugar cane, vine, wheat, poisonous potato).

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 29 changed Rust glue only: nature routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 19 frame(s), sha256 aac22489e1beebfec3bab7b4d3b2cff03a91e5679cb55933ad0ac3be2c6b5817 (nature), 3e5fb112564f05c7df9ba156da372cda2c7da5efc6deed4e74fc246dccd09fd4 (amethyst), 424cf269122b636481b4afcaaf0d39877286d108c775c08e1e19887dc1c342d6 (coal), 07f4762aa25bea8e8f407c4e61b624ebb64afdd5a4d2fbcf48a35435ccc978f7 (copper), 07fdc610a05b8bd6184e5dea01ab50d467d2d2567649d938894de6adcb9c4274 (deepslate), 7fd5d6368ce243233a574f72606de30ba0cd8025a4ae54baa9ce17ae93466a9a (diamond), 2b0dd97e4948136ad3662f0178888aa0e02ec749c727aa623870d4c1c1af9c53 (emerald), 6235b5af032c20e1b6f3c493634d5b24af32c2326865cd18bafaba0ad9eeed7a (glowstone), 7f6665f444a2cf981fb2299ecd386b2dc241c5a7911596885a3765c32112f7ce (gold), 43add99cfaeccaf0c33f81689b43034438cdad42053b674607d251b7cb695283 (ice), 2f987bcfabc9cadf5be78559fd61e8164238a8fcebc25df2c62483cf48fe2724 (iron), 95eee0485dc3767ca9543eef54ee9d4110cc41130e47951123b9a41223440a18 (lapis), 1d0455bd97432812cfa04ea1fb005ca3e7038290c0d242972652a238d0ce0b59 (netherite), 88187b5ec2b4fd93363cb0d97ee9aeb0887e3a642f2f97cccf0158ebc65f1db8 (nether-quartz), 40ca1ca58e53f77e6c1bae6ba88fa1e43d7c62e1b099bf2a194d8593bdf43601 (obsidian), b667d4743d0bb133ecb0a5438b7f7eb41a5777b3ed724b155abd7101f721a235 (prismarine), c3e80c26f0d4e18b69b868b8ba05c3718e41674dba9eb02e9c5639c1946a5255 (redstone), ac07f95638b04500865400aafec5c923a25da0235cc4c252a7950313692234ce (sculk), 76dee8a41bf015db22d5f4949eb416035ae271df0569168f305de3700b1e0506 (wood), verdict recorded (every frame was read-open: a first-person End-arena view with the hydrated farmland plot, one mature Mystical Agriculture crop standing at age 7 with its own flower geometry over a green stem, the HUD, the Ender Dragon boss bar and the harness command feedback - consistent with the parsed `<crop>[age=7]` lines and the drop assertions. Species by flower colour: nature green, amethyst light purple, coal black, copper salmon, deepslate dark grey, diamond cyan-teal, emerald green, glowstone yellow-brown, gold golden-yellow, ice pale blue, iron pale grey, lapis blue, netherite dark, nether quartz white, obsidian dark purple, prismarine pale teal-green, redstone dark red, sculk dark blue-green, wood brown-gold. The red "Could not set the block" chat lines are the harness's plot-refill attempts against occupied cells, not an assertion failure. The frames corroborate the parsed assertions, which remain primary), PNGs deleted

CI: backend=github (push-triggered run=50476585184 on ubuntu-24.04; a push trigger has no ROUTE_DECISION line - the watcher status records backend=github); single backend: no other backend tried (run 50473977078 on the same backend failed in the harness, not the family)

## Next slice

- **Family:** the next resource crop whose prerequisites this package carries - `dye_crop`/`dye_essence`/`dye_seeds`
  (`ModCrops.java:36` `DYE`, tier TWO, material `mysticalagriculture:dye_agglomeratio`) - same generic
  `MysticalCropBlock` shape as nature; its seed recipe's E is `prudentium_essence` (tier 2, already carried) and the
  `dye_agglomeratio` is another mod-own item crafted from vanilla materials (the gate must read its recipe from the
  jar before carrying).
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet, updated by
  slice 29; twenty-two resource crops carried.)
- **Tier fit:** content/machines; `harvest_resource` already covers the drop formula, tier-2 essence and farmland are
  carried, so only the crop assets, the agglomeratio item + craft, its seed recipe and its essence conversions are
  new; the gate must re-derive the jar files and conversion patterns before carrying.
- **In-game assertion:** plant `dye_seeds` on `minecraft:farmland[moisture=7]` inside the watered plot, grow to age
  7, survival-break and assert parsed `ctl break` drops contain `mysticalagriculture:dye_essence` >= 1 and
  `dye_seeds` >= 1 (and 0 agglomeratio); craft `dye_agglomeratio` from the jar's recipe, then the seed recipe
  (4 prudentium essence + 4 `dye_agglomeratio` + 1 prosperity seed base) with consumption asserted and a
  wrong-material control empty; the dye-essence conversion(s) from the jar with a short-pattern control;
  `SELFTEST=1` expects 0 dye essence and must fail EXIT:1 naming the observed drops.
- **Also open (separate row, not a family):** the secondary-chance tier defect above - pass the crop's tier into
  `harvest_resource` and pin it with a unit test.


## Slice 30 - tier-2 dye crop/essence/seeds (0.2.27) + the secondary-chance tier fix

*Gate (evidence: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/`).*
Scoped goal quoted from the brief `var/migration/brief-slice-mysticalagriculture-topup.md`
(rewritten 2026-12-18): "the next resource crop whose prerequisites this package carries -
`dye_crop`/`dye_essence`/`dye_seeds` (`ModCrops.java:36` `DYE`, tier TWO, material
`mysticalagriculture:dye_agglomeratio`)" plus its "Also open" row, the secondary-chance tier
defect recorded in slice 29. Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0 ("OURS on
main (status=ported): publish an Update, never an Add"). Manifest already names the live pin
`7ec3f5b46c…`/`e59da909…` -> **no recut**; delivered package at the gate: 0.2.26, 178,571 B,
sha256 `62b7505bb709c0ef39237e5eaec6050f1867fdf0150a0ebbe1b2cd2ee5403781`. Merge state
re-checked with `gh`: registry `main` entry head **0.2.21** (`b82967c8…37f1`), PR **#2959**
("Update mysticalagriculture 0.2.26", `submit/mysticalagriculture-0.2.22`) **OPEN**,
`mergedAt` null -> **0.2.27 verified unused** on main and on the PR's branch before the bump.
No other live session owned the port at the gate (the job list had no mysticalagriculture
owner besides this slice).

*Jar re-derivation (do-not-invent rule).* The upstream clone
(`ports/_shared/upstream/mysticalagriculture`, branch `1.21`, commit
`ce1a5aba2e8484917194ba51bfa44031c87c8867`) and the ATM10 jar were read fresh:
`ModCrops.java:36` `DYE = new Crop(MysticalAgriculture.resource("dye"), CropTier.TWO,
CropType.RESOURCE, LazyIngredient.item("mysticalagriculture:dye_agglomeratio"))` - the material
is the mod's **OWN item**, and the crop is **tier TWO**; `CropRegistry` gives it the default
`MysticalCropBlock` (generic formula). `CropComponentIngredient` resolves the seed recipe's
components (ESSENCE -> the tier's essence; `ModCorePlugin.java:42` pins `CropTier.TWO` to
**`prudentium_essence`**; SEED -> `prosperity_seed_base`; MATERIAL -> the agglomeratio item).
Jar files present: `blockstates/dye_crop.json`, `models/block/dye_crop.json` (parent
`mystical_resource_crop_7`), `models/item/{dye_seeds,dye_essence,dye_agglomeratio}.json`, the
flower/essence/seeds/agglomeratio textures **with their `.mcmeta` animation files**,
`recipe/dye_agglomeratio.json` (the 2x2 `CO/PL` = cyan, orange, pink, lime dyes, each read
through a `c:dyes/<colour>` tag), `recipe/seed/crafting/dye.json` (`MEM/ESE/MEM`) and **sixteen**
`recipe/essence/minecraft/<colour>_dye.json` conversions (three essence in each colour's own
pattern -> 6 of that dye; every pattern read from the jar). The jar ships **no** `dye_crop`
loot table -> the plain-farmland fallback is generated (the native hook is authoritative).
Blocked / not ported parts of the same family: `blocked(custom recipe type
mysticalagriculture:infusion)` and `…:reprocessor` for the two dye seed recipes (machines not
ported); the soul-extraction recipe for dye seeds is `blocked(custom recipe type
mysticalagriculture:soul_extraction)`; cruxes unchanged (no base-mod caller, `Crop.java:511`).
No upstream defect found in this family: the tier-2 essence resolution, the generic drop
formula, the agglomeratio craft and the sixteen conversions are internally consistent.

*The secondary-chance tier fix (the "Also open" row).* Slice 29 recorded that
`runtime::Ground::secondary_chance` granted the +0.1 effective-farmland bonus only on tier-1
ground while upstream `Crop.getSecondaryChance` (`api/crop/Crop.java:404-414`) adds it whenever
the ground is the *crop's own* tier farmland (`CropTier.isEffectiveFarmland`,
`CropTier.java:133`). `harvest_resource` now takes the crop's tier, `Ground::secondary_chance`
compares it with the ground's, and `support.rs`'s `BrokenCrop::Resource` carries each crop's
tier (1 stone/dirt/wood/ice/deepslate, 2 coal/amethyst/nature/dye, 3 copper/iron/obsidian/
nether quartz/glowstone/redstone/sculk/prismarine, 4 gold/lapis, 5 diamond/emerald/netherite).
`harvest` (the inferium override) passes tier 1, which is inferium's `CropTier.ONE`. Two
existing tests whose expectations encoded the defect were corrected (a tier-5 crop on
supremium farmland is its effective farmland: 0.2, not 0.1), and the new test
`a_resource_crop_on_its_own_tier_farmland_gets_the_effective_bonus` pins the fixed rule
(tier-2 crop on prudentium ground: 0.15 doubles both; on tertium ground: 0.1 does not).

*TDD red (hosted, harness first).* Red A run **50487164261** @ `d3632f0`: ladder green, e2e
red exactly at the new dye phase - `FAIL: cannot give mysticalagriculture:dye_seeds` +
`EXIT:1`, every earlier phase green. Red B run **50494973772** @ `c51d9af`: ladder red
exactly at the new unit test - `a_resource_crop_on_its_own_tier_farmland_gets_the_effective_bonus
... FAILED`, `test result: FAILED. 15 passed; 1 failed`, `EXIT:101`; the e2e job skipped by the
`needs: ladder` gate.

*Subset carried:* `dye_crop` block, `dye_seeds`/`dye_essence`/`dye_agglomeratio` items, the
flower/stem assets (with the jar's `.mcmeta` files), the agglomeratio craft (through four
`c:dyes/<colour>` tags this package declares with their vanilla members - 26.3 ships no `c`
tags), the seed recipe (material the mod's own `dye_agglomeratio`, E `prudentium_essence`) and
the sixteen dye-essence conversions, all generated by `tools/carry_content.py` (the carry
wrote 44 new files - the red state - then `--check`: 503 files, 0 pending, jar sha1
`4a774506…`; `tools/data_shape.py --data data` 129/129). Rust changed: the three id constants,
the `crop_tier` parameter of `harvest_resource` and the tier-carrying `Resource` variant (see
the fix above).

*Hosted proof (Tier G primary; red then green).*
- **Green (final bytes):** run **50530222612** @ `9221c2f` (push-triggered), conclusion
  **success**: fmt/unit (16 passed)/clippy (0 warnings)/package-build/package-2/check/fits/
  native-build all `EXIT:0`; `package-manifest.txt` records `BUILD_CMP=identical` (both
  sha256 `3acb098c…`), `SDK_PIN=7ec3f5b…`, `CHECK_EXIT=0`, `FITS_EXIT=0`. Exact parsed lines:
  `dye_seeds on farmland -> mysticalagriculture:dye_crop[age=0]`; `dye growth PASS after 280
  ticks: age 0->7`; `{"scenario":"dye age=7","block":"minecraft:air","block_before":
  "mysticalagriculture:dye_crop[age=7]","drops":{"mysticalagriculture:dye_essence":1,
  "mysticalagriculture:dye_seeds":1}}` with `dye loot PASS: age 7 -> 1 dye_essence + 1
  dye_seeds, 0 agglomeratio`; `{"scenario":"dye age=0",...}` with `dye young PASS: age 0 -> 0
  dye_essence + 1 dye_seeds`; recipes `1 cyan dye + 1 orange dye + 1 pink dye + 1 lime dye ->
  dye_agglomeratio`, `1 red dye + ... -> nothing (red is not c:dyes/cyan)`, `4 prudentium
  essence + 4 dye_agglomeratio + 1 prosperity seed base -> dye_seeds`, `4 prudentium essence +
  4 prismarine_agglomeratio + 1 prosperity seed base -> nothing (not the dye agglomeratio)`,
  each of the sixteen `dye essence <pattern> -> 6 minecraft:<colour>_dye` (black, blue, brown,
  cyan, gray, green, light blue, light gray, lime, magenta, orange, pink, purple, red, white,
  yellow), `2 dye essence (short black pattern) -> nothing`, `2 dye essence (short white row) ->
  nothing`, `3 inferium essence in the white row -> nothing (not dye essence)`; the summary
  line reads `a dye crop planted on farmland[moisture=7] grew 0->7 and dropped 1 dye_essence +
  1 dye_seeds (0 agglomeratio)`; final `PASS:` + `EXIT:0`. Inverted SELFTEST leg `EXIT:1` (the
  dye assertion is the first inverted one): `(selftest, must fail) (selftest: must fail)
  asserting the dye age-7 crop dropped no dye_essence` then `FAIL: the dye age-7 crop dropped
  1 dye_essence (selftest expects 0); observed drops: {"mysticalagriculture:dye_essence":1,
  "mysticalagriculture:dye_seeds":1}`.
- **Attempts kept as evidence (harness only, package bytes unchanged):** run **50495813243**
  @ `eca3785` was product-green (16 tests; dye crop, all sixteen conversions) and failed only
  at two craft controls that were themselves valid recipes (nature agglomeratio crafts
  nature_seeds; nature essence crafts potato) - the controls are now prismarine agglomeratio
  and inferium essence. Run **50502463951** @ `7c91e61` was fully green and is superseded by
  50530222612: its summary line echoed the dirt phase's variables (`0 dye_essence`) because
  the dye phase reused `dy_essence`/`dy_seeds`; the dye variables were renamed. Run
  **50529362455** @ `3af26ed` failed only at `cannot break the young dye crop`: the young
  crop's ok `setblock` left no block six ticks later; `place_young` now re-places with a
  read-back retry, the shape `plant` already uses.

*Package duty.* The hosted workflow built the package twice byte-identically
(`BUILD_CMP=identical`, both sha256 `3acb098c…`, SDK pin `7ec3f5b…`) and `gh-slice.sh mirror`
deployed that verified artifact to the port root: **0.2.27, 193,413 B, sha256
`3acb098cf4b7182ba06bee07397e95abd249ef65f2752c0515b2567204e901a3`** (inner `horizon-mod.toml`
and `Cargo.toml` both 0.2.27; hosted check/fits `EXIT:0`). `verify-sdk-package.py` reads
"package matches the tree".

Coverage added: dye crop block tested (planting on farmland[moisture=7], growth 0->7,
ripe/young survival breaks); dye essence tested (ripe drop + the sixteen conversions); dye
seeds tested (planting, ripe/young drops, crafted with prudentium essence); dye agglomeratio
item tested (crafted from the four tagged vanilla dyes, consumed; wrong-tag control empty);
dye seed recipe tested (output + consumption + prismarine-agglomeratio control); the sixteen
dye conversions tested (each product + short-pattern controls); dye loot fallback table
carried (native hook authoritative); the secondary-chance tier rule fixed and unit-tested;
infusion/reprocessor/soul-extraction dye seed recipes `blocked(custom recipe type)`.

Changelog 0.2.27 (for the publication): the tier-2 dye crop lands: dye seeds plant
`mysticalagriculture:dye_crop`, grow on farmland through the wheat template's ages and drop
the jar's dye essence and seeds. Its material is the mod's own dye agglomeratio (cyan, orange,
pink and lime dyes), its seed recipe uses prudentium essence (tier 2), and dye essence
converts into all sixteen vanilla dyes. Also fixes the secondary-drop chance so a crop on its
own tier's farmland gets the full 0.2 chance, as upstream.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 30 changed Rust: crop tier threaded into harvest_resource + the tier-carrying Resource variant; new unit test)

Visual: screenshots read-open 20 frame(s), sha256 23998cefd6cb3b1448fd89e426f6ea0ee12d6a433440390bcd6f54caf6377732 (dye; the other 19 are in shots-50530222612/shots-manifest.txt), verdict recorded (all 20 frames read-open: a mature Mystical Agriculture crop at age 7 on farmland in the End arena with HUD; flower colours match each parsed species line - dye green, amethyst light purple, coal black, copper salmon, deepslate dark grey, diamond cyan-teal, emerald green, glowstone yellow-brown, gold golden-yellow, ice pale blue, iron pale grey, lapis blue, nature green, netherite dark, nether quartz white, obsidian dark purple, prismarine pale teal, redstone dark red, sculk dark blue-green, wood brown-gold; species beyond flower colour is not distinguishable, so frames corroborate and parsed assertions stay primary; the red "Could not set the block" lines are plot refills), PNGs deleted

CI: backend=github (push-triggered run=50530222612 on ubuntu-24.04; a push trigger has no ROUTE_DECISION line - the watcher status records backend=github, and the route probe at dispatch printed ROUTE_BACKEND=github with Sengi/Groundbox unavailable and the Circle token suspended); single backend: no other backend tried (the earlier runs 50487164261, 50494973772, 50495813243, 50502463951 and 50529362455 ran on the same backend)

## Next slice

- **Family:** the next resource crop whose prerequisites this package carries - re-derive the
  candidate list from the jar at the gate (`ModCrops.java` resource crops whose seed recipe's
  tier essence, material and crafting seed are all carried). Candidates after dye: honey
  (`honey_agglomeratio`), coral (`coral_agglomeratio`), nether (`nether_agglomeratio`), each
  tier TWO with a mod-own agglomeratio; the gate reads each agglomeratio craft and conversion
  set from the jar before choosing.
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps
  bullet, updated by slice 30; twenty-three resource crops carried.)
- **Tier fit:** content/machines; `harvest_resource` covers the drop formula with the crop's
  tier, tier-2 essence and farmland are carried, so only the crop assets, the agglomeratio
  item + craft, its seed recipe and its essence conversions are new.
- **In-game assertion:** plant `<crop>_seeds` on `minecraft:farmland[moisture=7]` inside the
  watered plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain
  `mysticalagriculture:<crop>_essence` >= 1 and `<crop>_seeds` >= 1 (and 0 agglomeratio);
  craft the agglomeratio from the jar's recipe, then the seed recipe (4 prudentium essence + 4
  agglomeratio + 1 prosperity seed base) with consumption asserted and a wrong-material
  control empty; each essence conversion from the jar with a short-pattern control;
  `SELFTEST=1` expects 0 `<crop>` essence and must fail EXIT:1 naming the observed drops.

## Slice 31 - tier-2 nether crop/essence/seeds (0.2.28)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/gate-nethercrop.log`).*
Scoped goal quoted from the notes tail `## Next slice` (the brief
`var/migration/brief-slice-mysticalagriculture-topup.md` names the same family): "the next resource
crop whose prerequisites this package carries - the gate re-derives the candidate list from
`ModCrops.java` (after dye: honey, coral, nether - each tier TWO with a mod-own agglomeratio)".
Licence MIT rank 0 (`licence-gate` exit 0: "mysticalagriculture: MIT  status=ported -> dispatchable");
`dispatch-gate` exit 0 ("OURS on main (status=ported): publish an Update, never an Add"). Registry
`main` head at the gate: **0.2.27** (sha256 `3acb098c…01a3`, the delivered bytes) and **no open PR**
for the id -> **0.2.28 verified unused** before the bump. Delivered package at the gate: 0.2.27,
193,413 B, sha256 `3acb098c…01a3`; manifest already names the live pin `7ec3f5b46c…`/`e59da909…` ->
**no recut**. No other live session owned the port.

*Candidate choice (re-derived from the jar, not the brief's set).* In `ModCrops.java` order, after
the last carried crop (DYE, :36): NETHER (:37), COAL (:38, already carried), CORAL (:39), HONEY
(:40). NETHER is the first candidate whose prerequisites this package carries: its agglomeratio
craft is four vanilla items (netherrack, soul sand, nether bricks, nether wart), its seed recipe's
E is prudentium essence (tier TWO, carried) and S is prosperity_seed_base (carried), and its
cross-essence nether-wart conversion uses nature essence (carried since slice 29).

*Jar re-derivation (do-not-invent rule).* `ModCrops.java:37` `NETHER = new Crop(..., CropTier.TWO,
CropType.RESOURCE, LazyIngredient.item("mysticalagriculture:nether_agglomeratio"))` - the material
is the mod's **OWN item**, and the crop is **tier TWO**; `CropRegistry.java:114-131`
(`onRegisterBlocks`) gives it the default `MysticalCropBlock` (generic formula);
`ModCorePlugin.java:42` pins `CropTier.TWO` to **`prudentium_essence`**. Jar files present
(per-file inventory in the gate log): `blockstates/nether_crop.json` (729 B),
`models/block/nether_crop.json` (152 B), `models/item/{nether_agglomeratio,nether_essence,
nether_seeds}.json` (114/127/123 B), `textures/block/flower/nether_flower.png` (469 B),
`textures/item/essence/nether_essence.png` (311 B), `textures/item/nether_agglomeratio.png`
(182 B), `textures/item/seeds/nether_seeds.png` (244 B), `recipe/nether_agglomeratio.json` (the 2x2
`NS/BW` = netherrack, soul sand, nether bricks, nether wart), `recipe/seed/crafting/nether.json`
(`MEM/ESE/MEM`) and **three** essence conversions (`essence/minecraft/nether_bricks.json`
4-essence ring -> 8 nether bricks, `netherrack.json` 8-essence ring -> 24 netherrack,
`nether_wart.json` `ENE` -> 8 nether wart from 2 nether + 1 nature essence). The jar ships **no**
`nether_crop` loot table -> the plain-farmland fallback is generated (the native hook is
authoritative). Still blocked: `blocked(custom recipe type mysticalagriculture:infusion)` and
`…:reprocessor` for the two nether seed recipes (machines not ported); cruxes unchanged (no
base-mod caller, `Crop.java:511`). No upstream defect found in this family: the tier-2 essence
resolution, the generic drop formula and the three conversions are internally consistent.

*Subset carried:* `nether_crop` block, `nether_seeds`/`nether_essence`/`nether_agglomeratio` items,
the flower/stem assets, the agglomeratio craft, the seed recipe (material the mod's own
`mysticalagriculture:nether_agglomeratio`, E `prudentium_essence`) and the three nether-essence
conversions, all generated by `tools/carry_content.py` (red: `--check` exit 1, 23 pending; green:
525 files, 0 pending, jar sha1 `4a774506…`; `tools/data_shape.py --data data` 135/135). Rust
changed (glue only): `runtime` gained the three id constants (`NETHER_CROP`/`_ESSENCE`/`_SEEDS`)
and `support.rs` routes `nether_crop` through the generic `harvest_resource` formula (tier 2,
shared with the other twenty-two resource crops) and attaches the bone-meal Part to it. **No new
runtime rule**: the formula and its 16 runtime tests were already there; the family's red proof is
the in-game phase below (the same shape slices 25/26 recorded - a pinning unit test that passes
immediately would prove nothing).

*TDD red (hosted, harness first):* run **50632976651** @ `7815b75`, conclusion **failure**: the
ladder was green (`unit.log` 16 passed) and the e2e failed exactly at the new nether phase -
`FAIL: cannot give mysticalagriculture:nether_seeds` + `EXIT:1` - with every earlier phase green
(`wheat control PASS` last).

*Hosted proof (Tier G primary; green).* The first green attempt **50635460265** @ `6dae2db` had the
whole nether family green (`nether growth PASS after 460 ticks`, `nether loot PASS`, `nether young
PASS`) and the agglomeratio, seed recipe and all three conversions crafted; it failed only at one
new craft control that was itself a valid recipe (4 prudentium + 4 dye agglomeratio + seed base is
the dye seed recipe, so it crafted `dye_seeds`). Harness-only fix (tools are not packed): the
control is prismarine agglomeratio now. Final run **50641911155** @ `c654886` (push-triggered,
ubuntu-24.04), conclusion **success**, `SHOT_GATE=PASS frames=21`; ladder fmt/unit (16 passed)/
clippy (0 warnings)/package-build/package-2/check/fits/native-build all `EXIT:0`;
`package-manifest.txt` records `BUILD_CMP=identical` (both sha256 `cebdd2e0…`), `SDK_PIN=7ec3f5b…`,
`CHECK_EXIT=0`, `FITS_EXIT=0`. Exact parsed lines: `nether_seeds on farmland ->
mysticalagriculture:nether_crop[age=0]`; `nether growth PASS after 340 ticks: age 0->7`;
`{"scenario":"nether age=7","block":"minecraft:air","block_before":"mysticalagriculture:nether_crop[age=7]","drops":{"mysticalagriculture:nether_essence":1,"mysticalagriculture:nether_seeds":1}}`
with `nether loot PASS: age 7 -> 1 nether_essence + 1 nether_seeds, 0 agglomeratio`;
`{"scenario":"nether age=0",...}` with `nether young PASS: age 0 -> 0 nether_essence + 1
nether_seeds`; recipes `1 netherrack + 1 soul sand + 1 nether bricks + 1 nether wart ->
nether_agglomeratio`, `1 netherrack + 1 soul soil + ... -> nothing (not soul sand)`,
`4 prudentium essence + 4 nether_agglomeratio + 1 prosperity seed base -> nether_seeds`,
`4 prudentium essence + 4 prismarine_agglomeratio + ... -> nothing (not the nether
agglomeratio)`, `4 nether essence -> 8 minecraft:nether_bricks`, `8 nether essence -> 24
minecraft:netherrack`, `2 nether essence + 1 nature essence -> 8 minecraft:nether_wart`,
`2 nether essence + 1 inferium essence -> nothing (not nature essence)`, `3 nether essence (short
bricks ring) -> nothing`; `recipe PASS: … nether_agglomeratio (netherrack + soul sand + nether
bricks + nether wart), nether_seeds (shaped, material mysticalagriculture:nether_agglomeratio,
tier-2 E prudentium_essence), nether essence -> 8 nether bricks / 24 netherrack / 8 nether wart …`.
Every earlier leg green in the same run. Inverted SELFTEST leg `EXIT:1` (the nether assertion is
the first inverted one): `(selftest, must fail) (selftest: must fail) asserting the nether age-7
crop dropped no nether_essence` then `FAIL: the nether age-7 crop dropped 1 nether_essence
(selftest expects 0); observed drops: {"mysticalagriculture:nether_essence":1,"mysticalagriculture:nether_seeds":1}`.

*Package duty.* The hosted workflow built the package twice byte-identically
(`BUILD_CMP=identical`, both sha256 `cebdd2e0…`), and `gh-slice.sh mirror` deployed it to the port
root: **0.2.28, 201,286 B, sha256
`cebdd2e02f18d63d051dc4e804f069f1d5a3c9a2e8b1fc9c3f0f34d2a131b23b`** (534 entries; inner
`horizon-mod.toml` and `Cargo.toml` both 0.2.28; hosted check/fits `EXIT:0`). The port README and
VALIDATION were synced to the branch as a docs commit before the final run (the 2026-12-17 owner
ruling: push README, never rebuild on the host), so `verify-sdk-package.py` reads "package matches
the tree" (1/1, 16 tests, clippy 0 warnings).

Coverage added: nether crop block tested (planting on farmland[moisture=7], growth 0->7,
ripe/young survival breaks); nether essence tested (ripe drop + the three conversions); nether
seeds tested (planting, ripe/young drops, crafted with prudentium essence); nether agglomeratio
item tested (crafted from netherrack/soul sand/nether bricks/nether wart, consumed; soul-soil
control empty); nether seed recipe tested (output + consumption + prismarine-agglomeratio
control); the three nether-essence conversions tested (8 nether bricks / 24 netherrack / 8 nether
wart + short-ring and wrong-centre controls); nether loot fallback table carried (native hook
authoritative); infusion/reprocessor nether seed recipes `blocked(custom recipe type)`.

Changelog 0.2.28 (for the publication): the tier-2 nether crop lands: nether seeds plant
`mysticalagriculture:nether_crop`, grow on farmland through the wheat template's ages and drop
the jar's nether essence and seeds. Its material is the mod's own nether agglomeratio (netherrack,
soul sand, nether bricks, nether wart), its seed recipe uses prudentium essence (tier 2), and
nether essence converts into 8 nether bricks, 24 netherrack, or 8 nether wart with a nature
essence.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 31 changed Rust glue only: nether routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 21 frame(s), sha256 181054e9e2ad4c5781402cd256402671303627c98123b6d29c35e6461061ab62 (nether; the other 20 hashes are in shots-50641911155/shots-manifest.txt), verdict recorded (all 21 frames read-open: a first-person End-arena view with the farmland plot, one mature Mystical Agriculture crop standing at age 7 with its own flower geometry over a green stem, the HUD, the Ender Dragon boss bar and harness command feedback - consistent with the parsed <crop>[age=7] lines and the drop assertions. Species by flower colour: nether dark red, dye green, nature green, prismarine pale teal, netherite dark, emerald green, diamond cyan-teal, lapis blue, gold golden-yellow, sculk dark blue-green, redstone dark red, glowstone yellow-brown, nether quartz white, obsidian dark purple, iron pale grey, copper salmon, amethyst light purple, coal black, deepslate dark grey, ice pale blue, wood brown-gold; the magenta particles around amethyst/coal/deepslate are the dragon's, not missing textures; the red "Could not set the block" chat lines are the harness's plot-refill attempts against occupied cells, not an assertion failure), PNGs deleted

CI: backend=github (push-triggered run=50641911155 on ubuntu-24.04; a push trigger has no ROUTE_DECISION line - the watcher status records backend=github); single backend: no other backend tried (the red run 50632976651 and the first green attempt 50635460265 ran on the same backend)

## Next slice

- **Family:** the next resource crop whose prerequisites this package carries - re-derive the
  candidate list from the jar at the gate (`ModCrops.java` resource crops whose seed recipe's tier
  essence, material and crafting seed are all carried). In `ModCrops` order after nether: coral
  (`coral_agglomeratio` from the four coral blocks), honey (`honey_agglomeratio` from honey
  bottles and honeycomb), each tier TWO with a mod-own agglomeratio; the gate reads each
  agglomeratio craft and conversion set from the jar before choosing.
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps
  bullet, updated by slice 31; twenty-four resource crops carried.)
- **Tier fit:** content/machines; `harvest_resource` covers the drop formula with the crop's
  tier, tier-2 essence and farmland are carried, so only the crop assets, the agglomeratio item +
  craft, its seed recipe and its essence conversions are new.
- **In-game assertion:** plant `<crop>_seeds` on `minecraft:farmland[moisture=7]` inside the
  watered plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain
  `mysticalagriculture:<crop>_essence` >= 1 and `<crop>_seeds` >= 1 (and 0 agglomeratio); craft
  the agglomeratio from the jar's recipe, then the seed recipe (4 prudentium essence + 4
  agglomeratio + 1 prosperity seed base) with consumption asserted and a wrong-material control
  empty; each essence conversion from the jar with a short-pattern control; `SELFTEST=1` expects
  0 `<crop>` essence and must fail EXIT:1 naming the observed drops.

## Slice 32 - tier-2 coral crop/essence/seeds (0.2.29)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/gate-coralcrop.log`).*
Scoped goal quoted from the notes tail `## Next slice` (the brief
`var/migration/brief-slice-mysticalagriculture-topup.md` names the same family): "the next resource
crop whose prerequisites this package carries - re-derive from `ModCrops.java`; in ModCrops order
after nether: CORAL (:39, `coral_agglomeratio` from the four coral blocks), HONEY (:40), each tier
TWO with a mod-own agglomeratio". Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0 ("OURS on main
(status=ported): publish an Update, never an Add"). Registry `main` head at the gate: **0.2.28**
(sha256 `cebdd2e0…b23b`, merged by PR #3384 at 2026-12-20T16:17:01Z) and **no open PR** for the id ->
**0.2.29 verified unused** before the bump. Delivered package at the gate: 0.2.28, 201,286 B, sha256
`cebdd2e02f18d63d051dc4e804f069f1d5a3c9a2e8b1fc9c3f0f34d2a131b23b`; manifest already names the live
pin `7ec3f5b46c…`/`e59da909…` -> **no recut**. No other live session owned the port.

*Candidate choice (re-derived from the jar, not the brief's set).* In `ModCrops.java` order after
the last carried crop (NETHER, :37): COAL (:38, already carried), CORAL (:39), HONEY (:40). CORAL is
the first candidate whose prerequisites this package carries: its agglomeratio craft is four
vanilla coral blocks, its seed recipe's E is prudentium essence (tier TWO, carried) and S is
prosperity_seed_base (carried), and its conversions read `c:dyes/<colour>` tags the package
declares (pink since the dye slice; this slice declares magenta/red/yellow/blue). HONEY stays the
next row.

*Jar re-derivation (do-not-invent rule).* `ModCrops.java:39` `CORAL = new Crop(...,
CropTier.TWO, CropType.RESOURCE, LazyIngredient.item("mysticalagriculture:coral_agglomeratio"))` -
the material is the mod's **OWN item**, and the crop is **tier TWO**; `CropRegistry.java`
(`onRegisterBlocks`) gives it the default `MysticalCropBlock` (generic formula);
`ModCorePlugin.java:42` pins `CropTier.TWO` to **`prudentium_essence`**. Jar files present
(per-file inventory in the gate log): `blockstates/coral_crop.json` (728 B),
`models/block/coral_crop.json` (151 B), `models/item/{coral_agglomeratio,coral_essence,
coral_seeds}.json` (113/126/122 B), `textures/block/flower/coral_flower.png` + `.mcmeta`,
`textures/item/{coral_agglomeratio,essence/coral_essence,seeds/coral_seeds}.png` (each with its
`.mcmeta`), `recipe/coral_agglomeratio.json` (2x2 `CO/PL` = brain, tube, fire, horn coral blocks),
`recipe/seed/crafting/coral.json` (`MEM/ESE/MEM`) and **fifteen** essence conversions
(`essence/minecraft/<coral>[_block|_fan].json`: each coral, its block and its fan for the five
colours, the centre being that colour's `c:dyes` tag). The jar ships **no** `coral_crop` loot
table -> the plain-farmland fallback is generated (the native hook is authoritative). Still
blocked: `blocked(custom recipe type mysticalagriculture:infusion)` and `…:reprocessor` for the
two coral seed recipes (machines not ported); cruxes unchanged (no base-mod caller,
`Crop.java:511`). No upstream defect found in this family: the tier-2 essence resolution, the
generic drop formula and the fifteen conversions are internally consistent.

*Subset carried:* `coral_crop` block, `coral_seeds`/`coral_essence`/`coral_agglomeratio` items,
the flower/stem assets (with the animated-texture `.mcmeta` files), the agglomeratio craft, the
seed recipe (material the mod's own `mysticalagriculture:coral_agglomeratio`, E
`prudentium_essence`) and the fifteen essence conversions (with the four new `c:dyes` tags), all
generated by `tools/carry_content.py` (red: `--check` exit 1, 43 pending; green: 567 files, 0
pending, jar sha1 `4a774506…`; `tools/data_shape.py --data data` 153/153). Rust changed (glue
only): `runtime` gained the three id constants (`CORAL_CROP`/`_ESSENCE`/`_SEEDS`) and
`support.rs` routes `coral_crop` through the generic `harvest_resource` formula (tier 2, shared
with the other twenty-four resource crops) and attaches the bone-meal Part to it. **No new
runtime rule**: the formula and its 16 runtime tests were already there; the family's red proof
is the in-game phase below (the same shape slices 25/26/31 recorded - a pinning unit test that
passes immediately would prove nothing).

*TDD red (hosted, harness first):* branch prepared at `42bb92a` (the coral phase added to
`tools/e2e.sh`, no content), run **50649842876** (push-triggered, ubuntu-24.04): the ladder was
green (`unit.log` 16 passed) and the e2e failed exactly at the new coral phase -
`FAIL: cannot give mysticalagriculture:coral_seeds` + `EXIT:1` - with every earlier phase green
(`wheat control PASS` last). Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50649842876/`.

*Hosted proof (Tier G primary; green).* Branch re-prepared at `bf936b7` with the carried content,
Rust glue, the craft cases and 0.2.29; run **50653588708** (push-triggered, ubuntu-24.04),
conclusion **success**, `SHOT_GATE=PASS frames=22`; ladder fmt/unit (16 passed)/clippy (0
warnings)/package-build/package-2/check/fits/native-build all `EXIT:0`; `package-manifest.txt`
records `BUILD_CMP=identical` (both sha256 `e7fd2d8c…`), `SDK_PIN=7ec3f5b…`, `CHECK_EXIT=0`,
`FITS_EXIT=0`. Exact parsed lines: `coral_seeds on farmland ->
mysticalagriculture:coral_crop[age=0]`; `coral growth PASS after 320 ticks: age 0->7`;
`{"scenario":"coral age=7","block":"minecraft:air","block_before":"mysticalagriculture:coral_crop[age=7]","drops":{"mysticalagriculture:coral_essence":1,"mysticalagriculture:coral_seeds":1}}`
with `coral loot PASS: age 7 -> 1 coral_essence + 1 coral_seeds, 0 agglomeratio`; young crop
`{"scenario":"coral age=0",...}` with `coral young PASS: age 0 -> 0 coral_essence + 1
coral_seeds`; recipes `1 brain + 1 tube + 1 fire + 1 horn coral block ->
coral_agglomeratio`, `1 brain + 1 tube + 1 fire + 1 bubble coral block -> nothing (not horn)`,
`4 prudentium essence + 4 coral_agglomeratio + 1 prosperity seed base -> coral_seeds`,
`... 4 prismarine_agglomeratio ... -> nothing (not the coral agglomeratio)`, and the fifteen
conversions `coral essence ... with <colour> dye -> 8/12/6 minecraft:<coral>[_block|_fan]
(essence conversion)`, plus the short-pattern and white-dye controls `-> nothing`; `recipe PASS:
... coral_agglomeratio (brain + tube + fire + horn coral blocks), coral_seeds (shaped, material
mysticalagriculture:coral_agglomeratio, tier-2 E prudentium_essence), coral essence -> 8/12/6 of
each of the five corals, their blocks and fans ...`. Every earlier leg green in the same run.
Inverted SELFTEST leg `EXIT:1` (the coral assertion is the first inverted one): `(selftest, must
fail) (selftest: must fail) asserting the coral age-7 crop dropped no coral_essence` then `FAIL:
the coral age-7 crop dropped 1 coral_essence (selftest expects 0); observed drops:
{"mysticalagriculture:coral_essence":1,"mysticalagriculture:coral_seeds":1}`. Screenshots: the
run exported 22 frames (`e2e-shots-50653588708` / `shots-50653588708`), all read-open - see the
`Visual:` line. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50653588708/`; accepted
logs at `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/e2e-{default,selftest}-50653588708.log`.

*Package duty.* The hosted workflow built the package twice byte-identically
(`BUILD_CMP=identical`, both sha256 `e7fd2d8c…`), and `gh-slice.sh mirror` deployed it to the port
root: **0.2.29, 216,682 B, sha256
`e7fd2d8c4c0ab2f3a7fb3cbdc51f6fd5b15f027e9281f9050a88020ae2c13e38`** (576 entries; inner
`horizon-mod.toml` and `Cargo.toml` both 0.2.29; hosted check/fits `EXIT:0`). The port README and
VALIDATION were prepared with the branch before the run (the 2026-12-17 owner ruling: push
README, never rebuild on the host), so `verify-sdk-package.py` reads "package matches the tree"
(1/1, 16 tests, clippy 0 warnings).

Coverage added: coral crop block tested (planting on farmland[moisture=7], growth 0->7,
ripe/young survival breaks); coral essence tested (ripe drop + the fifteen conversions); coral
seeds tested (planting, ripe/young drops, crafted with prudentium essence); coral agglomeratio
item tested (crafted from the four coral blocks, consumed; wrong-block control empty); coral seed
recipe tested (output + consumption + prismarine-agglomeratio control); the fifteen
coral-essence conversions tested (8 coral / 12 block / 6 fan per colour + short-pattern and
white-dye controls); coral loot fallback table carried (native hook authoritative);
infusion/reprocessor coral seed recipes `blocked(custom recipe type)`.

Changelog 0.2.29 (for the publication): the tier-2 coral crop lands: coral seeds plant
`mysticalagriculture:coral_crop`, grow on farmland through the wheat template's ages and drop
the jar's coral essence and seeds. Its material is the mod's own coral agglomeratio (brain, tube,
fire and horn coral blocks), its seed recipe uses prudentium essence (tier 2), and coral essence
converts into every coral, coral block and coral fan of the five colours through the matching
dye.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,verification-before-completion; BeautifulRust/rust-best-practices (slice 32 changed Rust glue only: coral routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 22 frame(s), sha256 bff54be12a5b9c4fd275fa97bde2d6ed7adf74d08c8f165f430646ba8e8a7e54 (coral; the other 21 hashes are in shots-50653588708/shots-manifest.txt), verdict recorded (all 22 frames read-open: a first-person End-arena view with the farmland plot, one mature Mystical Agriculture crop standing at age 7 with its own flower geometry over a green stem, the HUD and harness command feedback - consistent with the parsed <crop>[age=7] lines and the drop assertions. Species by flower colour: coral blue/purple, amethyst purple, coal black, copper salmon, deepslate dark grey, diamond cyan, dye animated red/green, emerald green, glowstone yellow-brown, gold golden, ice pale blue, iron pale grey, lapis blue, nature green, nether dark red, netherite dark, nether quartz white, obsidian dark purple, prismarine pale teal, redstone dark red, sculk dark blue-green, wood brown-gold; the red "Could not set the block" chat lines are the harness's plot-refill attempts against occupied cells, not an assertion failure), PNGs deleted

CI: backend=github (push-triggered run=50653588708 on ubuntu-24.04; a push trigger has no ROUTE_DECISION line - the watcher status records backend=github); single backend: no other backend tried (the red run 50649842876 ran on the same backend)

## Next slice

- **Family:** the next resource crop whose prerequisites this package carries - re-derive the
  candidate list from the jar at the gate (`ModCrops.java` resource crops whose seed recipe's tier
  essence, material and crafting seed are all carried). In `ModCrops` order after coral: honey
  (`honey_agglomeratio` from honey bottles and honeycomb, tier TWO with a mod-own agglomeratio);
  the gate reads its agglomeratio craft and conversion set from the jar before choosing.
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps
  bullet, updated by slice 32; twenty-five resource crops carried.)
- **Tier fit:** content/machines; `harvest_resource` covers the drop formula with the crop's
  tier, tier-2 essence and farmland are carried, so only the crop assets, the agglomeratio item +
  craft, its seed recipe and its essence conversions are new.
- **In-game assertion:** plant `honey_seeds` on `minecraft:farmland[moisture=7]` inside the
  watered plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain
  `mysticalagriculture:honey_essence` >= 1 and `honey_seeds` >= 1 (and 0 agglomeratio); craft
  the agglomeratio from the jar's recipe, then the seed recipe (4 prudentium essence + 4
  agglomeratio + 1 prosperity seed base) with consumption asserted and a wrong-material control
  empty; each essence conversion from the jar with a short-pattern control; `SELFTEST=1` expects
  0 honey essence and must fail EXIT:1 naming the observed drops.

## Slice 33 - tier-2 honey crop/essence/seeds (0.2.30)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/gate-honeycrop.log`).*
Scoped goal quoted from the notes tail `## Next slice` (the brief
`var/migration/brief-slice-mysticalagriculture-topup.md` names the same family): "the next resource
crop whose prerequisites this package carries - re-derive the candidate list from the jar
(`ModCrops.java` resource crops whose seed recipe's tier essence, material and crafting seed are
all carried); in ModCrops order after coral: honey (honey_agglomeratio from honey bottles and
honeycomb, tier TWO with a mod-own agglomeratio)". Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0 ("OURS on main
(status=ported): publish an Update, never an Add"). Registry `main` head at the gate: **0.2.29**
(sha256 `e7fd2d8c…13e38`, merged by PR #3410 at 2026-12-20T18:06:42Z) and **no open PR** for the id ->
**0.2.30 verified unused** before the bump. Delivered package at the gate: 0.2.29, 216,682 B, sha256
`e7fd2d8c4c0ab2f3a7fb3cbdc51f6fd5b15f027e9281f9050a88020ae2c13e38`; manifest already names the live
pin `7ec3f5b46c…`/`e59da909…` -> **no recut**. No other live session owned the port.

*Candidate choice (re-derived from the jar, not the brief's set).* In `ModCrops.java` order after
the last carried crop (CORAL, :39): HONEY (:40), then AMETHYST (:41, carried since slice 14) and the
rest of the list already carried, a MOB crop (soul jar not ported) or a material tag no carried
content provides. HONEY is the first candidate whose prerequisites this package carries: its
agglomeratio craft is two vanilla items (honey bottle, honeycomb), its seed recipe's E is
prudentium essence (tier TWO, carried) and S is prosperity_seed_base (carried), and its two
conversions read vanilla items only (glass bottle, honeycomb).

*Jar re-derivation (do-not-invent rule).* `ModCrops.java:40` `HONEY = new Crop(..., CropTier.TWO,
CropType.RESOURCE, LazyIngredient.item("mysticalagriculture:honey_agglomeratio"))` - the material
is the mod's **OWN item**, and the crop is **tier TWO**; `CropRegistry` gives it the default
`MysticalCropBlock` (generic formula); `ModCorePlugin.java:42` pins `CropTier.TWO` to
**`prudentium_essence`**. Jar files present (per-file inventory in the gate log):
`blockstates/honey_crop.json` (728 B), `models/block/honey_crop.json` (151 B),
`models/item/{honey_agglomeratio,honey_essence,honey_seeds}.json` (113/126/122 B),
`textures/block/flower/honey_flower.png` (384 B),
`textures/item/{honey_agglomeratio,essence/honey_essence,seeds/honey_seeds}.png`
(345/332/236 B, **no `.mcmeta`** - the honey textures are not animated),
`recipe/honey_agglomeratio.json` (2x2 `BC/CB` = honey bottle, honeycomb, honeycomb, honey bottle),
`recipe/seed/crafting/honey.json` (`MEM/ESE/MEM`) and **two** essence conversions
(`essence/minecraft/honeycomb.json` top row -> 6 honeycomb,
`essence/minecraft/honey_bottle.json` shapeless glass bottle + essence -> honey bottle). The jar
ships **no** `honey_crop` loot table -> the plain-farmland fallback is generated (the native hook is
authoritative). Still blocked: `blocked(custom recipe type mysticalagriculture:infusion)` and
`…:reprocessor` for the two honey seed recipes (machines not ported); cruxes unchanged (no
base-mod caller, `Crop.java:511`). No upstream defect found in this family: the tier-2 essence
resolution, the generic drop formula, the agglomeratio craft and the two conversions are
internally consistent.

*Subset carried:* `honey_crop` block, `honey_seeds`/`honey_essence`/`honey_agglomeratio` items,
the flower/stem assets, the agglomeratio craft, the seed recipe (material the mod's own
`mysticalagriculture:honey_agglomeratio`, E `prudentium_essence`) and the two honey-essence
conversions, all generated by `tools/carry_content.py` (red: `--check` exit 1, 22 pending; green:
588 files, 0 pending, jar sha1 `4a774506…`; `tools/data_shape.py --data data` 158/158). Rust changed
(glue only): `runtime` gained the three id constants (`HONEY_CROP`/`_ESSENCE`/`_SEEDS`) and
`support.rs` routes `honey_crop` through the generic `harvest_resource` formula (tier 2, shared
with the other twenty-five resource crops) and attaches the bone-meal Part to it. **No new
runtime rule**: the formula and its 16 runtime tests were already there; the family's red proof is
the in-game phase below (the same shape slices 25/26/31/32 recorded - a pinning unit test that
passes immediately would prove nothing).

*TDD red (hosted, harness first):* branch prepared at `a91e8ba` (the honey phase added to
`tools/e2e.sh` and the summary line, no content), run **50661398210** (push-triggered,
ubuntu-24.04), conclusion **failure**: the ladder was green (`unit.log` 16 passed) and the e2e
failed exactly at the new honey phase - `FAIL: cannot give mysticalagriculture:honey_seeds` +
`EXIT:1` - with every earlier phase green (`wheat control PASS` last). Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50661398210/`.

*Hosted proof (Tier G primary; green).* Run **50664876200** @ `7d13758` (push-triggered,
ubuntu-24.04), conclusion **success**, `SHOT_GATE=PASS frames=23`; ladder fmt/unit (16 passed)/
clippy (0 warnings)/package-build/package-2/check/fits/native-build all `EXIT:0`;
`package-manifest.txt` records `BUILD_CMP=identical` (both sha256 `4ee555e3…`), `SDK_PIN=7ec3f5b…`,
`CHECK_EXIT=0`, `FITS_EXIT=0`. Exact parsed lines: `honey_seeds on farmland ->
mysticalagriculture:honey_crop[age=0]`; `honey growth PASS after 520 ticks: age 0->7`;
`{"scenario":"honey age=7","block":"minecraft:air","block_before":"mysticalagriculture:honey_crop[age=7]","drops":{"mysticalagriculture:honey_essence":1,"mysticalagriculture:honey_seeds":1}}`
with `honey loot PASS: age 7 -> 1 honey_essence + 1 honey_seeds, 0 agglomeratio`; young crop
`{"scenario":"honey age=0",...}` with `honey young PASS: age 0 -> 0 honey_essence + 1 honey_seeds`;
recipes `1 honey bottle + 1 honeycomb -> honey_agglomeratio (2x2)`,
`1 honey bottle + 1 honey block -> nothing (not honeycomb)`,
`4 prudentium essence + 4 honey_agglomeratio + 1 prosperity seed base -> honey_seeds`,
`4 prudentium essence + 4 prismarine_agglomeratio + 1 prosperity seed base -> nothing (not the
honey agglomeratio)`, `3 honey essence (top row) -> 6 minecraft:honeycomb (essence conversion)`,
`2 honey essence (short top row) -> nothing`, `1 glass bottle + 1 honey essence -> honey_bottle
(essence conversion)`, `1 glass bottle + 1 inferium essence -> nothing (not honey essence)`;
`recipe PASS: … honey_agglomeratio (honey bottle + honeycomb 2x2), honey_seeds (shaped, material
mysticalagriculture:honey_agglomeratio, tier-2 E prudentium_essence), honey essence -> 6 honeycomb
/ 1 honey bottle, …`; the summary line reads `a honey crop planted on farmland[moisture=7] grew
0->7 and dropped 1 honey_essence + 1 honey_seeds (0 agglomeratio), its young crop 1 honey_seeds
and no essence`; final `PASS:` + `EXIT:0`. Inverted SELFTEST leg `EXIT:1` (the honey assertion is
the first inverted one): `(selftest, must fail) (selftest: must fail) asserting the honey age-7
crop dropped no honey_essence` then `FAIL: the honey age-7 crop dropped 1 honey_essence (selftest
expects 0); observed drops: {"mysticalagriculture:honey_essence":1,"mysticalagriculture:honey_seeds":1}`.
Mirrored: `ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50664876200/`.

*Package duty.* The hosted workflow built the package twice byte-identically
(`BUILD_CMP=identical`, both sha256 `4ee555e3…`, SDK pin `7ec3f5b…`) and `gh-slice.sh mirror`
deployed that verified artifact to the port root: **0.2.30, 224,127 B, sha256
`4ee555e377dd473341a7b58c172fba440c092822d4778e43769b928b137cbce5`** (597 entries; inner
`horizon-mod.toml` and `Cargo.toml` both 0.2.30; hosted check/fits `EXIT:0`). The port README and
manifest description were prepared on the branch before the run (the 2026-12-17 owner ruling:
push README, never rebuild on the host), so `verify-sdk-package.py` reads "package matches the
tree" (1/1, 16 tests, clippy 0 warnings).

Coverage added: honey crop block tested (planting on farmland[moisture=7], growth 0->7,
ripe/young survival breaks); honey essence tested (ripe drop + the two conversions); honey seeds
tested (planting, ripe/young drops, crafted with prudentium essence); honey agglomeratio item
tested (crafted from honey bottles and honeycomb, consumed; honey-block control empty); honey seed
recipe tested (output + consumption + prismarine-agglomeratio control); the two honey-essence
conversions tested (6 honeycomb / 1 honey bottle + short-row and wrong-essence controls); honey
loot fallback table carried (native hook authoritative); infusion/reprocessor honey seed recipes
`blocked(custom recipe type)`.

Changelog 0.2.30 (for the publication): the tier-2 honey crop lands: honey seeds plant
`mysticalagriculture:honey_crop`, grow on farmland through the wheat template's ages and drop
the jar's honey essence and seeds. Its material is the mod's own honey agglomeratio (honey
bottles and honeycomb), its seed recipe uses prudentium essence (tier 2), and honey essence
converts into honeycomb or a honey bottle.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,verification-before-completion; BeautifulRust/rust-best-practices (slice 33 changed Rust glue only: honey routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 23 frame(s), sha256 b284dd82581023c53e957d7a95cd543116e884812aa022ef698708725e968de5 (honey; the other 22 hashes are in shots-50664876200/shots-manifest.txt), verdict recorded (all 23 frames read-open: a first-person End-arena view with the farmland plot, one mature Mystical Agriculture crop standing at age 7 with its own flower geometry over a green stem, the HUD and harness command feedback - consistent with the parsed <crop>[age=7] lines and the drop assertions; the honey frame shows the honey crop's orange/amber flower spikes. Species by flower colour: honey orange/amber, amethyst light purple, coal black, copper salmon, coral yellow-tan, deepslate dark grey, diamond cyan-teal, dye animated magenta/purple, emerald green, glowstone yellow-brown, gold golden-yellow, ice pale blue, iron pale grey, lapis blue, nature green, nether dark red, netherite dark, nether quartz white, obsidian dark purple, prismarine pale teal, redstone dark red, sculk dark blue-green, wood brown-gold; the red "Could not set the block" chat lines are the harness's plot-refill attempts against occupied cells, not an assertion failure), PNGs deleted

CI: backend=github (push-triggered run=50664876200 on ubuntu-24.04; the dispatch route probe printed ROUTE_DECISION backend=github kind=full runner_label=ubuntu-24.04 and then refused admission on an open GitHub circuit, while the push-triggered twin ran - a push trigger has no ROUTE_DECISION line, and the watcher status records backend=github); single backend: no other backend tried (the red run 50661398210 ran on the same backend)

## Next slice

- **Family:** the next resource crop whose prerequisites this package carries - re-derive the
  candidate list from the jar at the gate (`ModCrops.java` resource crops whose seed recipe's tier
  essence, material and crafting seed are all carried). In `ModCrops` order after honey: END
  (`end_agglomeratio`, tier FOUR) and EXPERIENCE (`experience_agglomeratio`, tier FOUR) are the
  next non-mob rows whose material is a mod-own agglomeratio; the AMETHYST row after honey is
  already carried, and the MOB rows are blocked on the soul jar. The gate reads each
  agglomeratio craft and conversion set from the jar before choosing.
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps
  bullet, updated by slice 33; twenty-six resource crops carried.)
- **Tier fit:** content/machines; `harvest_resource` covers the drop formula with the crop's
  tier, tier-4 essence (imperium) and farmland are carried, so only the crop assets, the
  agglomeratio item + craft, its seed recipe and its essence conversions are new.
- **In-game assertion:** plant `<crop>_seeds` on `minecraft:farmland[moisture=7]` inside the
  watered plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain
  `mysticalagriculture:<crop>_essence` >= 1 and `<crop>_seeds` >= 1 (and 0 agglomeratio); craft
  the agglomeratio from the jar's recipe, then the seed recipe (4 imperium essence + 4
  agglomeratio + 1 prosperity seed base) with consumption asserted and a wrong-material control
  empty; each essence conversion from the jar with a short-pattern control; `SELFTEST=1` expects
  0 `<crop>` essence and must fail EXIT:1 naming the observed drops.

## Slice 34 - tier-4 end crop/essence/seeds (0.2.31)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/gate-endcrop.log`).*
Scoped goal quoted from the notes tail `## Next slice` (the brief
`var/migration/brief-slice-mysticalagriculture-topup.md` names the same family): "the next resource
crop whose prerequisites this package carries - re-derive the candidate list from the jar
(`ModCrops.java` resource crops whose seed recipe's tier essence, material and crafting seed are
all carried); in ModCrops order after honey: END (`end_agglomeratio`, tier FOUR)". Licence MIT
rank 0 (`licence-gate` exit 0: "mysticalagriculture: MIT  status=ported -> dispatchable");
`dispatch-gate` exit 0 ("OURS on main (status=ported): publish an Update, never an Add"). Registry
`main` head at the gate: **0.2.29**, with **open PR #3437** carrying **0.2.30**
(`submit/mysticalagriculture-0.2.30`, created 2026-12-20T20:05:33Z) -> **0.2.31 verified unused**
before the bump. Delivered package at the gate: 0.2.30, 224,127 B, sha256
`4ee555e377dd473341a7b58c172fba440c092822d4778e43769b928b137cbce5`; manifest already names the
live pin `7ec3f5b46c…`/`e59da909…` -> **no recut**. No other live session owned the port.

*Candidate choice (re-derived from the jar, not the brief's set).* In `ModCrops.java` order after
the last carried crop (HONEY, :40): END (:69, tier FOUR, material the mod's own
`mysticalagriculture:end_agglomeratio`), then EXPERIENCE (:70, a component-carrying capsule),
the MOB rows (soul jar not ported) and rows whose material tag no carried content provides.
END is the first candidate whose prerequisites this package carries: its agglomeratio craft is
vanilla items (end stone x2, chorus fruit, purpur block), its seed recipe's E is imperium
essence (tier FOUR, carried since slice 6) and S is prosperity_seed_base (carried), and its
end-essence conversion reads only vanilla end stone.

*Jar re-derivation (do-not-invent rule).* `ModCrops.java:69` `END = new Crop(...,
CropTier.FOUR, CropType.RESOURCE, LazyIngredient.item("mysticalagriculture:end_agglomeratio"))`;
`CropRegistry` gives it the default `MysticalCropBlock` (generic formula);
`ModCorePlugin.java:44` pins `CropTier.FOUR` to **`imperium_essence`** (and imperium farmland).
Jar files present (per-file inventory in the gate log):
`blockstates/end_crop.json` (726 B), `models/block/end_crop.json` (149 B),
`models/item/{end_agglomeratio,end_essence,end_seeds}.json` (111/124/120 B),
`textures/block/flower/end_flower.png` (471 B),
`textures/item/{end_agglomeratio,essence/end_essence,seeds/end_seeds}.png`
(179/320/245 B, **no `.mcmeta`**), `recipe/end_agglomeratio.json`
(2x2 `SC/PS` = end stone, chorus fruit, purpur block, end stone),
`recipe/seed/crafting/end.json` (`MEM/ESE/MEM`) and **one** end-essence conversion
(`essence/minecraft/end_stone.json`, eight-essence ring -> 24 end stone). The other two
`ender_*` conversions (`ender_eye`, `ender_pearl`) are keyed on **enderman/blaze essence**, i.e.
mob crops the soul jar blocks -> `blocked(mob crop enderman/blaze not carried)`, not this
family. The jar ships **no** `end_crop` loot table -> the plain-farmland fallback is generated
(the native hook is authoritative). Still blocked: `blocked(custom recipe type
mysticalagriculture:infusion)` and `…:reprocessor` for the end seed recipes (machines not
ported); cruxes unchanged (no base-mod caller, `Crop.java:511`). No upstream defect found in
this family: the tier-4 essence resolution, the generic drop formula, the agglomeratio craft
and the end-stone conversion are internally consistent.

*Subset carried:* `end_crop` block, `end_seeds`/`end_essence`/`end_agglomeratio` items, the
flower/stem assets, the agglomeratio craft, the seed recipe (material the mod's own
`mysticalagriculture:end_agglomeratio`, E `imperium_essence`) and the end-stone conversion,
all generated by `tools/carry_content.py` (red: `--check` 21 pending; green: 608 files, 0
pending, jar sha1 `4a774506…`; `tools/data_shape.py --data data` 162/162). Rust changed
(glue only): `runtime` gained the three id constants (`END_CROP`/`_ESSENCE`/`_SEEDS`) and
`support.rs` routes `end_crop` through the generic `harvest_resource` formula (tier 4, shared
with the other twenty-six resource crops) and attaches the bone-meal Part to it. **No new
runtime rule**: the formula and its 16 runtime tests were already there; the family's red
proof is the in-game phase below (the same shape slice 33 recorded - a pinning unit test
that passes immediately would prove nothing).

*TDD red (hosted, harness first):* branch at `c46d398` (the end phase added to
`tools/e2e.sh`, the craft cases and the summary lines, no content), run **50675103704**
(push-triggered, ubuntu-24.04), conclusion **failure**: the ladder was green
(`unit.log` 16 passed) and the e2e failed exactly at the new end phase -
`FAIL: cannot give mysticalagriculture:end_seeds` + `EXIT:1` - with every earlier
phase green. Mirrored: `ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50675103704/`.

*Hosted proof (Tier G primary; green).* Run **50676550539** @ `5e94535` (push-triggered,
ubuntu-24.04), conclusion **success**, `SHOT_GATE=PASS frames=24`; ladder fmt/unit (16
passed)/clippy (0 warnings)/package-build/package-2/check/fits/native-build all `EXIT:0`;
`package-manifest.txt` records `BUILD_CMP=identical` (both sha256 `be1703bc…`),
`SDK_PIN=7ec3f5b…`, `CHECK_EXIT=0`, `FITS_EXIT=0`. Exact parsed lines:
`end_seeds on farmland -> mysticalagriculture:end_crop[age=0]`;
`end growth PASS after 180 ticks: age 0->7`;
`{"scenario":"end age=7","block":"minecraft:air","block_before":"mysticalagriculture:end_crop[age=7]","drops":{"mysticalagriculture:end_essence":1,"mysticalagriculture:end_seeds":1}}`
with `end loot PASS: age 7 -> 1 end_essence + 1 end_seeds, 0 agglomeratio`; young crop
`{"scenario":"end age=0",...}` with `end young PASS: age 0 -> 0 end_essence + 1 end_seeds`;
recipes `1 end stone + 1 chorus fruit + 1 purpur block + 1 end stone -> end_agglomeratio (2x2)`,
`1 end stone + 1 chorus fruit + 1 purpur block + 1 purpur pillar -> nothing (not end stone)`,
`4 imperium essence + 4 end_agglomeratio + 1 prosperity seed base -> end_seeds`,
`8 end essence (ring) -> 24 minecraft:end_stone (essence conversion)`,
`7 end essence (short ring) -> nothing`; `recipe PASS: … end_agglomeratio (end stone + chorus
fruit + purpur block 2x2), end_seeds (shaped, material mysticalagriculture:end_agglomeratio,
tier-4 E imperium_essence), end essence -> 24 end stone, …`; the final `PASS:` line ends
`EXIT:0`. Inverted SELFTEST leg `EXIT:1` (the end assertion is the first inverted one):
`(selftest, must fail) (selftest: must fail) asserting the end age-7 crop dropped no end_essence`
then `FAIL: the end age-7 crop dropped 1 end_essence (selftest expects 0); observed drops:
{"mysticalagriculture:end_essence":1,"mysticalagriculture:end_seeds":1}`.
Mirrored: `ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50676550539/`.

*Package duty.* The hosted workflow built the package twice byte-identically
(`BUILD_CMP=identical`, both sha256 `be1703bc…`, SDK pin `7ec3f5b…`) and `gh-slice.sh mirror`
deployed that verified artifact to the port root: **0.2.31, 231,102 B, sha256
`be1703bc341b9a16309a0693333c56a8d753b6ecb3bc3ee19e20c11f57ae14bf`** (617 entries; inner
`horizon-mod.toml` and `Cargo.toml` both 0.2.31; hosted check/fits `EXIT:0`). The port README and
manifest description were prepared on the branch before the run (the 2026-12-17 owner ruling:
push README, never rebuild on the host), so `verify-sdk-package.py` reads "package matches the
tree" (1/1, 16 tests, clippy 0 warnings).

*Coverage added (this slice's families).*

| Family | Status |
|---|---|
| end crop block: planting on farmland[moisture=7], growth 0->7, ripe/young survival breaks | tested - native leg |
| end essence: ripe drop + the end-stone conversion (ring -> 24, short ring empty) | tested - native leg + craft_check |
| end seeds: planting, ripe/young drops, crafted with imperium essence + end agglomeratio | tested - native leg + craft_check |
| end agglomeratio item: crafted from end stone, chorus fruit and purpur block (consumed); purpur-pillar control empty | tested - craft_check |
| end seed recipe: output + consumption + honey-agglomeratio control | tested - craft_check |
| end loot fallback table | carried - native hook authoritative |
| infusion/reprocessor end seed recipes | blocked(custom recipe type) |
| ender_pearl/ender_eye conversions | blocked(mob crop enderman/blaze not carried) |

Changelog 0.2.31 (for the publication): the tier-4 end crop lands: end seeds plant
`mysticalagriculture:end_crop`, grow on farmland through the wheat template's ages and drop
the jar's end essence and seeds. Its material is the mod's own end agglomeratio (end stone,
chorus fruit, purpur block), its seed recipe uses imperium essence (tier 4), and end essence
converts into end stone.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,verification-before-completion; BeautifulRust/rust-best-practices (slice 34 changed Rust glue only: end routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 24 frame(s), sha256 ee5728dd90cda49b40a420ef1b179ca6f5d2c6938baac66bccfab18d34acb4ef (end; the other 23 hashes are in shots-50676550539/shots-manifest.txt), verdict recorded (all 24 frames read-open: a first-person End-arena view with the farmland plot, one mature Mystical Agriculture crop standing at age 7 with its own flower geometry over a green stem, the HUD and harness command feedback - consistent with the parsed <crop>[age=7] lines and the drop assertions; the end frame shows the end crop's pale cream/yellow flower. Species by flower colour: end pale cream, honey orange/amber, coral yellow-tan, nether dark red, dye animated magenta/purple, nature green, prismarine pale teal, amethyst light purple, coal black, copper salmon, deepslate dark grey, diamond cyan-teal, emerald green, glowstone yellow-brown, gold golden-yellow, ice pale blue, iron pale grey, lapis blue, netherite dark, nether quartz white, obsidian dark purple, redstone dark red, sculk dark blue-green, wood brown-gold; the red "Could not set the block" chat lines are the harness's plot-refill attempts against occupied cells, not an assertion failure), PNGs deleted

CI: backend=github (push-triggered run=50676550539 on ubuntu-24.04; the dispatch probe printed ROUTE_DECISION backend=github kind=full runner_label=ubuntu-24.04 and then ROUTE_ADMISSION allowed=no reason=queue-backlog, while the push-triggered run for the same branch ran - a push trigger has no ROUTE_DECISION line, and the watcher status records backend=github); single backend: no other backend tried (the red run 50675103704 ran on the same backend)

## Next slice

- **Family:** EXPERIENCE (`ModCrops.java:70`, tier FOUR, material the mod's own
  `mysticalagriculture:experience_capsule` carrying `ExperienceCapsuleUtils.makeComponentMap`
  of XP points), the next non-mob resource row after END. Re-derive at the gate: the capsule
  item and its craft (`recipe/experience_capsule.json`), the droplet conversion
  (`recipe/essence/minecraft/experience_droplet.json`), the tier-4 essence (imperium) and the
  prosperity seed base must all be carried first.
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps
  bullet, updated by slice 34; twenty-seven resource crops carried.)
- **Tier fit:** content/machines; `harvest_resource` covers the drop formula with the crop's
  tier, tier-4 essence (imperium) and farmland are carried, so only the crop assets, the
  capsule item with its component map, its craft, the seed recipe and its conversions are new.
  The capsule is a **component-carrying stack**, the measured platform trap
  (`AGENT_MOD_STRUCTURE.md` §10: `native_count_items` sees only plain stacks), so the harness
  must read the slot directly instead of counting items.
- **In-game assertion:** plant `experience_seeds` on `minecraft:farmland[moisture=7]` inside
  the watered plot, grow to age 7, survival-break and assert parsed `ctl break` drops contain
  `mysticalagriculture:experience_essence` >= 1 and `experience_seeds` >= 1; craft the
  experience capsule from the jar's recipe and read the component-carrying stack back from
  its slot; craft the seed recipe (4 imperium essence + 4 capsules + 1 prosperity seed base)
  with consumption asserted and a wrong-material control empty; each essence conversion from
  the jar with a short-pattern control; `SELFTEST=1` expects 0 experience essence and must
  fail EXIT:1 naming the observed drops.

## Slice 35 - tier-4 experience crop/essence/seeds, the capsule material and its typed ingredient (0.2.32)

*Gate (the orchestrator's, re-run here).* Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0
("OURS on main (status=ported): publish an Update, never an Add"). Registry `main` head at the gate:
**0.2.29**, with **open PR #3437** carrying **0.2.31** (`submit/mysticalagriculture-0.2.30`, created
2026-12-20T20:05:33Z) -> **0.2.32 verified unused** before the bump. Delivered package at the gate:
0.2.31, 231,102 B, sha256 `be1703bc341b9a16309a0693333c56a8d753b6ecb3bc3ee19e20c11f57ae14bf`;
the manifest already names the live pin `7ec3f5b46c…`/`e59da909…` -> **no recut**. No other live
session owned the port.

*Candidate choice (re-derived from the jar, not the brief's set).* In `ModCrops.java` order after
the last carried crop (END, :69): EXPERIENCE (:70, tier FOUR, material the mod's own
`mysticalagriculture:experience_capsule` carrying `ExperienceCapsuleUtils.makeComponentMap(1200)`
of XP points). The MOB rows after it need the soul jar (not carried). EXPERIENCE is the first
candidate whose prerequisites this package carries: its seed recipe's E is imperium essence (tier
FOUR, carried since slice 6), S is prosperity_seed_base (carried), and the capsule craft's soulium
ingot and soul glass are carried as items by this slice.

*Jar re-derivation (do-not-invent rule).* `ModCrops.java:70` `EXPERIENCE = new Crop(..., CropTier.FOUR,
CropType.RESOURCE, LazyIngredient.item("mysticalagriculture:experience_capsule",
ExperienceCapsuleUtils.makeComponentMap(ExperienceCapsuleUtils.MAX_XP_POINTS)))`;
`ExperienceCapsuleUtils.MAX_XP_POINTS = 1200`; `ModCorePlugin.java:44` pins `CropTier.FOUR` to
`imperium_essence` (and imperium farmland). `ExperienceCapsuleItem` is `stacksTo(1)` with the
component defaulting to 0; its `use` fills from / empties into the player's XP (needs the player's XP
progress reads). Jar files present: `blockstates/experience_crop.json`, `models/block/experience_crop.json`,
`models/item/{experience_seeds,experience_essence,experience_droplet}.json`, the ten
`experience_capsule_1..10` fill-override models, `textures/block/flower/experience_flower.png`,
`textures/item/{seeds/experience_seeds,essence/experience_essence,experience_droplet}.png`,
`textures/item/experience_capsule.png` (+ `experience_capsule_inner_1..10`),
`recipe/experience_capsule.json` (`S/GG/S` = 2 soulium ingot + 2 soul glass),
`recipe/essence/minecraft/experience_droplet.json` (eight-essence ring -> 8 droplets),
`recipe/experience_bottle.json` (glass bottle + droplet), `recipe/seed/crafting/experience.json`
(`MEM/ESE/MEM`). `recipe/seed/{infusion,reprocessor}/experience.json` are
`blocked(custom recipe type mysticalagriculture:infusion|reprocessor)` (machines not ported). The jar
ships no experience-crop loot table, so the plain-farmland fallback is generated (the native hook is
authoritative). No upstream defect found in this family.

*The capsule material: a typed ingredient, not a raw component patch (platform finding).*
`LazyIngredient.item(name, components)` in the jar wraps a `DataComponentIngredient`, whose check is
`value.equals(stack.get(type))` on the `int` component. Carried as a `neoforge:components`
ingredient it cannot ever match a real capsule at this pin: JSON numbers convert to the **smallest**
NBT width (`horizon-core/src/json_nbt.rs` `integer_tag`: 1200 -> `Short`), while a stack's own
component written by a command (or by any Rust fill) is an `Int`, and `component_equal` compares the
raw tags. The port therefore expresses the material as its own ingredient kind
(`mysticalagriculture:experience_capsule` with `xp`), answered by the `ingredient` (load: the one
item) and `ingredient_test` (match: read the XP from the stack's own component patch and compare it
**by value** across NBT widths, the SDK's own guidance for custom numeric data). This is the closest
supported API with the difference stated; the capsule craft's second capsule (max stack 1) is proved
as a singleton.

*Subset carried:* `experience_crop` block, `experience_seeds`/`experience_essence`/
`experience_droplet`/`experience_capsule` items, `soulium_ingot` and `soul_glass` as items (the
capsule craft's ingredients; their acquisition paths are not this slice), the flower and seed
textures, the capsule craft, the typed seed recipe, the droplet conversion and the bottle recipe,
all generated by `tools/carry_content.py` (red: `--check` 36 pending; green: 643 files, 0 pending,
jar sha1 `4a774506…`; `tools/data_shape.py --data data` 167/167, extended to accept a typed
ingredient object as a 26.3 shape). The capsule's item model is generated as its base layer only:
the jar's ten `fill` overrides are legacy predicates this pin's item models do not read (gap).

*Rust:* `runtime` gained the three id constants and the capsule rule
`capsule_matches_xp(required, carried)` (exact value, bounded by 1200) with its unit test (17 tests
now, from 16); `support.rs` routes `experience_crop` through the generic `harvest_resource`
formula (tier 4), attaches the bone-meal Part to it, and implements the two ingredient halves;
`lib.rs` declares `component_types` (the XP component), `ingredient` and `ingredient_test`.

*TDD red (harness first, hosted).* Branch at `f11d07f` (the experience phase and its craft cases,
no content), run **50689240519** (push-triggered, ubuntu-24.04), conclusion **failure**: the ladder
was green (`unit.log` 16 passed) and the e2e failed exactly at the new experience phase -
`FAIL: cannot give mysticalagriculture:experience_seeds` + `EXIT:1` - with every earlier phase
green. Mirrored: `ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50689240519/`.

*Iterations before the green (all recorded, none a product failure after the first).*
**50709156835**: the experience crop legs passed (`experience growth PASS after 160 ticks: age 0->7`,
`experience loot PASS: age 7 -> 1 experience_essence + 1 experience_seeds, 0 capsule`); craft_check
failed on two harness defects - the capsule craft placed soul glass in row 0 instead of row 1
(`S/GG/S`), and the capsule control was written as `check()` instead of `empty_control()`.
**50737451332**: with both fixed and the typed ingredient in place, the 1200-XP seed craft, the
droplet conversion and the bottle all passed, but an older take-path case flaked under hosted load
(`8 wood_essence + 1 coal essence -> 12 charcoal: the crafted stack reached the inventory as 0;
ingredients left over`); the take path now retries the two clicks, bounded, and verifies the counts.
**50735763518**: the ladder's `fmt --check` broke one chain of mine; rustfmt's exact output was
applied. The ladder was otherwise green in each (`fmt EXIT:0`, clippy 0 warnings).

*Hosted proof (Tier G primary; green).* Run **50748801981** @ `bfd0f54`, push-triggered on
ubuntu-24.04, conclusion **success**, `SHOT_GATE=PASS frames=25`; ladder fmt `EXIT:0`, unit
**17 passed**, clippy **0 warnings**, package build x2 (`BUILD_CMP=identical`), `check EXIT:0`, `fits
EXIT:0`; `package-manifest.txt`: `PACKAGE_SIZE=245926`,
`PACKAGE_SHA256=1d695f16c7cd47b5a30fd87863204b3717faa2f191521df05d101207c3c266c0`,
`SDK_PIN=7ec3f5b46c2cd06bff377e8080bffef3e7edff19`. Exact parsed lines:
`experience_seeds on farmland -> mysticalagriculture:experience_crop[age=0]`;
`experience growth PASS after 120 ticks: age 0->7`;
`{"scenario":"experience age=7",...,"drops":{"mysticalagriculture:experience_essence":1,"mysticalagriculture:experience_seeds":1}}`
with `experience loot PASS: age 7 -> 1 experience_essence + 1 experience_seeds, 0 capsule`;
young crop `experience young PASS: age 0 -> 0 experience_essence + 1 experience_seeds`; the craft
cases `2 soulium ingot + 2 soul glass ( S /G G/ S ) -> experience_capsule`,
`4 imperium essence + 4 experience capsules (1200 xp) + 1 prosperity seed base -> experience_seeds`,
`4 imperium essence + 4 experience capsules (0 xp) + ... -> nothing (xp component required)`,
`8 experience essence (ring) -> 8 experience droplets`, `7 experience essence (short ring) -> nothing`,
`1 glass bottle + 1 experience droplet -> experience_bottle`,
`1 glass bottle + 1 experience essence -> nothing (not the droplet)`; the final `PASS:` line ends
`EXIT:0`. Inverted SELFTEST leg `EXIT:1` (the experience assertion is the first inverted one):
`(selftest, must fail) asserting the experience age-7 crop dropped no experience_essence` then
`FAIL: the experience age-7 crop dropped 1 experience_essence (selftest expects 0); observed drops:
{"mysticalagriculture:experience_essence":1,"mysticalagriculture:experience_seeds":1}`.
Mirrored: `ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50748801981/`.

*Package duty.* The hosted workflow built the package twice byte-identically and `gh-slice.sh
mirror` deployed the verified artifact to the port root: **0.2.32, 245,926 B, sha256
`1d695f16c7cd47b5a30fd87863204b3717faa2f191521df05d101207c3c266c0`** (inner `horizon-mod.toml` and
`Cargo.toml` both 0.2.32; hosted check/fits `EXIT:0`).

*Coverage added (this slice's families).*

| Family | Status |
|---|---|
| experience crop block: planting on farmland[moisture=7], growth 0->7, ripe/young survival breaks | tested - native leg |
| experience essence: ripe drop + the droplet conversion (ring -> 8, short ring empty) | tested - native leg + craft_check |
| experience seeds: planting, ripe/young drops, crafted with the 1200-XP capsule + imperium essence | tested - native leg + craft_check |
| experience capsule item: crafted from soulium ingot + soul glass (consumed); wrong-glass control empty; singleton; XP component read back from its slot | tested - craft_check |
| experience droplet and experience bottle: crafted (consumed); wrong-essence control empty | tested - craft_check |
| experience capsule XP component | declared by `component_types`; item default 0; read by value in the typed ingredient |
| capsule fill/empty use | blocked(no-player-experience-read) - the pin has `give_experience_points`/`set_experience_points`/`give_levels` but no player XP progress read |
| capsule XP pickup from orbs | not ported - `experience_orb_pickup` exists at this pin; next slice |
| experience droplet use (spawns an orb) | not ported - `LevelRef::award_experience` exists; next slice |
| capsule fill display (ten `fill` overrides) | not ported - the pin's item models do not read legacy overrides |
| soulium ingot / soul glass acquisition | not ported - their recipes belong to the soul family; the items are carried for the capsule craft |
| experience seed infusion/reprocessor recipes | blocked(custom recipe type) |
| experience crop loot fallback table | carried - native hook authoritative |

Changelog 0.2.32 (for the publication): the tier-4 experience crop lands: experience seeds plant
`mysticalagriculture:experience_crop`, grow on farmland through the wheat template's ages and drop
the jar's experience essence and seeds. Its material is the mod's component-carrying experience
capsule (crafted from soulium ingot and soul glass; its XP component is declared by this mod and
matched by value by the mod's own ingredient kind), its seed recipe uses imperium essence (tier 4),
and experience essence converts into droplets, which brew into experience bottles.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,verification-before-completion; BeautifulRust/rust-best-practices (slice 35: the typed ingredient glue in support.rs, the capsule rule and its test in runtime.rs)

Visual: screenshots read-open 25 frame(s), sha256 7dc5f184756fd6871d52ad11d0b44e3017dac241870172bd7b8f13a3a370e252 (experience; the other 24 hashes are in shots-50748801981/shots-manifest.txt), verdict recorded (all 25 frames read-open: a first-person End-arena view with the wet farmland plot, one mature Mystical Agriculture crop standing at age 7 with its own flower geometry over a green stem, the HUD and harness command feedback - consistent with the parsed <crop>[age=7] lines and the drop assertions; the experience frame shows the experience crop's pale yellow-green flower and the held experience seeds. The red "Could not set the block" chat lines are the harness's plot-refill attempts against occupied cells, not an assertion failure), PNGs deleted

CI: backend=github (push-triggered run=50748801981 on ubuntu-24.04; dispatch printed ROUTE_DECISION backend=github kind=full runner_label=ubuntu-24.04 but the shared queue circuit refused admission; first tried circle -> failed: HTTP 403 on pipeline dispatch for AdLf0208/mystical_agriculture (no pipeline created); fallback github); the green run is the push-triggered one and the watcher status records backend=github

## Next slice

- **Family:** AIR (`ModCrops.java:12`, `CropTier.ELEMENTAL` - its essence is inferium essence and its farmland inferium farmland, `ModCorePlugin.java:40` - material the mod's own `mysticalagriculture:air_agglomeratio` (`recipe/air_agglomeratio.json` is a 2x2 of glass bottle, gravel, dirt and clay ball, all vanilla; re-derive the rest at the gate), the first row of the ELEMENTAL block at the top of `ModCrops`.
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet, updated by slice 35; twenty-eight resource crops carried.)
- **Tier fit:** content/machines; `harvest_resource` covers the drop formula with the crop's tier (ELEMENTAL's index 1), inferium essence and farmland are carried, so only the crop assets, the agglomeratio craft, the seed recipe and its conversions are new.
- **In-game assertion:** plant `air_seeds` on `minecraft:farmland[moisture=7]`, grow to age 7, survival-break and assert parsed `ctl break` drops contain `mysticalagriculture:air_essence` >= 1 and `air_seeds` >= 1; craft the air agglomeratio (glass bottle + gravel + dirt + clay ball) with a wrong-material control empty; craft the seed recipe (4 inferium essence + 4 agglomeratio + 1 prosperity seed base) with consumption asserted; each air-essence conversion from the jar with a short-pattern control; `SELFTEST=1` expects 0 air essence and must fail EXIT:1 naming the observed drops.

## Slice 36 - the first ELEMENTAL crop, air, and the tier-1 elemental rule (0.2.33)

*Gate (the orchestrator's, re-run here).* Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0
("OURS on main (status=ported): publish an Update, never an Add"). Registry `main` head at the
gate: **0.2.29**, with **open PR #3437** carrying **0.2.31** (`submit/mysticalagriculture-0.2.30`,
created 2026-12-20T20:05:33Z) -> **0.2.33 verified unused** before the bump (0.2.32 is the
delivered package of slice 35, not on main and not in an open PR). Delivered package at the gate:
0.2.32, 245,926 B, sha256 `1d695f16c7cd47b5a30fd87863204b3717faa2f191521df05d101207c3c266c0`; the
manifest already names the live pin `7ec3f5b46c…`/`e59da909…` -> **no recut**. No other live session
owned the port.

*Candidate choice (re-derived from the jar, not the brief's set).* `ModCrops.java` opens with the
ELEMENTAL block (:12-15: AIR, EARTH, WATER, FIRE), before INFERIUM (:17); AIR is the first row and
every prerequisite this package carries: its material's craft is vanilla items, its seed recipe's
E is inferium essence (elemental tier value 1) and S is prosperity_seed_base (carried).

*Jar re-derivation (do-not-invent rule).* `ModCrops.java:12`
`AIR = new Crop(MysticalAgriculture.resource("air"), CropTier.ELEMENTAL, CropType.RESOURCE,
CropTextures.ELEMENTAL_CROP_TEXTURES, 0xDAD64D, LazyIngredient.item("mysticalagriculture:air_agglomeratio"))`;
`CropTier.java:15` `ELEMENTAL = new CropTier(..., 1, ...)` (value **1**); `ModCorePlugin.java:40-41`
`CropTier.ELEMENTAL.setFarmland(INFERIUM_FARMLAND).setEssence(INFERIUM_ESSENCE)` - so the elemental
tier's essence is **inferium essence** and its effective farmland is **inferium farmland**, the same
draws as tier ONE; `CropRegistry.java:126` gives AIR the plain `MysticalCropBlock` (generic
`harvest_resource` formula, harvest item its own `air_essence` registered per crop at
`CropRegistry.java:143-152`). Jar files present (per-file inventory read at the gate):
`blockstates/air_crop.json` (726 B), `models/block/air_crop.json` (144 B, parent
`mystical_resource_crop_7`, flower `block/flower_ingot`), `models/item/{air_agglomeratio,air_essence,air_seeds}.json`
(113/118/119 B), `recipe/air_agglomerato` = `air_agglomeratio.json` (2x2 `IG/DC` = glass bottle,
gravel / dirt, clay ball), `recipe/seed/crafting/air.json` (`MEM/ESE/MEM`),
`recipe/seed/{infusion,reprocessor}/air.json` (blocked, machines). The textures are the shared
ELEMENTAL blanks, not per-crop art: `textures/block/flower_ingot.png`,
`textures/item/essence_flame.png`, `textures/item/mystical_seeds.png`,
`textures/item/blank_agglomeratio.png` (none animated). The jar ships **no** `air_crop` loot table
(drops are code) -> the plain-farmland fallback is generated (the native hook is authoritative), and
**no air-essence conversion**: `air_essence` is only an awakening-altar input (a machine this package
does not port; `recipe/awakened_supremium_*` / `gear/awakened_supremium_*`), so the slice's
"each air-essence conversion" resolves to none in the jar. No upstream defect found in this family:
the elemental tier's essence/farmland resolution, the generic drop formula and the two crafts are
internally consistent.

*Subset carried:* `air_crop` block, `air_seeds`/`air_essence`/`air_agglomeratio` items, the shared
elemental flower/essence/seed/agglomeratio textures, the agglomeratio craft and the seed recipe
(material the mod's own `air_agglomeratio`, E `inferium_essence` because ELEMENTAL is value 1), all
generated by `tools/carry_content.py` (red: `--check` 20 pending; green: **662 files, 0 pending**, jar
sha1 `4a774506…`; `tools/data_shape.py --data data` **170/170**). Rust changed (glue only):
`runtime` gained the three id constants (`AIR_CROP`/`AIR_ESSENCE`/`AIR_SEEDS`) and `support.rs` routes
`air_crop` through the generic `harvest_resource` formula with **tier 1** (the elemental tier's value,
its farmland inferium's) and attaches the bone-meal Part to it. **No new runtime rule**: the formula
and its 17 runtime tests were already there; the family's red proof is the in-game phase below (the
same shape slices 33-35 recorded - a pinning unit test that passes immediately would prove nothing).

*TDD red (hosted, harness first):* branch at `856a338` (the air phase added to `tools/e2e.sh`, the
craft cases and the summary lines, no content), run **50766264421** (push-triggered, ubuntu-24.04),
conclusion **failure**: the ladder was green (`unit.log` **17 passed**, fmt/clippy `EXIT:0`) and the
e2e failed exactly at the new air phase - `FAIL: cannot give mysticalagriculture:air_seeds` +
`EXIT:1` - with every earlier phase green. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50766264421/`.

*Hosted proof (Tier G primary; green).* Run **50770576957** @ `ceeaa88` (push-triggered,
ubuntu-24.04), conclusion **success**, `SHOT_GATE=PASS frames=26`; ladder fmt `EXIT:0`, unit
**17 passed**, clippy **0 warnings**, package build x2 (`BUILD_CMP=identical`), `check EXIT:0`,
`fits EXIT:0`; `package-manifest.txt`: `PACKAGE_SIZE=253840`,
`PACKAGE_SHA256=082ce1d71e51e679fcf522f490a90ad367a8cb85a61f9824bbbff629a6c9b86b`,
`SDK_PIN=7ec3f5b46c2cd06bff377e8080bffef3e7edff19`. Exact parsed lines:
`air_seeds on farmland -> mysticalagriculture:air_crop[age=0]`;
`air growth PASS after 220 ticks: age 0->7`;
`{"scenario":"air age=7","block":"minecraft:air","block_before":"mysticalagriculture:air_crop[age=7]","drops":{"mysticalagriculture:air_essence":1,"mysticalagriculture:air_seeds":1}}`
with `air loot PASS: age 7 -> 1 air_essence + 1 air_seeds, 0 agglomeratio`; young crop
`{"scenario":"air age=0","block":"minecraft:air","block_before":"mysticalagriculture:air_crop[age=0]","drops":{"mysticalagriculture:air_seeds":1}}`
with `air young PASS: age 0 -> 0 air_essence + 1 air_seeds`; the craft cases
`1 glass bottle + 1 gravel + 1 dirt + 1 clay ball -> air_agglomeratio (2x2)`,
`1 glass bottle + 1 sand + 1 dirt + 1 clay ball -> nothing (not gravel)`,
`4 inferium essence + 4 air_agglomeratio + 1 prosperity seed base -> air_seeds`,
`4 prudentium essence + 4 air_agglomeratio + 1 prosperity seed base -> nothing (elemental essence is inferium)`;
the final `PASS:` line ends `EXIT:0`. Inverted SELFTEST leg `EXIT:1` (the air assertion is the first
inverted one): `(selftest, must fail) asserting the air age-7 crop dropped no air_essence` then
`FAIL: the air age-7 crop dropped 1 air_essence (selftest expects 0); observed drops:
{"mysticalagriculture:air_essence":1,"mysticalagriculture:air_seeds":1}`. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50770576957/`.

*Package duty.* The hosted workflow built the package twice byte-identically and `gh-slice.sh mirror`
deployed the verified artifact to the port root: **0.2.33, 253,840 B, sha256
`082ce1d71e51e679fcf522f490a90ad367a8cb85a61f9824bbbff629a6c9b86b`** (671 entries; inner
`horizon-mod.toml` and `Cargo.toml` both 0.2.33; hosted check/fits `EXIT:0`).

*Coverage added (this slice's families).*

| Family | Status |
|---|---|
| air crop block: planting on farmland[moisture=7], growth 0->7, ripe/young survival breaks | tested - native leg |
| air essence: ripe drop, young drop 0; harvest item is air_essence not the agglomeratio | tested - native leg |
| air seeds: planting, ripe/young drops, crafted with inferium essence + air agglomeratio | tested - native leg + craft_check |
| air agglomeratio item: crafted from glass bottle, gravel, dirt, clay ball (consumed); sand control empty | tested - craft_check |
| air seed recipe: output + consumption + prudentium-essence control empty (elemental E is inferium) | tested - craft_check |
| elemental tier rule: value 1, essence inferium, farmland inferium | tested in game - the tier-1 draw (on inferium farmland the +0.1 effective bonus applies, unit-tested) |
| air loot fallback table | carried - native hook authoritative |
| air-essence conversion | not ported - none exists in the jar (air_essence is an awakening-altar input, machine not ported) |
| infusion/reprocessor air seed recipes | blocked(custom recipe type) |

Changelog 0.2.33 (for the publication): the first ELEMENTAL crop lands - air. Air seeds plant
`mysticalagriculture:air_crop`, grow on farmland through the wheat template's ages and drop the
jar's air essence and seeds. Its material is the air agglomeratio (glass bottle, gravel, dirt, clay
ball); the elemental tier resolves to inferium essence and inferium farmland, so its seed recipe
uses inferium essence. The jar ships no air-essence conversion.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 36 changed Rust glue only: air routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 26 frame(s), sha256 18075398e8e8e4f2ba393a7e6e6013cf329a72e91bc846f79543e92ce9d3dfaf (air; the other 25 hashes are in shots-50770576957/shots-manifest.txt), verdict recorded (all 26 frames read-open: first-person End-arena views over the wet farmland plot with the HUD, the held seeds and harness command feedback; 24 clearly show the mature age-7 crop with its own flower over the green stem - the air frame shows the elemental pale spiky flower; the iron and nether frames are dark, the crop not clearly identifiable (camera/light), and the gold frame is partly obscured by the Ender Dragon's magenta particles - frame-quality observations, not contradictions of the parsed [age=7]/drop lines. The red "Could not set the block" chat lines are the harness's plot-refill attempts against occupied cells, not an assertion failure), PNGs deleted, verdict text in ports/_shared/evidence/mysticalagriculture/shots-50770576957/VERDICT-run-50770576957.txt

CI: backend=github (push-triggered run=50770576957 on ubuntu-24.04; a push trigger carries no ROUTE_DECISION line and the watcher status records backend=github); single backend: no other backend tried (the red run 50766264421 ran on the same backend)

## Slice 37 - the second ELEMENTAL crop, earth (0.2.34)

*Gate (the orchestrator's, re-run here).* Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0
("OURS on main (status=ported): publish an Update, never an Add"). Registry `main` head at the
gate: **0.2.29**, with **open PR #3437** carrying **0.2.32** (branch `submit/mysticalagriculture-0.2.30`,
created 2026-12-20T20:05:33Z, updated 2026-12-21T10:57:48Z) -> **0.2.34 verified unused** before the
bump (0.2.33 is this package's predecessor, slice 36, queued for that PR; neither is on main).
Delivered package at the gate: 0.2.33, 253,840 B, sha256
`082ce1d71e51e679fcf522f490a90ad367a8cb85a61f9824bbbff629a6c9b86b`; the manifest already names the
live pin `7ec3f5b46c…`/`e59da909…` -> **no recut**. No other live session owned the port.

*Candidate choice (re-derived from the jar, not the brief's set).* `ModCrops.java` opens with the
ELEMENTAL block (:12-15: AIR, EARTH, WATER, FIRE), before INFERIUM (:17); EARTH is the second row
and every prerequisite this package carries: its material's craft is vanilla items, its seed
recipe's E is inferium essence (elemental tier value 1) and S is prosperity_seed_base (carried).

*Jar re-derivation (do-not-invent rule).* `earth` is the same plain `MysticalCropBlock` as air
(generic `harvest_resource` formula, harvest item its own `earth_essence`). Jar files present:
`blockstates/earth_crop.json` (728 B), `models/block/earth_crop.json` (144 B, parent
`mystical_resource_crop_7`, flower `block/flower_ingot`), `models/item/{earth_agglomeratio,
earth_essence,earth_seeds}.json` (113/118/119 B), `recipe/earth_agglomeratio.json` (2x2 `IG/DC` =
short grass, gravel / dirt, clay ball), `recipe/seed/crafting/earth.json` (`MEM/ESE/MEM`),
`recipe/seed/{infusion,reprocessor}/earth.json` (blocked, machines). The textures are the shared
ELEMENTAL blanks already carried (flower_ingot, essence_flame, mystical_seeds,
blank_agglomeratio; none animated). The jar ships **no** `earth_crop` loot table (drops are code)
-> the plain-farmland fallback is generated (the native hook is authoritative), and **no
earth-essence conversion**: `earth_essence` is only an awakening-altar input (a machine this
package does not port), so the slice's "each earth-essence conversion" resolves to none in the jar.
No upstream defect found in this family.

*Subset carried:* `earth_crop` block, `earth_seeds`/`earth_essence`/`earth_agglomeratio` items, the
agglomeratio craft and the seed recipe (material the mod's own `earth_agglomeratio`, E
`inferium_essence` because ELEMENTAL is value 1), all generated by `tools/carry_content.py` (red:
`--check` 16 pending; green: **677 files, 0 pending**, jar sha1 `4a774506…`; `tools/data_shape.py
--data data` **173/173**). Rust changed (glue only): `runtime` gained the three id constants
(`EARTH_CROP`/`EARTH_ESSENCE`/`EARTH_SEEDS`), `support.rs` registered them, attached the bone-meal
Part, added `earth_crop` to the `age_in` name chain and routed it through the generic
`harvest_resource` formula with **tier 1**. **No new runtime rule**: the formula and its 17
runtime tests were already there; the family's red proof is the in-game phase below (the same
shape slices 33-36 recorded - a pinning unit test that passes immediately would prove nothing).

*TDD red (hosted, harness first):* branch at `5a711e4` (the earth phase added to `tools/e2e.sh`,
the craft cases and the summary lines, no content), run **50796792201** (push-triggered,
ubuntu-24.04), conclusion **failure**: the ladder was green (`unit.log` **17 passed**, fmt/clippy
`EXIT:0`) and the e2e failed exactly at the new earth phase - `FAIL: cannot give
mysticalagriculture:earth_seeds` + `EXIT:1` - with every earlier phase green. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50796792201/`.

*Hosted proof (Tier G primary; green).* Run **50799396756** @ `08493f5` (push-triggered,
ubuntu-24.04), conclusion **success**, `SHOT_GATE=PASS frames=27`; ladder fmt `EXIT:0`, unit
**17 passed**, clippy **0 warnings**, package build x2 (`BUILD_CMP=identical`), `check EXIT:0`,
`fits EXIT:0`; `package-manifest.txt`: `PACKAGE_SIZE=258575`,
`PACKAGE_SHA256=0581ed4d12842df16e73548450786306000e7f4d141a8448eab7d0d8f020c220`,
`SDK_PIN=7ec3f5b46c2cd06bff377e8080bffef3e7edff19`. Exact parsed lines:
`earth_seeds on farmland -> mysticalagriculture:earth_crop[age=0]`;
`earth growth PASS after 220 ticks: age 0->7`;
`{"scenario":"earth age=7","block":"minecraft:air","block_before":"mysticalagriculture:earth_crop[age=7]","drops":{"mysticalagriculture:earth_essence":1,"mysticalagriculture:earth_seeds":1}}`
with `earth loot PASS: age 7 -> 1 earth_essence + 1 earth_seeds, 0 agglomeratio`; young crop
`{"scenario":"earth age=0","block":"minecraft:air","block_before":"mysticalagriculture:earth_crop[age=0]","drops":{"mysticalagriculture:earth_seeds":1}}`
with `earth young PASS: age 0 -> 0 earth_essence + 1 earth_seeds`; the craft cases
`1 short grass + 1 gravel + 1 dirt + 1 clay ball -> earth_agglomeratio (2x2)` ->
`{"count":1,"item":"mysticalagriculture:earth_agglomeratio","slot":200}`,
`1 short grass + 1 sand + 1 dirt + 1 clay ball -> nothing (not gravel)` -> `null`,
`4 inferium essence + 4 earth_agglomeratio + 1 prosperity seed base -> earth_seeds` ->
`{"count":1,"item":"mysticalagriculture:earth_seeds","slot":200}`,
`4 prudentium essence + 4 earth_agglomeratio + 1 prosperity seed base -> nothing (elemental essence is inferium)`
-> `null`; the final `PASS:` line ends `EXIT:0`. Inverted SELFTEST leg `EXIT:1` (the earth
assertion is the first inverted one): `(selftest, must fail) asserting the earth age-7 crop dropped
no earth_essence` then `FAIL: the earth age-7 crop dropped 1 earth_essence (selftest expects 0);
observed drops: {"mysticalagriculture:earth_essence":1,"mysticalagriculture:earth_seeds":1}`.
Mirrored: `ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50799396756/`.

*Package duty.* The hosted workflow built the package twice byte-identically and `gh-slice.sh
mirror` deployed the verified artifact to the port root: **0.2.34, 258,575 B, sha256
`0581ed4d12842df16e73548450786306000e7f4d141a8448eab7d0d8f020c220`** (inner `horizon-mod.toml`
and `Cargo.toml` both 0.2.34; hosted check/fits `EXIT:0`).

*Coverage added (this slice's families).*

| Family | Status |
|---|---|
| earth crop block: planting on farmland[moisture=7], growth 0->7, ripe/young survival breaks | tested - native leg |
| earth essence: ripe drop, young drop 0; harvest item is earth_essence not the agglomeratio | tested - native leg |
| earth seeds: planting, ripe/young drops, crafted with inferium essence + earth agglomeratio | tested - native leg + craft_check |
| earth agglomeratio item: crafted from short grass, gravel, dirt, clay ball (consumed); sand control empty | tested - craft_check |
| earth seed recipe: output + consumption + prudentium-essence control empty (elemental E is inferium) | tested - craft_check |
| elemental tier rule: value 1, essence inferium, farmland inferium | tested in game - the tier-1 draw (on inferium farmland the +0.1 effective bonus applies, unit-tested) |
| earth loot fallback table | carried - native hook authoritative |
| earth-essence conversion | not ported - none exists in the jar (earth_essence is an awakening-altar input, machine not ported) |
| infusion/reprocessor earth seed recipes | blocked(custom recipe type) |

Changelog 0.2.34 (for the publication): the second ELEMENTAL crop lands - earth. Earth seeds plant
`mysticalagriculture:earth_crop`, grow on farmland through the wheat template's ages and drop the
jar's earth essence and seeds. Its material is the earth agglomeratio (short grass, gravel, dirt,
clay ball); the elemental tier resolves to inferium essence and inferium farmland, so its seed
recipe uses inferium essence. The jar ships no earth-essence conversion.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 37 changed Rust glue only: earth routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 27 frame(s), sha256 09316c7a7c26f17db6eab265718e690c28e17664a029ddc53affe6c54df03242 (earth; the other 26 hashes are in shots-50799396756/shots-manifest.txt), verdict recorded (all 27 frames read-open: first-person End-arena views over the wet farmland plot with the HUD, the held seeds and harness command feedback; the mature age-7 crops show the green stem and their own flowers - the new earth frame shows the ELEMENTAL pale spiky flower over the green stem, matching its parsed age=7/drop lines; coal/iron/obsidian/redstone are partly obscured by the Ender Dragon's magenta particles, netherite's flower is cropped at the top edge and wood is dark (frame-quality observations, not contradictions of the parsed [age=7]/drop lines); the red "Could not set the block" chat lines are the harness's plot-refill attempts against occupied cells), PNGs deleted, verdict text in ports/_shared/evidence/mysticalagriculture/shots-50799396756/VERDICT-run-50799396756.txt

CI: backend=github (push-triggered run=50799396756 on ubuntu-24.04; a push trigger carries no ROUTE_DECISION line and the watcher status records backend=github); single backend: no other backend tried (the red run 50796792201 ran on the same backend)

## Next slice

- **Family:** WATER (`ModCrops.java:14`, `CropTier.ELEMENTAL` - essence inferium, farmland inferium,
  material the mod's own `mysticalagriculture:water_agglomeratio`, `recipe/water_agglomeratio.json`
  is a 2x2 of water bucket, gravel, dirt and clay ball), the third row of the ELEMENTAL block.
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet,
  updated by slice 37; thirty resource crops carried.)
- **Tier fit:** content/machines; `harvest_resource` covers the drop formula with the elemental
  tier's value 1, inferium essence and farmland are carried, so only the crop assets, the
  agglomeratio craft, the seed recipe and its (nonexistent) conversions are new.
- **In-game assertion:** plant `water_seeds` on `minecraft:farmland[moisture=7]`, grow to age 7,
  survival-break and assert parsed `ctl break` drops contain `mysticalagriculture:water_essence` >= 1
  and `water_seeds` >= 1; craft the water agglomeratio (water bucket + gravel + dirt + clay ball)
  with a wrong-material control empty; craft the seed recipe (4 inferium essence + 4 agglomeratio +
  1 prosperity seed base) with consumption asserted; `SELFTEST=1` expects 0 water essence and must
  fail EXIT:1 naming the observed drops.
## Slice 38 - the third ELEMENTAL crop, water (0.2.35)

*Gate (the orchestrator's, re-run here).* Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0
("OURS on main (status=ported): publish an Update, never an Add"). Registry `main` head at the
gate: **0.2.29**, with **open PR #3437** carrying **0.2.34** (`submit/mysticalagriculture-0.2.30`,
"Update mysticalagriculture 0.2.34") -> **0.2.35 verified unused** before the bump. Delivered
package at the gate: 0.2.35, 263,643 B, sha256
`9c53391871b3397badfd85d4f0770d7e7c02a7e1762fbf226a8bd9a5603d1c3a`; the manifest already names
the live pin `7ec3f5b46c…`/`e59da909…` -> **no recut**. No other live session owned the port.

*Candidate choice (re-derived from the jar, not the brief's set).* `ModCrops.java` opens with
the ELEMENTAL block (:12-15: AIR, EARTH, WATER, FIRE), before INFERIUM (:17); WATER is the third
row and every prerequisite this package carries: its material's craft is vanilla items, its
seed recipe's E is inferium essence (elemental tier value 1) and S is prosperity_seed_base
(carried).

*Jar re-derivation (do-not-invent rule).* `ModCrops.java:14` WATER with `CropTier.ELEMENTAL`
and material `LazyIngredient.item("mysticalagriculture:water_agglomeratio")`;
`CropTier.java:15` `ELEMENTAL` value **1**; `ModCorePlugin.java:40-41` elemental essence =
inferium essence, farmland = inferium farmland; `CropRegistry` gives WATER the plain
`MysticalCropBlock` (generic `harvest_resource` formula, harvest item its own `water_essence`).
Jar files present: `blockstates/water_crop.json`, `models/block/water_crop.json` (parent
`mystical_resource_crop_7`), `models/item/{water_agglomeratio,water_essence,water_seeds}.json`,
`recipe/water_agglomeratio.json` (2x2 water bucket/gravel/dirt/clay ball),
`recipe/seed/crafting/water.json` (`MEM/ESE/MEM`), `recipe/seed/{infusion,reprocessor}/water.json`
(blocked, machines), and - unlike air/earth - **one water-essence conversion**
`recipe/essence/minecraft/water_bucket.json` (four essence around a bucket -> a water bucket).
The textures are the shared ELEMENTAL blanks already carried (flower_ingot, essence_flame,
mystical_seeds, blank_agglomeratio). The jar ships **no** `water_crop` loot table (drops are
code) -> the plain-farmland fallback is generated (the native hook is authoritative). No
upstream defect found in this family.

*Subset carried:* `water_crop` block, `water_seeds`/`water_essence`/`water_agglomeratio` items,
the agglomeratio craft, the seed recipe (material the mod's own `water_agglomeratio`, E
`inferium_essence` because ELEMENTAL is value 1) and the water-essence -> water-bucket
conversion, all generated by `tools/carry_content.py` (green: **693 files, 0 pending**, jar
sha1 `4a774506…`; `tools/data_shape.py --data data` **177/177**). Rust changed (glue only):
`runtime` gained the three id constants (`WATER_CROP`/`WATER_ESSENCE`/`WATER_SEEDS`),
`support.rs` registered them, attached the bone-meal Part, added `water_crop` to the `age_in`
name chain and routed it through the generic `harvest_resource` formula with **tier 1** (the
elemental tier's value, its farmland inferium's). **No new runtime rule**: the formula and its
17 runtime tests were already there; the family's red proof is the in-game phase below (the
same shape slices 33-37 recorded).

*TDD red (hosted, harness first):* the branch carried the water phase in `tools/e2e.sh` and
the craft cases in `tools/craft_check.py`, with no content or Rust. Run **50821208792**
(push-triggered, ubuntu-24.04), conclusion **failure**: the ladder was green (`unit.log` **17
passed**, fmt/clippy `EXIT:0`) and the e2e failed exactly at the new water phase -
`FAIL: cannot give mysticalagriculture:water_seeds` + `EXIT:1` - with every earlier phase
green. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50821208792/`.

*Harness cell.* Run **50841802874** then failed at the plant click on the first chosen cells
(`plant: interact mysticalagriculture:water_seeds on 42,2 failed` x5 ->
`FAIL: cannot click farmland with mysticalagriculture:water_seeds`): a harness cell collision,
not a product failure - the phase moved to x=44/45 z=3 (first used by the much later
ice/wood legs). No product change.

*Hosted proof (Tier G primary; green).* Run **50921478953** @ `a4783d6` (push-triggered,
ubuntu-24.04), conclusion **success**, `SHOT_GATE=PASS frames=28`; ladder fmt `EXIT:0`, unit
**17 passed**, clippy **0 warnings**, package build x2 (`BUILD_CMP=identical`), `check EXIT:0`,
`fits EXIT:0`; `package-manifest.txt`: `PACKAGE_SIZE=263643`,
`PACKAGE_SHA256=9c53391871b3397badfd85d4f0770d7e7c02a7e1762fbf226a8bd9a5603d1c3a`,
`SDK_PIN=7ec3f5b46c2cd06bff377e8080bffef3e7edff19`. Exact parsed lines:
`water_seeds on farmland -> mysticalagriculture:water_crop[age=0]`;
`water growth PASS after 220 ticks: age 0->7`;
`{"scenario":"water age=7","block":"minecraft:air","block_before":"mysticalagriculture:water_crop[age=7]","drops":{"mysticalagriculture:water_essence":1,"mysticalagriculture:water_seeds":1}}`
with `water loot PASS: age 7 -> 1 water_essence + 1 water_seeds, 0 agglomeratio`; young crop
`{"scenario":"water age=0","block":"minecraft:air","block_before":"mysticalagriculture:water_crop[age=0]","drops":{"mysticalagriculture:water_seeds":1}}`
with `water young PASS: age 0 -> 0 water_essence + 1 water_seeds`; the craft cases
`1 water bucket + 1 gravel + 1 dirt + 1 clay ball -> water_agglomeratio (2x2)` ->
`{"count":1,"item":"mysticalagriculture:water_agglomeratio","slot":200}`,
`1 bucket + 1 gravel + 1 dirt + 1 clay ball -> nothing (not water bucket)` -> `null`,
`4 inferium essence + 4 water_agglomeratio + 1 prosperity seed base -> water_seeds` ->
`{"count":1,"item":"mysticalagriculture:water_seeds","slot":200}`,
`4 prudentium essence + 4 water_agglomeratio + 1 prosperity seed base -> nothing (elemental essence is inferium)`
-> `null`,
`4 water essence + 1 bucket -> water_bucket (essence conversion)` ->
`{"count":1,"item":"minecraft:water_bucket","slot":200}`,
`3 water essence (short ring) + 1 bucket -> nothing` -> `null`; the final `PASS:` line ends
`EXIT:0`. Inverted SELFTEST leg `EXIT:1`: `(selftest, must fail) asserting the water age-7 crop
dropped no water_essence` then `FAIL: the water age-7 crop dropped 1 water_essence (selftest
expects 0); observed drops:
{"mysticalagriculture:water_essence":1,"mysticalagriculture:water_seeds":1}`. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50921478953/`.

*SELFTEST ordering follow-up.* The preceding green run **50852481227** @ `5f560c95` (same
package bytes, `SHOT_GATE=PASS frames=28`) exited 1 on its inverted leg but named the
**earth** assertion, because earth ran before water and the harness supports only the generic
`SELFTEST=1`. The water phase was moved ahead of earth - the established pattern, each new
family is the first inverted assertion - and the pipeline re-run (run 50921478953 above,
whose inverted leg names the water drops). Harness only: the package bytes are unchanged.

*Package duty.* The hosted workflow built the package twice byte-identically and
`gh-slice.sh mirror` deployed the verified artifact to the port root: **0.2.35, 263,643 B,
sha256 `9c53391871b3397badfd85d4f0770d7e7c02a7e1762fbf226a8bd9a5603d1c3a`** (702 entries; inner
`horizon-mod.toml` and `Cargo.toml` both 0.2.35; hosted check/fits `EXIT:0`).

*Coverage added (this slice's families).*

| Family | Status |
|---|---|
| water crop block: planting on farmland[moisture=7], growth 0->7, ripe/young survival breaks | tested - native leg |
| water essence: ripe drop, young drop 0; harvest item is water_essence not the agglomeratio | tested - native leg |
| water seeds: planting, ripe/young drops, crafted with inferium essence + water agglomeratio | tested - native leg + craft_check |
| water agglomeratio item: crafted from water bucket, gravel, dirt, clay ball (consumed); bucket control empty | tested - craft_check |
| water seed recipe: output + consumption + prudentium-essence control empty (elemental E is inferium) | tested - craft_check |
| water-essence conversion -> water bucket; short-ring control empty | tested - craft_check |
| elemental tier rule: value 1, essence inferium, farmland inferium | tested in game - the tier-1 draw |
| water loot fallback table | carried - native hook authoritative |
| infusion/reprocessor water seed recipes | blocked(custom recipe type) |

Changelog 0.2.35 (for the publication): the third ELEMENTAL crop lands - water. Water seeds
plant `mysticalagriculture:water_crop`, grow on farmland through the wheat template's ages and
drop the jar's water essence and seeds. Its material is the water agglomeratio (water bucket,
gravel, dirt, clay ball); the elemental tier resolves to inferium essence and inferium
farmland, so its seed recipe uses inferium essence. Unlike air and earth, water essence also
converts back to a water bucket (four essence around a bucket).

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 38 changed Rust glue only: water routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 28 frame(s), sha256 0a09dd9fe5012876bf86220a07441c898361af7bab2af3e0abeacbb63b8794d5 (water; the other 27 hashes are in shots-50921478953/shots-manifest.txt), verdict recorded (all 28 frames read-open: first-person End-arena views over the wet farmland plot with the HUD, the held seeds and harness command feedback; every crop frame shows the mature age-7 crop with its own flower over the green stem - the new water frame shows the ELEMENTAL pale spiky flower, matching its parsed age=7/drop lines and the inverted FAIL line; coral/ice/iron/nether/obsidian frames are partly obscured by the Ender Dragon's magenta particles, netherite's flower is cropped at the top edge and experience is dark but visible - frame-quality observations, not contradictions of the parsed [age=7]/drop lines; the red "Could not set the block" chat lines are the harness's plot-refill attempts against occupied cells, not an assertion failure), PNGs deleted, verdict text in ports/_shared/evidence/mysticalagriculture/shots-50921478953/VERDICT-run-50921478953.txt

CI: backend=github (push-triggered run=50921478953 on ubuntu-24.04; a push trigger carries no ROUTE_DECISION line and the watcher status records backend=github); single backend: no other backend tried (the red run 50821208792 ran on the same backend)

## Next slice

- **Family:** FIRE (`ModCrops.java:15`, `CropTier.ELEMENTAL` - essence inferium, farmland inferium,
  material the mod's own fire agglomeratio, its 2x2 craft, seed recipe and any fire-essence
  conversions; the fourth and last row of the ELEMENTAL block).
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet,
  updated by slice 38; thirty-one resource crops carried.)
- **Tier fit:** content/machines; `harvest_resource` covers the drop formula with the elemental
  tier's value 1, inferium essence and farmland are carried, so only the crop assets, the
  agglomeratio craft, the seed recipe and its conversions are new.
- **In-game assertion:** plant `fire_seeds` on `minecraft:farmland[moisture=7]`, grow to age 7,
  survival-break and assert parsed `ctl break` drops contain `mysticalagriculture:fire_essence` >= 1
  and `fire_seeds` >= 1; craft the fire agglomeratio with a wrong-material control empty; craft the
  seed recipe (4 inferium essence + 4 agglomeratio + 1 prosperity seed base) with consumption
  asserted; `SELFTEST=1` expects 0 fire essence and must fail EXIT:1 naming the observed drops.

## Slice 39 - the fourth and last ELEMENTAL crop, fire (0.2.36)

*Gate (the orchestrator's, re-run here).* Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0
("OURS on main (status=ported): publish an Update, never an Add"). Registry `main` head at the
gate: **0.2.29**, with **open PR #3437** carrying **0.2.34** (`submit/mysticalagriculture-0.2.30`,
"Update mysticalagriculture 0.2.34") -> **0.2.36 verified unused** before the bump (0.2.35 is this
package's predecessor, slice 38, queued for that PR; neither is on main). Delivered package at the
gate: 0.2.35, 263,643 B, sha256 `9c53391871b3397badfd85d4f0770d7e7c02a7e1762fbf226a8bd9a5603d1c3a`;
the manifest already names the live pin `7ec3f5b46c…`/`e59da909…` -> **no recut**. No other live
session owned the port.

*Candidate choice (re-derived from the jar, not the brief's set).* `ModCrops.java` opens with the
ELEMENTAL block (AIR, EARTH, WATER, FIRE), before INFERIUM; FIRE is the fourth and last row and
every prerequisite this package carries: its material's craft is vanilla items, its seed recipe's
E is inferium essence (elemental tier value 1) and S is prosperity_seed_base (carried).

*Jar re-derivation (do-not-invent rule).* The upstream clone
(`ports/_shared/upstream/mysticalagriculture`, `1.21` branch, commit
`f38a092852538905de72a999f462936b71181554` = Release 8.0.29) was read fresh:
`ModCrops.java:26` `FIRE = new Crop(..., CropTier.ELEMENTAL, CropType.RESOURCE,
CropTextures.ELEMENTAL_CROP_TEXTURES, 0xDA4D4D, LazyIngredient.item("mysticalagriculture:fire_agglomeratio"))`;
`CropTier.java:15` `ELEMENTAL` value **1**; `ModCorePlugin.java:40` elemental essence =
inferium essence, farmland = inferium farmland; `CropRegistry` gives FIRE the plain
`MysticalCropBlock` (generic `harvest_resource` formula, harvest item its own `fire_essence`).
Jar files present: `blockstates/fire_crop.json` (727 B), `models/block/fire_crop.json` (144 B,
parent `mystical_resource_crop_7`, flower `block/flower_ingot`),
`models/item/{fire_agglomeratio,fire_essence,fire_seeds}.json` (113/118/119 B),
`recipe/fire_agglomeratio.json` (2x2 lava bucket/gravel/dirt/clay ball),
`recipe/seed/crafting/fire.json` (`MEM/ESE/MEM`), `recipe/seed/{infusion,reprocessor}/fire.json`
(blocked, machines). The textures are the shared ELEMENTAL blanks already carried
(flower_ingot, essence_flame, mystical_seeds, blank_agglomeratio; none animated). The jar ships
**no** `fire_crop` loot table (drops are code) -> the plain-farmland fallback is generated (the
native hook is authoritative). Unlike air/earth, and like water, the jar has fire-essence
conversions: **six** - lava bucket (4 essence around a bucket), sand (2 fire + 2 dirt essence ->
16), red sand (4 fire + 2 dirt -> 16), flint (2 stone + 2 fire -> 8), tuff (4 stone + 1 fire ->
12) and soul sand (8 nether + 1 fire -> 16); every co-essence is carried, so all six are
carried and crafted in game. No upstream defect found in this family.

*Subset carried:* `fire_crop` block, `fire_seeds`/`fire_essence`/`fire_agglomeratio` items, the
agglomeratio craft, the seed recipe (material the mod's own `fire_agglomeratio`, E
`inferium_essence` because ELEMENTAL is value 1) and the six fire-essence conversions, all
generated by `tools/carry_content.py` (red: `--check` exit 1, 22 pending; green: **714 files,
0 pending**, jar sha1 `4a774506…`; `tools/data_shape.py --data data` **186/186**). Rust changed
(glue only): `runtime` gained the three id constants (`FIRE_CROP`/`FIRE_ESSENCE`/`FIRE_SEEDS`),
`support.rs` registered them, attached the bone-meal Part, added `fire_crop` to the `age_in`
name chain and routed it through the generic `harvest_resource` formula with **tier 1** (the
elemental tier's value, its farmland inferium's). **No new runtime rule**: the formula and its
17 runtime tests were already there; the family's red proof is the in-game phase below (the
same shape slices 33-38 recorded).

*TDD red (hosted, harness first):* the branch carried the fire phase in `tools/e2e.sh` and
the craft cases in `tools/craft_check.py`, with no content or Rust. Run **50947999722**
(push-triggered, ubuntu-24.04), conclusion **failure**: the ladder was green (`unit.log`
**17 passed**, fmt/clippy `EXIT:0`) and the e2e failed exactly at the new fire phase -
`FAIL: cannot give mysticalagriculture:fire_seeds` + `EXIT:1` - with every earlier phase
green. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50947999722/`.

*Hosted proof (Tier G primary; green).* Run **50951877465** @ `6101f3a` (push-triggered,
ubuntu-24.04), conclusion **success**, `SHOT_GATE=PASS frames=29`; ladder fmt `EXIT:0`, unit
**17 passed**, clippy **0 warnings**, package build x2 (`BUILD_CMP=identical`), `check EXIT:0`,
`fits EXIT:0`; `package-manifest.txt`: `PACKAGE_SIZE=270424`,
`PACKAGE_SHA256=dc1418a9efa2e6d086770579ea159101ab7ba01ff2ad2e1414f64111e677248a`,
`SDK_PIN=7ec3f5b46c2cd06bff377e8080bffef3e7edff19`. Exact parsed lines:
`fire_seeds on farmland -> mysticalagriculture:fire_crop[age=0]`;
`fire growth PASS after 220 ticks: age 0->7`;
`{"scenario":"fire age=7","block":"minecraft:air","block_before":"mysticalagriculture:fire_crop[age=7]","drops":{"mysticalagriculture:fire_essence":1,"mysticalagriculture:fire_seeds":1}}`
with `fire loot PASS: age 7 -> 1 fire_essence + 1 fire_seeds, 0 agglomeratio`; young crop
`{"scenario":"fire age=0","block":"minecraft:air","block_before":"mysticalagriculture:fire_crop[age=0]","drops":{"mysticalagriculture:fire_seeds":1}}`
with `fire young PASS: age 0 -> 0 fire_essence + 1 fire_seeds`; the craft cases
`1 lava bucket + 1 gravel + 1 dirt + 1 clay ball -> fire_agglomeratio (2x2)`,
`4 inferium essence + 4 fire_agglomeratio + 1 prosperity seed base -> fire_seeds`,
`4 fire essence + 1 bucket -> lava_bucket (essence conversion)`,
`2 fire essence + 2 dirt essence -> 16 sand (essence conversion)`,
`4 fire essence + 2 dirt essence -> 16 red sand (essence conversion)`,
`2 stone essence + 2 fire essence -> 8 flint (essence conversion)`,
`4 stone essence + 1 fire essence -> 12 tuff (essence conversion)`,
`8 nether essence + 1 fire essence -> 16 soul sand (essence conversion)`, with the controls
`1 bucket + 1 gravel + 1 dirt + 1 clay ball -> nothing (not lava bucket)`,
`4 prudentium essence + 4 fire_agglomeratio + 1 prosperity seed base -> nothing (elemental essence is inferium)`,
`3 fire essence (short ring) + 1 bucket -> nothing` and
`2 fire essence + 2 inferium essence -> nothing (not dirt essence)` all `null`; the final
`PASS:` line ends `EXIT:0`. Inverted SELFTEST leg `EXIT:1` (the fire assertion is the first
inverted one): `(selftest, must fail) asserting the fire age-7 crop dropped no fire_essence`
then `FAIL: the fire age-7 crop dropped 1 fire_essence (selftest expects 0); observed drops:
{"mysticalagriculture:fire_essence":1,"mysticalagriculture:fire_seeds":1}`. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50951877465/`.

*Package duty.* The hosted workflow built the package twice byte-identically and `gh-slice.sh
mirror` deployed the verified artifact to the port root: **0.2.36, 270,424 B, sha256
`dc1418a9efa2e6d086770579ea159101ab7ba01ff2ad2e1414f64111e677248a`** (inner `horizon-mod.toml`
and `Cargo.toml` both 0.2.36; hosted check/fits `EXIT:0`).

*Coverage added (this slice's families).*

| Family | Status |
|---|---|
| fire crop block: planting on farmland[moisture=7], growth 0->7, ripe/young survival breaks | tested - native leg |
| fire essence: ripe drop, young drop 0; harvest item is fire_essence not the agglomeratio | tested - native leg |
| fire seeds: planting, ripe/young drops, crafted with inferium essence + fire agglomeratio | tested - native leg + craft_check |
| fire agglomeratio item: crafted from lava bucket, gravel, dirt, clay ball (consumed); bucket control empty | tested - craft_check |
| fire seed recipe: output + consumption + prudentium-essence control empty (elemental E is inferium) | tested - craft_check |
| six fire-essence conversions (lava bucket, sand, red sand, flint, tuff, soul sand) + short-ring/wrong-material controls | tested - craft_check |
| elemental tier rule: value 1, essence inferium, farmland inferium | tested in game - the tier-1 draw |
| fire loot fallback table | carried - native hook authoritative |
| infusion/reprocessor fire seed recipes | blocked(custom recipe type) |

Changelog 0.2.36 (for the publication): the fourth and last ELEMENTAL crop lands - fire. Fire
seeds plant `mysticalagriculture:fire_crop`, grow on farmland through the wheat template's ages
and drop the jar's fire essence and seeds. Its material is the fire agglomeratio (lava bucket,
gravel, dirt, clay ball); the elemental tier resolves to inferium essence and inferium farmland,
so its seed recipe uses inferium essence. The ELEMENTAL block is complete (air, earth, water,
fire), and fire essence converts back to a lava bucket, sand, red sand, flint, tuff and soul
sand (six conversions with the already-carried essence).

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 39 changed Rust glue only: fire routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 29 frame(s), sha256 9215d3acf6e1ed2de559c4a7bc04e5723f8b3df114cbf5ee8f19d92a04fe99e9 (fire; the other 28 hashes are in shots-50951877465/shots-manifest.txt), verdict recorded (all 29 frames read-open: first-person End-arena views over the wet farmland plot with the HUD, the held seeds and harness command feedback; every crop frame shows the mature age-7 crop with its own flower over the green stem - the new fire frame shows the ELEMENTAL pale spiky flower, matching its parsed age=7/drop lines and the inverted FAIL line; netherite's flower is cropped at the top edge and a few frames are dim (frame-quality observations, not contradictions of the parsed [age=7]/drop lines); the red "Could not set the block" chat lines are the harness's plot-refill attempts against occupied cells, not an assertion failure), PNGs deleted, verdict text in ports/_shared/evidence/mysticalagriculture/shots-50951877465/VERDICT-run-50951877465.txt

CI: backend=github (push-triggered run=50951877465 on ubuntu-24.04; a push trigger carries no ROUTE_DECISION line and the watcher status records backend=github); single backend: no other backend tried (the red run 50947999722 ran on the same backend)

## Next slice

- **Family:** SOULIUM (`ModCrops.java` MYSTICAL AGRICULTURE block - `soulium` crop, tier FOUR, material the mod's own `mysticalagriculture:soulium_dust`, essence imperium, plus the jar's soulium-essence ring -> 4 soulium dust conversion).
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet, updated by slice 39; thirty-two resource crops carried.)
- **Tier fit:** content/machines; `harvest_resource` covers the drop formula with the crop's tier (FOUR), the soulium ingredient items (`soulium_ingot`, `soul_glass`) are already carried, and `soulium_dust` is the mod's own item, so its material has a real acquisition path in this package (the metal/gem COMMON crops' `c:` tags have no member in 26.3 and stay blocked like rubber).
- **In-game assertion:** plant `soulium_seeds` on `minecraft:farmland[moisture=7]`, grow to age 7, survival-break and assert parsed `ctl break` drops contain `mysticalagriculture:soulium_essence` >= 1 and `soulium_seeds` >= 1 (0 soulium dust); craft the seed recipe (4 imperium essence + 4 soulium dust + 1 prosperity seed base) with consumption asserted and a prudentium-essence control empty; craft the soulium-essence ring (8 essence -> 4 soulium dust) with a short-ring control empty; `SELFTEST=1` expects 0 soulium essence and must fail EXIT:1 naming the observed drops.

## Slice 40 - the tier-4 soulium crop (0.2.37)

*Gate (the orchestrator's, re-run here).* Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0
("OURS on main (status=ported): publish an Update, never an Add"). Registry `main` head at the
gate: **0.2.35** (GitHub `horizon-rust/horizon-mods`; PR **#3437** "Update mysticalagriculture
0.2.35" merged 2026-12-22T01:59:07Z), **no open submit PR** for the id, and **0.2.36 (slice 39) is
the delivered package queued for publication as a snapshot** -> **0.2.37 verified unused** before
the bump (the dispatch named 0.2.37 and instructed that 0.2.36 must not be rebuilt). Delivered
package at the gate: 0.2.36, 270,424 B, sha256 `dc1418a9…7248a` (its bytes were copied to
`/tmp/opencode/mysticalagriculture-0.2.36/` before the mirror replaced the port file); the
manifest already names the live pin `7ec3f5b46c…`/`e59da909…` -> **no recut**. No other live
session owned the port.

*Jar re-derivation (do-not-invent rule).* The upstream clone
(`ports/_shared/upstream/mysticalagriculture`, `1.21` branch, commit
`f38a092852538905de72a999f462936b71181554` = Release 8.0.29) was read fresh:
`ModCrops.java:110` `SOULIUM = new Crop(MysticalAgriculture.resource("soulium"),
CropTier.FOUR, CropType.RESOURCE, LazyIngredient.item("mysticalagriculture:soulium_dust"))`;
`CropTier.java:16` `FOUR` value **4**; `ModCorePlugin.java:44` tier FOUR essence =
imperium essence, farmland = imperium farmland; `CropRegistry` gives SOULIUM the plain
`MysticalCropBlock` (generic `harvest_resource` formula, harvest item its own
`soulium_essence`). Jar files present (per-file inventory read at the gate):
`blockstates/soulium_crop.json` (730 B), `models/block/soulium_crop.json` (153 B, parent
`mystical_resource_crop_7`), mature flower `textures/block/flower/soulium_flower.png`
(433 B), `models/item/{soulium_essence,soulium_seeds,soulium_dust}.json`,
`textures/item/essence/soulium_essence.png` (342 B), `textures/item/seeds/soulium_seeds.png`
(243 B), `textures/item/soulium_dust.png` (182 B), `recipe/seed/crafting/soulium.json`
(`MEM/ESE/MEM`), `recipe/essence/mysticalagriculture/soulium_dust.json` (eight-essence ring ->
4 soulium dust) and `recipe/seed/{infusion,reprocessor}/soulium.json` (blocked, machines).
The jar ships **no** `soulium_crop` loot table (drops are code) -> the plain-farmland
fallback is generated (the native hook is authoritative). No upstream defect found in this
family.

*Subset carried:* `soulium_crop` block, `soulium_seeds`/`soulium_essence`/`soulium_dust`
items, the flower/essence/seeds/dust assets, the seed recipe (material the mod's own
`soulium_dust`, E `imperium_essence` because the crop is tier FOUR) and the soulium-essence
ring, all generated by `tools/carry_content.py` (red: `--check` 20 pending; green: **733
files, 0 pending**, jar sha1 `4a774506…`; `tools/data_shape.py --data data` **189/189**).
Rust changed (glue only): `runtime` gained the three id constants
(`SOULIUM_CROP`/`SOULIUM_ESSENCE`/`SOULIUM_SEEDS`), `support.rs` registered them, attached
the bone-meal Part, added `soulium_crop` to the `age_in` name chain and routed it through
the generic `harvest_resource` formula with **tier 4**. **No new runtime rule**: the
formula and its 17 runtime tests were already there; the family's red proof is the in-game
phase (the same shape slices 33-39 recorded - a pinning unit test that passes immediately
would prove nothing).

*TDD red (hosted, harness first):* the branch at `625acfa` carried the soulium phase in
`tools/e2e.sh`, the craft cases in `tools/craft_check.py`, the summary lines and the version
bump to 0.2.37 (so the red run never rebuilt the queued 0.2.36 bytes), with no content or
Rust. Run **50972044921** (backend sengi, `sengi-basic-4-ubuntu-2404`), conclusion
**failure**: the ladder was green (fmt/unit/clippy/package-build/package-check/package-fits
`EXIT:0`) and the e2e failed exactly at the new soulium phase -
`FAIL: cannot give mysticalagriculture:soulium_seeds` + `EXIT:1` - with every earlier phase
green. Its text logs were downloaded by hand (never mirrored: the red run's ladder package
is 0.2.37 with old content and the mirror would have deployed it over the queued 0.2.36
delivered file) into
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50972044921/`.

*Hosted proof (Tier G primary; green).* Run **50973824487** @ `926692e` (branch
`test/github-actions-mysticalagriculture`), backend **sengi**
(`ROUTE_DECISION backend=sengi kind=full runner_label=sengi-basic-4-ubuntu-2404`; GitHub's
circuit was open on a queue-stalled run and Sengi was selected by the availability-aware
router), conclusion **success**, `SHOT_GATE=PASS frames=30`; ladder fmt `EXIT:0`, unit
**17 passed**, clippy **0 warnings**, package build x2 (`BUILD_CMP=identical`), `check
EXIT:0`, `fits EXIT:0`; `package-manifest.txt`: `PACKAGE_SIZE=277252`,
`PACKAGE_SHA256=c3fb46a50469fcb279eb6c98cf3dc373ddb6d6fed23ae10bafabc58cafe79b2f`,
`SDK_PIN=7ec3f5b46c2cd06bff377e8080bffef3e7edff19`. Exact parsed lines:
`soulium_seeds on farmland -> mysticalagriculture:soulium_crop[age=0]`;
`soulium growth PASS after 340 ticks: age 0->7`;
`{"scenario":"soulium age=7","block":"minecraft:air","block_before":"mysticalagriculture:soulium_crop[age=7]","drops":{"mysticalagriculture:soulium_essence":1,"mysticalagriculture:soulium_seeds":1}}`
with `soulium loot PASS: age 7 -> 1 soulium_essence + 1 soulium_seeds, 0 soulium dust`; young
crop `{"scenario":"soulium age=0","block":"minecraft:air","block_before":"mysticalagriculture:soulium_crop[age=0]","drops":{"mysticalagriculture:soulium_seeds":1}}`
with `soulium young PASS: age 0 -> 0 soulium_essence + 1 soulium_seeds`; the craft cases
`4 imperium essence + 4 soulium_dust + 1 prosperity seed base -> soulium_seeds` ->
`{"count": 1, "item": "mysticalagriculture:soulium_seeds", "slot": 200}`,
`4 prudentium essence + 4 soulium_dust + 1 prosperity seed base -> nothing (tier-4 essence is imperium)` -> `null`,
`8 soulium essence -> 4 soulium_dust (essence ring)` -> `{"count": 4, "item": "mysticalagriculture:soulium_dust", "slot": 200}`,
`7 soulium essence (short ring) -> nothing` -> `null`; the final `PASS:` line ends `EXIT:0`.
Inverted SELFTEST leg `EXIT:1` (the soulium assertion is the first inverted one):
`(selftest, must fail) asserting the soulium age-7 crop dropped no soulium_essence` then
`FAIL: the soulium age-7 crop dropped 1 soulium_essence (selftest expects 0); observed drops:
{"mysticalagriculture:soulium_essence":1,"mysticalagriculture:soulium_seeds":1}`. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50973824487/`; accepted
logs also at
`ports/_shared/evidence/mysticalagriculture/repin-7ec3f5b/e2e-{default,selftest}-50973824487.log`.

*Package duty.* The hosted workflow built the package twice byte-identically and
`gh-slice.sh mirror` deployed the verified artifact to the port root: **0.2.37, 277,252 B,
sha256 `c3fb46a50469fcb279eb6c98cf3dc373ddb6d6fed23ae10bafabc58cafe79b2f`** (742 entries;
inner `horizon-mod.toml` and `Cargo.toml` both 0.2.37; hosted check/fits `EXIT:0`;
`verify-sdk-package.py` 1/1).

*Coverage added (this slice's families).*

| Family | Status |
|---|---|
| soulium crop block: planting on farmland[moisture=7], growth 0->7, ripe/young survival breaks | tested - native leg |
| soulium essence: ripe drop, young drop 0; harvest item is soulium_essence not the dust | tested - native leg |
| soulium seeds: planting, ripe/young drops, crafted with imperium essence + soulium dust | tested - native leg + craft_check |
| soulium seed recipe: output + consumption + prudentium-essence control empty (tier-4 E is imperium) | tested - craft_check |
| soulium-essence ring -> 4 soulium dust; short-ring control empty | tested - craft_check |
| tier-4 draw: value 4, essence imperium, farmland imperium | tested in game - the tier-4 draw |
| soulium loot fallback table | carried - native hook authoritative |
| infusion/reprocessor soulium seed recipes | blocked(custom recipe type) |
| soulium ore/storage blocks, spawner and their recipes | not ported - later slices |

Changelog 0.2.37 (for the publication): the soulium crop lands - the MYSTICAL AGRICULTURE
block's own crop. Soulium seeds plant `mysticalagriculture:soulium_crop`, grow on farmland
through the wheat template's ages and drop the jar's soulium essence and seeds. Its material
is soulium dust (the mod's own item, crafted from eight soulium essence in a ring); the crop
is tier FOUR, so its seed recipe uses imperium essence. The infusion/reprocessor seed recipes
stay with the machines.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (slice 40 changed Rust glue only: soulium routing in support.rs + id constants in runtime.rs, no new runtime rule)

Visual: screenshots read-open 30 frame(s), sha256 69ab9b026e67222fdff6d4a8401bb1fcafc312e4ad2dbd791629f2ed55b221b4 (soulium; the other 29 hashes are in shots-50973824487/shots-manifest.txt), verdict recorded (all 30 frames read-open: first-person End-arena views over the wet farmland plot with the HUD, the held seeds and harness command feedback; the new soulium frame shows the mature age-7 soulium crop with its dark spiky flower over the green stem, matching its parsed age=7/drop line; the ice and wood frames are partly obscured by the Ender Dragon's magenta particles and the prismarine frame is dark - frame-quality observations, not contradictions of the parsed [age=7]/drop lines; the red "Could not set the block" chat lines are the harness's plot-refill attempts against occupied cells), PNGs deleted, verdict text in ports/_shared/evidence/mysticalagriculture/shots-50973824487/VERDICT-run-50973824487.txt

CI: backend=sengi (ROUTE_DECISION backend=sengi kind=full runner_label=sengi-basic-4-ubuntu-2404 run=50973824487); single backend: no other backend ran (one dispatch attempt was refused admission on GitHub's open circuit while Sengi was at capacity - no run created there)

## Next slice

- **Family:** the soulium material blocks and ore - `soulium_ore` (the Nether ore), `soulium_block`, `soulium_ingot_block`, `soulium_gemstone_block`, their 26.3 loot tables and the dust/ingot/gemstone/nugget crafts (the item chain this slice made real by carrying soulium_dust).
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet) plus the ore/blocks row of the jar's remaining families; every remaining RESOURCE crop's material is a `c:` tag with no member in 26.3 or a mod of another port (the vanilla-material crops are all carried), so the next workable family is the soulium material line, not another crop.
- **Tier fit:** content/machines; data-tier blocks with vanilla templates (the ore is the stone template + its carried table), the recipes are carried crafts; the soulium spawner (block entity) stays a later machines gap.
- **In-game assertion:** setblock `mysticalagriculture:soulium_ore`, break it with a pickaxe and assert the parsed `ctl break` drops contain `mysticalagriculture:soulium_dust` 1..3 (the jar's uniform count) and 0 `soulium_ore`; repeat with a silk-touch pickaxe and assert exactly 1 `soulium_ore`; smelt one ore in a furnace and assert `soulium_dust`; craft 2 soulium dust + 1 prosperity ingot -> `soulium_ingot` with consumption asserted and a 1-dust control empty; `SELFTEST=1` expects 0 soulium dust from the plain ore break and must fail EXIT:1 naming the observed drops. Re-derive every number from the jar at the gate (do-not-invent).

## Slice 41 - the soulium material blocks and ore (0.2.38)

*Gate (the orchestrator's, re-run here).* Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0
("OURS on main (status=ported): publish an Update, never an Add"). Registry `main` head at the
gate: **0.2.35** (the entry's newest record; "Update mysticalagriculture 0.2.35" merged
2026-12-22T01:59:07Z), open PR **#3571** carries 0.2.36, and **0.2.37 is queued at the batch
tail** -> **0.2.38 verified unused** before the bump (the dispatch named 0.2.38 and instructed
that the queued 0.2.36/0.2.37 snapshots must not be touched). Delivered package at the gate:
0.2.37, 277,252 B, sha256 `c3fb46a5…9b2f` (its bytes were copied to
`/tmp/opencode/mysticalagriculture-0.2.37/` before the mirror replaced the port file); the
manifest already named the live pin `7ec3f5b46c…`/`e59da909…` -> **no recut**. No other live
session owned the port.

*Jar re-derivation (do-not-invent rule).* The upstream clone
(`ports/_shared/upstream/mysticalagriculture`, commit `f38a0928…` = Release 8.0.29) was read
fresh: `ModBlocks.java:54` `SOULIUM_BLOCK = BaseBlock(STONE, 4.0F, 6.0F, true)`, `:62`
`SOULIUM_INGOT_BLOCK = BaseBlock(METAL, 5.0F, 6.0F, true)`, `:70`
`SOULIUM_GEMSTONE_BLOCK = BaseBlock(METAL, 5.0F, 6.0F, true)`, `:86`
`SOULIUM_ORE = BaseOreBlock(STONE, 3.0F, 3.0F, 3, 7)`. The jar's data files (per-file
inventory read at the gate): `loot_table/blocks/soulium_ore.json` (silk touch -> the ore,
else `soulium_dust` with `set_count` uniform **1..3**, `apply_bonus` fortune `ore_drops`,
`explosion_decay`), `loot_table/blocks/{soulium,soulium_ingot,soulium_gemstone}_block.json`
(self + `survives_explosion`), the 11 crafting recipes (`soulium_ingot`/`soulium_gemstone`
shapeless prosperity metal + **2** dust, 3x3 storage and uncraft for dust/ingot/gemstone,
`ingot_recraft` 9 nuggets, `ingot_uncraft` -> 9 nuggets), `recipe/soulium_dust_smelted.json`
(smelting `c:ores/soulium` -> 1 dust, 0.1 xp, 200 ticks), the `c:` tags
(ores/storage_blocks/gems/ingots/nuggets) and the tool tags
(`mineable/pickaxe`: all four; `needs_stone_tool`: ingot block; `needs_iron_tool`: gemstone
block; the ore and the dust block need no tier). The ore's **3..7 break experience** is not
expressible: the pin's break experience is name-based over vanilla ids, so a mod ore gets
none - recorded as a gap, not faked.

*Subset carried:* the four blocks with their blockstates/models/textures (the ore model
overlays `soulium_ore` on `soulstone`, both carried), the block item models, the
gemstone/nugget item models+textures and the prosperity gemstone (the gemstone craft's other
ingredient, carried like prosperity ingot), all generated by `tools/carry_content.py` (red:
`--check` 67 pending; green: **799 files, 0 pending**, jar sha1 `4a774506…`;
`tools/data_shape.py --data data` **204/204**). The jar's loot tables were rewritten in
26.3's shape (silk touch is the string shortcut `minecraft:tool/can_silk_touch`, entries use
`modifier`, the pool condition is `{"type": "minecraft:survives_explosion"}`), and the
smelting recipe's tag ingredient is 26.3's bare `#c:ores/soulium`. **No Rust change**: plain
template blocks plus vanilla loot/recipe/tag systems; the crop formula already existed.

*TDD red (hosted, harness first):* the branch at `6c0e58b` carried the new e2e phase, the
craft cases and the 0.2.38 bump with **no content**. Run **50985786523** (backend github,
`ROUTE_DECISION backend=github kind=full runner_label=ubuntu-24.04`), conclusion
**failure**: the ladder was green and the e2e failed exactly at the new phase -
`== soulium ore: a pickaxe break drops 1..3 dust (never the ore), silk touch exactly 1 ore ==`
then `FAIL: soulium_ore did not place at 47,6: minecraft:air` + `EXIT:1` - with every
earlier phase green. Its logs were pulled by hand (never mirrored: the red run's ladder
package is 0.2.38 with old content and the mirror would have deployed it over the delivered
0.2.37 file) into
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50985786523/`
(`verdict.txt`, `e2e-red.log`).

*Hosted proof (Tier G primary; green).* Run **50989110542** @ `e50e354` (branch
`test/github-actions-mysticalagriculture`), backend **sengi**
(`ROUTE_DECISION backend=sengi kind=full runner_label=sengi-basic-4-ubuntu-2404`; selected by
the availability-aware least-utilization router), conclusion **success**,
`SHOT_GATE=PASS frames=31`; ladder fmt `EXIT:0`, unit **17 passed**, clippy **0 warnings**
(`EXIT:0`), package build x2 (`BUILD_CMP=identical`), `CHECK_EXIT=0`, `FITS_EXIT=0`;
`package-manifest.txt`: `PACKAGE_SIZE=298242`,
`PACKAGE_SHA256=9dfc1d7d46945ac4cd3759e2072804a6ba900672c18edcb10de154594ba19bc7`,
`SDK_PIN=7ec3f5b46c2cd06bff377e8080bffef3e7edff19`. Exact parsed lines:
`{"scenario":"soulium ore plain","block":"minecraft:air","block_before":"mysticalagriculture:soulium_ore","drops":{"mysticalagriculture:soulium_dust":1}}`
with `soulium ore plain PASS: 1 soulium_dust (1..3), 0 soulium_ore`; the three storage blocks
`{"scenario":"soulium_block plain",…,"drops":{"mysticalagriculture:soulium_block":1}}` (same
for `soulium_ingot_block`/`soulium_gemstone_block`) with
`soulium storage blocks PASS: each dropped exactly 1 of itself`;
`{"scenario":"soulium ore silk",…,"drops":{"mysticalagriculture:soulium_ore":1}}` with
`soulium ore silk PASS: exactly 1 soulium_ore, 0 soulium_dust`; and the furnace leg
`soulium ore smelting PASS: 1 soulium_ore -> 1 soulium_dust in 200 ticks` (input still there
at ~170 ticks, consumed by ~230). The craft cases: `1 prosperity ingot + 2 soulium dust ->
soulium_ingot`, `1 prosperity gemstone + 2 soulium dust -> soulium_gemstone`, `9 soulium
dust -> soulium_block`, `soulium_block -> 9 soulium dust (uncraft)`, the ingot and gemstone
block crafts/uncrafts and `9 soulium nugget -> soulium_ingot (recraft)` /
`soulium_ingot -> 9 soulium nugget (uncraft)`, each taken from the result slot with the
ingredients asserted consumed, and both 1-dust controls staying empty; the final `PASS:`
line ends `EXIT:0`. Inverted SELFTEST leg `EXIT:1`:
`FAIL: the plain soulium_ore break dropped 1 soulium_dust (selftest expects 0); observed
drops: {"mysticalagriculture:soulium_dust":1}`. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-50989110542/`.

*Package duty.* The hosted workflow built the package twice byte-identically and
`gh-slice.sh mirror` deployed the verified artifact to the port root: **0.2.38, 298,242 B,
sha256 `9dfc1d7d46945ac4cd3759e2072804a6ba900672c18edcb10de154594ba19bc7`** (808 entries;
inner `horizon-mod.toml` and `Cargo.toml` both 0.2.38; hosted check/fits `EXIT:0`).

*Coverage added (this slice's families).*

| Family | Status |
|---|---|
| soulium_ore: place/read-back, pickaxe plain break -> 1..3 soulium_dust, 0 ore | tested - native leg |
| soulium_ore: silk touch -> exactly 1 ore, 0 dust | tested - native leg |
| soulium ore smelting (`c:ores/soulium` -> 1 dust, 200 ticks, not before) | tested - furnace leg |
| soulium_block / soulium_ingot_block / soulium_gemstone_block: place, read back, self drop | tested - native leg |
| storage 3x3 crafts and their uncrafts (dust/ingot/gemstone) | tested - craft_check |
| prosperity metal + 2 dust -> ingot / gemstone, with 1-dust controls empty | tested - craft_check |
| nugget recraft (9 -> ingot) and ingot uncraft (-> 9) | tested - craft_check |
| `c:` tags (ores/storage_blocks/gems/ingots/nuggets) and tool tags | carried - declared |
| ore 3-7 break experience | not expressible - the pin's break experience is name-based over vanilla ids; a mod ore gets none |
| soulium_spawner, ore worldgen, soulium daggers | not ported - later slices |
| infusion/reprocessor soulium seed recipes | blocked(custom recipe type) |

Changelog 0.2.38 (for the publication): the soulium material line - soulium ore (a pickaxe
break drops 1-3 soulium dust, silk touch drops the ore itself, and it smelts to dust), the
soulium block, ingot block and gemstone block with their 3x3 storage and uncraft recipes, the
prosperity-metal ingot/gemstone crafts and the nugget recraft/uncraft. The soulium spawner
and ore worldgen stay gaps.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/none (no Rust change: the material blocks are carried content, vanilla loot/recipe/tag systems only; rust-best-practices was read for the judgement)

Visual: screenshots read-open 31 frame(s), sha256 2dcfd43376522a7974a6c223606d9e57bf3c36847a8cb9579e9c3a073ca90d57 (soulium-ore; the other 30 crop hashes are in shots-50989110542/shots-manifest.txt), verdict recorded (all 31 frames read-open: 30 crop frames show the mature age-7 flower over the green stem on the wet farmland with the HUD, matching their parsed [age=7]/drop lines; soulium-ore.png shows the placed soulium_ore block with the Diamond Pickaxe held and the chat line "Changed the block at 47, 120, 6", matching the parsed plain-break drop of 1 soulium_dust and 0 ore; frame-quality notes only: the nature frame is very dark under the dragon, the experience flower top is cut by the frame edge, deepslate/honey carry dragon particles; the red "Could not set the block" chat lines are the harness's plot-refill attempts against occupied cells), PNGs deleted, verdict text in ports/_shared/evidence/mysticalagriculture/shots-50989110542/VERDICT-run-50989110542.txt

CI: backend=sengi (ROUTE_DECISION backend=sengi kind=full runner_label=sengi-basic-4-ubuntu-2404 run=50989110542); single backend for the accepted run: no other backend tried for this run (the earlier TDD red run 50985786523 ran on github and was the intended product-red before the content existed, not a backend failure)

## Next slice

- **Family:** the prosperity material line - `prosperity_ore` and `deepslate_prosperity_ore`, `prosperity_block`, `prosperity_ingot_block`, `prosperity_gemstone_block`, `prosperity_shard` and `prosperity_nugget` with their 26.3 loot tables and the shard/nugget crafts. This closes the "prerequisite has no acquisition path" gap the gemstone/ingot crafts inherit (both are only given in the harness today) and completes the material family my slice started.
- **Exact gap line:** the Gaps bullet's ore/blocks family ("ore worldgen" is separate) plus this slice's own note that `prosperity_ingot`/`prosperity_gemstone` have no acquisition path yet.
- **Tier fit:** content/machines; data-tier blocks on vanilla templates with carried loot/recipes, no block entity; the prosperity ore worldgen stays a gap.
- **In-game assertion:** setblock `mysticalagriculture:prosperity_ore`, plain-break with a pickaxe and assert the parsed `ctl break` drops contain `mysticalagriculture:prosperity_shard` (count re-derived from the jar at the gate) and 0 ore; silk-touch asserts exactly 1 ore; smelt one ore and assert the jar's dust/product; craft the prosperity ingot/gemstone/nugget/storage recipes with consumption asserted and wrong-count controls empty; `SELFTEST=1` expects 0 shards from the plain break and must fail EXIT:1 naming the observed drops. Re-derive every number from the jar at the gate (do-not-invent).

## Slice 42 - the prosperity material line (0.2.39)

*Gate (the orchestrator's, re-run here).* Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0
("mysticalagriculture: registry -> OURS on main (status=ported): publish an Update, never an Add").
Registry `main` head at the gate: **0.2.36**, **no open submit PR** for the id
(`gh pr list --search mysticalagriculture` -> `[]`), and **0.2.37/0.2.38 are queued snapshots
pending publication** (their changelogs exist; they were never touched) -> **0.2.39 verified unused**
before the bump. Delivered package at the gate: 0.2.38, 298,242 B, sha256 `9dfc1d7d…bc7`
(copied to `/tmp/opencode/mysticalagriculture-0.2.38/` before the mirror replaced the port file);
the manifest already named the live pin `7ec3f5b46c…`/`e59da909…` -> **no recut**. No other live
session owned the port (`gh-slice.sh active` had no mysticalagriculture row).

*Jar re-derivation (do-not-invent rule).* The upstream clone
(`ports/_shared/upstream/mysticalagriculture`, `1.21` branch, commit `f38a0928…` = Release 8.0.29)
was read fresh: `ModBlocks.java:47` `PROSPERITY_BLOCK = BaseBlock(STONE, 4.0F, 6.0F, true)`, `:55`
`PROSPERITY_INGOT_BLOCK = BaseBlock(METAL, 5.0F, 6.0F, true)`, `:63`
`PROSPERITY_GEMSTONE_BLOCK = BaseBlock(METAL, 5.0F, 6.0F, true)`, `:82`
`PROSPERITY_ORE = BaseOreBlock(STONE, 3.0F, 3.0F, 2, 5)`, `:83`
`DEEPSLATE_PROSPERITY_ORE = BaseOreBlock(DEEPSLATE, 4.5F, 3.0F, 2, 5)`;
`ModItems.java:61/68/76/84` register the shard/ingot/nugget/gemstone. The jar's data files (per-file
inventory read at the gate): `loot_table/blocks/{prosperity,deepslate_prosperity}_ore.json` (silk
touch -> the ore, else `prosperity_shard` with `set_count` uniform **1..4**, `apply_bonus` fortune
`ore_drops`, `explosion_decay`), `loot_table/blocks/{prosperity,prosperity_ingot,prosperity_gemstone}_block.json`
(self + `survives_explosion`), the 12 crafting recipes (shard ring + iron ingot -> ingot, + diamond ->
gemstone, + wheat seeds -> seed base; 3x3 storage and uncraft for shard/ingot/gemstone; nugget
recraft/uncraft), `recipe/prosperity_shard_smelted.json` (smelting `c:ores/prosperity` -> 1 shard,
0.1 xp, 200 ticks), the `c:` tags (ores/storage_blocks/gems/ingots/nuggets) and the tool tags
(`mineable/pickaxe`: all five blocks; `needs_stone_tool`: the ingot block; `needs_iron_tool`: the
gemstone block and both ores). The ores' **2..5 break experience** is not expressible: the pin's
break experience is name-based over vanilla ids, so a mod ore gets none - recorded as a gap, not
faked. The prosperity ore worldgen (`neoforge/biome_modifier` + `worldgen/configured_feature` +
`placed_feature`) stays a gap like the other ore worldgen.

*Subset carried:* the five blocks with their blockstates/models/textures (both ore models overlay
`prosperity_ore` on stone/deepslate), the block item models, the shard/nugget item models and
textures, all generated by `tools/carry_content.py` (red: `--check` 69 pending; green: **864
files, 0 pending**, jar sha1 `4a774506…`; `tools/data_shape.py --data data` **221/221**). The jar's
loot tables were rewritten in 26.3's shape (silk touch is the string shortcut
`minecraft:tool/can_silk_touch`, entries use `modifier`, the pool condition is
`{"type": "minecraft:survives_explosion"}`), the smelting recipe's tag ingredient is 26.3's bare
`#c:ores/prosperity`, and the tool tags carry both material families in one file. **No Rust
change**: plain template blocks plus vanilla loot/recipe/tag systems; the 17 runtime tests are
unchanged.

*TDD red (hosted, harness first):* the branch at `98bf41d` carried the new e2e phase, the craft
cases and the 0.2.39 bump with **no content**. Run **51004696750** (backend sengi,
`sengi-basic-4-ubuntu-2404`), conclusion **failure**: the ladder was green (fmt, 17 unit tests,
clippy) and the e2e failed exactly at the new phase -
`== prosperity ore: a pickaxe break drops 1..4 shards (never the ore), silk touch exactly 1 ore ==`
then `FAIL: mysticalagriculture:prosperity_ore did not place at 52,10: minecraft:air` + `EXIT:1` -
with every earlier phase green. Its logs were pulled by hand (never mirrored: the red run's package
is 0.2.39 with old content and the mirror would have deployed it over the delivered 0.2.38 file)
into `ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-51004696750/`
(`verdict.txt`, `e2e-red.log`).

*Hosted proof (Tier G primary; green).* Run **51006032949** @ `2a985c2` (branch
`test/github-actions-mysticalagriculture`), backend **github**
(`ROUTE_DECISION backend=github kind=full runner_label=ubuntu-24.04`), conclusion **success**,
`SHOT_GATE=PASS frames=32`; ladder fmt `EXIT:0`, unit **17 passed**, clippy **0 warnings**
(`EXIT:0`), package build x2 (`BUILD_CMP=identical`), `CHECK_EXIT=0`, `FITS_EXIT=0`;
`package-manifest.txt`: `PACKAGE_SIZE=319669`,
`PACKAGE_SHA256=c189a60d6a6ee1806824f241d85b50ed120a2caee2e030dba7ad7dc0d23d9631`,
`SDK_PIN=7ec3f5b46c2cd06bff377e8080bffef3e7edff19`. Exact parsed lines:
`{"scenario":"prosperity ore plain","block":"minecraft:air","block_before":"mysticalagriculture:prosperity_ore","drops":{"mysticalagriculture:prosperity_shard":3}}`
with `prosperity ore plain PASS: 3 prosperity_shard (1..4), 0 prosperity_ore`;
`{"scenario":"deepslate prosperity ore plain",…,"drops":{"mysticalagriculture:prosperity_shard":1}}`
with `deepslate prosperity ore plain PASS: 1 prosperity_shard (1..4), 0 deepslate_prosperity_ore`;
the three storage blocks
`{"scenario":"prosperity_block plain",…,"drops":{"mysticalagriculture:prosperity_block":1}}` (same
for `prosperity_ingot_block`/`prosperity_gemstone_block`) with
`prosperity storage blocks PASS: each dropped exactly 1 of itself`;
`{"scenario":"prosperity ore silk",…,"drops":{"mysticalagriculture:prosperity_ore":1}}` and the
deepslate one with `prosperity ore silk PASS: exactly 1 ore each, 0 shards`; the furnace leg
`prosperity ore smelting PASS: 1 prosperity_ore -> 1 prosperity_shard in 200 ticks` (input still
there at ~170 ticks: `input 1, output 0`). The craft cases:
`4 prosperity shards + 1 iron ingot -> prosperity_ingot`,
`4 prosperity shards + 1 diamond -> prosperity_gemstone`,
`4 prosperity shards + 1 wheat seed -> prosperity_seed_base`,
`4 prosperity shards + 1 copper ingot -> nothing (not iron)`,
`1 prosperity shard + 1 iron ingot -> nothing (needs four shards)`,
`9 prosperity shard -> prosperity_block` and its uncraft back to 9, the ingot/gemstone block
crafts/uncrafts and `9 prosperity nugget -> prosperity_ingot (recraft)` /
`prosperity_ingot -> 9 prosperity nugget (uncraft)`, each taken from the result slot with the
ingredients asserted consumed; the final `PASS:` line ends `EXIT:0`. Inverted SELFTEST leg
`EXIT:1`: `(selftest, must fail) asserting the plain prosperity_ore break dropped no
prosperity_shard` then `FAIL: the plain prosperity_ore break dropped 3 prosperity_shard (selftest
expects 0); observed drops: {"mysticalagriculture:prosperity_shard":3}`. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-51006032949/`.

*Package duty.* The hosted workflow built the package twice byte-identically and
`gh-slice.sh mirror` deployed the verified artifact to the port root: **0.2.39, 319,669 B, sha256
`c189a60d6a6ee1806824f241d85b50ed120a2caee2e030dba7ad7dc0d23d9631`** (873 entries; inner
`horizon-mod.toml` and `Cargo.toml` both 0.2.39; hosted check/fits `EXIT:0`).

*Coverage added (this slice's families).*

| Family | Status |
|---|---|
| prosperity_ore / deepslate_prosperity_ore: place/read-back, pickaxe plain break -> 1..4 shards, 0 ore | tested - native leg |
| prosperity ores: silk touch -> exactly 1 ore, 0 shards | tested - native leg |
| prosperity ore smelting (`c:ores/prosperity` -> 1 shard, 200 ticks, not before) | tested - furnace leg |
| prosperity_block / prosperity_ingot_block / prosperity_gemstone_block: place, read back, self drop | tested - native leg |
| shard ring -> ingot / gemstone / seed base, with wrong-material and short-ring controls empty | tested - craft_check |
| storage 3x3 crafts and their uncrafts (shard/ingot/gemstone) | tested - craft_check |
| nugget recraft (9 -> ingot) and ingot uncraft (-> 9) | tested - craft_check |
| `c:` tags (ores/storage_blocks/gems/ingots/nuggets) and tool tags | carried - declared |
| ore 2-5 break experience | not expressible - the pin's break experience is name-based over vanilla ids; a mod ore gets none |
| prosperity ore worldgen (biome modifier, configured/placed feature) | not ported - worldgen gap |
| patchouli prosperity_shards entry | not ported - the guide is a gap |

Changelog 0.2.39 (for the publication): the prosperity material line - prosperity ore and
deepslate prosperity ore (a pickaxe break drops 1-4 prosperity shards, silk touch drops the ore
itself, and it smelts to a shard), the prosperity block, ingot block and gemstone block with their
3x3 storage and uncraft recipes, the shard-ring crafts for the prosperity ingot (iron centre), the
prosperity gemstone (diamond centre) and the prosperity seed base (wheat seeds centre), and the
nugget recraft/uncraft. The prosperity ore worldgen stays a gap.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/none (no Rust change: the material blocks are carried content, vanilla loot/recipe/tag systems only; rust-best-practices was read for the judgement)

Visual: screenshots read-open 32 frame(s), sha256 0816ad84916514c52d0fbf7fb8c0f48312aaf696c575f0b6783f784c2229d0ea (prosperity-ore; the other 31 crop/ore hashes are in shots-51006032949/shots-manifest.txt), verdict recorded (all 32 frames read-open: prosperity-ore.png shows the placed prosperity ore block under the crosshair with the Diamond Pickaxe held and the chat line "Changed the block at 52, 120, 10", matching its parsed plain-break line; soulium-ore.png shows the brown soulstone-based soulium ore with "Changed the block at 47, 120, 6"; the 30 crop frames each show a mature flower over wet farmland with the HUD, matching their parsed [age=7]/drop lines - frame-quality notes only: gold and prismarine are dark, deepslate/honey/sculk carry Ender-Dragon particles, the experience flower is cut by the frame edge; the red "Could not set the block" chat lines are the harness's plot-refill attempts against occupied cells), PNGs deleted, verdict text in ports/_shared/evidence/mysticalagriculture/shots-51006032949/VERDICT-run-51006032949.txt

CI: backend=github (ROUTE_DECISION backend=github kind=full runner_label=ubuntu-24.04 run=51006032949); single backend for the accepted run: no other backend tried for this run (the earlier TDD red run 51004696750 ran on sengi and was the intended product-red before the content existed, not a backend failure)

## Slice 43 - the inferium ore pair (0.2.40)

*Gate (the orchestrator's, re-run here).* Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0
("mysticalagriculture: registry -> OURS on main (status=ported): publish an Update, never an Add").
Registry `main` head at the gate: **0.2.37**, **no open submit PR** for the id
(`gh pr list -R horizon-rust/horizon-mods --search mysticalagriculture` -> `[]`), and
**0.2.38/0.2.39 are queued snapshots pending publication** (byte-identical copies live in
`/tmp/opencode/publish-snapshots/` and were never touched) -> **0.2.40 verified unused**
before the bump. Delivered package at the gate: 0.2.39, 319,669 B, sha256 `c189a60d…9631`
(the queued `publish-snapshots/mysticalagriculture-0.2.39.hmod` has the same sha256); the
manifest already named the live pin `7ec3f5b46c…`/`e59da909…` -> **no recut**. No other live
session owned the port (`gh-slice.sh active` had no mysticalagriculture row).

*Jar re-derivation (do-not-invent rule).* The upstream clone
(`ports/_shared/upstream/mysticalagriculture`, `1.21` branch, commit `f38a0928…` = Release 8.0.29)
was read fresh: `ModBlocks.java:84` `INFERIUM_ORE = BaseOreBlock(STONE, 3.0F, 3.0F, 2, 5)`, `:85`
`DEEPSLATE_INFERIUM_ORE = BaseOreBlock(DEEPSLATE, 4.5F, 3.0F, 2, 5)`. The exact ATM10 jar
(`MysticalAgriculture-1.21.1-8.0.29.jar`, sha1 `4a774506…`) carries:
`loot_table/blocks/{,deepslate_}inferium_ore.json` (silk touch -> the ore, else
`inferium_essence` with `set_count` uniform **2..4**, `apply_bonus` fortune `ore_drops`,
`explosion_decay`), `recipe/inferium_essence_smelted.json` (smelting `c:ores/inferium` ->
1 essence, 0.1 xp, 200 ticks), `c:tags/{block,item}/ores/inferium.json` (both ores), and the
ores are `mineable/pickaxe` + `needs_stone_tool` members. The ores' **2..5 break experience**
is not expressible (the pin's break experience is name-based over vanilla ids) - a recorded
gap. The inferium ore worldgen (`neoforge/biome_modifier` + configured/placed feature) stays
a gap like the other ore worldgen.

*Subset carried:* the two ores with their blockstates, block models (the inferium_ore
texture overlaid on stone/deepslate) and item models, generated by
`tools/carry_content.py` (red: `--check` **19 pending**; green: **880 files, 0 pending**,
jar sha1 `4a774506…`; `tools/data_shape.py --data data` **224/224**). The jar's tables are
written in 26.3's shape by the existing `ore_loot` generator (silk touch is the string
shortcut `minecraft:tool/can_silk_touch`, the entry uses `modifier`, uniform 2..4, fortune
ore_drops, explosion decay), the smelting recipe's tag ingredient is 26.3's bare
`#c:ores/inferium`, and the tool tags carry the pair beside the soulium/prosperity blocks.
**No Rust change**: plain template blocks plus vanilla loot/recipe/tag systems; the 17
runtime tests are unchanged.

*TDD red (hosted, harness first):* the branch at `3d9b0ba` carried the new e2e phase and
the 0.2.40 bump with **no content**. Run **51022324637** (backend sengi,
`sengi-basic-4-ubuntu-2404`), conclusion **failure**: the ladder was green (fmt, 17 unit
tests, clippy) and the e2e failed exactly at the new phase -
`== inferium ore: a pickaxe break drops 2..4 essence (never the ore), silk touch exactly 1 ore ==`
then `FAIL: mysticalagriculture:inferium_ore did not place at 51,10: minecraft:air` +
`EXIT:1`, every earlier phase green. Its logs were pulled by hand (never mirrored: the red
run's package carries no inferium ore content and the mirror would have deployed it over
the delivered 0.2.39) into
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-51022324637/`
(`verdict.txt`, `e2e-red.log`, `full-red.log`).

*Hosted proof (Tier G primary; green).* Run **51023893630** @ `cdd03c4` (branch
`test/github-actions-mysticalagriculture`), backend **sengi**
(`ROUTE_DECISION backend=sengi kind=full run=51023893630 runner_label=sengi-basic-4-ubuntu-2404`),
conclusion **success**, `SHOT_GATE=PASS frames=33`; ladder fmt `EXIT:0`, unit
**17 passed**, clippy **0 warnings** (`EXIT:0`), package build x2
(`BUILD_CMP=identical`), `CHECK_EXIT=0`, `FITS_EXIT=0`; `package-manifest.txt`:
`PACKAGE_SIZE=325554`,
`PACKAGE_SHA256=37975602fded8bdf63a37b592d011be26c45d1b202af43021afafe6df6edc84f`,
`SDK_PIN=7ec3f5b46c2cd06bff377e8080bffef3e7edff19`. Exact parsed lines:
`{"scenario":"inferium ore plain","block":"minecraft:air","block_before":"mysticalagriculture:inferium_ore","drops":{"mysticalagriculture:inferium_essence":2}}`
with `inferium ore plain PASS: 2 inferium_essence (2..4), 0 inferium_ore`;
`{"scenario":"deepslate inferium ore plain",…,"drops":{"mysticalagriculture:inferium_essence":2}}`
with `deepslate inferium ore plain PASS: 2 inferium_essence (2..4), 0 deepslate_inferium_ore`;
`{"scenario":"inferium ore silk",…,"drops":{"mysticalagriculture:inferium_ore":1}}` and the
deepslate one with `inferium ore silk PASS: exactly 1 ore each, 0 essence`; the furnace leg
`inferium ore smelting PASS: 1 inferium_ore -> 1 inferium_essence in 200 ticks` (input
still there at ~170 ticks, consumed by ~230). The final `PASS:` line ends `EXIT:0`.
Inverted SELFTEST leg `EXIT:1`: `(selftest, must fail) asserting the plain inferium_ore
break dropped no inferium_essence` then `FAIL: the plain inferium_ore break dropped
2 inferium_essence (selftest expects 0); observed drops:
{"mysticalagriculture:inferium_essence":2}`. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-51023893630/`.

*Package duty.* The hosted workflow built the package twice byte-identically and
`gh-slice.sh mirror` deployed the verified artifact to the port root: **0.2.40, 325,554 B,
sha256 `37975602fded8bdf63a37b592d011be26c45d1b202af43021afafe6df6edc84f`** (inner
`horizon-mod.toml` and `Cargo.toml` both 0.2.40; hosted check/fits `EXIT:0`).

*Coverage added (this slice's families).*

| Family | Status |
|---|---|
| inferium_ore / deepslate_inferium_ore: place/read-back, pickaxe plain break -> 2..4 essence, 0 ore | tested - native leg |
| inferium ores: silk touch -> exactly 1 ore, 0 essence | tested - native leg |
| inferium ore smelting (`c:ores/inferium` -> 1 essence, 200 ticks, not before) | tested - furnace leg |
| `c:ores/inferium` tags and the pickaxe/stone-tool tags | carried - declared |
| ore 2-5 break experience | not expressible - the pin's break experience is name-based over vanilla ids; a mod ore gets none |
| inferium ore worldgen (biome modifier, configured/placed feature) | not ported - worldgen gap |

Changelog 0.2.40 (for the publication): the inferium ore pair - inferium ore and deepslate
inferium ore (a pickaxe break drops 2-4 inferium essence, silk touch drops the ore itself,
and it smelts to essence). Their ore worldgen stays a gap.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/none (no Rust change: the ores are carried content, vanilla loot/recipe/tag systems only; rust-best-practices was read for the judgement)

Visual: screenshots read-open 33 frame(s), sha256 91ab4862a4f0d6bccc2adb8a3619e315d4c2748bb5ff876b52a4e20f7307afe8 (inferium-ore; the other 32 crop/ore hashes are in shots-51023893630/shots-manifest.txt), verdict recorded (all 33 frames read-open: inferium-ore.png shows the placed inferium ore block - a stone base with the green-yellow inferium overlay - under the crosshair with the Diamond Pickaxe held and the chat line "Changed the block at 51, 120, 10", matching its parsed plain-break line; prosperity-ore.png and soulium-ore.png likewise match their parsed lines at 52,120,10 and 47,120,6; the 30 crop frames each show a mature flower over wet farmland with the HUD, matching their parsed [age=7]/drop lines - frame-quality notes only: wood is covered by magenta Ender-Dragon particles, honey/end/netherite/nether flowers are cut by the frame edge, prismarine/gold/sculk are dark, the red "Could not set the block" chat lines are the harness's plot-refill attempts against occupied cells; no frame contradicts a parsed assertion), PNGs deleted, verdict text in ports/_shared/evidence/mysticalagriculture/shots-51023893630/VERDICT-run-51023893630.txt

CI: backend=sengi (ROUTE_DECISION backend=sengi kind=full run=51023893630 runner_label=sengi-basic-4-ubuntu-2404); single backend: no other backend tried (the TDD red run 51022324637 also ran on sengi; it was the intended product-red before the content existed, not a backend failure)

## Next slice

- **Family:** the inferium storage/material chain the ore pair now feeds - `inferium_block`, `inferium_ingot_block`, `inferium_gemstone_block`, the `inferium_gemstone`/`inferium_nugget` items and their 3x3 storage/uncraft, nugget recraft/uncraft and shard-ring crafts (the jar's own recipe files), using the prosperity/soulium generator pattern. The inferium ore worldgen (biome modifier + configured/placed feature) and the patchouli guide stay recorded gaps, as does the `soulium_spawner` (block entity, machines tier).
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet) plus the ore/blocks row: only the inferium ore pair is carried; the inferium block/ingot block/gemstone block and gemstone/nugget items are still missing while every their-tier prosperity/soulium counterpart is carried.
- **Tier fit:** content/machines; data-tier blocks on their jar templates with carried self-drop loot, no block entity.
- **In-game assertion:** setblock `mysticalagriculture:inferium_block`, break it and assert the parsed `ctl break` drops exactly 1 of itself; craft 9 `inferium_essence` -> 1 `inferium_block`, take it and assert the 9 were consumed, then uncraft it back to 9 essence; craft 9 `inferium_nugget` -> 1 `inferium_ingot` (recraft) and uncraft it back; an 8-essence control stays empty. Re-derive every count from the jar at the gate (do-not-invent).

## Slice 44 - the inferium material chain (0.2.41)

*Gate (the orchestrator's, re-run here).* Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0
("mysticalagriculture: registry -> OURS on main (status=ported): publish an Update, never an Add").
Registry `main` head at the gate: **0.2.40** (read from `mods/mysticalagriculture.toml`), **no open
submit PR** for the id (`gh pr list -R horizon-rust/horizon-mods --state open --search
mysticalagriculture` -> `[]`) -> **0.2.41 verified unused** before the bump. No other live session
owned the port.

*Re-cut at the campaign pin.* The manifest was re-cut to `c666da0ce8…`/`4b21053b…` with
`ports/tools/repin-port.sh mysticalagriculture --bump patch --apply`; `repin-port.sh --check` is
green ("gate green - [native] horizon -> c666da0ce8…, mixins 4b21053b (unchanged)"; `.horizon/sdk`
current).

*Jar re-derivation (do-not-invent rule).* The upstream clone
(`ports/_shared/upstream/mysticalagriculture`, branch `1.21`, commit `f38a0928…` = Release 8.0.29)
registers `ModBlocks.java:48/56/64` `inferium_block` `BaseBlock(STONE, 4.0F, 6.0F, true)`,
`inferium_ingot_block`/`inferium_gemstone_block` `BaseBlock(METAL, 5.0F, 6.0F, true)`. The exact
ATM10 jar (`MysticalAgriculture-1.21.1-8.0.29.jar`, sha1 `4a774506…`) carries nine inferium material
recipes (`inferium_block` 9 essence -> 1, `inferium_block_uncraft` -> 9, `inferium_gemstone`
prosperity gemstone + 2 essence, `inferium_gemstone_block`/`_uncraft`, `inferium_ingot_block`/
`_uncraft`, `inferium_ingot_recraft` 9 nugget -> 1, `inferium_ingot_uncraft` -> 9 nugget), three
self-drop loot tables (`survives_explosion`, one item entry) and the `c:` tags (block+item
`storage_blocks/inferium_essence`, `/inferium_gemstone`, `/inferium_ingot`; item
`gems|ingots|nuggets/inferium`) - each re-read fresh from the jar with `unzip -p` at the gate.

*Subset carried:* the three blocks with their blockstates, block models and item models, the
gemstone and nugget items, generated by `tools/carry_content.py` (green: `927 files, 0 pending
(jar sha1 4a774506…)`; `tools/data_shape.py --data data` -> `236 recipe/loot file(s), every one in
the 26.3 dialect`). The jar's tables are written in 26.3's shape and the recipes in 26.3's bare
item-string dialect. **No Rust change**: plain template blocks plus vanilla loot/recipe/tag
systems; the 17 runtime tests are unchanged.

*TDD red (hosted, harness first).* Run **51230370085** @ `4a82e86` (backend sengi,
workflow_dispatch): ladder **success** (fmt, 17 unit tests, clippy) and e2e **failure** exactly at
the new phase - `== inferium storage blocks: place, read back, break -> exactly 1 of itself ==`
then `FAIL: inferium_block did not place` + `EXIT:1`. Recorded in
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-51230370085/`
(`verdict.txt`, `e2e-red.log`, `full-red.log`). Two later runs before the green one were
infrastructure failures, not product results: 51231537013 (e2e exit 5) and 51312476249
(`error: nightly-2026-12-13-7ec3f5b has no build for this platform`, a launcher/pin mismatch on
that head).

*Hosted proof (Tier G primary; green).* Run **51342290056** @ `ea7b013` (branch
`test/github-actions-mysticalagriculture`), backend **github**
(`ROUTE_DECISION backend=github kind=full run=51342290056 runner_label=ubuntu-24.04`; rationale:
sengi at capacity 8/8, groundbox unavailable, circle unavailable, cloudflare platform-ineligible),
conclusion **success**, `SHOT_GATE=PASS frames=34`; ladder fmt `EXIT:0`, unit **17 passed**,
clippy **0 warnings** (`EXIT:0`), package build x2 (`BUILD_CMP=identical`), `CHECK_EXIT=0`,
`FITS_EXIT=0`; `package-manifest.txt`: `PACKAGE_SIZE=340313`,
`PACKAGE_SHA256=6a6dd8b4bbeae413cba23bcbe645fd38dbf53f78e2c6bba288f5ca1da6499284`,
`SDK_PIN=c666da0ce8ba97d5542e9d321d40f9df10455e29`.

Exact parsed lines: `{"scenario":"inferium_block plain","block":"minecraft:air","block_before":
"mysticalagriculture:inferium_block","drops":{"mysticalagriculture:inferium_block":1}}` with
`inferium storage blocks PASS: each dropped exactly 1 of itself`; the craft_check `recipe PASS:`
line includes "inferium storage blocks and their uncrafts, inferium gemstone, inferium nugget
recraft/uncraft" with wrong-ingredient controls empty; the final `PASS:` line ends `EXIT:0` and
quotes "the inferium storage blocks dropped inferium_block=1 inferium_ingot_block=1
inferium_gemstone_block=1 and their storage/uncraft, gemstone and nugget recipes crafted with empty
controls". Inverted SELFTEST leg `EXIT:1`: `(selftest, must fail) asserting the inferium_block break
dropped no inferium_block` then `FAIL: the inferium_block break dropped 1 inferium_block (selftest
expects 0); observed drops: {"mysticalagriculture:inferium_block":1}`. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-51342290056/`.

*Package duty.* The hosted workflow built the package twice byte-identically and
`gh-slice.sh mirror` deployed the verified artifact to the port root: **0.2.41, 340,313 B, sha256
`6a6dd8b4bbeae413cba23bcbe645fd38dbf53f78e2c6bba288f5ca1da6499284`** (936 entries; inner
`horizon-mod.toml` and `Cargo.toml` both 0.2.41; hosted check/fits `EXIT:0`).

*Coverage added (this slice's families).*

| Family | Status |
|---|---|
| inferium_block / inferium_ingot_block / inferium_gemstone_block: place/read-back, pickaxe break -> exactly 1 of itself | tested - native leg |
| 3x3 storage crafts (essence/ingot/gemstone -> block) and their uncrafts (block -> 9), taken from the result slot with the ingredients asserted consumed | tested - craft_check |
| inferium gemstone (prosperity gemstone + 2 essence) with a 1-essence control empty | tested - craft_check |
| inferium nugget recraft (9 -> ingot) and ingot uncraft (-> 9 nugget) | tested - craft_check |
| `c:` tags (storage_blocks essence/gemstone/ingot block+item, gems/ingots/nuggets inferium) and the pickaxe/stone/iron tool tags | carried - declared |
| inferium growth accelerator (machine block) | not ported - machines gap |
| patchouli guide entry | not ported - the guide is a gap |

Changelog 0.2.41 (for the publication): the inferium material chain - the inferium block, ingot
block and gemstone block (each drops itself), the inferium gemstone and nugget, their 3x3
storage/uncraft recipes, the gemstone craft (prosperity gemstone + two essence) and the nugget
recraft/uncraft, with the conventional `c:` tags.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,verification-before-completion; BeautifulRust/rust-best-practices (read for the judgement; no Rust change)

Visual: screenshots read-open 34 frame(s), sha256 7e707cb62f8a660be2247f30cfbb50b283c8d70a024a78420ae253b6fe895932 (inferium-material-block; the other 33 hashes are in shots-51342290056/VERDICT-run-51342290056.txt), verdict recorded (all 34 frames read-open: inferium-material-block.png shows the placed yellow-green inferium_block under the crosshair with the Diamond Pickaxe held and the chat line "Changed the block at 58, 120, 12", matching its parsed placement line; inferium-ore/prosperity-ore/soulium-ore match their parsed lines; the 30 crop frames each show a mature flower over farmland matching their parsed [age=7]/drop lines - frame-quality notes only: deepslate/fire/nether-quartz are dark, redstone carries Ender-Dragon particles, end/experience/honey/netherite are cut by the frame edge, and the red "Could not set the block" chat lines are the harness's plot-refill attempts), PNGs deleted, verdict text in ports/_shared/evidence/mysticalagriculture/shots-51342290056/VERDICT-run-51342290056.txt

CI: backend=github (ROUTE_DECISION backend=github kind=full run=51342290056 runner_label=ubuntu-24.04); single backend for the accepted run: no other backend tried for this run (the TDD red run 51230370085 ran on sengi and was the intended product-red before the content existed, not a backend failure)

## Next slice

- **Family:** the inferium growth accelerator (`assets/mysticalagriculture/blockstates/inferium_growth_accelerator.json` in the jar; the machine block that speeds nearby crop growth), using the port's machines-tier pattern. The inferium ore worldgen (biome modifier + configured/placed feature), the cruxes, the remaining crops, the patchouli guide and the `soulium_spawner` (block entity, machines tier) stay recorded gaps.
- **Exact gap line:** "Cruxes, the remaining crops and their seed-crafting recipes." (Gaps bullet) plus the machines row: the growth accelerators are the mod's signature machine family and the port has none of them.
- **Tier fit:** content/machines; a block with a ticking block entity (radius growth acceleration), so the port's first `block_entity_tick` machine.
- **In-game assertion:** setblock `mysticalagriculture:inferium_growth_accelerator` beside a mature-boundary crop plot, plant `inferium_seeds` on `minecraft:farmland[moisture=7]` and assert the parsed ages after a fixed `ctl wait` advance strictly faster than a control plot with no accelerator (differential), then break the accelerator and assert the parsed `ctl break` drops exactly 1 of itself; `SELFTEST=1` expects no acceleration and must fail EXIT:1 naming the observed ages. Re-derive the acceleration radius and rate from the jar at the gate (do-not-invent).

## Slice 45 - the inferium growth accelerator, the port's first machine (0.2.42)

*Gate (the orchestrator's, re-run here).* Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0
("mysticalagriculture: registry -> OURS on main (status=ported): publish an Update, never an Add").
Registry `main` head at the gate: **0.2.40** (read from `mods/mysticalagriculture.toml`; the
orchestrator's verified 0.2.41 package update was being published at the same time), **no open
submit PR** for the id (`gh pr list -R horizon-rust/horizon-mods --state open --search
mysticalagriculture` -> empty) -> **0.2.42 verified unused** before the bump. Delivered package at
the gate: 0.2.41, 340,313 B, sha256 `6a6dd8b4bbeae413cba23bcbe645fd38dbf53f78e2c6bba288f5ca1da6499284`.
The manifest already named the live pin `c666da0ce8…`/`4b21053b…` -> **no recut**. No other live
session owned the port (`gh-slice.sh active` had no mysticalagriculture row).

*Jar re-derivation (do-not-invent rule).* The upstream clone
(`ports/_shared/upstream/mysticalagriculture`, branch `1.21`, Release 8.0.29) and the exact ATM10 jar
(`MysticalAgriculture-1.21.1-8.0.29.jar`, sha1 `4a774506…`) were read fresh:
`ModBlocks.java:76` `INFERIUM_GROWTH_ACCELERATOR = register("inferium_growth_accelerator", () ->
new GrowthAcceleratorBlock(9, CropTier.ONE.getTextColor()))`. `GrowthAcceleratorBlock.java`:
- it extends `BaseBlock(SoundType.STONE, 5.0F, 8.0F, true)` and has **no block entity** - the jar's
  class census has only `GrowthAcceleratorBlock.class`, and the behaviour is a scheduled tick:
  `onPlace` -> `level.scheduleTick(pos, this, getTickRate())`; `tick` -> scan
  `BlockPos.betweenClosedStream(pos.above(2), pos.offset(0, range + 2, 0))`, keep the first
  `BonemealableBlock`, call its `randomTick`, then `scheduleTick` again;
- `getTickRate()` = `(int)(ModConfigs.GROWTH_ACCELERATOR_COOLDOWN.get() * variance) * 20` with
  `variance = Math.random() * (1.1 - 0.9) + 0.9`; the common config defines
  `growthAcceleratorCooldown` default **10** (s), so the default delay is **180 or 200 ticks**
  (220 needs a draw of exactly 1.0, which `Math.random()` never makes).
The jar's data: `recipe/inferium_growth_accelerator.json` is `ESE/SDS/ESE`
(E inferium essence, S `c:stones`, D inferium gemstone) -> **3** accelerators; its loot table drops
the block itself; the blockstate is one stateless variant of a `cube_all` model; the `_static`
block/item model siblings are referenced by nothing upstream (0 `_static` hits in the Java source)
and are not carried. The block is in `mineable/pickaxe` (the jar's tag) and in no `needs_*_tool`
tag - the first green attempt proved why that matters: without the tag a diamond pickaxe is not a
"correct tool for drops" and the break dropped nothing.

*The measured pin gap, and the closest supported API.* Upstream's effect is
`level.getBlockState(aoePos).randomTick(level, aoePos, random)`. At `c666da0` the mod API has
`BlockPart::on_place` and `BlockPart::tick_block` (both with a `LevelWriteHost`),
`LevelTicksHost::schedule_block_tick`, `LevelHost::block_states().is_bonemealable(state)`,
`LevelHost::state_property` and `LevelWriteHost::set_block_property`; the exact random-tick call,
`LevelRef::block_random_tick`, takes a `&mut dyn ServerHost` (`mod_api_generated_host.rs`), which a
`tick_block` part is not and cannot reach. So the port runs the jar's scheduling, column, target
selection and cadence, and instead of the block's whole `randomTick` it advances one `age` step of
the first bonemealable age-bearing block (the mod's crops are all `age` 0..7). Semantic
difference recorded, not faked: no light check and no vanilla growth-probability roll per cycle.

*TDD red (hosted, harness first).* The four runtime tests and the accelerator e2e phase were pushed
with `todo!()` rule stubs, no content. First push run **51385531932** failed at `fmt` only (an
import wrap), so it was not the test red; fixed. Run **51387545756** @ `0f18d98c`, conclusion
**failure**: `fmt EXIT:0`, `unit EXIT:101` - `test result: FAILED. 17 passed; 4 failed`, exactly
the four new tests (`the_inferium_accelerator_scans_a_column_two_to_eleven_blocks_above`,
`the_tick_rate_is_the_cooldown_times_the_variance_times_twenty`,
`the_first_bonemealable_cell_of_the_column_is_the_target`,
`one_acceleration_step_advances_an_age_but_not_past_seven`) - and e2e skipped by `needs: ladder`.
Evidence: `ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-51387545756/`.

*Attempts kept as evidence (product/harness only, each fixed in turn).* Run **51393703304** @
`e905511a`: fmt diff on the support.rs import wrap (fixed to rustfmt's exact output). Run
**51395039130** @ `ea9e3ee8`: the accelerator phase itself passed (`accelerated age 2 > control
age 0; the crop 12 above stayed 0`) but the break dropped `{}` - the block was not in
`mineable/pickaxe`, so the pickaxe was not a correct tool; the tag was added. Run
**51398326777** @ `a09360c9`: the accelerator passed again but `ctl break` flaked ("cannot break
the growth accelerator"); the break leg now retries up to five times re-placing and re-aiming,
printing the failing reply. All three logs are under
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-<id>/`; none was mirrored
(their packages carried old content).

*Hosted proof (Tier G primary; green).* Run **51400290328** @ `d31b4040` (branch
`test/github-actions-mysticalagriculture`), push-triggered on the GitHub-hosted `ubuntu-24.04`
runner (a push trigger carries no `ROUTE_DECISION` line; the watcher status records
`backend=github`), conclusion **success**, both jobs success, `SHOT_GATE=PASS frames=35`; ladder
fmt `EXIT:0`, unit **21 passed**, clippy **0 warnings** (`EXIT:0`), package build x2
(`BUILD_CMP=identical`), `CHECK_EXIT=0`, `FITS_EXIT=0`, native-build `EXIT:0`, prepare `EXIT:0`.
Exact parsed lines: `growth accelerator PASS: accelerated age 2 > control age 0; the crop 12
above stayed 0`; `{"scenario":"growth accelerator plain","block":"minecraft:air","block_before":
"mysticalagriculture:inferium_growth_accelerator","drops":{"mysticalagriculture:inferium_growth_accelerator":1}}`
with `growth accelerator break PASS: dropped exactly 1 of itself`; the craft cases
`inferium growth accelerator: 4 essence + 4 stone + 1 gemstone -> 3 -> {"count": 3, "item":
"mysticalagriculture:inferium_growth_accelerator", "slot": 200}` and `inferium growth
accelerator: a wrong centre -> nothing -> null`; the final `PASS:` line ends `EXIT:0` and quotes
"a growth accelerator under a crop advanced it to age 2 against the control's 0 (a crop 12 blocks
above it stayed 0) and broke for 1 of itself". Inverted SELFTEST leg `EXIT:1` (the accelerator
assertion is the first inverted one): `(selftest, must fail) asserting the crop above the
accelerator advanced` then `FAIL: the crop above the accelerator advanced to 2 (selftest expects
0); observed ages: accelerated=2 control=0 far=0`. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-51400290328/`; accepted logs
at `ports/_shared/evidence/mysticalagriculture/repin-c666da0/e2e-{default,selftest}-51400290328.log`.

*Package duty.* The hosted workflow built the package twice byte-identically
(`BUILD_CMP=identical`, both sha256 `852a426d…`, SDK pin `c666da0ce8…`) and `gh-slice.sh mirror`
deployed the verified artifact to the port root: **0.2.42, 347,796 B, sha256
`852a426d4e0a96afba7414cfdbd8494a813b8d761a23de74f634922ff1a105e1`** (945 entries; the inner
`horizon-mod.toml` and `Cargo.toml` both 0.2.42; hosted check/fits `EXIT:0`). No README drift: the
prepared branch carries the port's README (verify-sdk-package reads a package that matches the
tree).

*Coverage added (this slice's families).*

| Family | Status |
|---|---|
| growth accelerator block: places, schedules its own tick, accelerates the first bonemealable cell of the 2..=11 column | tested - native leg |
| acceleration differential: the crop above advanced to 2 while the no-accelerator control stayed 0 (random ticks off) | tested - native leg |
| range: a crop 12 blocks above the accelerator stayed 0 | tested - native leg |
| self-drop: survival pickaxe break -> exactly 1 inferium_growth_accelerator | tested - native leg |
| recipe ESE/SDS/ESE (essence + `c:stones` + inferium gemstone) -> 3, with a wrong-centre control | tested - craft_check |
| the jar's exact `randomTick` of the target | not expressible - `block_random_tick` needs a `ServerHost`; the port advances one age step (deviation above) |
| the higher accelerators (prudentium..awakened supremium) | not ported - later machines |
| accelerator tooltip (the range text) | not ported - client tooltip |
| patchouli growth-accelerators entry | not ported - the guide is a gap |

Changelog 0.2.42 (for the publication): the inferium growth accelerator, the port's first machine.
A placed accelerator schedules its own tick (the default 10 s cooldown, 180-220 ticks) and each
cycle accelerates the first bonemealable block in the column 2-11 blocks above it; it drops itself
and is crafted from essence, stones and an inferium gemstone (three at a time). The higher
accelerators stay gaps.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (the accelerator rules and their four tests in runtime.rs, the scheduled-tick glue in support.rs)

Visual: screenshots read-open 35 frame(s), sha256 9cab611f073aec314d6cde9968a7c840d9f1bf0fb731a2120bb513028bac4ff5 (growth-accelerator; the other 34 hashes are in shots-51400290328/shots-manifest.txt), verdict recorded (all 35 frames read-open: every crop frame is a first-person End-arena view over the wet farmland plot with the HUD, the held seeds and the harness feedback, showing one mature crop at age 7 with its own flower colour over the green stem - matching its parsed [age=7]/drop line; the ore frames show the placed ore under the crosshair with the Diamond Pickaxe and the matching "Changed the block at x, 120, z" chat line; growth-accelerator.png shows the green accelerator block face at the crosshair with farmland and a crop beside it, the held pickaxe and the HUD, consistent with the parsed "accelerated age 2 > control age 0; the crop 12 above stayed 0" and the 1-of-itself break; frame-quality notes only: netherite's flower is cut by the top edge, a few frames are dim, and the red "Could not set the block" chat lines are the harness's plot-refill attempts against occupied cells, not assertion failures; no frame contradicts a parsed assertion), PNGs deleted, verdict text in ports/_shared/evidence/mysticalagriculture/shots-51400290328/VERDICT-run-51400290328.txt

CI: backend=github (push-triggered run=51400290328 on ubuntu-24.04; a push trigger carries no ROUTE_DECISION line and the watcher status records backend=github); single backend: no other backend tried (the earlier runs 51387545756, 51393703304, 51395039130 and 51398326777 ran on the same backend and were product/harness reds, not backend failures)

## Next slice

- **Family:** the prudentium growth accelerator (the same machine at tier 2, range 18 - `ModBlocks.java:77` `new GrowthAcceleratorBlock(18, CropTier.TWO.getTextColor())`), then the remaining tiers; the port's Accelerator part already takes its range from the runtime constant, so the next slice generalises it per block.
- **Exact gap line:** the machines row of the Gaps bullet (the growth accelerators) - only the inferium accelerator is ported.
- **Tier fit:** content/machines; same scheduled-tick shape, one more block per tier with its own carried assets, recipe and loot.
- **In-game assertion:** setblock `mysticalagriculture:prudentium_growth_accelerator` with a crop 2 cells above it on farmland, random ticks off, fixed `ctl wait`, assert the crop's parsed age advanced while a control with no accelerator stayed 0 and a crop beyond the tier's range stayed 0; break it and assert exactly 1 of itself drops; `SELFTEST=1` expects no acceleration and must fail EXIT:1 naming the observed ages. Re-derive each tier's range from the jar at the gate (do-not-invent).

## Slice 46 - the prudentium growth accelerator, the per-tier range (0.2.43)

*Gate (the orchestrator's, re-run here).* Licence MIT rank 0 (`licence-gate` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate` exit 0
("mysticalagriculture: registry -> OURS on main (status=ported): publish an Update, never an Add").
Registry `main` head at the gate: **0.2.42** (read from `mods/mysticalagriculture.toml`), **no open
submit PR** for the id (`gh pr list -R horizon-rust/horizon-mods --state open --search
mysticalagriculture` -> empty) -> **0.2.43 verified unused** before the bump. Delivered package at
the gate: 0.2.42, 347,796 B, sha256 `852a426d…`. The manifest already named the live pin
`c666da0ce8…`/`4b21053b…` -> **no recut**. No other live session owned the port
(`gh-slice.sh active` had no mysticalagriculture row).

*Jar re-derivation (do-not-invent rule).* The upstream clone
(`ports/_shared/upstream/mysticalagriculture`, branch `1.21`, Release 8.0.29) and the exact ATM10 jar
(`MysticalAgriculture-1.21.1-8.0.29.jar`, sha1 `4a774506…`) were read fresh:
`ModBlocks.java:77` `PRUDENTIUM_GROWTH_ACCELERATOR = register("prudentium_growth_accelerator", () ->
new GrowthAcceleratorBlock(18, CropTier.TWO.getTextColor()))`. `GrowthAcceleratorBlock.java` is the
same class as the inferium one: it extends `BaseBlock(SoundType.STONE, 5.0F, 8.0F, true)`, has **no
block entity**, and its `tick` scans `betweenClosed(pos.above(2), pos.offset(0, range + 2, 0))` for the
first `BonemealableBlock`, so range **18** is the column y+2 ..= y+20 (19 cells). `getTickRate()` is
the one global `growthAcceleratorCooldown` (default 10 s -> 180/220 ticks), unchanged. The jar's data:
`recipe/prudentium_growth_accelerator.json` is `ESE/SDS/ESE` (E prudentium essence, S `c:stones`,
D prudentium gemstone) -> **3**; its loot table drops the block itself; its blockstate is one
stateless `cube_all` variant; it is in `mineable/pickaxe` and in no `needs_*_tool` tag. Its centre
item, `prudentium_gemstone`, is the jar's shapeless prosperity gemstone + 2 prudentium essence.

*Product change.* `runtime::accelerator_range(block)` returns the tier's own range (inferium 9,
prudentium 18) and the `Accelerator` BlockPart reads the range back from the ticking block's state
instead of one shared constant; the same Part is registered on both blocks. Content: the prudentium
accelerator (block declaration, item definition, blockstate/models/texture, self-drop table, recipe)
and the prudentium gemstone (item, model, texture, declaration, recipe); `tools/carry_content.py`
green: `949 files, 0 pending (jar sha1 4a774506…)`.

*TDD red (hosted, harness first).* Run **51430330642** @ `d3664828` (push, branch
`test/github-actions-mysticalagriculture`): `fmt EXIT:0`, `unit EXIT:101` - `test result: FAILED. 21
passed; 2 failed`, exactly the two new tests
(`the_prudentium_accelerator_scans_a_column_two_to_twenty_blocks_above`,
`each_accelerator_tier_reads_its_own_range`); e2e skipped by `needs: ladder`. Evidence:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-51430330642/`.
Attempts kept as evidence: **51427751139** and **51429343104** failed at `fmt` only (the const wrap,
then two assert layouts - fixed by hand to rustfmt's exact output); **51432903118** @ `7cb3226`
failed compiling (`error[E0716]: temporary value dropped while borrowed`, `src/support.rs:757` - the
`BlockStates` temporary), fixed with a binding.

*Hosted proof (Tier G primary; green).* Run **51434324887** @ `dcb48c76` (push-triggered on the
GitHub-hosted `ubuntu-24.04` runner; a push trigger carries no `ROUTE_DECISION` line and the watcher
status records `backend=github`), conclusion **success**, both jobs success, `SHOT_GATE=PASS
frames=36`; ladder fmt `EXIT:0`, unit **23 passed**, clippy **0 warnings** (`EXIT:0`), package build
x2 (`BUILD_CMP=identical`), `CHECK_EXIT=0`, `FITS_EXIT=0`. Exact parsed lines: `prudentium growth
accelerator PASS: accelerated age 2 > control age 0; the crop 21 above stayed 0`; `prudentium growth
accelerator break PASS: dropped exactly 1 of itself`; the craft cases `prudentium gemstone
(prosperity gemstone + 2 prudentium essence)` and `prudentium_growth_accelerator (4 essence + 4 stone
+ 1 gemstone -> 3)` with a wrong centre empty; the final `PASS:` line ends `EXIT:0` and quotes "a
prudentium growth accelerator under a crop advanced it to age 2 against the control's 0 (a crop 21
blocks above it stayed 0) and broke for 1 of itself". Inverted SELFTEST leg `EXIT:1` (the
prudentium assertion is the first inverted one): `(selftest, must fail) asserting the crop above the
prudentium accelerator advanced` then `FAIL: the crop above the prudentium accelerator advanced to 2
(selftest expects 0); observed ages: accelerated=2 control=0 far=0`. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-51434324887/`.

*Package duty.* The hosted workflow built the package twice byte-identically
(`BUILD_CMP=identical`, both sha256 `21e909f2…`, SDK pin `c666da0ce8…`) and `gh-slice.sh mirror`
deployed the verified artifact to the port root: **0.2.43, 353,910 B, sha256
`21e909f278cde48d15d0f70955b6610b5c4938efc3dee8742fb2f6253fcc3b6d`** (the inner `horizon-mod.toml`
and `Cargo.toml` both 0.2.43; hosted check/fits `EXIT:0`).

*Coverage added (this slice's families).*

| Family | Status |
|---|---|
| prudentium accelerator block: places, schedules its own tick, accelerates the first bonemealable cell of the 2..=20 column | tested - native leg |
| per-tier range: the prudentium block scans 18 (y+2..=20) while the inferium block keeps 9 (y+2..=11) | tested - unit + native leg |
| acceleration differential: the crop above advanced to 2 while the no-accelerator control stayed 0 (random ticks off) | tested - native leg |
| range control: a crop 21 blocks above the prudentium accelerator stayed 0 | tested - native leg |
| self-drop: survival pickaxe break -> exactly 1 prudentium_growth_accelerator | tested - native leg |
| recipe ESE/SDS/ESE (prudentium essence + `c:stones` + prudentium gemstone) -> 3, with a wrong-centre control | tested - craft_check |
| prudentium gemstone (prosperity gemstone + 2 prudentium essence) and the accelerator's item model/texture | tested - craft_check |
| prudentium gemstone block, and the jar's exact `randomTick` of the target | not ported - storage block gap; the random-tick deviation is recorded above |
| the higher accelerators (tertium, imperium, supremium, awakened supremium) | not ported - later machines |
| accelerator tooltip (the range text) | not ported - client tooltip |
| patchouli growth-accelerators entry | not ported - the guide is a gap |

Changelog 0.2.43 (for the publication): the prudentium growth accelerator. Same scheduled-tick
machine as the inferium one at range 18 (the tier's own column, now carried per block), crafted from
prudentium essence, stones and a prudentium gemstone (three at a time); the prudentium gemstone is
carried with it. The higher accelerators stay gaps.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (the per-tier range rule and its tests in runtime.rs, the state-driven range glue in support.rs)

Visual: screenshots read-open 36 frame(s), sha256 41e23cec2cde15d0c7bc276f62b377f05f3fe60bd25a38027859f31b6815c498 (prudentium-growth-accelerator; the other 35 hashes are in shots-51434324887/shots-manifest.txt), verdict recorded (all 36 frames read-open: the 30 crop frames each show one mature age-7 flower over the green stem on farmland, matching their parsed [age=7]/drop lines; inferium-material-block/inferium-ore/prosperity-ore/soulium-ore show the placed block or ore under the crosshair with the Diamond Pickaxe and the matching "Changed the block at x, y, z" chat line; prudentium-growth-accelerator.png shows the green tier-2 accelerator face at the crosshair with farmland and the crop above it, consistent with the parsed acceleration and 1-of-itself break; frame-quality notes only: nature-crop-age7 is very dark, the red "Could not set the block" chat lines are the harness's plot-refill attempts, and the Ender Dragon boss bar is visible in frames; no frame contradicts a parsed assertion), PNGs deleted, verdict text in ports/_shared/evidence/mysticalagriculture/shots-51434324887/VERDICT-run-51434324887.txt

CI: backend=github (push-triggered run=51434324887 on ubuntu-24.04; a push trigger carries no ROUTE_DECISION line and the watcher status records backend=github); single backend: no other backend tried (the earlier runs 51427751139, 51429343104, 51430330642 and 51432903118 ran on the same backend and were fmt/product/compile reds, not backend failures)

## Next slice

- **Family:** the tertium growth accelerator (`ModBlocks.java:78` `new GrowthAcceleratorBlock(27, CropTier.THREE.getTextColor())`), then imperium (36), supremium (45) and awakened supremium (54); the per-tier range table is already in `runtime::accelerator_range`, so each is one table row plus its carried assets/recipe.
- **Exact gap line:** the machines row of the Gaps bullet - the higher growth accelerators are not ported.
- **Tier fit:** content/machines; same scheduled-tick shape, one more block per tier with its own carried assets, recipe and loot.
- **In-game assertion:** setblock `mysticalagriculture:tertium_growth_accelerator` with a crop 2 cells above it on farmland, random ticks off, fixed `ctl wait`, assert the crop's parsed age advanced while a no-accelerator control stayed 0 and a crop 30 blocks above it stayed 0 (range 27 scans 2..=29, so the 21-offset control that proved prudentium is now inside); break it and assert exactly 1 of itself drops; `SELFTEST=1` expects no acceleration and must fail EXIT:1 naming the observed ages. Re-derive the range from the jar at the gate (do-not-invent).

## Slice 47 - the tertium growth accelerator and the ee172b7 re-cut (0.2.44)

*Pin gate + re-cut.* The campaign pin gate was green (`ports/_shared/sdk/ee172b7/sdk.json`,
`repin-port.sh` and `repin_plan.py` both naming `ee172b7`), so the port was re-cut first:
`ports/tools/repin-port.sh mysticalagriculture --bump patch --apply` (exit 0) moved
`[native] game` to `26.4.1`, `[native] horizon` to `ee172b7b26ebc080a62d0914363e5e3c4de68c84`
and staged `.horizon/sdk/` from `ports/_shared/sdk/ee172b7/`; `Cargo.toml` and `horizon-mod.toml`
both read 0.2.44. `tools/e2e.sh` was re-pointed from `horizon-c666da0` to `horizon-ee172b7` and
from `26.3` to `26.4.1` (the repin script's note). The GitHub workflow template at prepare time
still named launcher 0.2.114 / game 26.3, so the prepared branch commit was amended by a
branch-only 3-line adapt to launcher 0.2.123 / game 26.4.1 (the same adapt the other re-cut
branches carry, `[skip ci]`).

*Gate (the orchestrator's, re-run here).* Licence MIT rank 0 (`licence-gate.py` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate.py` exit 0
("mysticalagriculture: registry -> OURS on main (status=ported): publish an Update, never an Add");
`precheck-mod.py` exit 3 ("already ported / in registry -> work only continuation slices"). Registry
`main` head at the gate: **0.2.43** (0.2.43 was already merged; `mods/mysticalagriculture.toml` sha
`21e909f2…`), **no open PR** for the id (`gh pr list --search mysticalagriculture` -> `[]`). The
delivered package at the gate was 0.2.43, 353,910 B, sha256 `21e909f2…`. No other live session
owned the port (`gh-slice.sh active` had no mysticalagriculture row).

*Jar re-derivation (do-not-invent rule).* Upstream clone
(`ports/_shared/upstream/mysticalagriculture`, Release 8.0.29) and the ATM10 jar
(`MysticalAgriculture-1.21.1-8.0.29.jar`, sha1 `4a774506…`) read fresh:
`ModBlocks.java:78` `TERTIUM_GROWTH_ACCELERATOR = register("tertium_growth_accelerator", () ->
new GrowthAcceleratorBlock(27, CropTier.THREE.getTextColor()))`; `ModItems.java:87`
`TERTIUM_GEMSTONE = register("tertium_gemstone")`. `GrowthAcceleratorBlock.java` is the same class
as inferium/prudentium (extends `BaseBlock(STONE, 5.0F, 8.0F, true)`, no block entity; `tick`
scans `betweenClosed(pos.above(2), pos.offset(0, range + 2, 0))` -> y+2..=y+29 for range 27;
`getTickRate` unchanged). The jar's data: `recipe/tertium_growth_accelerator.json` is `ESE/SDS/ESE`
(E tertium essence, S `c:stones`, D tertium gemstone) -> **3**; `recipe/tertium_gemstone.json` is
shapeless prosperity gemstone + 2 tertium essence; `loot_table/blocks/tertium_growth_accelerator.json`
drops the block itself; blockstate one stateless `cube_all` variant; `mineable/pickaxe` member, no
`needs_*_tool`.

*Product change.* `runtime::accelerator_range` gained the tertium row
(`TERTIUM_GROWTH_ACCELERATOR` -> `TERTIUM_GROWTH_ACCELERATOR_RANGE` = 27); the constants and the
two tertium unit tests were already present in the tree from the harness-first push and failed on
the table miss, so the one-line table row is the Rust change. `support.rs`: the `Accelerator`
BlockPart is registered on `ids.tertium_growth_accelerator` (range read back from the ticking
block's state, as for the two lower tiers). Content via `tools/carry_content.py` (962 files,
0 pending, jar sha1 `4a774506…`): the tertium accelerator (block declaration, item definition,
blockstate/models/texture, self-drop table, recipe) and the tertium gemstone (item, model,
texture, declaration, recipe); `minecraft:tags/block/mineable/pickaxe` gained the accelerator.
`tools/data_shape.py`: 244 recipe/loot files, every one in the 26.3 dialect. `tools/craft_check.py`
gained three cases: the accelerator ESE/SDS/ESE -> 3, a wrong-centre control, and the tertium
gemstone shapeless craft.

*TDD red (hosted, harness first).* The two tertium runtime tests (`each_accelerator_tier_reads_its_own_range`,
`the_tertium_accelerator_scans_a_column_two_to_twenty_nine_blocks_above`), the tertium e2e phase and
the craft cases were pushed before the product change; hosted run **51455475875** @ `8a692d8c`:
`fmt EXIT:0`, `unit EXIT:101` - `test result: FAILED. 22 passed; 2 failed`, exactly those two
(`left: None, right: Some(27)` and `the tertium accelerator block has a range`); e2e skipped by
`needs: ladder`. Evidence: `ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-51455475875/`.

*Hosted proof (Tier G primary; green, ee172b7 / 26.4.1).* Run **51605718150** @ `88d7cd23`
(branch `test/github-actions-mysticalagriculture`; dispatched with `gh-slice.sh dispatch` ->
`ROUTE_DECISION backend=github kind=full runner_label=ubuntu-24.04`, conclusion **success**, both
jobs success, `SHOT_GATE=PASS frames=37`; ladder job `ladder (fmt/test/clippy)` success, e2e job
success): ladder fmt `EXIT:0`, unit **24 passed** (`test result: ok. 24 passed; 0 failed`, `EXIT:0`),
clippy **0 warnings** (`EXIT:0`), package build x2 (`BUILD_CMP=identical`, both sha256 `2640bb0f…`),
`CHECK_EXIT=0`, `FITS_EXIT=0` (`ee172b7 made for`, `EXIT:0`), native-build `native-ee172b7-82a452290553
built and selected for its instance` `EXIT:0`, prepare `EXIT:0` (`nightly-2026-12-24-ee172b7 is
prepared.`). Exact parsed lines: `tertium growth accelerator PASS: accelerated age 2 > control age 0;
the crop 30 above stayed 0`; `{"scenario":"tertium growth accelerator plain","block":"minecraft:air",
"block_before":"mysticalagriculture:tertium_growth_accelerator","drops":{"mysticalagriculture:tertium_growth_accelerator":1}}`
with `tertium growth accelerator break PASS: dropped exactly 1 of itself`; the craft cases
`tertium growth accelerator: 4 essence + 4 stone + 1 gemstone -> 3 -> {"count": 3, "item":
"mysticalagriculture:tertium_growth_accelerator", "slot": 200}`, `tertium growth accelerator: a wrong
centre -> nothing -> null`, `1 prosperity gemstone + 2 tertium essence -> tertium_gemstone ->
{"count": 1, "item": "mysticalagriculture:tertium_gemstone", "slot": 200}`; the final `PASS:` line
ends `EXIT:0` and quotes "a tertium growth accelerator under a crop advanced it to age 2 against the
control's 0 (a crop 30 blocks above it stayed 0) and broke for 1 of itself". Inverted SELFTEST leg
`EXIT:1` (the tertium assertion is the first inverted one): `(selftest, must fail) asserting the crop
above the tertium accelerator advanced` then `FAIL: the crop above the tertium accelerator advanced
to 2 (selftest expects 0); observed ages: accelerated=2 control=0 far=0`. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-51605718150/`; accepted logs at
`ports/_shared/evidence/mysticalagriculture/repin-ee172b7/e2e-{default,selftest}-51605718150.log`.

*Package duty.* The hosted workflow built the package twice byte-identically (`BUILD_CMP=identical`,
both sha256 `2640bb0f…`, SDK pin `ee172b7b26…`, `check` prints `mysticalagriculture 0.2.44 (native-mod,
format native-1/ee172b7b26…/4b21053b…, for 26.4.1)`) and `gh-slice.sh mirror` deployed the verified
artifact to the port root: **0.2.44, 358,945 B, sha256
`2640bb0f4f334c9e1c1411e00375f9f380fb6470a712c15ffbb238bf6541dc32`** (971 entries; the inner
`horizon-mod.toml` and `Cargo.toml` both 0.2.44; hosted check/fits `EXIT:0`). No README drift: the
prepared branch carries the port's README (verify-sdk-package reads a package that matches the tree).

*Coverage added (this slice's families).*

| Family | Status |
|---|---|
| tertium accelerator block: places, schedules its own tick, accelerates the first bonemealable cell of the 2..=29 column | tested - native leg |
| per-tier range: the tertium block scans 27 (y+2..=29) while inferium keeps 9 and prudentium 18 | tested - unit + native leg |
| acceleration differential: the crop above advanced to 2 while the no-accelerator control stayed 0 (random ticks off) | tested - native leg |
| range control: a crop 30 blocks above the tertium accelerator stayed 0 | tested - native leg |
| self-drop: survival pickaxe break -> exactly 1 tertium_growth_accelerator | tested - native leg |
| recipe ESE/SDS/ESE (tertium essence + `c:stones` + tertium gemstone) -> 3, with a wrong-centre control | tested - craft_check |
| tertium gemstone (prosperity gemstone + 2 tertium essence) and the accelerator's item model/texture | tested - craft_check |
| the jar's exact `randomTick` of the target | not expressible - `block_random_tick` needs a `ServerHost`; the port advances one age step (deviation recorded in Slice 45) |
| the higher accelerators (imperium 36, supremium 45, awakened supremium 54) | not ported - later machines |
| accelerator tooltip (the range text) | not ported - client tooltip |
| patchouli growth-accelerators entry | not ported - the guide is a gap |

Changelog 0.2.44 (for the publication): the tertium growth accelerator, re-cut to SDK ee172b7 /
game 26.4.1. Same scheduled-tick machine as the inferium and prudentium ones at range 27 (the
tier's own column, y+2..=29), crafted from tertium essence, stones and a tertium gemstone (three at
a time); the tertium gemstone (prosperity gemstone + 2 tertium essence) is carried with it. The
imperium, supremium and awakened supremium accelerators stay gaps.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (the tertium range table row and its two tests in runtime.rs, the Accelerator part registration in support.rs)

Visual: screenshots read-open 37 frame(s), sha256 f3d21dcffd0f60c55a169c2b39d2ecc6958860cf6f5236c6851abd24a13e3757 (tertium-growth-accelerator; the other 36 hashes are in shots-51605718150/shots-manifest.txt), verdict recorded (all 37 frames read-open: the 30 crop frames each show one mature age-7 flower over the green stem on farmland, matching their parsed [age=7]/loot lines; inferium-material-block/inferium-ore/prosperity-ore/soulium-ore show the placed block or ore under the crosshair with the Diamond Pickaxe and the matching "Changed the block at x, y, z" chat line; tertium-growth-accelerator.png shows the green tier-3 accelerator face under the crosshair with farmland and the crop above it, consistent with the parsed "accelerated age 2 > control age 0; the crop 30 above stayed 0" and the 1-of-itself break; prudentium-growth-accelerator.png and growth-accelerator.png show the tier-2 and tier-1 accelerators the same way; frame-quality notes only: red "Could not set the block" chat lines are the harness's plot-refill attempts, water/wood/soulium-ore frames carry magenta enderman particles, netherite's flower is very dark, and the Ender Dragon boss bar is visible; no frame contradicts a parsed assertion), PNGs deleted, verdict text in ports/_shared/evidence/mysticalagriculture/shots-51605718150/VERDICT-run-51605718150.txt

CI: backend=github (ROUTE_DECISION backend=github kind=full runner_label=ubuntu-24.04; run=51605718150 on ubuntu-24.04); single backend: no other backend tried (the red run 51455475875 ran on the same backend and was a product red, not a backend failure)

## Next slice

- **Family:** the imperium growth accelerator (`ModBlocks.java:79` `new GrowthAcceleratorBlock(36, CropTier.FOUR.getTextColor())`), then supremium (45) and awakened supremium (54); the per-tier range table is already in `runtime::accelerator_range`, so each is one table row plus its carried assets/recipe.
- **Exact gap line:** the machines row of the Gaps bullet - the higher growth accelerators are not ported (only inferium, prudentium and tertium are).
- **Tier fit:** content/machines; same scheduled-tick shape, one more block per tier with its own carried assets, recipe and loot.
- **In-game assertion:** setblock `mysticalagriculture:imperium_growth_accelerator` with a crop 2 cells above it on farmland, random ticks off, fixed `ctl wait`, assert the crop's parsed age advanced while a no-accelerator control stayed 0 and a crop 39 blocks above it stayed 0 (range 36 scans 2..=38, so the 30-offset control that proved tertium is now inside); break it and assert exactly 1 of itself drops; `SELFTEST=1` expects no acceleration and must fail EXIT:1 naming the observed ages. Re-derive the range from the jar at the gate (do-not-invent).

## Slice 48 - the imperium growth accelerator (0.2.45)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-ee172b7/gate-imperium-accelerator.log`).*
Scoped goal quoted from the notes tail `## Next slice`: "the imperium growth accelerator (`ModBlocks.java:79` `new GrowthAcceleratorBlock(36, CropTier.FOUR.getTextColor())`), then supremium (45) and awakened supremium (54); the per-tier range table is already in `runtime::accelerator_range`, so each is one table row plus its carried assets/recipe." Licence MIT rank 0 (`licence-gate.py` exit 0: "mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate.py` exit 0 ("OURS on main (status=ported): publish an Update, never an Add"). Manifest already named the live pin `ee172b7b26…`/`4b21053b…` (game 26.4.1) -> **no recut**; delivered package at the gate: 0.2.44, 358,945 B, sha256 `2640bb0f4f334c9e1c1411e00375f9f380fb6470a712c15ffbb238bf6541dc32`. Registry `main` head at the gate: **0.2.44** (sha256 `2640bb0f…dc32`), **no open submit PR** (`gh pr list -R horizon-rust/horizon-mods --state open --search mysticalagriculture` -> `[]`) -> **0.2.45 verified unused** before the bump. No other live session owned the port (`gh-slice.sh active` had no mysticalagriculture row).

*Jar re-derivation (do-not-invent rule).* The upstream clone (`ports/_shared/upstream/mysticalagriculture`, Release 8.0.29) and the exact ATM10 jar (`MysticalAgriculture-1.21.1-8.0.29.jar`, sha1 `4a774506…`) were read fresh: `ModBlocks.java:79` `IMPERIUM_GROWTH_ACCELERATOR = register("imperium_growth_accelerator", () -> new GrowthAcceleratorBlock(36, CropTier.FOUR.getTextColor()))`; `GrowthAcceleratorBlock.java` is the same class as the lower three (extends `BaseBlock(STONE, 5.0F, 8.0F, true)`, no block entity; `tick` scans `betweenClosed(pos.above(2), pos.offset(0, range + 2, 0))` -> y+2..=y+38 for range 36; `getTickRate` unchanged). The jar's data: `recipe/imperium_growth_accelerator.json` is `ESE/SDS/ESE` (E imperium essence, S `c:stones`, D imperium gemstone) -> **3**; `recipe/imperium_gemstone.json` is shapeless prosperity gemstone + 2 imperium essence; `loot_table/blocks/imperium_growth_accelerator.json` drops the block itself; blockstate one stateless `cube_all` variant; `mineable/pickaxe` member, no `needs_*_tool`. The `_static` block/item model siblings are referenced by nothing upstream and are not carried. No upstream defect found in this family.

*Product change.* `runtime` gained `IMPERIUM_GROWTH_ACCELERATOR`, `IMPERIUM_GROWTH_ACCELERATOR_RANGE = 36` and the table row in `accelerator_range`; `support.rs` registered the `Accelerator` BlockPart on `ids.imperium_growth_accelerator` (range read back from the ticking block's state, as for the lower tiers). Content via `tools/carry_content.py` (red: `--check` exit 1, 15 pending; green: **975 files, 0 pending**, jar sha1 `4a774506…`; `tools/data_shape.py --data data` **247/247**): the imperium accelerator (block declaration, item definition, blockstate/models/texture, self-drop table, recipe) and the imperium gemstone (item, model, texture, declaration, recipe); `data/minecraft/tags/block/mineable/pickaxe` gained the accelerator. `README.md` and the manifest description were updated for the new tier.

*TDD red (hosted, harness first).* The two new imperium runtime tests (`the_imperium_accelerator_scans_a_column_two_to_thirty_eight_blocks_above`, `each_accelerator_tier_reads_its_own_range` extended with the imperium row), the imperium e2e phase and the three craft cases were pushed with no product change. Test-pipeline run **51667826358** @ `b46b601` (push twin of dispatched `51667826379`, which hit the author repo's legacy `ci.yml` and failed in SDK preparation), conclusion **failure**: `fmt EXIT:0`, `unit EXIT:101` - `test result: FAILED. 23 passed; 2 failed`, exactly those two (`left: None, right: Some(36)` and `the imperium accelerator block has a range`); e2e skipped by `needs: ladder`. Evidence: `ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-51667826358/full-red.log`.

*Attempts kept as evidence (harness only, product bytes unchanged).* Run **51669712444** @ `75f3a34` (`ROUTE_DECISION backend=github kind=full runner_label=ubuntu-24.04`) had the ladder green (25 tests, 0 warnings, `BUILD_CMP=identical`, check/fits `EXIT:0`) and every imperium assertion green (`imperium growth accelerator PASS: accelerated age 2 > control age 0; the crop 39 above stayed 0`, screenshot captured), then failed at the imperium self-break: the phase's cells x=18..22 lay outside the End arena's stone floor (x=24..64), so the player fell 9-10 blocks per retry and every `ctl break` answered "out of reach". Fix: moved the phase to x=50/52/54 (inside the arena floor, clear of all other cells) and added a `floor` re-assert before the break loop. Re-prepared (`GHSLICE_PREPARE_SKIP_CI=1`, branch `998fff9`) and re-dispatched.

*Hosted proof (Tier G primary; green, ee172b7 / 26.4.1).* Run **51672015421** @ `998fff9` (`ROUTE_DECISION backend=github kind=full run=51672015421 runner_label=ubuntu-24.04`; availability-aware least-utilization: github 19/20, sengi circuit-open queue-stalled, groundbox quota-exhausted, circle token invalid), conclusion **success**, both jobs success, `SHOT_GATE=PASS frames=38`: ladder fmt `EXIT:0`, unit **25 passed**, clippy **0 warnings** (`EXIT:0`), package build x2 (`BUILD_CMP=identical`, both sha256 `3e6c8c03…`), `CHECK_EXIT=0`, `FITS_EXIT=0` (`ee172b7 made for`), native-build `EXIT:0`, prepare `EXIT:0`. Exact parsed lines: `imperium growth accelerator PASS: accelerated age 2 > control age 0; the crop 39 above stayed 0`; `{"scenario":"imperium growth accelerator plain","block":"minecraft:air","block_before":"mysticalagriculture:imperium_growth_accelerator","drops":{"mysticalagriculture:imperium_growth_accelerator":1}}` with `imperium growth accelerator break PASS: dropped exactly 1 of itself`; the craft cases `imperium growth accelerator: 4 essence + 4 stone + 1 gemstone -> 3 -> {"count": 3, "item": "mysticalagriculture:imperium_growth_accelerator", "slot": 200}`, `imperium growth accelerator: a wrong centre -> nothing -> null`, `1 prosperity gemstone + 2 imperium essence -> imperium_gemstone`; the final `PASS:` line ends `EXIT:0`. Inverted SELFTEST leg `EXIT:1` (the imperium assertion is the first inverted one): `(selftest, must fail) asserting the crop above the imperium accelerator advanced` then `FAIL: the crop above the imperium accelerator advanced to 2 (selftest expects 0); observed ages: accelerated=2 control=0 far=0`. Mirrored: `ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-51672015421/`; accepted logs at `ports/_shared/evidence/mysticalagriculture/repin-ee172b7/e2e-{default,selftest}-51672015421.log`.

*Package duty.* The hosted workflow built the package twice byte-identically (`BUILD_CMP=identical`, both sha256 `3e6c8c03…`, SDK pin `ee172b7b26…`) and `gh-slice.sh mirror` deployed that verified artifact to the port root: **0.2.45, 363,829 B, sha256 `3e6c8c0380c0227757cccefa55b9b04de4c04dd8787838715d43a23c303f6015`** (990 entries; inner `horizon-mod.toml` and `Cargo.toml` both 0.2.45; hosted check/fits `EXIT:0`). No README drift: the prepared branch carries the port's README.

*Coverage added (this slice's families).*

| Family | Status |
|---|---|
| imperium accelerator block: places, schedules its own tick, accelerates the first bonemealable cell of the 2..=38 column | tested - native leg |
| per-tier range: the imperium block scans 36 (y+2..=38) while inferium keeps 9, prudentium 18 and tertium 27 | tested - unit + native leg |
| acceleration differential: the crop above advanced to 2 while the no-accelerator control stayed 0 (random ticks off) | tested - native leg |
| range control: a crop 39 blocks above the imperium accelerator stayed 0 | tested - native leg |
| self-drop: survival pickaxe break -> exactly 1 imperium_growth_accelerator | tested - native leg |
| recipe ESE/SDS/ESE (imperium essence + `c:stones` + imperium gemstone) -> 3, with a wrong-centre control | tested - craft_check |
| imperium gemstone (prosperity gemstone + 2 imperium essence) and the accelerator's item model/texture | tested - craft_check |
| the jar's exact `randomTick` of the target | not expressible - `block_random_tick` needs a `ServerHost`; the port advances one age step (deviation recorded in Slice 45) |
| the higher accelerators (supremium 45, awakened supremium 54) | not ported - later machines |
| accelerator tooltip (the range text) | not ported - client tooltip |
| patchouli growth-accelerators entry | not ported - the guide is a gap |

Changelog 0.2.45 (for the publication): the imperium growth accelerator. Same scheduled-tick machine as the inferium, prudentium and tertium ones at range 36 (the tier's own column, y+2..=38), crafted from imperium essence, stones and an imperium gemstone (three at a time); the imperium gemstone (prosperity gemstone + 2 imperium essence) is carried with it. The supremium and awakened supremium accelerators stay gaps.

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (the imperium range table row and its two tests in runtime.rs, the Accelerator part registration in support.rs)

Visual: screenshots read-open 38 frame(s), sha256 6f3c40ba82c8bdf73fbe2eca307199644714e07b4e6845f145f917669b89458b (imperium-growth-accelerator; the other 37 hashes are in shots-51672015421/VERDICT-run-51672015421.txt), verdict recorded (all 38 frames read-open: imperium-growth-accelerator.png shows the blue tier-4 accelerator block face under the crosshair with farmland and the crop above it, the held pickaxe and the HUD - consistent with the parsed "accelerated age 2 > control age 0; the crop 39 above stayed 0" and the 1-of-itself break; tertium/prudentium/growth-accelerator.png show the red, green and yellow-green lower tiers the same way; the 30 crop frames each show one mature age-7 flower over the green stem on the wet farmland plot with HUD and harness feedback; inferium-material-block/inferium-ore/prosperity-ore/soulium-ore show the placed block or ore under the crosshair with the Diamond Pickaxe and the matching "Changed the block at x, 120, z" chat line; the red "Could not set the block" lines are plot-refill attempts against occupied cells, not assertion failures; no frame contradicts a parsed assertion), PNGs deleted

CI: backend=github (ROUTE_DECISION backend=github kind=full run=51672015421 runner_label=ubuntu-24.04); single backend: no other backend tried (the earlier red run 51667826358 and harness-cell run 51669712444 ran on the same backend and were product/harness reds, not backend failures)

CF: published as PR 3973 (https://github.com/horizon-rust/horizon-mods/pull/3973) with 0.2.45 head; ROUTE_DECISION backend=cloudflare kind=release_validation_result mod=mysticalagriculture version=0.2.45 build=887dd6c9-3a4a-456a-a3a0-86b6286d8a3b trigger=push_event outcome=success version_id=6c331ea0-54ab-44fb-b872-e9b64062cead sha256=3e6c8c0380c0227757cccefa55b9b04de4c04dd8787838715d43a23c303f6015 size=363829
BUILD_UUID=887dd6c9-3a4a-456a-a3a0-86b6286d8a3b
VERSION_ID=6c331ea0-54ab-44fb-b872-e9b64062cead
LIVE_VALIDATION=PASS mod=mysticalagriculture version=0.2.45 sha256=3e6c8c0380c0227757cccefa55b9b04de4c04dd8787838715d43a23c303f6015 size_bytes=363829
EXIT:0

## Slice 49 - the supremium growth accelerator (0.2.46)

*Gate (log: `ports/_shared/evidence/mysticalagriculture/repin-ee172b7/gate-supremium-accelerator.log`).*
The brief `var/migration/brief-next-hy4-mysticalagriculture.md` still named the imperium
accelerator (0.2.45), but this port's own notes tail (slice 48) shows that family already
implemented, hosted-proved (run 51672015421), published (PR #3973) and Cloudflare-validated.
The open row is slice 48's coverage table: "the higher accelerators (supremium 45,
awakened supremium 54) | not ported - later machines", and its changelog "The supremium
and awakened supremium accelerators stay gaps." Licence MIT rank 0 (`licence-gate.py` exit 0:
"mysticalagriculture: MIT  status=ported -> dispatchable"); `dispatch-gate.py` exit 0
("OURS on main (status=ported): publish an Update, never an Add"). Manifest already named
the live pin `ee172b7b26…`/`4b21053b…` (game 26.4.1) -> **no recut**. Registry `main` head
at the gate: **0.2.45** (sha256 `3e6c8c03…6015`, the delivered bytes), **no open submit PR**
-> **0.2.46 verified unused** before the bump. No other live session owned the port.

*Jar re-derivation (do-not-invent rule).* Upstream clone
(`ports/_shared/upstream/mysticalagriculture`, Release 8.0.29) and the exact ATM10 jar
(`MysticalAgriculture-1.21.1-8.0.29.jar`, sha1 `4a774506…`) read fresh:
`ModBlocks.java:80` `SUPREMIUM_GROWTH_ACCELERATOR = register("supremium_growth_accelerator",
() -> new GrowthAcceleratorBlock(45, CropTier.FIVE.getTextColor()))`;
`GrowthAcceleratorBlock.java` is the same class as the lower four (extends
`BaseBlock(STONE, 5.0F, 8.0F, true)`, no block entity; `tick` scans
`betweenClosed(pos.above(2), pos.offset(0, range + 2, 0))` -> y+2..=y+47 for range 45;
`getTickRate` unchanged). Jar data: `recipe/supremium_growth_accelerator.json` is
`ESE/SDS/ESE` (E supremium essence, S `c:stones`, D supremium gemstone) -> **3**;
`recipe/supremium_gemstone.json` is shapeless prosperity gemstone + 2 supremium essence;
`loot_table/blocks/supremium_growth_accelerator.json` drops the block itself; blockstate
one stateless `cube_all` variant; `mineable/pickaxe` member, no `needs_*_tool`.
The `_static` model siblings are referenced by nothing upstream and are not carried.
No upstream defect found in this family.

*Scope boundary.* `ModBlocks.java:81` `AWAKENED_SUPREMIUM_GROWTH_ACCELERATOR` (range 54)
is **blocked(awakened_supremium_essence not ported)**: its recipe and gemstone need
`mysticalagriculture:awakened_supremium_essence`, which requires the unported awakening
altar, so carrying the block would create unobtainable dead content.

*Product change.* `runtime` gained `SUPREMIUM_GROWTH_ACCELERATOR`,
`SUPREMIUM_GROWTH_ACCELERATOR_RANGE = 45` and the table row in `accelerator_range`;
`support.rs` added the `Ids` field, resolved it and registered the same `Accelerator`
BlockPart (range read back from the ticking block's state, as for the lower tiers).
Content via `tools/carry_content.py` (red: `--check` 15 pending; green: **988 files,
0 pending**, jar sha1 `4a774506…`; `tools/data_shape.py --data data` **250/250**):
the supremium accelerator (block declaration, item definition, blockstate/models/texture,
self-drop table, recipe) and the supremium gemstone (item, model, texture, declaration,
recipe); `data/minecraft/tags/block/mineable/pickaxe` gained the accelerator.
`README.md` and the manifest description were updated for the new tier.

*TDD red (hosted, harness first).* The two new supremium runtime tests
(`the_supremium_accelerator_scans_a_column_two_to_forty_seven_blocks_above`,
`each_accelerator_tier_reads_its_own_range` extended with the supremium row), the
supremium e2e phase and the three craft cases were pushed with no product change.
Run **51682868145** @ `0c966e2` (`ROUTE_DECISION backend=github kind=full
runner_label=ubuntu-24.04`), conclusion **failure**: `fmt EXIT:0`,
`unit EXIT:101` - `test result: FAILED. 24 passed; 2 failed`, exactly those two
(`left: None, right: Some(45)` and `the supremium accelerator block has a range`);
e2e skipped by `needs: ladder`. Evidence:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-51682868145/full-red.log`.

*Hosted proof (Tier G primary; green, ee172b7 / 26.4.1).* The first green dispatch
attempt was refused admission (`queue-backlog`, running 14/20 queued 21/20); after the
backlog dropped to 19 the dispatch was admitted: `ROUTE_DECISION backend=github kind=full
runner_label=ubuntu-24.04`, `ROUTE_ADMISSION backend=github allowed=yes reason=github-ok
(running 15/20 queued 19/20)`. Run **51684138152** @ `5da92b7`, conclusion **success**,
both jobs success, `SHOT_GATE=PASS frames=39`: ladder fmt `EXIT:0`, unit **26 passed**,
clippy **0 warnings** (`EXIT:0`), package build x2 (`BUILD_CMP=identical`, both sha256
`1f408732…`), `CHECK_EXIT=0`, `FITS_EXIT=0` (`ee172b7 made for`), native-build `EXIT:0`,
prepare `EXIT:0`. Exact parsed lines: `supremium growth accelerator PASS: accelerated age
2 > control age 0; the crop 48 above stayed 0`;
`{"scenario":"supremium growth accelerator plain","block":"minecraft:air","block_before":"mysticalagriculture:supremium_growth_accelerator","drops":{"mysticalagriculture:supremium_growth_accelerator":1}}`
with `supremium growth accelerator break PASS: dropped exactly 1 of itself`; the craft
cases `supremium growth accelerator: 4 essence + 4 stone + 1 gemstone -> 3`, a wrong-centre
control -> null, `1 prosperity gemstone + 2 supremium essence -> supremium_gemstone`;
final `PASS:` + `EXIT:0`. Inverted SELFTEST leg `EXIT:1` (the supremium assertion is the
first inverted one): `(selftest, must fail) asserting the crop above the supremium
accelerator advanced` then `FAIL: the crop above the supremium accelerator advanced to 2
(selftest expects 0); observed ages: accelerated=2 control=0 far=0`. Mirrored:
`ports/_shared/evidence/github-actions-probes/mysticalagriculture/run-51684138152/`;
accepted logs at `ports/_shared/evidence/mysticalagriculture/repin-ee172b7/e2e-{default,selftest}-51684138152.log`.

*Package duty.* The hosted workflow built the package twice byte-identically
(`BUILD_CMP=identical`, both sha256 `1f408732…`, SDK pin `ee172b7b26…`) and
`gh-slice.sh mirror` deployed that verified artifact to the port root:
**0.2.46, 368,752 B, sha256
`1f40873250311f26531556a3b9d53331c1e00bd3dc871219e8128dbf15f6d328`** (997 entries;
inner `horizon-mod.toml` and `Cargo.toml` both 0.2.46; hosted check/fits `EXIT:0`).
No README drift: the branch README was synced before dispatch, so `verify-sdk-package.py`
reads "package matches the tree" (1/1, 26 tests, clippy 0 warnings).

*Coverage added (this slice's families).*

| Family | Status |
|---|---|
| supremium accelerator block: places, schedules its own tick, accelerates the first bonemealable cell of the 2..=47 column | tested - native leg |
| per-tier range: supremium scans 45 (y+2..=47) while inferium keeps 9, prudentium 18, tertium 27 and imperium 36 | tested - unit + native leg |
| acceleration differential: the crop above advanced to 2 while the no-accelerator control stayed 0 (random ticks off) | tested - native leg |
| range control: a crop 48 blocks above the supremium accelerator stayed 0 | tested - native leg |
| self-drop: survival pickaxe break -> exactly 1 supremium_growth_accelerator | tested - native leg |
| recipe ESE/SDS/ESE (supremium essence + `c:stones` + supremium gemstone) -> 3, with a wrong-centre control | tested - craft_check |
| supremium gemstone (prosperity gemstone + 2 supremium essence) and the accelerator's item model/texture | tested - craft_check |
| the jar's exact `randomTick` of the target | not expressible - `block_random_tick` needs a `ServerHost`; the port advances one age step (deviation recorded in Slice 45) |
| awakened supremium accelerator (range 54) | blocked(awakened_supremium_essence not ported) |
| accelerator tooltip (the range text) | not ported - client tooltip |
| patchouli growth-accelerators entry | not ported - the guide is a gap |

Changelog 0.2.46 (for the publication): the supremium growth accelerator. Same scheduled-tick
machine as the lower five at range 45 (the tier's own column, y+2..=47), crafted from
supremium essence, stones and a supremium gemstone (three at a time); the supremium gemstone
(prosperity gemstone + 2 supremium essence) is carried with it. The awakened supremium
accelerator stays blocked on awakened supremium essence (the awakening altar is not ported).

Skills: superpowers/using-superpowers,writing-plans,test-driven-development,systematic-debugging,verification-before-completion; BeautifulRust/rust-best-practices (the supremium range table row and its two tests in runtime.rs, the Accelerator part registration in support.rs)

Visual: screenshots read-open 39 frame(s), sha256 5b5443ec88d38b9b40716c716f245ab8917c043d38d5be1473a720f906c185f9 (supremium-growth-accelerator; the other 38 hashes are in shots-51684138152/VERDICT-run-51684138152.txt), verdict recorded (all 39 frames read-open: supremium-growth-accelerator.png shows the dark-red tier-5 accelerator face at 58,120,2 with the pickaxe and HUD, matching the parsed acceleration and 1-of-itself break; the four lower accelerator frames show tier-4 blue, tier-3 orange-red, tier-2 green and tier-1 yellow-green faces; the five ore/block frames and 30 crop frames show their placed blocks / mature age-7 flowers over wet farmland with the HUD; frame-quality notes only: coal dark under the dragon, redstone veiled by magenta dragon particles, emerald/experience flowers cut by the frame edge, inferium-material-block dark; no frame contradicts a parsed assertion), PNGs deleted

CI: backend=github (ROUTE_DECISION backend=github kind=full run=51684138152 runner_label=ubuntu-24.04); single backend: no other backend tried (the red run 51682868145 ran on the same backend and was a product red, not a backend failure; the first green dispatch was refused admission on queue backlog and re-dispatched on the same backend once the backlog dropped)

## Next slice

- **Family:** the awakened supremium growth accelerator is blocked on awakened supremium essence; the next workable machines family is the awakening altar chain (`awakened_supremium_essence`, `awakened_supremium` crop/essence/seeds and the altar's other inputs) if its scheduled-tick shape is expressible, or a re-check of `blocked(awakened_supremium_essence not ported)` at the next pin.
- **Exact gap line:** slice 49's coverage row `awakened supremium accelerator (range 54) | blocked(awakened_supremium_essence not ported)` plus the machines row of the Gaps bullet (infuser, reprocessor, seed reprocessor, soul jars, essence vessel, spawner).
- **Tier fit:** content/machines; `accelerator_range` already has the awakened tier's table slot to add (54), and its assets/recipe/loot follow the supremium pattern, but the acquisition path needs the awakening-altar machine.
- **In-game assertion (when unblocked):** setblock `mysticalagriculture:awakened_supremium_growth_accelerator` with a crop 2 cells above it on farmland, random ticks off, fixed `ctl wait`, assert the crop's parsed age advanced while a no-accelerator control stayed 0 and a crop 57 blocks above it stayed 0 (range 54 scans 2..=56, so the 48-offset supremium control is now inside); break it and assert exactly 1 of itself drops; `SELFTEST=1` expects no acceleration and must fail EXIT:1 naming the observed ages.
