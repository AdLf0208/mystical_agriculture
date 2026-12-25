#!/usr/bin/env python3
"""Craft the two inferium recipes in a real crafting table.

Called by tools/e2e.sh with the open game's control socket. The harness's
crafting grid is slots 100-108 row-major, result 200 (`ctl screen`). Cases:

  1. shaped `inferium_seeds`: eight essence around one wheat seed ->
     `mysticalagriculture:inferium_seeds` x1, and the stack reaches the
     inventory (the jar's `EEE/ESE/EEE` recipe);
  2. its control: a stick in the centre -> empty result;
  3. shapeless `inferium_ingot`: prosperity ingot + two essence ->
     `mysticalagriculture:inferium_ingot` x1;
  4. its control: wheat seeds instead of the essence -> empty result;
  5. shapeless `inferium_farmland`: one essence + one vanilla farmland ->
     `mysticalagriculture:inferium_farmland`;
  6. its control: essence + dirt -> empty result;
  7. shaped `dirt_seeds`: 4 inferium essence + 4 dirt + 1 prosperity seed base
     (`MEM/ESE/MEM`, `gate-dirtcrop.log`) -> `mysticalagriculture:dirt_seeds`,
     and a gravel control staying empty;
  8. shaped essence conversion: 8 dirt essence in a ring ->
     `minecraft:dirt` x24, and an inferium-ring control staying empty;
  9. shaped `wood_seeds`: 4 inferium essence + 4 oak logs + 1 prosperity seed
     base (`MEM/ESE/MEM`, the M is the TAG `#minecraft:logs`) ->
     `mysticalagriculture:wood_seeds`, and a gravel control staying empty;
 10. the eight wood-essence conversions: 3 wood essence in each log's own
     pattern -> 16 of that log, and a pattern-less control staying empty;
 11. shaped `ice_seeds`: 4 inferium essence + 4 minecraft:ice + 1 prosperity
     seed base (`MEM/ESE/MEM`, M is the ITEM `minecraft:ice`, ModCrops:32) ->
     `mysticalagriculture:ice_seeds`, and a packed-ice control staying empty;
 12. the two ice-essence conversions: 8 ice essence in a ring ->
     `minecraft:ice` x24, 9 in the full grid -> `minecraft:packed_ice` x20,
     and a short/filled-centre control staying empty;
 13. shaped `deepslate_seeds`: 4 inferium essence + 4 minecraft:deepslate +
     1 prosperity seed base (`MEM/ESE/MEM`, M is the ITEM
     `minecraft:deepslate`, ModCrops:33) -> `mysticalagriculture:deepslate_seeds`,
     and a cobbled-deepslate control staying empty;
 14. the deepslate-essence conversion: 8 deepslate essence in a ring ->
     `minecraft:cobbled_deepslate` x24, and a short-ring control staying empty;
 15. shaped `coal_seeds`: 4 prudentium essence + 4 minecraft:coal + 1
     prosperity seed base (`MEM/ESE/MEM`, M is the ITEM `minecraft:coal`,
     ModCrops:38, tier TWO so E is prudentium, CropComponentIngredient:70) ->
     `mysticalagriculture:coal_seeds`, and a charcoal control staying empty;
 16. the coal-essence ring: 8 coal essence -> `minecraft:coal` x12, and a
     short-ring control staying empty;
 17. the conversions unblocked by coal essence, each `EEE/ECE/EEE` with C =
     coal essence: stone essence -> 20 stone, deepslate essence -> 20
     deepslate, wood essence -> 12 charcoal; and each ring with a wrong centre
     item staying empty.
 18. shaped `amethyst_seeds`: 4 prudentium essence + 4 minecraft:amethyst_shard
     + 1 prosperity seed base (`MEM/ESE/MEM`, M is the ITEM
     `minecraft:amethyst_shard`, ModCrops:41, tier TWO so E is prudentium,
     CropComponentIngredient:70) -> `mysticalagriculture:amethyst_seeds`, and an
     amethyst-block control staying empty;
 19. the amethyst-essence ring: 8 amethyst essence -> `minecraft:amethyst_shard`
     x20, and a short-ring control staying empty;
 20. shaped `copper_seeds`: 4 tertium essence + 4 minecraft:copper_ingot + 1
     prosperity seed base (`MEM/ESE/MEM`, M is the ITEM `minecraft:copper_ingot`,
     ModCrops:53, tier THREE so E is tertium, CropComponentIngredient:70) ->
     `mysticalagriculture:copper_seeds`, and a copper-block control staying empty;
 21. the copper-essence ring: 8 copper essence -> `minecraft:copper_ingot` x6,
     and a short-ring control staying empty;
 22. shaped `iron_seeds`: 4 tertium essence + 4 minecraft:iron_ingot + 1
     prosperity seed base (`MEM/ESE/MEM`, M is the TAG `#c:ingots/iron`,
     ModCrops:52, tier THREE so E is tertium, CropComponentIngredient:70) ->
     `mysticalagriculture:iron_seeds`, and an iron-block control staying empty;
 23. the iron-essence ring: 8 iron essence -> `minecraft:iron_ingot` x6,
     and a short-ring control staying empty;
 24. shaped `obsidian_seeds`: 4 tertium essence + 4 obsidian + 1 prosperity
     seed base (`MEM/ESE/MEM`, M is the ITEM `minecraft:obsidian`,
     ModCrops:57, tier THREE so E is tertium, CropComponentIngredient:70) ->
     `mysticalagriculture:obsidian_seeds`, and a crying-obsidian control
     staying empty;
 25. the obsidian-essence ring: 8 obsidian essence -> `minecraft:obsidian` x8,
     and a short-ring control staying empty;
  26. shaped `nether_quartz_seeds`: 4 tertium essence + 4 quartz + 1 prosperity
      seed base (`MEM/ESE/MEM`, M is the TAG `#c:gems/quartz`,
      ModCrops:54, tier THREE so E is tertium, CropComponentIngredient:70) ->
      `mysticalagriculture:nether_quartz_seeds`, and a quartz-block control
      staying empty;
  27. the nether-quartz-essence ring: 8 nether quartz essence ->
      `minecraft:quartz` x12, and a short-ring control staying empty;
  28. shaped `glowstone_seeds`: 4 tertium essence + 4 glowstone dust + 1
      prosperity seed base (`MEM/ESE/MEM`, M is the TAG `#c:dusts/glowstone`,
      ModCrops:55, tier THREE so E is tertium, CropComponentIngredient:70) ->
      `mysticalagriculture:glowstone_seeds`, and a glowstone-block control
      staying empty;
  29. the glowstone-essence ring: 8 glowstone essence ->
      `minecraft:glowstone_dust` x12, and a short-ring control staying empty;
  30. shaped `redstone_seeds`: 4 tertium essence + 4 redstone + 1
      prosperity seed base (`MEM/ESE/MEM`, M is the TAG `#c:dusts/redstone`,
      ModCrops:56, tier THREE so E is tertium, CropComponentIngredient:70) ->
      `mysticalagriculture:redstone_seeds`, and a redstone-block control
      staying empty;
  31. the redstone-essence ring: 8 redstone essence -> `minecraft:redstone`
      x12, and a short-ring control staying empty;
  32. shaped `sculk_seeds`: 4 tertium essence + 4 sculk + 1 prosperity seed
      base (`MEM/ESE/MEM`, M is the ITEM `minecraft:sculk`, ModCrops:59,
      tier THREE so E is tertium, CropComponentIngredient:70) ->
      `mysticalagriculture:sculk_seeds`, and a sculk-catalyst control staying
      empty;
  33. the five sculk-essence conversions: 3 in the middle row -> 16 sculk,
      8 in a ring -> 3 sculk catalyst, EEE/ E /EEE -> 2 sculk sensor,
      E E/EEE/E E -> 2 sculk shrieker, 3 vertical -> 12 sculk vein; each with
      a control that stays empty (2 essence and a 6-cell two-row grid craft
      nothing).
  34. shaped `gold_seeds`: 4 imperium essence + 4 gold ingots + 1 prosperity
      seed base (`MEM/ESE/MEM`, M is the TAG `#c:ingots/gold`, ModCrops:67,
      tier FOUR so E is imperium, CropComponentIngredient:70) ->
      `mysticalagriculture:gold_seeds`, and a gold-block control staying
      empty; the gold-essence ring: 8 gold essence -> `minecraft:gold_ingot`
      x4, and a short-ring control staying empty.
  35. shaped `lapis_lazuli_seeds`: 4 imperium essence + 4 lapis lazuli + 1
      prosperity seed base (`MEM/ESE/MEM`, M is the TAG `#c:gems/lapis`,
      ModCrops:68, tier FOUR so E is imperium, CropComponentIngredient:70) ->
      `mysticalagriculture:lapis_lazuli_seeds`, and a lapis-block control
      staying empty; the lapis-essence ring: 8 lapis essence ->
      `minecraft:lapis_lazuli` x12, and a short-ring control staying empty.
  36. shaped `diamond_seeds`: 4 supremium essence + 4 diamonds + 1
      prosperity seed base (`MEM/ESE/MEM`, M is the TAG `#c:gems/diamond`,
      ModCrops:76, tier FIVE so E is supremium, CropComponentIngredient:70) ->
      `mysticalagriculture:diamond_seeds`, and a diamond-block control
      staying empty; the diamond-essence conversion: the full 3x3 of 9 essence
      -> `minecraft:diamond` x1, and a one-cell-short control staying empty.
  37. shaped `emerald_seeds`: 4 supremium essence + 4 emeralds + 1
      prosperity seed base (`MEM/ESE/MEM`, M is the TAG `#c:gems/emerald`,
      ModCrops:77, tier FIVE so E is supremium, CropComponentIngredient:70) ->
      `mysticalagriculture:emerald_seeds`, and an emerald-block control
      staying empty; the emerald-essence conversion: the full 3x3 of 9 essence
      -> `minecraft:emerald` x1, and a one-cell-short control staying empty.
  38. shaped `netherite_seeds`: 4 supremium essence + 4 netherite ingots + 1
      prosperity seed base (`MEM/ESE/MEM`, M is the ITEM
      `minecraft:netherite_ingot`, ModCrops:78, tier FIVE so E is supremium,
      CropComponentIngredient:70) -> `mysticalagriculture:netherite_seeds`,
      and a netherite-block control staying empty; the netherite-essence
      conversion: the eight-essence ring -> `minecraft:netherite_ingot` x1,
      and a one-cell-short control staying empty.
  39. shaped `prismarine_agglomeratio`: 2 prismarine crystals + 2 prismarine
      shards in the 2x2 `CS/SC` -> `mysticalagriculture:prismarine_agglomeratio`,
      and a prismarine-block control staying empty; shaped `prismarine_seeds`:
      4 tertium essence + 4 prismarine agglomeratio + 1 prosperity seed base
      (`MEM/ESE/MEM`, M is the mod's own ITEM
      `mysticalagriculture:prismarine_agglomeratio`, ModCrops:58, tier THREE
      so E is tertium, CropComponentIngredient:70) ->
      `mysticalagriculture:prismarine_seeds`, and a prismarine-shard control
      staying empty; the two prismarine-essence conversions: a diagonal of 3
      -> `minecraft:prismarine_crystals` x8 and the top row of 3 ->
      `minecraft:prismarine_shard` x8, each with a short-pattern control
      staying empty.
  40. the nature family: the 2x2 `PO/CS` agglomeratio craft (pumpkin, potato,
      cactus, sugar cane) -> `mysticalagriculture:nature_agglomeratio`, and a
      wrong-material control staying empty; shaped `nature_seeds`: 4 prudentium
      essence + 4 nature agglomeratio + 1 prosperity seed base
      (`MEM/ESE/MEM`, M is the mod's own ITEM
      `mysticalagriculture:nature_agglomeratio`, ModCrops:35, tier TWO so E is
      prudentium, CropComponentIngredient:70) -> `mysticalagriculture:nature_seeds`,
      and a prismarine-agglomeratio control staying empty; the jar's
      nature-only essence conversions (apple, bamboo, beetroot, cactus, carrot,
      cocoa beans, lily pad, melon, potato, pumpkin, sugar cane, vine, wheat,
      poisonous potato), each pattern and count the jar's, with short-pattern
      controls staying empty.

  41. the dye family: the 2x2 `CO/PL` agglomeratio craft (cyan, orange, pink
      and lime dyes, each read through its `c:dyes/<colour>` tag, which this
      package declares) -> `mysticalagriculture:dye_agglomeratio`, and a
      red-in-the-cyan-cell control staying empty; shaped `dye_seeds`:
      4 prudentium essence + 4 dye agglomeratio + 1 prosperity seed base
      (`MEM/ESE/MEM`, M is the mod's own ITEM
      `mysticalagriculture:dye_agglomeratio`, ModCrops:36, tier TWO so E is
      prudentium, CropComponentIngredient:70) -> `mysticalagriculture:dye_seeds`,
      and a prismarine-agglomeratio control staying empty; the jar's 16
      dye-essence conversions (one per vanilla dye, each three essence -> six
      dyes, every pattern the jar's), each with a short-pattern control staying
      empty.

  42. the nether family: the 2x2 `NS/BW` agglomeratio craft (netherrack, soul
      sand, nether bricks, nether wart) ->
      `mysticalagriculture:nether_agglomeratio`, and a soul-soil control
      staying empty; shaped `nether_seeds`: 4 prudentium essence + 4 nether
      agglomeratio + 1 prosperity seed base (`MEM/ESE/MEM`, M is the mod's own
      ITEM `mysticalagriculture:nether_agglomeratio`, ModCrops:37, tier TWO so
      E is prudentium, CropComponentIngredient:70) ->
      `mysticalagriculture:nether_seeds`, and a prismarine-agglomeratio control
      staying empty; the jar's nether-essence conversions: the 4-essence ring
      -> nether bricks x8, the 8-essence ring -> netherrack x24, and
      2 nether + 1 nature essence (top row) -> nether wart x8, each with a
      short-pattern or wrong-centre control staying empty.

  43. the fire family: the 2x2 `IG/DC` agglomeratio craft (lava bucket,
      gravel, dirt, clay ball) -> `mysticalagriculture:fire_agglomeratio`, and a
      plain-bucket control staying empty; shaped `fire_seeds`:
      4 inferium essence + 4 fire agglomeratio + 1 prosperity seed base
      (`MEM/ESE/MEM`, M is the mod's own ITEM
      `mysticalagriculture:fire_agglomeratio`, ModCrops:15, elemental tier so
      E is inferium, CropComponentIngredient:70) -> `mysticalagriculture:fire_seeds`,
      and a prudentium-essence control staying empty; the jar's six
      fire-essence conversions (lava bucket, 16 sand, 16 red sand, 8 flint,
      12 tuff, 16 soul sand), each pattern and count the jar's, with a
      short-ring and a wrong-material control staying empty.

  44. the soulium family: shaped `soulium_seeds`:
      4 imperium essence + 4 soulium dust + 1 prosperity seed base
      (`MEM/ESE/MEM`, M is the mod's own ITEM `mysticalagriculture:soulium_dust`,
      ModCrops:110, tier FOUR so E is imperium, CropComponentIngredient:70) ->
      `mysticalagriculture:soulium_seeds`, and a prudentium-essence control
      staying empty; the soulium-essence ring: 8 essence -> 4
      `mysticalagriculture:soulium_dust`, and a short-ring control staying empty.

  45. the soulium material chain: prosperity ingot + 2 soulium dust ->
      `soulium_ingot` (and a 1-dust control), prosperity gemstone + 2 dust ->
      `soulium_gemstone` (and a 1-dust control), the three 3x3 storage crafts
      (dust -> soulium_block, ingot -> soulium_ingot_block, gemstone ->
      soulium_gemstone_block) each with its shapeless uncraft back to 9, and the
      nugget recraft (9 nuggets -> ingot) with the ingot uncraft (-> 9 nuggets).

  46. the inferium material chain: 9 essence -> `inferium_block` (and an
      8-essence control staying empty) with its uncraft back to 9, prosperity
      gemstone + 2 essence -> `inferium_gemstone` (and a 1-essence control),
      the ingot and gemstone 3x3 storage crafts each with their uncraft back to
      9, and the nugget recraft (9 nuggets -> ingot) with the ingot uncraft
      (-> 9 nuggets).

Exits 1 on the first mismatch.
"""
import json
import subprocess
import sys


def main():
    sock, ctl, x, y, z = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]

    def run(*args):
        out = subprocess.run([ctl, "--socket", sock, *args], text=True,
                             capture_output=True)
        try:
            return json.loads(out.stdout)
        except json.JSONDecodeError:
            raise SystemExit(f"ctl {' '.join(args)}: {out.stdout}{out.stderr}")

    def wait(ticks=4):
        run("wait", str(ticks))

    class MenuClosed(Exception):
        """The crafting-table menu is gone while a case is mid-flight."""

    def slots():
        screen = run("screen")
        if "slots" not in screen:
            raise MenuClosed(f"no menu is open: {screen}")
        return screen["slots"]

    def find(item):
        for slot in slots():
            if slot.get("item") == item:
                return slot["slot"]
        raise SystemExit(f"missing ingredient {item} in the inventory")

    def grid():
        return {s["slot"]: s.get("item") for s in slots()
                if 100 <= s["slot"] <= 108 and s.get("item")}

    def drain_grid():
        # Empty every crafting-grid cell into free inventory space: a taken
        # result can leave a stale pattern behind (run 49933860307 crafted
        # cherry logs from the previous cherry pattern), and the next craft
        # then matches a recipe nobody placed.
        before = grid()
        if before:
            print(f"  grid before drain: {before}", file=sys.stderr)
        for slot in sorted(before):
            run("click-slot", str(slot))
            wait(1)
            free = next((s["slot"] for s in slots()
                         if not (100 <= s["slot"] <= 108) and s["slot"] != 200
                         and not s.get("item")), None)
            if free is None:
                raise SystemExit("no free inventory slot to drain the crafting grid")
            run("click-slot", str(free))
            wait(1)
        if grid():
            raise SystemExit(f"crafting grid still not empty after draining: {grid()}")

    def setup(items):
        try:
            run("close")
        except SystemExit:
            pass
        wait(5)
        run("setblock", x, y, z, "minecraft:air")
        run("setblock", x, y, z, "minecraft:crafting_table")
        wait(2)
        # Hosted timing flake (runs 49624821863, 49663813649 and 49857301814, the
        # last one exhausting the old 10-retry loop): the table menu can open
        # late or the interact can miss after the teleport. Re-teleport and
        # look at the table before every attempt, re-place it midway, and fail
        # with the block state and the last screen instead of proceeding.
        last = None
        for attempt in range(16):
            # In the End every time: a respawn can leave the player in the
            # Overworld, where this table's coordinates have no floor and the
            # interact falls out of reach (run 50087081980).
            # The tp cell must have a floor: run 50205638052 fell from y=120 to
            # y=98 mid-craft after many green setups (and 50192395757's redstone
            # setup showed the same after ~27 min), every interact then missing
            # out of reach. Re-assert the one block the player stands on before
            # the teleport - a no-op while the arena's stone floor is there.
            run("setblock", str(int(x) - 1), str(int(y) - 1), str(int(z)), "minecraft:stone")
            run("command", f"execute in minecraft:the_end run tp @s {float(x) - 0.5} {y} {float(z) + 0.5}")
            wait(2)
            # Re-place the table on EVERY attempt, after the teleport (the
            # break_farmland lesson: place after moving, never before). Run
            # 50192395757 answered 'playing' to 12 interacts in the redstone
            # setup after ~27 min; a missing table is the simplest cause, and
            # a setblock per attempt costs nothing.
            run("setblock", x, y, z, "minecraft:crafting_table")
            run("look-at", f"{x}.5", f"{y}.5", f"{z}.5")
            wait(1)
            run("interact", x, y, z)
            wait(6)
            last = run("screen")
            if last.get("screen") == "dead":
                # A dragon death mid-run leaves the death screen; recover and
                # come back to the table instead of failing every interact.
                run("respawn")
                wait(5)
                run("command", "gamemode survival @s")
                run("command", f"tp @s {float(x) - 0.5} {y} {float(z) + 0.5}")
                wait(5)
                continue
            if "slots" in last:
                # Clean the grid BEFORE handing the items over: clearing first
                # would let a stale pattern survive into the craft.
                drain_grid()
                run("command", "clear @s")
                for item, count in items:
                    run("give", item, str(count))
                wait(3)
                return
            state = run("state")
            print(
                f"  attempt {attempt}: screen={last.get('screen')} "
                f"block={run('block', x, y, z)} "
                f"player={json.dumps({'dimension': state.get('dimension'), 'player': state.get('player')})}",
                file=sys.stderr,
            )
        block = run("block", x, y, z)
        raise SystemExit(
            f"no menu is open after 12 interacts: {last}; block at {x} {y} {z}: {block}")

    def result():
        stack = [s for s in slots() if s["slot"] == 200]
        if not stack or not stack[0].get("item"):
            return None
        return stack[0]

    def place(item, targets):
        slot = find(item)
        run("click-slot", str(slot))
        wait(1)
        for target in targets:
            run("click-slot", str(target), "right")
            wait(1)
        run("click-slot", str(slot))
        wait(2)

    failures = []

    def run_case(case):
        """Run one craft case, retrying when the table menu closes mid-case.

        Hosted load can close the menu between the setup and the placement
        (run 50312978817: right after the glowstone conversion the next
        case's menu was gone while the player was still 'playing'). A retry
        re-runs the whole case, and its setup drains the grid and re-gives
        the exact amounts, so a half-placed pattern never leaks into it.
        """
        for attempt in range(3):
            try:
                return case()
            except MenuClosed as error:
                print(f"  menu closed mid-case (attempt {attempt + 1}): {error}",
                      file=sys.stderr)
                wait(5)
        raise SystemExit("the crafting menu kept closing; 3 case attempts failed")

    def check(label, items, placements, want_item, want_count, take=False, consumed=(),
              components=None, singleton=False):
        def case():
            setup(items)
            for item, targets in placements:
                place(item, targets)
            got = result()
            print(f"{label} ->", json.dumps(got))
            if not got or got.get("item") != want_item or got.get("count") != want_count:
                print(f"  grid at mismatch: {grid()}", file=sys.stderr)
                failures.append(f"{label}: expected {want_count} {want_item}, got {got}")
                return
            if take:
                # A take click can be refused under hosted load (a stale menu
                # state id resyncs the server): retry the two clicks until the
                # product is in the inventory, bounded. Clicking an empty result
                # slot is a no-op, so a retry never crafts twice.
                made = 0
                for attempt in range(3):
                    run("click-slot", "200")
                    wait(5)
                    run("click-slot", "9")
                    wait(3)
                    counts = run("inventory")["counts"]
                    made = counts.get(want_item, 0)
                    if made >= want_count:
                        break
                    print(f"  take attempt {attempt + 1}: {want_item} in the inventory as {made}",
                          file=sys.stderr)
                if made < want_count:
                    failures.append(
                        f"{label}: the crafted stack reached the inventory as {made}")
                # The parity rule asks that the ingredients were consumed, not just that
                # the product appeared: every one is given exactly its recipe amount.
                leftover = {item: counts.get(item, 0) for item in consumed if counts.get(item, 0)}
                if leftover:
                    failures.append(f"{label}: ingredients left over {leftover}")
                # A component-carrying result is read from its slot, not from `counts`
                # (a native count sees only plain stacks): the taken stack must carry
                # the expected component, and a `singleton` item must not merge.
                if components is not None or singleton:
                    held = next((s for s in slots() if s["slot"] == 9), None)
                    if held is None or held.get("item") != want_item:
                        failures.append(f"{label}: slot 9 holds {held}, expected {want_item}")
                    elif components is not None and components not in (held.get("components") or ""):
                        failures.append(
                            f"{label}: slot 9 stack lacks component {components}: {held}")
                    elif singleton and held.get("count") != 1:
                        failures.append(f"{label}: slot 9 stack is not a singleton: {held}")
                    if singleton:
                        # One more of a max-stack-1 item must occupy a new slot.
                        run("give", want_item, "1")
                        wait(3)
                        caps = [s for s in slots() if s.get("item") == want_item]
                        if len(caps) < 2 or any(s.get("count", 0) > 1 for s in caps):
                            failures.append(
                                f"{label}: the item stacked, expected separate singletons: {caps}")
        run_case(case)

    def empty_control(label, items, placements):
        def case():
            setup(items)
            for item, targets in placements:
                place(item, targets)
            got = result()
            print(f"{label} ->", json.dumps(got))
            if got is not None:
                print(f"  grid at control match: {grid()}", file=sys.stderr)
                failures.append(f"{label}: control crafted {got['item']}")
        run_case(case)

    ring = [str(n) for n in (100, 101, 102, 103, 105, 106, 107, 108)]
    check(
        "8 essence + 1 wheat seed -> inferium_seeds",
        [("mysticalagriculture:inferium_essence", 8), ("minecraft:wheat_seeds", 1)],
        [
            ("mysticalagriculture:inferium_essence", ring),
            ("minecraft:wheat_seeds", ["104"]),
        ],
        "mysticalagriculture:inferium_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:inferium_essence", "minecraft:wheat_seeds"),
    )
    empty_control(
        "8 essence + 1 stick -> nothing",
        [("mysticalagriculture:inferium_essence", 8), ("minecraft:stick", 1)],
        [
            ("mysticalagriculture:inferium_essence", ring),
            ("minecraft:stick", ["104"]),
        ],
    )
    check(
        "1 prosperity ingot + 2 essence -> inferium_ingot",
        [("mysticalagriculture:prosperity_ingot", 1),
         ("mysticalagriculture:inferium_essence", 2)],
        [
            ("mysticalagriculture:prosperity_ingot", ["100"]),
            ("mysticalagriculture:inferium_essence", ["101", "102"]),
        ],
        "mysticalagriculture:inferium_ingot",
        1,
        take=True,
        consumed=("mysticalagriculture:prosperity_ingot",
                  "mysticalagriculture:inferium_essence"),
    )
    empty_control(
        "1 prosperity ingot + 2 wheat seeds -> nothing",
        [("mysticalagriculture:prosperity_ingot", 1), ("minecraft:wheat_seeds", 2)],
        [
            ("mysticalagriculture:prosperity_ingot", ["100"]),
            ("minecraft:wheat_seeds", ["101", "102"]),
        ],
    )

    check(
        "1 essence + 1 farmland -> inferium_farmland",
        [("mysticalagriculture:inferium_essence", 1),
         ("minecraft:farmland", 1)],
        [
            ("mysticalagriculture:inferium_essence", ["100"]),
            ("minecraft:farmland", ["101"]),
        ],
        "mysticalagriculture:inferium_farmland",
        1,
        take=True,
        consumed=("mysticalagriculture:inferium_essence", "minecraft:farmland"),
    )
    empty_control(
        "1 essence + 1 dirt -> nothing",
        [("mysticalagriculture:inferium_essence", 1),
         ("minecraft:dirt", 1)],
        [
            ("mysticalagriculture:inferium_essence", ["100"]),
            ("minecraft:dirt", ["101"]),
        ],
    )
    check(
        "1 prudentium essence + 1 farmland -> prudentium_farmland",
        [("mysticalagriculture:prudentium_essence", 1),
         ("minecraft:farmland", 1)],
        [
            ("mysticalagriculture:prudentium_essence", ["100"]),
            ("minecraft:farmland", ["101"]),
        ],
        "mysticalagriculture:prudentium_farmland",
        1,
        take=True,
        consumed=("mysticalagriculture:prudentium_essence", "minecraft:farmland"),
    )
    empty_control(
        "1 prudentium essence + 1 dirt -> nothing",
        [("mysticalagriculture:prudentium_essence", 1),
         ("minecraft:dirt", 1)],
        [
            ("mysticalagriculture:prudentium_essence", ["100"]),
            ("minecraft:dirt", ["101"]),
        ],
    )
    check(
        "1 prudentium essence -> 4 inferium essence (uncraft)",
        [("mysticalagriculture:prudentium_essence", 1)],
        [
            ("mysticalagriculture:prudentium_essence", ["100"]),
        ],
        "mysticalagriculture:inferium_essence",
        4,
        take=True,
        consumed=("mysticalagriculture:prudentium_essence",),
    )
    empty_control(
        "1 inferium essence -> nothing (no uncraft)",
        [("mysticalagriculture:inferium_essence", 1)],
        [
            ("mysticalagriculture:inferium_essence", ["100"]),
        ],
    )
    check(
        "1 tertium essence + 1 farmland -> tertium_farmland",
        [("mysticalagriculture:tertium_essence", 1),
         ("minecraft:farmland", 1)],
        [
            ("mysticalagriculture:tertium_essence", ["100"]),
            ("minecraft:farmland", ["101"]),
        ],
        "mysticalagriculture:tertium_farmland",
        1,
        take=True,
        consumed=("mysticalagriculture:tertium_essence", "minecraft:farmland"),
    )
    empty_control(
        "1 tertium essence + 1 dirt -> nothing",
        [("mysticalagriculture:tertium_essence", 1),
         ("minecraft:dirt", 1)],
        [
            ("mysticalagriculture:tertium_essence", ["100"]),
            ("minecraft:dirt", ["101"]),
        ],
    )
    check(
        "1 tertium essence -> 4 prudentium essence (uncraft)",
        [("mysticalagriculture:tertium_essence", 1)],
        [
            ("mysticalagriculture:tertium_essence", ["100"]),
        ],
        "mysticalagriculture:prudentium_essence",
        4,
        take=True,
        consumed=("mysticalagriculture:tertium_essence",),
    )
    empty_control(
        "1 dirt -> nothing (no uncraft)",
        [("minecraft:dirt", 1)],
        [
            ("minecraft:dirt", ["100"]),
        ],
    )
    check(
        "1 imperium essence + 1 farmland -> imperium_farmland",
        [("mysticalagriculture:imperium_essence", 1),
         ("minecraft:farmland", 1)],
        [
            ("mysticalagriculture:imperium_essence", ["100"]),
            ("minecraft:farmland", ["101"]),
        ],
        "mysticalagriculture:imperium_farmland",
        1,
        take=True,
        consumed=("mysticalagriculture:imperium_essence", "minecraft:farmland"),
    )
    empty_control(
        "1 imperium essence + 1 dirt -> nothing",
        [("mysticalagriculture:imperium_essence", 1),
         ("minecraft:dirt", 1)],
        [
            ("mysticalagriculture:imperium_essence", ["100"]),
            ("minecraft:dirt", ["101"]),
        ],
    )
    check(
        "1 imperium essence -> 4 tertium essence (uncraft)",
        [("mysticalagriculture:imperium_essence", 1)],
        [
            ("mysticalagriculture:imperium_essence", ["100"]),
        ],
        "mysticalagriculture:tertium_essence",
        4,
        take=True,
        consumed=("mysticalagriculture:imperium_essence",),
    )
    check(
        "1 supremium essence + 1 farmland -> supremium_farmland",
        [("mysticalagriculture:supremium_essence", 1),
         ("minecraft:farmland", 1)],
        [
            ("mysticalagriculture:supremium_essence", ["100"]),
            ("minecraft:farmland", ["101"]),
        ],
        "mysticalagriculture:supremium_farmland",
        1,
        take=True,
        consumed=("mysticalagriculture:supremium_essence", "minecraft:farmland"),
    )
    empty_control(
        "1 supremium essence + 1 dirt -> nothing",
        [("mysticalagriculture:supremium_essence", 1),
         ("minecraft:dirt", 1)],
        [
            ("mysticalagriculture:supremium_essence", ["100"]),
            ("minecraft:dirt", ["101"]),
        ],
    )
    check(
        "1 supremium essence -> 4 imperium essence (uncraft)",
        [("mysticalagriculture:supremium_essence", 1)],
        [
            ("mysticalagriculture:supremium_essence", ["100"]),
        ],
        "mysticalagriculture:imperium_essence",
        4,
        take=True,
        consumed=("mysticalagriculture:supremium_essence",),
    )
    empty_control(
        "1 inferium farmland -> nothing (no uncraft)",
        [("mysticalagriculture:inferium_farmland", 1)],
        [
            ("mysticalagriculture:inferium_farmland", ["100"]),
        ],
    )

    check(
        "4 inferium essence + 4 stone + 1 prosperity seed base -> stone_seeds",
        [("mysticalagriculture:inferium_essence", 4),
         ("minecraft:stone", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:stone", ["100", "102", "106", "108"]),
            ("mysticalagriculture:inferium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:stone_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:inferium_essence", "minecraft:stone",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 inferium essence + 4 cobblestone + 1 prosperity seed base -> nothing (not stone)",
        [("mysticalagriculture:inferium_essence", 4),
         ("minecraft:cobblestone", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:cobblestone", ["100", "102", "106", "108"]),
            ("mysticalagriculture:inferium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )

    check(
        "4 inferium essence + 4 dirt + 1 prosperity seed base -> dirt_seeds",
        [("mysticalagriculture:inferium_essence", 4),
         ("minecraft:dirt", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:dirt", ["100", "102", "106", "108"]),
            ("mysticalagriculture:inferium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:dirt_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:inferium_essence", "minecraft:dirt",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 inferium essence + 4 gravel + 1 prosperity seed base -> nothing (not dirt)",
        [("mysticalagriculture:inferium_essence", 4),
         ("minecraft:gravel", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:gravel", ["100", "102", "106", "108"]),
            ("mysticalagriculture:inferium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )

    check(
        "8 dirt essence -> 24 minecraft:dirt (essence conversion)",
        [("mysticalagriculture:dirt_essence", 8)],
        [
            ("mysticalagriculture:dirt_essence", ring),
        ],
        "minecraft:dirt",
        24,
        take=True,
        consumed=("mysticalagriculture:dirt_essence",),
    )
    empty_control(
        "8 inferium essence -> nothing (no such conversion)",
        [("mysticalagriculture:inferium_essence", 8)],
        [
            ("mysticalagriculture:inferium_essence", ring),
        ],
    )

    # The wood family (slice 10, gate-woodcrop.log): the seed recipe's material
    # is the TAG #minecraft:logs (an oak log stands for it), and the jar ships one
    # wood-essence conversion per log, each with its own pattern.
    check(
        "4 inferium essence + 4 oak logs + 1 prosperity seed base -> wood_seeds",
        [("mysticalagriculture:inferium_essence", 4),
         ("minecraft:oak_log", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:oak_log", ["100", "102", "106", "108"]),
            ("mysticalagriculture:inferium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:wood_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:inferium_essence", "minecraft:oak_log",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 inferium essence + 4 gravel + 1 prosperity seed base -> nothing (not a log)",
        [("mysticalagriculture:inferium_essence", 4),
         ("minecraft:gravel", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:gravel", ["100", "102", "106", "108"]),
            ("mysticalagriculture:inferium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )
    # The eight jar conversions, pattern verbatim: three wood essence -> 16 logs.
    for log, cells in (
        ("oak_log", ["100", "101", "102"]),
        ("spruce_log", ["101", "102", "103"]),
        ("birch_log", ["105", "106", "107"]),
        ("jungle_log", ["100", "104", "107"]),
        ("acacia_log", ["101", "104", "108"]),
        ("dark_oak_log", ["102", "105", "108"]),
        ("mangrove_log", ["100", "103", "104"]),
        ("cherry_log", ["102", "104", "106"]),
    ):
        check(
            f"3 wood essence -> 16 minecraft:{log} (essence conversion)",
            [("mysticalagriculture:wood_essence", 3)],
            [("mysticalagriculture:wood_essence", cells)],
            f"minecraft:{log}",
            16,
            take=True,
            consumed=("mysticalagriculture:wood_essence",),
        )
    # Not the main diagonal: vanilla shaped matching tries both orientations
    # (crafting.rs: "both orientations are tried"), and the main diagonal is
    # cherry's mirror (run 49965168617 crafted cherry from it with a clean
    # grid). 100/105/108 matches no log pattern in either orientation.
    empty_control(
        "3 wood essence off every log's pattern -> nothing",
        [("mysticalagriculture:wood_essence", 3)],
        [("mysticalagriculture:wood_essence", ["100", "105", "108"])],
    )

    # The ice family (slice 11, gate-icecrop.log): the seed recipe's material is
    # the ITEM minecraft:ice (ModCrops.java:32), and the jar ships two
    # ice-essence conversions.
    check(
        "4 inferium essence + 4 ice + 1 prosperity seed base -> ice_seeds",
        [("mysticalagriculture:inferium_essence", 4),
         ("minecraft:ice", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:ice", ["100", "102", "106", "108"]),
            ("mysticalagriculture:inferium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:ice_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:inferium_essence", "minecraft:ice",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 inferium essence + 4 packed ice + 1 prosperity seed base -> nothing (not ice)",
        [("mysticalagriculture:inferium_essence", 4),
         ("minecraft:packed_ice", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:packed_ice", ["100", "102", "106", "108"]),
            ("mysticalagriculture:inferium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )
    check(
        "8 ice essence -> 24 minecraft:ice (essence conversion)",
        [("mysticalagriculture:ice_essence", 8)],
        [("mysticalagriculture:ice_essence", ring)],
        "minecraft:ice",
        24,
        take=True,
        consumed=("mysticalagriculture:ice_essence",),
    )
    check(
        "9 ice essence -> 20 minecraft:packed_ice (essence conversion)",
        [("mysticalagriculture:ice_essence", 9)],
        [("mysticalagriculture:ice_essence", [str(n) for n in range(100, 109)])],
        "minecraft:packed_ice",
        20,
        take=True,
        consumed=("mysticalagriculture:ice_essence",),
    )
    empty_control(
        "7 ice essence (centre filled, packed_ice short) -> nothing",
        [("mysticalagriculture:ice_essence", 7)],
        [("mysticalagriculture:ice_essence", [str(n) for n in range(100, 107)])],
    )

    # The deepslate family (slice 12, gate-deepslatecrop.log): the seed
    # recipe's material is the ITEM minecraft:deepslate (ModCrops.java:33), and
    # the one deepslate-essence conversion the jar ships that needs no uncarried
    # essence is the ring to 24 cobbled deepslate.
    check(
        "4 inferium essence + 4 deepslate + 1 prosperity seed base -> deepslate_seeds",
        [("mysticalagriculture:inferium_essence", 4),
         ("minecraft:deepslate", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:deepslate", ["100", "102", "106", "108"]),
            ("mysticalagriculture:inferium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:deepslate_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:inferium_essence", "minecraft:deepslate",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 inferium essence + 4 cobbled deepslate + 1 prosperity seed base -> nothing (not deepslate)",
        [("mysticalagriculture:inferium_essence", 4),
         ("minecraft:cobbled_deepslate", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:cobbled_deepslate", ["100", "102", "106", "108"]),
            ("mysticalagriculture:inferium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )
    check(
        "8 deepslate essence -> 24 minecraft:cobbled_deepslate (essence conversion)",
        [("mysticalagriculture:deepslate_essence", 8)],
        [("mysticalagriculture:deepslate_essence", ring)],
        "minecraft:cobbled_deepslate",
        24,
        take=True,
        consumed=("mysticalagriculture:deepslate_essence",),
    )
    empty_control(
        "7 deepslate essence (short ring) -> nothing",
        [("mysticalagriculture:deepslate_essence", 7)],
        [("mysticalagriculture:deepslate_essence", [str(n) for n in range(100, 107)])],
    )

    # The coal family (slice 13, gate-coalcrop.log): the first tier-2 crop. Its
    # seed recipe's E is PRUDENTIUM essence (CropComponentIngredient:70 resolves
    # ESSENCE to the crop tier's essence, CropTier.TWO) and its material is the
    # ITEM minecraft:coal (ModCrops.java:38). Carrying coal essence also
    # unblocks the conversions whose centre is coal essence (stone, deepslate,
    # charcoal).
    check(
        "4 prudentium essence + 4 coal + 1 prosperity seed base -> coal_seeds",
        [("mysticalagriculture:prudentium_essence", 4),
         ("minecraft:coal", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:coal", ["100", "102", "106", "108"]),
            ("mysticalagriculture:prudentium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:coal_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:prudentium_essence", "minecraft:coal",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 prudentium essence + 4 charcoal + 1 prosperity seed base -> nothing (not coal)",
        [("mysticalagriculture:prudentium_essence", 4),
         ("minecraft:charcoal", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:charcoal", ["100", "102", "106", "108"]),
            ("mysticalagriculture:prudentium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )
    check(
        "8 coal essence -> 12 minecraft:coal (essence conversion)",
        [("mysticalagriculture:coal_essence", 8)],
        [("mysticalagriculture:coal_essence", ring)],
        "minecraft:coal",
        12,
        take=True,
        consumed=("mysticalagriculture:coal_essence",),
    )
    empty_control(
        "7 coal essence (short ring) -> nothing",
        [("mysticalagriculture:coal_essence", 7)],
        [("mysticalagriculture:coal_essence", [str(n) for n in range(100, 107)])],
    )
    for ring_essence, product, count in (
        ("stone_essence", "minecraft:stone", 20),
        ("deepslate_essence", "minecraft:deepslate", 20),
        ("wood_essence", "minecraft:charcoal", 12),
    ):
        check(
            f"8 {ring_essence} + 1 coal essence -> {count} {product} (centred conversion)",
            [(f"mysticalagriculture:{ring_essence}", 8),
             ("mysticalagriculture:coal_essence", 1)],
            [
                (f"mysticalagriculture:{ring_essence}", ring),
                ("mysticalagriculture:coal_essence", ["104"]),
            ],
            product,
            count,
            take=True,
            consumed=(f"mysticalagriculture:{ring_essence}",
                      "mysticalagriculture:coal_essence"),
        )
        empty_control(
            f"8 {ring_essence} + 1 inferium essence -> nothing (the centre must be coal essence)",
            [(f"mysticalagriculture:{ring_essence}", 8),
             ("mysticalagriculture:inferium_essence", 1)],
            [
                (f"mysticalagriculture:{ring_essence}", ring),
                ("mysticalagriculture:inferium_essence", ["104"]),
            ],
        )

    # The amethyst family (slice 14, gate-amethystcrop.log): the second tier-2
    # crop. Its seed recipe's E is PRUDENTIUM essence (CropComponentIngredient:70
    # resolves ESSENCE to the crop tier's essence, CropTier.TWO) and its
    # material is the ITEM minecraft:amethyst_shard (ModCrops.java:41).
    check(
        "4 prudentium essence + 4 amethyst shard + 1 prosperity seed base -> amethyst_seeds",
        [("mysticalagriculture:prudentium_essence", 4),
         ("minecraft:amethyst_shard", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:amethyst_shard", ["100", "102", "106", "108"]),
            ("mysticalagriculture:prudentium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:amethyst_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:prudentium_essence", "minecraft:amethyst_shard",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 prudentium essence + 4 amethyst block + 1 prosperity seed base -> nothing (not amethyst shard)",
        [("mysticalagriculture:prudentium_essence", 4),
         ("minecraft:amethyst_block", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:amethyst_block", ["100", "102", "106", "108"]),
            ("mysticalagriculture:prudentium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )
    check(
        "8 amethyst essence -> 20 minecraft:amethyst_shard (essence conversion)",
        [("mysticalagriculture:amethyst_essence", 8)],
        [("mysticalagriculture:amethyst_essence", ring)],
        "minecraft:amethyst_shard",
        20,
        take=True,
        consumed=("mysticalagriculture:amethyst_essence",),
    )
    empty_control(
        "7 amethyst essence (short ring) -> nothing",
        [("mysticalagriculture:amethyst_essence", 7)],
        [("mysticalagriculture:amethyst_essence", [str(n) for n in range(100, 107)])],
    )

    # The copper family (slice 15, gate-coppercrop.log): the first tier-3 crop.
    # Its seed recipe's E is TERTIUM essence (CropComponentIngredient:70 resolves
    # ESSENCE to the crop tier's essence, CropTier.THREE) and its material is
    # the ITEM minecraft:copper_ingot (ModCrops.java:53).
    check(
        "4 tertium essence + 4 copper ingot + 1 prosperity seed base -> copper_seeds",
        [("mysticalagriculture:tertium_essence", 4),
         ("minecraft:copper_ingot", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:copper_ingot", ["100", "102", "106", "108"]),
            ("mysticalagriculture:tertium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:copper_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:tertium_essence", "minecraft:copper_ingot",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 tertium essence + 4 copper block + 1 prosperity seed base -> nothing (not copper ingot)",
        [("mysticalagriculture:tertium_essence", 4),
         ("minecraft:copper_block", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:copper_block", ["100", "102", "106", "108"]),
            ("mysticalagriculture:tertium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )
    check(
        "8 copper essence -> 6 minecraft:copper_ingot (essence conversion)",
        [("mysticalagriculture:copper_essence", 8)],
        [("mysticalagriculture:copper_essence", ring)],
        "minecraft:copper_ingot",
        6,
        take=True,
        consumed=("mysticalagriculture:copper_essence",),
    )
    empty_control(
        "7 copper essence (short ring) -> nothing",
        [("mysticalagriculture:copper_essence", 7)],
        [("mysticalagriculture:copper_essence", [str(n) for n in range(100, 107)])],
    )

    # The iron family (slice 16, gate-ironcrop.log): the second tier-3 crop.
    # Its seed recipe's E is TERTIUM essence (CropComponentIngredient:70 resolves
    # ESSENCE to the crop tier's essence, CropTier.THREE) and its material is
    # the TAG c:ingots/iron (ModCrops.java:52), declared by this package as
    # minecraft:iron_ingot because 26.3 ships no c tags (as dyenamics does for
    # c:dyes). The recipe matches the ingot through the tag.
    check(
        "4 tertium essence + 4 iron ingot + 1 prosperity seed base -> iron_seeds",
        [("mysticalagriculture:tertium_essence", 4),
         ("minecraft:iron_ingot", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:iron_ingot", ["100", "102", "106", "108"]),
            ("mysticalagriculture:tertium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:iron_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:tertium_essence", "minecraft:iron_ingot",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 tertium essence + 4 iron block + 1 prosperity seed base -> nothing (not iron ingot)",
        [("mysticalagriculture:tertium_essence", 4),
         ("minecraft:iron_block", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:iron_block", ["100", "102", "106", "108"]),
            ("mysticalagriculture:tertium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )
    check(
        "8 iron essence -> 6 minecraft:iron_ingot (essence conversion)",
        [("mysticalagriculture:iron_essence", 8)],
        [("mysticalagriculture:iron_essence", ring)],
        "minecraft:iron_ingot",
        6,
        take=True,
        consumed=("mysticalagriculture:iron_essence",),
    )
    empty_control(
        "7 iron essence (short ring) -> nothing",
        [("mysticalagriculture:iron_essence", 7)],
        [("mysticalagriculture:iron_essence", [str(n) for n in range(100, 107)])],
    )

    # The obsidian family (slice 17, gate-obsidiancrop.log): the third tier-3
    # crop. Its seed recipe's E is TERTIUM essence (CropComponentIngredient:70
    # resolves ESSENCE to the crop tier's essence, CropTier.THREE) and its
    # material is the ITEM minecraft:obsidian (ModCrops.java:57).
    check(
        "4 tertium essence + 4 obsidian + 1 prosperity seed base -> obsidian_seeds",
        [("mysticalagriculture:tertium_essence", 4),
         ("minecraft:obsidian", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:obsidian", ["100", "102", "106", "108"]),
            ("mysticalagriculture:tertium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:obsidian_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:tertium_essence", "minecraft:obsidian",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 tertium essence + 4 crying obsidian + 1 prosperity seed base -> nothing (not obsidian)",
        [("mysticalagriculture:tertium_essence", 4),
         ("minecraft:crying_obsidian", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:crying_obsidian", ["100", "102", "106", "108"]),
            ("mysticalagriculture:tertium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )
    check(
        "8 obsidian essence -> 8 minecraft:obsidian (essence conversion)",
        [("mysticalagriculture:obsidian_essence", 8)],
        [("mysticalagriculture:obsidian_essence", ring)],
        "minecraft:obsidian",
        8,
        take=True,
        consumed=("mysticalagriculture:obsidian_essence",),
    )
    empty_control(
        "7 obsidian essence (short ring) -> nothing",
        [("mysticalagriculture:obsidian_essence", 7)],
        [("mysticalagriculture:obsidian_essence", [str(n) for n in range(100, 107)])],
    )

    # The nether quartz family (slice 18, gate-netherquartzcrop.log): the fourth
    # tier-3 crop. Its seed recipe's E is TERTIUM essence (CropComponentIngredient:70
    # resolves ESSENCE to the crop tier's essence, CropTier.THREE) and its material
    # is the TAG c:gems/quartz (ModCrops.java:54), declared by this package as
    # minecraft:quartz because 26.3 ships no c tags. The recipe matches the quartz
    # through the tag.
    check(
        "4 tertium essence + 4 quartz + 1 prosperity seed base -> nether_quartz_seeds",
        [("mysticalagriculture:tertium_essence", 4),
         ("minecraft:quartz", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:quartz", ["100", "102", "106", "108"]),
            ("mysticalagriculture:tertium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:nether_quartz_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:tertium_essence", "minecraft:quartz",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 tertium essence + 4 quartz block + 1 prosperity seed base -> nothing (not quartz)",
        [("mysticalagriculture:tertium_essence", 4),
         ("minecraft:quartz_block", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:quartz_block", ["100", "102", "106", "108"]),
            ("mysticalagriculture:tertium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )
    check(
        "8 nether quartz essence -> 12 minecraft:quartz (essence conversion)",
        [("mysticalagriculture:nether_quartz_essence", 8)],
        [("mysticalagriculture:nether_quartz_essence", ring)],
        "minecraft:quartz",
        12,
        take=True,
        consumed=("mysticalagriculture:nether_quartz_essence",),
    )
    empty_control(
        "7 nether quartz essence (short ring) -> nothing",
        [("mysticalagriculture:nether_quartz_essence", 7)],
        [("mysticalagriculture:nether_quartz_essence", [str(n) for n in range(100, 107)])],
    )

    # The glowstone family (slice 19, gate-glowstonecrop.log): the fifth
    # tier-3 crop. Its seed recipe's E is TERTIUM essence (CropComponentIngredient:70
    # resolves ESSENCE to the crop tier's essence, CropTier.THREE) and its material
    # is the TAG c:dusts/glowstone (ModCrops.java:55), declared by this package as
    # minecraft:glowstone_dust because 26.3 ships no c tags. The recipe matches the
    # dust through the tag.
    check(
        "4 tertium essence + 4 glowstone dust + 1 prosperity seed base -> glowstone_seeds",
        [("mysticalagriculture:tertium_essence", 4),
         ("minecraft:glowstone_dust", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:glowstone_dust", ["100", "102", "106", "108"]),
            ("mysticalagriculture:tertium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:glowstone_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:tertium_essence", "minecraft:glowstone_dust",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 tertium essence + 4 glowstone block + 1 prosperity seed base -> nothing (not glowstone)",
        [("mysticalagriculture:tertium_essence", 4),
         ("minecraft:glowstone", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:glowstone", ["100", "102", "106", "108"]),
            ("mysticalagriculture:tertium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )
    check(
        "8 glowstone essence -> 12 minecraft:glowstone_dust (essence conversion)",
        [("mysticalagriculture:glowstone_essence", 8)],
        [("mysticalagriculture:glowstone_essence", ring)],
        "minecraft:glowstone_dust",
        12,
        take=True,
        consumed=("mysticalagriculture:glowstone_essence",),
    )
    empty_control(
        "7 glowstone essence (short ring) -> nothing",
        [("mysticalagriculture:glowstone_essence", 7)],
        [("mysticalagriculture:glowstone_essence", [str(n) for n in range(100, 107)])],
    )

    # The redstone family (slice 20, gate-redstonecrop.log): the sixth
    # tier-3 crop. Its seed recipe's E is TERTIUM essence (CropComponentIngredient:70
    # resolves ESSENCE to the crop tier's essence, CropTier.THREE) and its material
    # is the TAG c:dusts/redstone (ModCrops.java:56), declared by this package as
    # minecraft:redstone because 26.3 ships no c tags. The recipe matches the
    # dust through the tag.
    check(
        "4 tertium essence + 4 redstone + 1 prosperity seed base -> redstone_seeds",
        [("mysticalagriculture:tertium_essence", 4),
         ("minecraft:redstone", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:redstone", ["100", "102", "106", "108"]),
            ("mysticalagriculture:tertium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:redstone_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:tertium_essence", "minecraft:redstone",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 tertium essence + 4 redstone block + 1 prosperity seed base -> nothing (not redstone)",
        [("mysticalagriculture:tertium_essence", 4),
         ("minecraft:redstone_block", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:redstone_block", ["100", "102", "106", "108"]),
            ("mysticalagriculture:tertium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )
    check(
        "8 redstone essence -> 12 minecraft:redstone (essence conversion)",
        [("mysticalagriculture:redstone_essence", 8)],
        [("mysticalagriculture:redstone_essence", ring)],
        "minecraft:redstone",
        12,
        take=True,
        consumed=("mysticalagriculture:redstone_essence",),
    )
    empty_control(
        "7 redstone essence (short ring) -> nothing",
        [("mysticalagriculture:redstone_essence", 7)],
        [("mysticalagriculture:redstone_essence", [str(n) for n in range(100, 107)])],
    )

    # The sculk family (slice 21, gate-sculkcrop.log): the seventh tier-3 crop.
    # Its seed recipe's E is TERTIUM essence (CropComponentIngredient:70 resolves
    # ESSENCE to the crop tier's essence, CropTier.THREE) and its material is the
    # ITEM minecraft:sculk (ModCrops.java:59). The jar ships five sculk-essence
    # conversions, each pattern read verbatim.
    check(
        "4 tertium essence + 4 sculk + 1 prosperity seed base -> sculk_seeds",
        [("mysticalagriculture:tertium_essence", 4),
         ("minecraft:sculk", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:sculk", ["100", "102", "106", "108"]),
            ("mysticalagriculture:tertium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:sculk_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:tertium_essence", "minecraft:sculk",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 tertium essence + 4 sculk catalyst + 1 prosperity seed base -> nothing (not sculk)",
        [("mysticalagriculture:tertium_essence", 4),
         ("minecraft:sculk_catalyst", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:sculk_catalyst", ["100", "102", "106", "108"]),
            ("mysticalagriculture:tertium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )
    check(
        "3 sculk essence (middle row) -> 16 minecraft:sculk (essence conversion)",
        [("mysticalagriculture:sculk_essence", 3)],
        [("mysticalagriculture:sculk_essence", ["103", "104", "105"])],
        "minecraft:sculk",
        16,
        take=True,
        consumed=("mysticalagriculture:sculk_essence",),
    )
    empty_control(
        "2 sculk essence -> nothing (no conversion takes two)",
        [("mysticalagriculture:sculk_essence", 2)],
        [("mysticalagriculture:sculk_essence", ["103", "104"])],
    )
    check(
        "8 sculk essence -> 3 minecraft:sculk_catalyst (essence conversion)",
        [("mysticalagriculture:sculk_essence", 8)],
        [("mysticalagriculture:sculk_essence", ring)],
        "minecraft:sculk_catalyst",
        3,
        take=True,
        consumed=("mysticalagriculture:sculk_essence",),
    )
    check(
        "7 sculk essence (EEE/ E /EEE) -> 2 minecraft:sculk_sensor (essence conversion)",
        [("mysticalagriculture:sculk_essence", 7)],
        [("mysticalagriculture:sculk_essence", ["100", "101", "102", "104", "106", "107", "108"])],
        "minecraft:sculk_sensor",
        2,
        take=True,
        consumed=("mysticalagriculture:sculk_essence",),
    )
    check(
        "7 sculk essence (E E/EEE/E E) -> 2 minecraft:sculk_shrieker (essence conversion)",
        [("mysticalagriculture:sculk_essence", 7)],
        [("mysticalagriculture:sculk_essence", ["100", "102", "103", "104", "105", "106", "108"])],
        "minecraft:sculk_shrieker",
        2,
        take=True,
        consumed=("mysticalagriculture:sculk_essence",),
    )
    empty_control(
        "6 sculk essence (two rows, no centre) -> nothing",
        [("mysticalagriculture:sculk_essence", 6)],
        [("mysticalagriculture:sculk_essence", ["100", "101", "102", "106", "107", "108"])],
    )
    check(
        "3 sculk essence (vertical) -> 12 minecraft:sculk_vein (essence conversion)",
        [("mysticalagriculture:sculk_essence", 3)],
        [("mysticalagriculture:sculk_essence", ["102", "105", "108"])],
        "minecraft:sculk_vein",
        12,
        take=True,
        consumed=("mysticalagriculture:sculk_essence",),
    )
    empty_control(
        "3 sculk essence (diagonal) -> nothing (the vein pattern is vertical)",
        [("mysticalagriculture:sculk_essence", 3)],
        [("mysticalagriculture:sculk_essence", ["100", "104", "108"])],
    )

    # The gold family (slice 22, gate-goldcrop.log): the first tier-4 crop. Its
    # seed recipe's E is IMPERIUM essence (CropComponentIngredient:70 resolves
    # ESSENCE to the crop tier's essence, CropTier.FOUR) and its material is the
    # TAG c:ingots/gold (ModCrops.java:67), declared by this package as
    # minecraft:gold_ingot because 26.3 ships no c tags. The jar's essence
    # conversion is a ring of eight -> 4 gold ingots.
    check(
        "4 imperium essence + 4 gold ingot + 1 prosperity seed base -> gold_seeds",
        [("mysticalagriculture:imperium_essence", 4),
         ("minecraft:gold_ingot", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:gold_ingot", ["100", "102", "106", "108"]),
            ("mysticalagriculture:imperium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:gold_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:imperium_essence", "minecraft:gold_ingot",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 imperium essence + 4 gold block + 1 prosperity seed base -> nothing (not gold ingot)",
        [("mysticalagriculture:imperium_essence", 4),
         ("minecraft:gold_block", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:gold_block", ["100", "102", "106", "108"]),
            ("mysticalagriculture:imperium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )
    check(
        "8 gold essence -> 4 minecraft:gold_ingot (essence conversion)",
        [("mysticalagriculture:gold_essence", 8)],
        [("mysticalagriculture:gold_essence", ring)],
        "minecraft:gold_ingot",
        4,
        take=True,
        consumed=("mysticalagriculture:gold_essence",),
    )
    empty_control(
        "7 gold essence (short ring) -> nothing",
        [("mysticalagriculture:gold_essence", 7)],
        [("mysticalagriculture:gold_essence", [str(n) for n in range(100, 107)])],
    )

    # The lapis lazuli family (slice 23, gate-lapiscrop.log): the second tier-4
    # crop. Its seed recipe's E is IMPERIUM essence (CropComponentIngredient:70
    # resolves ESSENCE to the crop tier's essence, CropTier.FOUR) and its
    # material is the TAG c:gems/lapis (ModCrops.java:68), declared by this
    # package as minecraft:lapis_lazuli because 26.3 ships no c tags. The jar's
    # essence conversion is a ring of eight -> 12 lapis lazuli
    # (recipe/essence/minecraft/lapis_lazuli.json).
    check(
        "4 imperium essence + 4 lapis lazuli + 1 prosperity seed base -> lapis_lazuli_seeds",
        [("mysticalagriculture:imperium_essence", 4),
         ("minecraft:lapis_lazuli", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:lapis_lazuli", ["100", "102", "106", "108"]),
            ("mysticalagriculture:imperium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:lapis_lazuli_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:imperium_essence", "minecraft:lapis_lazuli",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 imperium essence + 4 lapis block + 1 prosperity seed base -> nothing (not lapis lazuli)",
        [("mysticalagriculture:imperium_essence", 4),
         ("minecraft:lapis_block", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:lapis_block", ["100", "102", "106", "108"]),
            ("mysticalagriculture:imperium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )
    check(
        "8 lapis essence -> 12 minecraft:lapis_lazuli (essence conversion)",
        [("mysticalagriculture:lapis_lazuli_essence", 8)],
        [("mysticalagriculture:lapis_lazuli_essence", ring)],
        "minecraft:lapis_lazuli",
        12,
        take=True,
        consumed=("mysticalagriculture:lapis_lazuli_essence",),
    )
    empty_control(
        "7 lapis essence (short ring) -> nothing",
        [("mysticalagriculture:lapis_lazuli_essence", 7)],
        [("mysticalagriculture:lapis_lazuli_essence", [str(n) for n in range(100, 107)])],
    )

    # The diamond family (slice 24, gate-diamondcrop.log): the first tier-5
    # crop. Its seed recipe's E is SUPREMIUM essence (CropComponentIngredient:70
    # resolves ESSENCE to the crop tier's essence, CropTier.FIVE) and its
    # material is the TAG c:gems/diamond (ModCrops.java:76), declared by this
    # package as minecraft:diamond because 26.3 ships no c tags. The jar's
    # essence conversion is the full 3x3 -> 1 diamond
    # (recipe/essence/minecraft/diamond.json), so its control is the same grid
    # with one cell empty.
    full = [str(n) for n in range(100, 109)]
    check(
        "4 supremium essence + 4 diamonds + 1 prosperity seed base -> diamond_seeds",
        [("mysticalagriculture:supremium_essence", 4),
         ("minecraft:diamond", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:diamond", ["100", "102", "106", "108"]),
            ("mysticalagriculture:supremium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:diamond_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:supremium_essence", "minecraft:diamond",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 supremium essence + 4 diamond blocks + 1 prosperity seed base -> nothing (not diamond)",
        [("mysticalagriculture:supremium_essence", 4),
         ("minecraft:diamond_block", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:diamond_block", ["100", "102", "106", "108"]),
            ("mysticalagriculture:supremium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )
    check(
        "9 diamond essence -> 1 minecraft:diamond (essence conversion)",
        [("mysticalagriculture:diamond_essence", 9)],
        [("mysticalagriculture:diamond_essence", full)],
        "minecraft:diamond",
        1,
        take=True,
        consumed=("mysticalagriculture:diamond_essence",),
    )
    empty_control(
        "8 diamond essence (one cell short) -> nothing",
        [("mysticalagriculture:diamond_essence", 8)],
        [("mysticalagriculture:diamond_essence", ring)],
    )

    # The emerald family (slice 25, gate-emeraldcrop.log): the second tier-5
    # crop. Its seed recipe's E is SUPREMIUM essence (CropComponentIngredient:70
    # resolves ESSENCE to the crop tier's essence, CropTier.FIVE) and its
    # material is the TAG c:gems/emerald (ModCrops.java:77), declared by this
    # package as minecraft:emerald because 26.3 ships no c tags. The jar's
    # essence conversion is the full 3x3 -> 1 emerald
    # (recipe/essence/minecraft/emerald.json), so its control is the same grid
    # with one cell empty.
    check(
        "4 supremium essence + 4 emeralds + 1 prosperity seed base -> emerald_seeds",
        [("mysticalagriculture:supremium_essence", 4),
         ("minecraft:emerald", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:emerald", ["100", "102", "106", "108"]),
            ("mysticalagriculture:supremium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:emerald_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:supremium_essence", "minecraft:emerald",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 supremium essence + 4 emerald blocks + 1 prosperity seed base -> nothing (not emerald)",
        [("mysticalagriculture:supremium_essence", 4),
         ("minecraft:emerald_block", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:emerald_block", ["100", "102", "106", "108"]),
            ("mysticalagriculture:supremium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )
    check(
        "9 emerald essence -> 1 minecraft:emerald (essence conversion)",
        [("mysticalagriculture:emerald_essence", 9)],
        [("mysticalagriculture:emerald_essence", full)],
        "minecraft:emerald",
        1,
        take=True,
        consumed=("mysticalagriculture:emerald_essence",),
    )
    empty_control(
        "8 emerald essence (one cell short) -> nothing",
        [("mysticalagriculture:emerald_essence", 8)],
        [("mysticalagriculture:emerald_essence", ring)],
    )

    # The netherite family (slice 26): the third tier-5 crop. Its seed recipe's
    # E is SUPREMIUM essence (CropComponentIngredient:70, CropTier.FIVE) and its
    # material is the ITEM minecraft:netherite_ingot (ModCrops.java:78), so no
    # c: tag is declared. The jar's essence conversion is the eight-essence RING
    # -> 1 netherite ingot (recipe/essence/minecraft/netherite_ingot.json), so
    # its control is the same ring one cell short.
    check(
        "4 supremium essence + 4 netherite ingots + 1 prosperity seed base -> netherite_seeds",
        [("mysticalagriculture:supremium_essence", 4),
         ("minecraft:netherite_ingot", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:netherite_ingot", ["100", "102", "106", "108"]),
            ("mysticalagriculture:supremium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:netherite_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:supremium_essence", "minecraft:netherite_ingot",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 supremium essence + 4 netherite blocks + 1 prosperity seed base -> nothing (not netherite)",
        [("mysticalagriculture:supremium_essence", 4),
         ("minecraft:netherite_block", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:netherite_block", ["100", "102", "106", "108"]),
            ("mysticalagriculture:supremium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )
    check(
        "8 netherite essence -> 1 minecraft:netherite_ingot (essence conversion)",
        [("mysticalagriculture:netherite_essence", 8)],
        [("mysticalagriculture:netherite_essence", ring)],
        "minecraft:netherite_ingot",
        1,
        take=True,
        consumed=("mysticalagriculture:netherite_essence",),
    )
    empty_control(
        "7 netherite essence (one cell short) -> nothing",
        [("mysticalagriculture:netherite_essence", 7)],
        [("mysticalagriculture:netherite_essence", ring[:-1])],
    )

    # The prismarine family (slice 28): the eighth tier-3 crop. Its seed
    # recipe's E is TERTIUM essence (CropComponentIngredient:70 resolves
    # ESSENCE to the crop tier's essence, CropTier.THREE) and its material is
    # the mod's OWN item mysticalagriculture:prismarine_agglomeratio
    # (ModCrops.java:58), itself a vanilla-material craft: 2 prismarine
    # crystals + 2 prismarine shards in the 2x2 CS/SC
    # (data/mysticalagriculture/recipe/prismarine_agglomeratio.json). The jar's
    # two essence conversions are a diagonal of three -> 8 prismarine crystals
    # and the top row of three -> 8 prismarine shards.
    check(
        "2 prismarine crystals + 2 prismarine shards -> prismarine_agglomeratio",
        [("minecraft:prismarine_crystals", 2),
         ("minecraft:prismarine_shard", 2)],
        [
            ("minecraft:prismarine_crystals", ["100", "104"]),
            ("minecraft:prismarine_shard", ["101", "103"]),
        ],
        "mysticalagriculture:prismarine_agglomeratio",
        1,
        take=True,
        consumed=("minecraft:prismarine_crystals", "minecraft:prismarine_shard"),
    )
    empty_control(
        "2 prismarine crystals + 2 prismarine blocks -> nothing (not the shard)",
        [("minecraft:prismarine_crystals", 2),
         ("minecraft:prismarine", 2)],
        [
            ("minecraft:prismarine_crystals", ["100", "104"]),
            ("minecraft:prismarine", ["101", "103"]),
        ],
    )
    check(
        "4 tertium essence + 4 prismarine_agglomeratio + 1 prosperity seed base -> prismarine_seeds",
        [("mysticalagriculture:tertium_essence", 4),
         ("mysticalagriculture:prismarine_agglomeratio", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("mysticalagriculture:prismarine_agglomeratio", ["100", "102", "106", "108"]),
            ("mysticalagriculture:tertium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
        "mysticalagriculture:prismarine_seeds",
        1,
        take=True,
        consumed=("mysticalagriculture:tertium_essence",
                  "mysticalagriculture:prismarine_agglomeratio",
                  "mysticalagriculture:prosperity_seed_base"),
    )
    empty_control(
        "4 tertium essence + 4 prismarine shards + 1 prosperity seed base -> nothing (not the agglomeratio)",
        [("mysticalagriculture:tertium_essence", 4),
         ("minecraft:prismarine_shard", 4),
         ("mysticalagriculture:prosperity_seed_base", 1)],
        [
            ("minecraft:prismarine_shard", ["100", "102", "106", "108"]),
            ("mysticalagriculture:tertium_essence", ["101", "103", "105", "107"]),
            ("mysticalagriculture:prosperity_seed_base", ["104"]),
        ],
    )
    check(
        "3 prismarine essence (diagonal) -> 8 minecraft:prismarine_crystals (essence conversion)",
        [("mysticalagriculture:prismarine_essence", 3)],
        [("mysticalagriculture:prismarine_essence", ["100", "104", "108"])],
        "minecraft:prismarine_crystals",
        8,
        take=True,
        consumed=("mysticalagriculture:prismarine_essence",),
    )
    empty_control(
        "2 prismarine essence (short diagonal) -> nothing",
        [("mysticalagriculture:prismarine_essence", 2)],
        [("mysticalagriculture:prismarine_essence", ["100", "104"])],
    )
    check(
        "3 prismarine essence (top row) -> 8 minecraft:prismarine_shard (essence conversion)",
        [("mysticalagriculture:prismarine_essence", 3)],
        [("mysticalagriculture:prismarine_essence", ["100", "101", "102"])],
        "minecraft:prismarine_shard",
        8,
        take=True,
        consumed=("mysticalagriculture:prismarine_essence",),
    )
    empty_control(
        "2 prismarine essence (short row) -> nothing",
        [("mysticalagriculture:prismarine_essence", 2)],
        [("mysticalagriculture:prismarine_essence", ["100", "101"])],
    )

    # The nature family (slice 29): the tier-2 nature crop. Its seed recipe's
    # E is PRUDENTIUM essence (CropTier.TWO, CropComponentIngredient:70) and its
    # material is the mod's own mysticalagriculture:nature_agglomeratio
    # (ModCrops.java:35), itself a vanilla-material craft: pumpkin, potato,
    # cactus and sugar cane in the 2x2 PO/CS
    # (data/mysticalagriculture/recipe/nature_agglomeratio.json). The essence
    # conversions are the jar's nature-only ones (recipe/essence/minecraft/
    # <product>.json; the neoforge config conditions are not carried): every
    # pattern and count below is the jar's.
    def pattern_case(label, rows, keys, want_item=None, want_count=1):
        """One shaped case derived from a jar pattern (3 rows of 3 cells).

        `keys` maps a pattern cell to an item id, so the given items and the
        clicked slots are computed from the pattern and cannot disagree with
        it; `want_item=None` makes it an empty control.
        """
        slots = {}
        for row, line in enumerate(rows):
            for col, cell in enumerate(line):
                if cell != " ":
                    slots.setdefault(keys[cell], []).append(str(100 + row * 3 + col))
        items = [(item, len(targets)) for item, targets in slots.items()]
        if want_item is None:
            empty_control(label, items, list(slots.items()))
        else:
            check(label, items, list(slots.items()), want_item, want_count,
                  take=True, consumed=tuple(slots))

    pattern_case(
        "1 pumpkin + 1 potato + 1 cactus + 1 sugar cane -> nature_agglomeratio",
        ["PO", "CS"],
        {"P": "minecraft:pumpkin", "O": "minecraft:potato",
         "C": "minecraft:cactus", "S": "minecraft:sugar_cane"},
        "mysticalagriculture:nature_agglomeratio",
    )
    pattern_case(
        "1 pumpkin + 1 potato + 1 cactus + 1 sugar -> nothing (not the cane)",
        ["PO", "CS"],
        {"P": "minecraft:pumpkin", "O": "minecraft:potato",
         "C": "minecraft:cactus", "S": "minecraft:sugar"},
    )
    pattern_case(
        "4 prudentium essence + 4 nature_agglomeratio + 1 prosperity seed base -> nature_seeds",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:nature_agglomeratio",
         "E": "mysticalagriculture:prudentium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
        "mysticalagriculture:nature_seeds",
    )
    pattern_case(
        "4 prudentium essence + 4 prismarine_agglomeratio + 1 prosperity seed base -> nothing (not the nature agglomeratio)",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:prismarine_agglomeratio",
         "E": "mysticalagriculture:prudentium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
    )
    nature_conversions = {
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
    for product, (rows, count) in nature_conversions.items():
        pattern_case(
            f"nature essence {rows} -> {count} minecraft:{product} (essence conversion)",
            rows,
            {"E": "mysticalagriculture:nature_essence"},
            f"minecraft:{product}",
            count,
        )
    pattern_case(
        "1 potato + 1 nature essence -> poisonous_potato (essence conversion)",
        ["PE ", "   ", "   "],
        {"P": "minecraft:potato", "E": "mysticalagriculture:nature_essence"},
        "minecraft:poisonous_potato",
    )
    pattern_case(
        "8 nature essence (one melon cell short) -> nothing",
        ["E E", "EEE", "EEE"],
        {"E": "mysticalagriculture:nature_essence"},
    )
    pattern_case(
        "7 nature essence (short pumpkin ring) -> nothing",
        ["EEE", "E E", "E  "],
        {"E": "mysticalagriculture:nature_essence"},
    )
    pattern_case(
        "2 nature essence (short apple diagonal) -> nothing",
        ["E  ", " E ", "   "],
        {"E": "mysticalagriculture:nature_essence"},
    )
    pattern_case(
        "2 nature essence (short potato row) -> nothing",
        ["   ", "EE ", "   "],
        {"E": "mysticalagriculture:nature_essence"},
    )
    pattern_case(
        "1 nature essence (no potato) -> nothing",
        [" E ", "   ", "   "],
        {"E": "mysticalagriculture:nature_essence"},
    )

    # The dye family (slice 30): the tier-2 dye crop. Its seed recipe's E is
    # PRUDENTIUM essence (CropTier.TWO, CropComponentIngredient:70) and its
    # material is the mod's own mysticalagriculture:dye_agglomeratio
    # (ModCrops.java:36), itself a craft of four vanilla dyes read through the
    # c:dyes/<colour> tags the package declares:
    # data/mysticalagriculture/recipe/dye_agglomeratio.json is the 2x2 CO/PL
    # (cyan, orange / pink, lime). The essence conversions are the jar's
    # (recipe/essence/minecraft/<colour>_dye.json; the neoforge config
    # conditions are not carried): every pattern and count below is the jar's,
    # each three essence -> six dyes.
    pattern_case(
        "1 cyan dye + 1 orange dye + 1 pink dye + 1 lime dye -> dye_agglomeratio",
        ["CO", "PL"],
        {"C": "minecraft:cyan_dye", "O": "minecraft:orange_dye",
         "P": "minecraft:pink_dye", "L": "minecraft:lime_dye"},
        "mysticalagriculture:dye_agglomeratio",
    )
    pattern_case(
        "1 red dye + 1 orange dye + 1 pink dye + 1 lime dye -> nothing (red is not c:dyes/cyan)",
        ["CO", "PL"],
        {"C": "minecraft:red_dye", "O": "minecraft:orange_dye",
         "P": "minecraft:pink_dye", "L": "minecraft:lime_dye"},
    )
    pattern_case(
        "4 prudentium essence + 4 dye_agglomeratio + 1 prosperity seed base -> dye_seeds",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:dye_agglomeratio",
         "E": "mysticalagriculture:prudentium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
        "mysticalagriculture:dye_seeds",
    )
    pattern_case(
        "4 prudentium essence + 4 prismarine_agglomeratio + 1 prosperity seed base -> nothing (not the dye agglomeratio)",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:prismarine_agglomeratio",
         "E": "mysticalagriculture:prudentium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
    )
    dye_conversions = {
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
    for product, rows in dye_conversions.items():
        pattern_case(
            f"dye essence {rows} -> 6 minecraft:{product} (essence conversion)",
            rows,
            {"E": "mysticalagriculture:dye_essence"},
            f"minecraft:{product}",
            6,
        )
    pattern_case(
        "2 dye essence (short black pattern) -> nothing",
        ["   ", "EE ", "   "],
        {"E": "mysticalagriculture:dye_essence"},
    )
    pattern_case(
        "2 dye essence (short white row) -> nothing",
        ["EE ", "   ", "   "],
        {"E": "mysticalagriculture:dye_essence"},
    )
    pattern_case(
        "3 inferium essence in the white row -> nothing (not dye essence)",
        ["EEE", "   ", "   "],
        {"E": "mysticalagriculture:inferium_essence"},
    )

    # The nether family (slice 31): the tier-2 nether crop. Its seed recipe's E
    # is PRUDENTIUM essence (CropTier.TWO, CropComponentIngredient:70) and its
    # material is the mod's own mysticalagriculture:nether_agglomeratio
    # (ModCrops.java:37), itself a craft of vanilla netherrack, soul sand,
    # nether bricks and nether wart (2x2 NS/BW). The essence conversions are
    # the jar's (recipe/essence/minecraft/{nether_bricks,nether_wart,netherrack}.json;
    # the neoforge config conditions are not carried).
    pattern_case(
        "1 netherrack + 1 soul sand + 1 nether bricks + 1 nether wart -> nether_agglomeratio",
        ["NS", "BW"],
        {"N": "minecraft:netherrack", "S": "minecraft:soul_sand",
         "B": "minecraft:nether_bricks", "W": "minecraft:nether_wart"},
        "mysticalagriculture:nether_agglomeratio",
    )
    pattern_case(
        "1 netherrack + 1 soul soil + 1 nether bricks + 1 nether wart -> nothing (not soul sand)",
        ["NS", "BW"],
        {"N": "minecraft:netherrack", "S": "minecraft:soul_soil",
         "B": "minecraft:nether_bricks", "W": "minecraft:nether_wart"},
    )
    pattern_case(
        "4 prudentium essence + 4 nether_agglomeratio + 1 prosperity seed base -> nether_seeds",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:nether_agglomeratio",
         "E": "mysticalagriculture:prudentium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
        "mysticalagriculture:nether_seeds",
    )
    pattern_case(
        "4 prudentium essence + 4 prismarine_agglomeratio + 1 prosperity seed base -> nothing (not the nether agglomeratio)",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:prismarine_agglomeratio",
         "E": "mysticalagriculture:prudentium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
    )
    pattern_case(
        "4 nether essence (nether bricks ring) -> 8 minecraft:nether_bricks (essence conversion)",
        [" E ", "E E", " E "],
        {"E": "mysticalagriculture:nether_essence"},
        "minecraft:nether_bricks",
        8,
    )
    pattern_case(
        "8 nether essence (netherrack ring) -> 24 minecraft:netherrack (essence conversion)",
        ["EEE", "E E", "EEE"],
        {"E": "mysticalagriculture:nether_essence"},
        "minecraft:netherrack",
        24,
    )
    pattern_case(
        "2 nether essence + 1 nature essence -> 8 minecraft:nether_wart (essence conversion)",
        ["ENE", "   ", "   "],
        {"E": "mysticalagriculture:nether_essence",
         "N": "mysticalagriculture:nature_essence"},
        "minecraft:nether_wart",
        8,
    )
    pattern_case(
        "2 nether essence + 1 inferium essence -> nothing (not nature essence)",
        ["ENE", "   ", "   "],
        {"E": "mysticalagriculture:nether_essence",
         "N": "mysticalagriculture:inferium_essence"},
    )
    pattern_case(
        "3 nether essence (short bricks ring) -> nothing",
        [" E ", "E E", "   "],
        {"E": "mysticalagriculture:nether_essence"},
    )

    # The coral family (slice 32): the tier-2 coral crop. Its seed recipe's E is
    # PRUDENTIUM essence (CropTier.TWO, CropComponentIngredient:70) and its
    # material is the mod's own mysticalagriculture:coral_agglomeratio
    # (ModCrops.java:39), itself a craft of the four coral blocks
    # (brain, tube / fire, horn; 2x2 CO/PL). The essence conversions are the
    # jar's fifteen (recipe/essence/minecraft/<coral>[_block|_fan].json), the
    # centre being the colour's c:dyes tag (pink declared by the dye slice,
    # magenta/red/yellow/blue by this one); the neoforge config conditions are
    # not carried.
    pattern_case(
        "1 brain + 1 tube + 1 fire + 1 horn coral block -> coral_agglomeratio",
        ["CO", "PL"],
        {"C": "minecraft:brain_coral_block", "O": "minecraft:tube_coral_block",
         "P": "minecraft:fire_coral_block", "L": "minecraft:horn_coral_block"},
        "mysticalagriculture:coral_agglomeratio",
    )
    pattern_case(
        "1 brain + 1 tube + 1 fire + 1 bubble coral block -> nothing (not horn)",
        ["CO", "PL"],
        {"C": "minecraft:brain_coral_block", "O": "minecraft:tube_coral_block",
         "P": "minecraft:fire_coral_block", "L": "minecraft:bubble_coral_block"},
    )
    pattern_case(
        "4 prudentium essence + 4 coral_agglomeratio + 1 prosperity seed base -> coral_seeds",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:coral_agglomeratio",
         "E": "mysticalagriculture:prudentium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
        "mysticalagriculture:coral_seeds",
    )
    pattern_case(
        "4 prudentium essence + 4 prismarine_agglomeratio + 1 prosperity seed base -> nothing (not the coral agglomeratio)",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:prismarine_agglomeratio",
         "E": "mysticalagriculture:prudentium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
    )
    coral_conversions = {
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
    for product, (colour, rows, count) in coral_conversions.items():
        pattern_case(
            f"coral essence {rows} with {colour} dye -> {count} minecraft:{product} (essence conversion)",
            rows,
            {"E": "mysticalagriculture:coral_essence", "D": f"minecraft:{colour}_dye"},
            f"minecraft:{product}",
            count,
        )
    pattern_case(
        "coral essence (short brain pattern, 3) -> nothing",
        [" E ", "E E", "   "],
        {"E": "mysticalagriculture:coral_essence", "D": "minecraft:pink_dye"},
    )
    pattern_case(
        "brain coral pattern with white dye -> nothing (no white coral recipe)",
        [" E ", "EDE", " E "],
        {"E": "mysticalagriculture:coral_essence", "D": "minecraft:white_dye"},
    )

    # The honey family (slice 33): the tier-2 honey crop. Its seed recipe's E is
    # PRUDENTIUM essence (CropTier.TWO, CropComponentIngredient:70) and its
    # material is the mod's own mysticalagriculture:honey_agglomeratio
    # (ModCrops.java:40), itself a craft of honey bottles and honeycomb
    # (2x2 BC/CB). The two essence conversions are the jar's
    # (recipe/essence/minecraft/{honey_bottle,honeycomb}.json); the neoforge
    # config conditions are not carried.
    pattern_case(
        "1 honey bottle + 1 honeycomb -> honey_agglomeratio (2x2)",
        ["BC", "CB"],
        {"B": "minecraft:honey_bottle", "C": "minecraft:honeycomb"},
        "mysticalagriculture:honey_agglomeratio",
    )
    pattern_case(
        "1 honey bottle + 1 honey block -> nothing (not honeycomb)",
        ["BC", "CB"],
        {"B": "minecraft:honey_bottle", "C": "minecraft:honey_block"},
    )
    pattern_case(
        "4 prudentium essence + 4 honey_agglomeratio + 1 prosperity seed base -> honey_seeds",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:honey_agglomeratio",
         "E": "mysticalagriculture:prudentium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
        "mysticalagriculture:honey_seeds",
    )
    pattern_case(
        "4 prudentium essence + 4 prismarine_agglomeratio + 1 prosperity seed base -> nothing (not the honey agglomeratio)",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:prismarine_agglomeratio",
         "E": "mysticalagriculture:prudentium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
    )
    pattern_case(
        "3 honey essence (top row) -> 6 minecraft:honeycomb (essence conversion)",
        ["EEE", "   ", "   "],
        {"E": "mysticalagriculture:honey_essence"},
        "minecraft:honeycomb",
        6,
    )
    pattern_case(
        "2 honey essence (short top row) -> nothing",
        ["EE ", "   ", "   "],
        {"E": "mysticalagriculture:honey_essence"},
    )
    check(
        "1 glass bottle + 1 honey essence -> honey_bottle (essence conversion)",
        [("minecraft:glass_bottle", 1), ("mysticalagriculture:honey_essence", 1)],
        [
            ("minecraft:glass_bottle", ["100"]),
            ("mysticalagriculture:honey_essence", ["101"]),
        ],
        "minecraft:honey_bottle",
        1,
        take=True,
        consumed=("minecraft:glass_bottle", "mysticalagriculture:honey_essence"),
    )
    empty_control(
        "1 glass bottle + 1 inferium essence -> nothing (not honey essence)",
        [("minecraft:glass_bottle", 1), ("mysticalagriculture:inferium_essence", 1)],
        [
            ("minecraft:glass_bottle", ["100"]),
            ("mysticalagriculture:inferium_essence", ["101"]),
        ],
    )

    # The end family (slice 34): the tier-4 end crop. Its seed recipe's E is
    # IMPERIUM essence (CropTier.FOUR, CropComponentIngredient:70) and its
    # material is the mod's own mysticalagriculture:end_agglomeratio
    # (ModCrops.java:69), itself a craft of end stone, chorus fruit and purpur
    # block (2x2 SC/PS). The essence conversion is the jar's
    # (recipe/essence/minecraft/end_stone.json); the neoforge config
    # conditions are not carried.
    pattern_case(
        "1 end stone + 1 chorus fruit + 1 purpur block + 1 end stone -> end_agglomeratio (2x2)",
        ["SC", "PS"],
        {"S": "minecraft:end_stone", "C": "minecraft:chorus_fruit",
         "P": "minecraft:purpur_block"},
        "mysticalagriculture:end_agglomeratio",
    )
    pattern_case(
        "1 end stone + 1 chorus fruit + 1 purpur block + 1 purpur pillar -> nothing (not end stone)",
        ["SC", "PS"],
        {"S": "minecraft:purpur_pillar", "C": "minecraft:chorus_fruit",
         "P": "minecraft:purpur_block"},
    )
    pattern_case(
        "4 imperium essence + 4 end_agglomeratio + 1 prosperity seed base -> end_seeds",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:end_agglomeratio",
         "E": "mysticalagriculture:imperium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
        "mysticalagriculture:end_seeds",
    )
    pattern_case(
        "4 imperium essence + 4 honey_agglomeratio + 1 prosperity seed base -> nothing (not the end agglomeratio)",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:honey_agglomeratio",
         "E": "mysticalagriculture:imperium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
    )
    pattern_case(
        "8 end essence (ring) -> 24 minecraft:end_stone (essence conversion)",
        ["EEE", "E E", "EEE"],
        {"E": "mysticalagriculture:end_essence"},
        "minecraft:end_stone",
        24,
    )
    pattern_case(
        "7 end essence (short ring) -> nothing",
        ["EEE", "E E", "EE "],
        {"E": "mysticalagriculture:end_essence"},
    )

    # The experience family (slice 35): the tier-4 experience crop. Its material
    # is the mod's own EXPERIENCE CAPSULE carrying the XP component
    # (ModCrops.java:70, ExperienceCapsuleUtils.makeComponentMap(MAX_XP_POINTS));
    # the capsule itself is crafted from 2 soulium ingots and 2 soul glass
    # (recipe/experience_capsule.json), the essence conversion is the jar's
    # experience_droplet (8-essence ring -> 8 droplets), and the droplet turns
    # into a vanilla experience bottle (recipe/experience_bottle.json).
    check(
        "2 soulium ingot + 2 soul glass ( S /G G/ S ) -> experience_capsule",
        [("mysticalagriculture:soulium_ingot", 2), ("mysticalagriculture:soul_glass", 2)],
        [("mysticalagriculture:soulium_ingot", ["101", "107"]),
         ("mysticalagriculture:soul_glass", ["103", "105"])],
        "mysticalagriculture:experience_capsule",
        1,
        take=True,
        consumed=("mysticalagriculture:soulium_ingot", "mysticalagriculture:soul_glass"),
        singleton=True,
    )
    empty_control(
        "2 soulium ingot + 1 soul glass + 1 glass (not soul glass) -> nothing",
        [("mysticalagriculture:soulium_ingot", 2), ("mysticalagriculture:soul_glass", 1),
         ("minecraft:glass", 1)],
        [("mysticalagriculture:soulium_ingot", ["101", "107"]),
         ("mysticalagriculture:soul_glass", ["103"]),
         ("minecraft:glass", ["105"])],
    )

    def xp_capsule_case(label, xp, want_seeds):
        """The seed recipe with its material's XP component: the capsule is given
        through the give command (its component is not settable by `ctl give`) and
        the slot is read directly, because a native item count sees only plain
        stacks (AGENT_MOD_STRUCTURE.md §10)."""
        def case():
            setup([("mysticalagriculture:imperium_essence", 4),
                   ("mysticalagriculture:prosperity_seed_base", 1)])
            run("command",
                "give @s mysticalagriculture:experience_capsule"
                f"[mysticalagriculture:experience_capsule={xp}] 4")
            wait(3)
            given = [s for s in slots()
                     if s.get("item") == "mysticalagriculture:experience_capsule"]
            print(f"{label}: capsule slots ->", json.dumps(given[:2]))
            carried = given[:1] and (given[0].get("components") or "")
            if not given or (xp and ("mysticalagriculture:experience_capsule" not in carried
                                     or str(xp) not in carried)):
                failures.append(
                    f"{label}: the capsule slot does not carry xp {xp}: {given[:1]}")
                return
            for target in ("100", "102", "106", "108"):
                # Only from the inventory, never from the grid: a placed capsule
                # is itself a slot with this item.
                slot = next(s["slot"] for s in slots()
                            if s.get("item") == "mysticalagriculture:experience_capsule"
                            and not (100 <= s["slot"] <= 108))
                run("click-slot", str(slot))
                wait(1)
                run("click-slot", target, "right")
                wait(1)
                run("click-slot", str(slot))
                wait(1)
            place("mysticalagriculture:imperium_essence", ["101", "103", "105", "107"])
            place("mysticalagriculture:prosperity_seed_base", ["104"])
            got = result()
            print(f"{label} ->", json.dumps(got))
            if not want_seeds:
                if got is not None:
                    failures.append(f"{label}: control crafted {got.get('item')}")
                return
            if not got or got.get("item") != "mysticalagriculture:experience_seeds":
                failures.append(f"{label}: expected experience_seeds, got {got}")
                return
            run("click-slot", "200")
            wait(5)
            run("click-slot", "9")
            wait(3)
            counts = run("inventory")["counts"]
            leftover = {i: counts.get(i, 0) for i in
                        ("mysticalagriculture:imperium_essence",
                         "mysticalagriculture:prosperity_seed_base",
                         "mysticalagriculture:experience_capsule") if counts.get(i, 0)}
            if leftover:
                failures.append(f"{label}: ingredients left over {leftover}")
        run_case(case)

    xp_capsule_case(
        "4 imperium essence + 4 experience capsules (1200 xp) + 1 prosperity seed base -> experience_seeds",
        1200, True)
    xp_capsule_case(
        "4 imperium essence + 4 experience capsules (0 xp) + 1 prosperity seed base -> nothing (xp component required)",
        0, False)

    pattern_case(
        "8 experience essence (ring) -> 8 experience droplets (essence conversion)",
        ["EEE", "E E", "EEE"],
        {"E": "mysticalagriculture:experience_essence"},
        "mysticalagriculture:experience_droplet",
        8,
    )
    pattern_case(
        "7 experience essence (short ring) -> nothing",
        ["EEE", "E E", "EE "],
        {"E": "mysticalagriculture:experience_essence"},
    )
    check(
        "1 glass bottle + 1 experience droplet -> experience_bottle",
        [("minecraft:glass_bottle", 1), ("mysticalagriculture:experience_droplet", 1)],
        [("minecraft:glass_bottle", ["100"]),
         ("mysticalagriculture:experience_droplet", ["101"])],
        "minecraft:experience_bottle",
        1,
        take=True,
        consumed=("minecraft:glass_bottle", "mysticalagriculture:experience_droplet"),
    )
    empty_control(
        "1 glass bottle + 1 experience essence -> nothing (not the droplet)",
        [("minecraft:glass_bottle", 1), ("mysticalagriculture:experience_essence", 1)],
        [("minecraft:glass_bottle", ["100"]),
         ("mysticalagriculture:experience_essence", ["101"])],
    )

    # The air family (slice 36): the first ELEMENTAL crop. CropTier.ELEMENTAL has
    # value 1 and its essence/farmland are inferium's (CropTier.java:15,
    # ModCorePlugin.java:40-41), so the seed recipe's E is INFERIUM essence and
    # its material is the mod's own mysticalagriculture:air_agglomeratio
    # (ModCrops.java:12), itself a 2x2 craft of glass bottle, gravel, dirt and
    # clay ball (recipe/air_agglomeratio.json). The jar has no air-essence
    # conversion (air_essence is only an awakening-altar input, a machine this
    # package does not port), so only the agglomeratio and the seed recipe have
    # cases.
    pattern_case(
        "1 glass bottle + 1 gravel + 1 dirt + 1 clay ball -> air_agglomeratio (2x2)",
        ["IG", "DC"],
        {"I": "minecraft:glass_bottle", "G": "minecraft:gravel",
         "D": "minecraft:dirt", "C": "minecraft:clay_ball"},
        "mysticalagriculture:air_agglomeratio",
    )
    pattern_case(
        "1 glass bottle + 1 sand + 1 dirt + 1 clay ball -> nothing (not gravel)",
        ["IG", "DC"],
        {"I": "minecraft:glass_bottle", "G": "minecraft:sand",
         "D": "minecraft:dirt", "C": "minecraft:clay_ball"},
    )
    pattern_case(
        "4 inferium essence + 4 air_agglomeratio + 1 prosperity seed base -> air_seeds",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:air_agglomeratio",
         "E": "mysticalagriculture:inferium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
        "mysticalagriculture:air_seeds",
    )
    pattern_case(
        "4 prudentium essence + 4 air_agglomeratio + 1 prosperity seed base -> nothing (elemental essence is inferium)",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:air_agglomeratio",
         "E": "mysticalagriculture:prudentium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
    )

    # The earth family (slice 37): the second ELEMENTAL crop. CropTier.ELEMENTAL
    # has value 1 and its essence/farmland are inferium's (CropTier.java:15,
    # ModCorePlugin.java:40-41), so the seed recipe's E is INFERIUM essence and
    # its material is the mod's own mysticalagriculture:earth_agglomeratio
    # (ModCrops.java:13), itself a 2x2 craft of short grass, gravel, dirt and
    # clay ball (recipe/earth_agglomeratio.json). The jar has no earth-essence
    # conversion (earth_essence is only an awakening-altar input, a machine this
    # package does not port), so only the agglomeratio and the seed recipe have
    # cases.
    pattern_case(
        "1 short grass + 1 gravel + 1 dirt + 1 clay ball -> earth_agglomeratio (2x2)",
        ["IG", "DC"],
        {"I": "minecraft:short_grass", "G": "minecraft:gravel",
         "D": "minecraft:dirt", "C": "minecraft:clay_ball"},
        "mysticalagriculture:earth_agglomeratio",
    )
    pattern_case(
        "1 short grass + 1 sand + 1 dirt + 1 clay ball -> nothing (not gravel)",
        ["IG", "DC"],
        {"I": "minecraft:short_grass", "G": "minecraft:sand",
         "D": "minecraft:dirt", "C": "minecraft:clay_ball"},
    )
    pattern_case(
        "4 inferium essence + 4 earth_agglomeratio + 1 prosperity seed base -> earth_seeds",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:earth_agglomeratio",
         "E": "mysticalagriculture:inferium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
        "mysticalagriculture:earth_seeds",
    )
    pattern_case(
        "4 prudentium essence + 4 earth_agglomeratio + 1 prosperity seed base -> nothing (elemental essence is inferium)",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:earth_agglomeratio",
         "E": "mysticalagriculture:prudentium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
    )

    # The water family (slice 38): the third ELEMENTAL crop. CropTier.ELEMENTAL
    # has value 1 and its essence/farmland are inferium's (CropTier.java:15,
    # ModCorePlugin.java:40-41), so the seed recipe's E is INFERIUM essence and
    # its material is the mod's own mysticalagriculture:water_agglomeratio
    # (ModCrops.java:14), itself a 2x2 craft of water bucket, gravel, dirt and
    # clay ball (recipe/water_agglomeratio.json). Unlike air/earth, the jar
    # ships one water-essence conversion (essence/minecraft/water_bucket.json:
    # four essence around a bucket -> a water bucket), so it has a case too.
    pattern_case(
        "1 water bucket + 1 gravel + 1 dirt + 1 clay ball -> water_agglomeratio (2x2)",
        ["IG", "DC"],
        {"I": "minecraft:water_bucket", "G": "minecraft:gravel",
         "D": "minecraft:dirt", "C": "minecraft:clay_ball"},
        "mysticalagriculture:water_agglomeratio",
    )
    pattern_case(
        "1 bucket + 1 gravel + 1 dirt + 1 clay ball -> nothing (not water bucket)",
        ["IG", "DC"],
        {"I": "minecraft:bucket", "G": "minecraft:gravel",
         "D": "minecraft:dirt", "C": "minecraft:clay_ball"},
    )
    pattern_case(
        "4 inferium essence + 4 water_agglomeratio + 1 prosperity seed base -> water_seeds",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:water_agglomeratio",
         "E": "mysticalagriculture:inferium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
        "mysticalagriculture:water_seeds",
    )
    pattern_case(
        "4 prudentium essence + 4 water_agglomeratio + 1 prosperity seed base -> nothing (elemental essence is inferium)",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:water_agglomeratio",
         "E": "mysticalagriculture:prudentium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
    )
    pattern_case(
        "4 water essence + 1 bucket -> water_bucket (essence conversion)",
        [" E ", "EBE", " E "],
        {"E": "mysticalagriculture:water_essence", "B": "minecraft:bucket"},
        "minecraft:water_bucket",
    )
    pattern_case(
        "3 water essence (short ring) + 1 bucket -> nothing",
        [" E ", "EBE", "  "],
        {"E": "mysticalagriculture:water_essence", "B": "minecraft:bucket"},
    )

    # The soulium family (slice 40). CropTier.FOUR has value 4 and its
    # essence/farmland are imperium's (CropTier.java:16, ModCorePlugin.java:44),
    # so the seed recipe's E is IMPERIUM essence and its material is the mod's
    # own mysticalagriculture:soulium_dust (ModCrops.java:110). The jar also
    # ships the soulium-essence ring (8 essence -> 4 soulium dust,
    # recipe/essence/mysticalagriculture/soulium_dust.json).
    pattern_case(
        "4 imperium essence + 4 soulium_dust + 1 prosperity seed base -> soulium_seeds",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:soulium_dust",
         "E": "mysticalagriculture:imperium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
        "mysticalagriculture:soulium_seeds",
    )
    pattern_case(
        "4 prudentium essence + 4 soulium_dust + 1 prosperity seed base -> nothing (tier-4 essence is imperium)",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:soulium_dust",
         "E": "mysticalagriculture:prudentium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
    )
    pattern_case(
        "8 soulium essence -> 4 soulium_dust (essence ring)",
        ["EEE", "E E", "EEE"],
        {"E": "mysticalagriculture:soulium_essence"},
        "mysticalagriculture:soulium_dust",
        4,
    )
    pattern_case(
        "7 soulium essence (short ring) -> nothing",
        ["EEE", "E E", "E  "],
        {"E": "mysticalagriculture:soulium_essence"},
    )

    # The fire family (slice 39): the fourth and last ELEMENTAL crop.
    # CropTier.ELEMENTAL has value 1 and its essence/farmland are inferium's
    # (CropTier.java:15, ModCorePlugin.java:40-41), so the seed recipe's E is
    # INFERIUM essence and its material is the mod's own
    # mysticalagriculture:fire_agglomeratio (ModCrops.java:15), itself a 2x2
    # craft of lava bucket, gravel, dirt and clay ball
    # (recipe/fire_agglomeratio.json). The jar ships six fire-essence
    # conversions (lava bucket, sand, red sand, flint, tuff, soul sand); each
    # pattern and count below is the jar's, and each is crafted here.
    pattern_case(
        "1 lava bucket + 1 gravel + 1 dirt + 1 clay ball -> fire_agglomeratio (2x2)",
        ["IG", "DC"],
        {"I": "minecraft:lava_bucket", "G": "minecraft:gravel",
         "D": "minecraft:dirt", "C": "minecraft:clay_ball"},
        "mysticalagriculture:fire_agglomeratio",
    )
    pattern_case(
        "1 bucket + 1 gravel + 1 dirt + 1 clay ball -> nothing (not lava bucket)",
        ["IG", "DC"],
        {"I": "minecraft:bucket", "G": "minecraft:gravel",
         "D": "minecraft:dirt", "C": "minecraft:clay_ball"},
    )
    pattern_case(
        "4 inferium essence + 4 fire_agglomeratio + 1 prosperity seed base -> fire_seeds",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:fire_agglomeratio",
         "E": "mysticalagriculture:inferium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
        "mysticalagriculture:fire_seeds",
    )
    pattern_case(
        "4 prudentium essence + 4 fire_agglomeratio + 1 prosperity seed base -> nothing (elemental essence is inferium)",
        ["MEM", "ESE", "MEM"],
        {"M": "mysticalagriculture:fire_agglomeratio",
         "E": "mysticalagriculture:prudentium_essence",
         "S": "mysticalagriculture:prosperity_seed_base"},
    )
    pattern_case(
        "4 fire essence + 1 bucket -> lava_bucket (essence conversion)",
        [" E ", "EBE", " E "],
        {"E": "mysticalagriculture:fire_essence", "B": "minecraft:bucket"},
        "minecraft:lava_bucket",
    )
    pattern_case(
        "3 fire essence (short ring) + 1 bucket -> nothing",
        [" E ", "EBE", "  "],
        {"E": "mysticalagriculture:fire_essence", "B": "minecraft:bucket"},
    )
    pattern_case(
        "2 fire essence + 2 dirt essence -> 16 sand (essence conversion)",
        ["EF ", "FE "],
        {"E": "mysticalagriculture:fire_essence", "F": "mysticalagriculture:dirt_essence"},
        "minecraft:sand",
        16,
    )
    pattern_case(
        "4 fire essence + 2 dirt essence -> 16 red sand (essence conversion)",
        [" E ", "F F", " E "],
        {"E": "mysticalagriculture:fire_essence", "F": "mysticalagriculture:dirt_essence"},
        "minecraft:red_sand",
        16,
    )
    pattern_case(
        "2 stone essence + 2 fire essence -> 8 flint (essence conversion)",
        ["EF ", "FE "],
        {"E": "mysticalagriculture:stone_essence", "F": "mysticalagriculture:fire_essence"},
        "minecraft:flint",
        8,
    )
    pattern_case(
        "4 stone essence + 1 fire essence -> 12 tuff (essence conversion)",
        [" E ", "EAE", " E "],
        {"E": "mysticalagriculture:stone_essence", "A": "mysticalagriculture:fire_essence"},
        "minecraft:tuff",
        12,
    )
    pattern_case(
        "8 nether essence + 1 fire essence -> 16 soul sand (essence conversion)",
        ["EEE", "EFE", "EEE"],
        {"E": "mysticalagriculture:nether_essence", "F": "mysticalagriculture:fire_essence"},
        "minecraft:soul_sand",
        16,
    )
    pattern_case(
        "2 fire essence + 2 inferium essence -> nothing (not dirt essence)",
        ["EF ", "FE "],
        {"E": "mysticalagriculture:fire_essence", "F": "mysticalagriculture:inferium_essence"},
    )

    # The soulium material chain (slice 41): the jar's recipe/soulium_*.json
    # files. soulium ingot/gemstone are prosperity-metal + two dust; the three
    # storage blocks and their uncrafts; the nugget recraft/uncraft.
    check(
        "1 prosperity ingot + 2 soulium dust -> soulium_ingot",
        [("mysticalagriculture:prosperity_ingot", 1),
         ("mysticalagriculture:soulium_dust", 2)],
        [
            ("mysticalagriculture:prosperity_ingot", ["100"]),
            ("mysticalagriculture:soulium_dust", ["101", "102"]),
        ],
        "mysticalagriculture:soulium_ingot",
        1,
        take=True,
        consumed=("mysticalagriculture:prosperity_ingot",
                  "mysticalagriculture:soulium_dust"),
    )
    empty_control(
        "1 prosperity ingot + 1 soulium dust -> nothing (needs two dust)",
        [("mysticalagriculture:prosperity_ingot", 1),
         ("mysticalagriculture:soulium_dust", 1)],
        [
            ("mysticalagriculture:prosperity_ingot", ["100"]),
            ("mysticalagriculture:soulium_dust", ["101"]),
        ],
    )
    check(
        "1 prosperity gemstone + 2 soulium dust -> soulium_gemstone",
        [("mysticalagriculture:prosperity_gemstone", 1),
         ("mysticalagriculture:soulium_dust", 2)],
        [
            ("mysticalagriculture:prosperity_gemstone", ["100"]),
            ("mysticalagriculture:soulium_dust", ["101", "102"]),
        ],
        "mysticalagriculture:soulium_gemstone",
        1,
        take=True,
        consumed=("mysticalagriculture:prosperity_gemstone",
                  "mysticalagriculture:soulium_dust"),
    )
    empty_control(
        "1 prosperity gemstone + 1 soulium dust -> nothing (needs two dust)",
        [("mysticalagriculture:prosperity_gemstone", 1),
         ("mysticalagriculture:soulium_dust", 1)],
        [
            ("mysticalagriculture:prosperity_gemstone", ["100"]),
            ("mysticalagriculture:soulium_dust", ["101"]),
        ],
    )
    for label, member, block in (
        ("soulium dust", "mysticalagriculture:soulium_dust", "soulium_block"),
        ("soulium ingot", "mysticalagriculture:soulium_ingot", "soulium_ingot_block"),
        ("soulium gemstone", "mysticalagriculture:soulium_gemstone",
         "soulium_gemstone_block"),
    ):
        pattern_case(
            f"9 {label} -> {block}",
            ["###", "###", "###"],
            {"#": member},
            f"mysticalagriculture:{block}",
        )
        check(
            f"{block} -> 9 {label} (uncraft)",
            [(f"mysticalagriculture:{block}", 1)],
            [(f"mysticalagriculture:{block}", ["100"])],
            member,
            9,
            take=True,
            consumed=(f"mysticalagriculture:{block}",),
        )
    pattern_case(
        "9 soulium nugget -> soulium_ingot (recraft)",
        ["###", "###", "###"],
        {"#": "mysticalagriculture:soulium_nugget"},
        "mysticalagriculture:soulium_ingot",
    )
    check(
        "soulium_ingot -> 9 soulium nugget (uncraft)",
        [("mysticalagriculture:soulium_ingot", 1)],
        [("mysticalagriculture:soulium_ingot", ["100"])],
        "mysticalagriculture:soulium_nugget",
        9,
        take=True,
        consumed=("mysticalagriculture:soulium_ingot",),
    )

    # The prosperity material chain (slice 42): the jar's recipe/prosperity_*.json
    # files. The shard ring (4 shards + a centre) makes the ingot (iron centre),
    # the gemstone (diamond centre) and the seed base (wheat seeds centre); the
    # three storage blocks and their uncrafts; the nugget recraft/uncraft.
    p_ring = [str(n) for n in (101, 103, 105, 107)]
    for label, centre, product in (
        ("1 iron ingot", "minecraft:iron_ingot", "prosperity_ingot"),
        ("1 diamond", "minecraft:diamond", "prosperity_gemstone"),
        ("1 wheat seed", "minecraft:wheat_seeds", "prosperity_seed_base"),
    ):
        check(
            f"4 prosperity shards + {label} -> {product}",
            [("mysticalagriculture:prosperity_shard", 4), (centre, 1)],
            [
                ("mysticalagriculture:prosperity_shard", p_ring),
                (centre, ["104"]),
            ],
            f"mysticalagriculture:{product}",
            1,
            take=True,
            consumed=("mysticalagriculture:prosperity_shard", centre),
        )
    empty_control(
        "4 prosperity shards + 1 copper ingot -> nothing (not iron)",
        [("mysticalagriculture:prosperity_shard", 4), ("minecraft:copper_ingot", 1)],
        [
            ("mysticalagriculture:prosperity_shard", p_ring),
            ("minecraft:copper_ingot", ["104"]),
        ],
    )
    empty_control(
        "1 prosperity shard + 1 iron ingot -> nothing (needs four shards)",
        [("mysticalagriculture:prosperity_shard", 1), ("minecraft:iron_ingot", 1)],
        [
            ("mysticalagriculture:prosperity_shard", ["101"]),
            ("minecraft:iron_ingot", ["104"]),
        ],
    )
    for label, member, block in (
        ("prosperity shard", "mysticalagriculture:prosperity_shard", "prosperity_block"),
        ("prosperity ingot", "mysticalagriculture:prosperity_ingot",
         "prosperity_ingot_block"),
        ("prosperity gemstone", "mysticalagriculture:prosperity_gemstone",
         "prosperity_gemstone_block"),
    ):
        pattern_case(
            f"9 {label} -> {block}",
            ["###", "###", "###"],
            {"#": member},
            f"mysticalagriculture:{block}",
        )
        check(
            f"{block} -> 9 {label} (uncraft)",
            [(f"mysticalagriculture:{block}", 1)],
            [(f"mysticalagriculture:{block}", ["100"])],
            member,
            9,
            take=True,
            consumed=(f"mysticalagriculture:{block}",),
        )
    pattern_case(
        "9 prosperity nugget -> prosperity_ingot (recraft)",
        ["###", "###", "###"],
        {"#": "mysticalagriculture:prosperity_nugget"},
        "mysticalagriculture:prosperity_ingot",
    )
    check(
        "prosperity_ingot -> 9 prosperity nugget (uncraft)",
        [("mysticalagriculture:prosperity_ingot", 1)],
        [("mysticalagriculture:prosperity_ingot", ["100"])],
        "mysticalagriculture:prosperity_nugget",
        9,
        take=True,
        consumed=("mysticalagriculture:prosperity_ingot",),
    )

    # The inferium material chain (slice 44): the jar's recipe/inferium_*.json
    # files. The 3x3 storage crafts and their uncrafts for essence, ingot and
    # gemstone, the gemstone craft (prosperity gemstone + two essence), the
    # nugget recraft/uncraft, and an eight-essence control staying empty.
    pattern_case(
        "9 inferium essence -> inferium_block",
        ["###", "###", "###"],
        {"#": "mysticalagriculture:inferium_essence"},
        "mysticalagriculture:inferium_block",
    )
    check(
        "inferium_block -> 9 inferium essence (uncraft)",
        [("mysticalagriculture:inferium_block", 1)],
        [("mysticalagriculture:inferium_block", ["100"])],
        "mysticalagriculture:inferium_essence",
        9,
        take=True,
        consumed=("mysticalagriculture:inferium_block",),
    )
    pattern_case(
        "8 inferium essence -> nothing (needs nine)",
        ["###", "# #", "###"],
        {"#": "mysticalagriculture:inferium_essence"},
    )
    check(
        "1 prosperity gemstone + 2 inferium essence -> inferium_gemstone",
        [("mysticalagriculture:prosperity_gemstone", 1),
         ("mysticalagriculture:inferium_essence", 2)],
        [
            ("mysticalagriculture:prosperity_gemstone", ["100"]),
            ("mysticalagriculture:inferium_essence", ["101", "102"]),
        ],
        "mysticalagriculture:inferium_gemstone",
        1,
        take=True,
        consumed=("mysticalagriculture:prosperity_gemstone",
                  "mysticalagriculture:inferium_essence"),
    )
    empty_control(
        "1 prosperity gemstone + 1 inferium essence -> nothing (needs two)",
        [("mysticalagriculture:prosperity_gemstone", 1),
         ("mysticalagriculture:inferium_essence", 1)],
        [
            ("mysticalagriculture:prosperity_gemstone", ["100"]),
            ("mysticalagriculture:inferium_essence", ["101"]),
        ],
    )
    for label, member, block in (
        ("inferium ingot", "mysticalagriculture:inferium_ingot",
         "inferium_ingot_block"),
        ("inferium gemstone", "mysticalagriculture:inferium_gemstone",
         "inferium_gemstone_block"),
    ):
        pattern_case(
            f"9 {label} -> {block}",
            ["###", "###", "###"],
            {"#": member},
            f"mysticalagriculture:{block}",
        )
        check(
            f"{block} -> 9 {label} (uncraft)",
            [(f"mysticalagriculture:{block}", 1)],
            [(f"mysticalagriculture:{block}", ["100"])],
            member,
            9,
            take=True,
            consumed=(f"mysticalagriculture:{block}",),
        )
    pattern_case(
        "9 inferium nugget -> inferium_ingot (recraft)",
        ["###", "###", "###"],
        {"#": "mysticalagriculture:inferium_nugget"},
        "mysticalagriculture:inferium_ingot",
    )
    check(
        "inferium_ingot -> 9 inferium nugget (uncraft)",
        [("mysticalagriculture:inferium_ingot", 1)],
        [("mysticalagriculture:inferium_ingot", ["100"])],
        "mysticalagriculture:inferium_nugget",
        9,
        take=True,
        consumed=("mysticalagriculture:inferium_ingot",),
    )

    # The growth accelerator (slice 45): ModBlocks.java:76 registers it and the
    # jar's recipe/inferium_growth_accelerator.json is ESE/SDS/ESE (E inferium
    # essence, S c:stones, D inferium gemstone) -> 3. 26.3 ships no c tags, so
    # the package declares c:stones itself (stone among its members).
    pattern_case(
        "inferium growth accelerator: 4 essence + 4 stone + 1 gemstone -> 3",
        ["ESE", "SDS", "ESE"],
        {"E": "mysticalagriculture:inferium_essence",
         "S": "minecraft:stone",
         "D": "mysticalagriculture:inferium_gemstone"},
        "mysticalagriculture:inferium_growth_accelerator",
        3,
    )
    pattern_case(
        "inferium growth accelerator: a wrong centre -> nothing",
        ["ESE", "SDS", "ESE"],
        {"E": "mysticalagriculture:inferium_essence",
         "S": "minecraft:stone",
         "D": "mysticalagriculture:inferium_block"},
    )

    # The prudentium growth accelerator (slice 46): ModBlocks.java:77
    # `new GrowthAcceleratorBlock(18, …)`; the jar's
    # recipe/prudentium_growth_accelerator.json is ESE/SDS/ESE (E prudentium
    # essence, S c:stones, D prudentium gemstone) -> 3.
    pattern_case(
        "prudentium growth accelerator: 4 essence + 4 stone + 1 gemstone -> 3",
        ["ESE", "SDS", "ESE"],
        {"E": "mysticalagriculture:prudentium_essence",
         "S": "minecraft:stone",
         "D": "mysticalagriculture:prudentium_gemstone"},
        "mysticalagriculture:prudentium_growth_accelerator",
        3,
    )
    pattern_case(
        "prudentium growth accelerator: a wrong centre -> nothing",
        ["ESE", "SDS", "ESE"],
        {"E": "mysticalagriculture:prudentium_essence",
         "S": "minecraft:stone",
         "D": "mysticalagriculture:inferium_gemstone"},
    )
    # The gemstone the accelerator's recipe takes: the jar's
    # recipe/prudentium_gemstone.json is shapeless
    # (prosperity gemstone + 2 prudentium essence).
    check(
        "1 prosperity gemstone + 2 prudentium essence -> prudentium_gemstone",
        [("mysticalagriculture:prosperity_gemstone", 1),
         ("mysticalagriculture:prudentium_essence", 2)],
        [("mysticalagriculture:prosperity_gemstone", ["100"]),
         ("mysticalagriculture:prudentium_essence", ["101", "102"])],
        "mysticalagriculture:prudentium_gemstone",
        1,
        take=True,
        consumed=("mysticalagriculture:prosperity_gemstone",
                  "mysticalagriculture:prudentium_essence"),
    )

    # The tertium growth accelerator (slice 47): ModBlocks.java:78
    # `new GrowthAcceleratorBlock(27, …)`; the jar's
    # recipe/tertium_growth_accelerator.json is ESE/SDS/ESE (E tertium essence,
    # S c:stones, D tertium gemstone) -> 3.
    pattern_case(
        "tertium growth accelerator: 4 essence + 4 stone + 1 gemstone -> 3",
        ["ESE", "SDS", "ESE"],
        {"E": "mysticalagriculture:tertium_essence",
         "S": "minecraft:stone",
         "D": "mysticalagriculture:tertium_gemstone"},
        "mysticalagriculture:tertium_growth_accelerator",
        3,
    )
    pattern_case(
        "tertium growth accelerator: a wrong centre -> nothing",
        ["ESE", "SDS", "ESE"],
        {"E": "mysticalagriculture:tertium_essence",
         "S": "minecraft:stone",
         "D": "mysticalagriculture:inferium_gemstone"},
    )
    # The gemstone the accelerator's recipe takes: the jar's
    # recipe/tertium_gemstone.json is shapeless
    # (prosperity gemstone + 2 tertium essence).
    check(
        "1 prosperity gemstone + 2 tertium essence -> tertium_gemstone",
        [("mysticalagriculture:prosperity_gemstone", 1),
         ("mysticalagriculture:tertium_essence", 2)],
        [("mysticalagriculture:prosperity_gemstone", ["100"]),
         ("mysticalagriculture:tertium_essence", ["101", "102"])],
        "mysticalagriculture:tertium_gemstone",
        1,
        take=True,
        consumed=("mysticalagriculture:prosperity_gemstone",
                  "mysticalagriculture:tertium_essence"),
    )

    # The supremium growth accelerator (slice 49): ModBlocks.java:80
    # `new GrowthAcceleratorBlock(45, …)`; the jar's
    # recipe/supremium_growth_accelerator.json is ESE/SDS/ESE (E supremium essence,
    # S c:stones, D supremium gemstone) -> 3.
    pattern_case(
        "supremium growth accelerator: 4 essence + 4 stone + 1 gemstone -> 3",
        ["ESE", "SDS", "ESE"],
        {"E": "mysticalagriculture:supremium_essence",
         "S": "minecraft:stone",
         "D": "mysticalagriculture:supremium_gemstone"},
        "mysticalagriculture:supremium_growth_accelerator",
        3,
    )
    pattern_case(
        "supremium growth accelerator: a wrong centre -> nothing",
        ["ESE", "SDS", "ESE"],
        {"E": "mysticalagriculture:supremium_essence",
         "S": "minecraft:stone",
         "D": "mysticalagriculture:inferium_gemstone"},
    )
    # The gemstone the accelerator's recipe takes: the jar's
    # recipe/supremium_gemstone.json is shapeless
    # (prosperity gemstone + 2 supremium essence).
    check(
        "1 prosperity gemstone + 2 supremium essence -> supremium_gemstone",
        [("mysticalagriculture:prosperity_gemstone", 1),
         ("mysticalagriculture:supremium_essence", 2)],
        [("mysticalagriculture:prosperity_gemstone", ["100"]),
         ("mysticalagriculture:supremium_essence", ["101", "102"])],
        "mysticalagriculture:supremium_gemstone",
        1,
        take=True,
        consumed=("mysticalagriculture:prosperity_gemstone",
                  "mysticalagriculture:supremium_essence"),
    )

    # The imperium growth accelerator (slice 48): ModBlocks.java:79
    # `new GrowthAcceleratorBlock(36, …)`; the jar's
    # recipe/imperium_growth_accelerator.json is ESE/SDS/ESE (E imperium essence,
    # S c:stones, D imperium gemstone) -> 3.
    pattern_case(
        "imperium growth accelerator: 4 essence + 4 stone + 1 gemstone -> 3",
        ["ESE", "SDS", "ESE"],
        {"E": "mysticalagriculture:imperium_essence",
         "S": "minecraft:stone",
         "D": "mysticalagriculture:imperium_gemstone"},
        "mysticalagriculture:imperium_growth_accelerator",
        3,
    )
    pattern_case(
        "imperium growth accelerator: a wrong centre -> nothing",
        ["ESE", "SDS", "ESE"],
        {"E": "mysticalagriculture:imperium_essence",
         "S": "minecraft:stone",
         "D": "mysticalagriculture:inferium_gemstone"},
    )
    # The gemstone the accelerator's recipe takes: the jar's
    # recipe/imperium_gemstone.json is shapeless
    # (prosperity gemstone + 2 imperium essence).
    check(
        "1 prosperity gemstone + 2 imperium essence -> imperium_gemstone",
        [("mysticalagriculture:prosperity_gemstone", 1),
         ("mysticalagriculture:imperium_essence", 2)],
        [("mysticalagriculture:prosperity_gemstone", ["100"]),
         ("mysticalagriculture:imperium_essence", ["101", "102"])],
        "mysticalagriculture:imperium_gemstone",
        1,
        take=True,
        consumed=("mysticalagriculture:prosperity_gemstone",
                  "mysticalagriculture:imperium_essence"),
    )

    run("close")
    wait(3)
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}", file=sys.stderr)
        raise SystemExit(1)
    print("recipe PASS: inferium_seeds (shaped), stone_seeds (shaped), dirt_seeds (shaped), "
          "wood_seeds (shaped, material #minecraft:logs), "
          "ice_seeds (shaped, material minecraft:ice), "
          "deepslate_seeds (shaped, material minecraft:deepslate), "
          "coal_seeds (shaped, material minecraft:coal, tier-2 E prudentium_essence), "
          "amethyst_seeds (shaped, material minecraft:amethyst_shard, tier-2 E prudentium_essence), "
          "dirt essence -> 24 dirt, wood essence -> 16 of each of the eight logs, "
          "ice essence -> 24 ice / 20 packed ice, deepslate essence -> 24 cobbled deepslate, "
          "coal essence -> 12 coal, and the coal-centred stone/charcoal/deepslate conversions "
          "(20 stone / 12 charcoal / 20 deepslate), amethyst essence -> 20 amethyst shards, "
          "copper_seeds (shaped, material minecraft:copper_ingot, tier-3 E tertium_essence), "
          "copper essence -> 6 copper ingots, "
          "iron_seeds (shaped, material #c:ingots/iron, tier-3 E tertium_essence), "
          "iron essence -> 6 iron ingots, "
          "obsidian_seeds (shaped, material minecraft:obsidian, tier-3 E tertium_essence), "
          "obsidian essence -> 8 obsidian, "
          "nether_quartz_seeds (shaped, material #c:gems/quartz, tier-3 E tertium_essence), "
          "nether quartz essence -> 12 quartz, "
          "glowstone_seeds (shaped, material #c:dusts/glowstone, tier-3 E tertium_essence), "
          "glowstone essence -> 12 glowstone dust, "
          "redstone_seeds (shaped, material #c:dusts/redstone, tier-3 E tertium_essence), "
          "redstone essence -> 12 redstone, "
          "sculk_seeds (shaped, material minecraft:sculk, tier-3 E tertium_essence), "
          "sculk essence -> 16 sculk / 3 sculk catalyst / 2 sculk sensor / 2 sculk shrieker / 12 sculk vein, inferium_ingot, "
          "gold_seeds (shaped, material #c:ingots/gold, tier-4 E imperium_essence), gold essence -> 4 gold ingots, "
          "lapis_lazuli_seeds (shaped, material #c:gems/lapis, tier-4 E imperium_essence), lapis essence -> 12 lapis lazuli, "
          "diamond_seeds (shaped, material #c:gems/diamond, tier-5 E supremium_essence), diamond essence -> 1 diamond, "
          "emerald_seeds (shaped, material #c:gems/emerald, tier-5 E supremium_essence), emerald essence -> 1 emerald, "
          "netherite_seeds (shaped, material minecraft:netherite_ingot, tier-5 E supremium_essence), netherite essence -> 1 netherite ingot, "
          "prismarine_agglomeratio (2 crystals + 2 shards), "
          "prismarine_seeds (shaped, material mysticalagriculture:prismarine_agglomeratio, tier-3 E tertium_essence), "
          "prismarine essence -> 8 prismarine crystals / 8 prismarine shards, "
          "nature_agglomeratio (pumpkin + potato + cactus + sugar cane), "
          "nature_seeds (shaped, material mysticalagriculture:nature_agglomeratio, tier-2 E prudentium_essence), "
          "nature essence -> 8 apple / 12 bamboo / 8 beetroot / 16 cactus / 8 carrot / 8 cocoa beans / "
          "8 lily pad / 16 melon / 8 potato / 16 pumpkin / 16 sugar cane / 12 vine / 8 wheat / 1 poisonous potato, "
          "dye_agglomeratio (cyan + orange + pink + lime dyes through the c:dyes tags), "
          "dye_seeds (shaped, material mysticalagriculture:dye_agglomeratio, tier-2 E prudentium_essence), "
          "dye essence -> 6 of each of the sixteen dyes, "
          "nether_agglomeratio (netherrack + soul sand + nether bricks + nether wart), "
          "nether_seeds (shaped, material mysticalagriculture:nether_agglomeratio, tier-2 E prudentium_essence), "
          "nether essence -> 8 nether bricks / 24 netherrack / 8 nether wart, "
          "coral_agglomeratio (brain + tube + fire + horn coral blocks), "
          "coral_seeds (shaped, material mysticalagriculture:coral_agglomeratio, tier-2 E prudentium_essence), "
          "coral essence -> 8/12/6 of each of the five corals, their blocks and fans, "
          "honey_agglomeratio (honey bottle + honeycomb 2x2), "
          "honey_seeds (shaped, material mysticalagriculture:honey_agglomeratio, tier-2 E prudentium_essence), "
          "honey essence -> 6 honeycomb / 1 honey bottle, "
          "experience_capsule (soulium ingot + soul glass), "
          "experience_seeds (shaped, material the 1200-xp experience capsule, tier-4 E imperium_essence), "
          "experience essence -> 8 droplets, droplet + glass bottle -> experience bottle, "
          "end_agglomeratio (end stone + chorus fruit + purpur block 2x2), "
          "end_seeds (shaped, material mysticalagriculture:end_agglomeratio, tier-4 E imperium_essence), "
          "end essence -> 24 end stone, "
          "air_agglomeratio (glass bottle + gravel + dirt + clay ball 2x2), "
          "air_seeds (shaped, material mysticalagriculture:air_agglomeratio, elemental E inferium_essence), "
          "earth_agglomeratio (short grass + gravel + dirt + clay ball 2x2), "
          "earth_seeds (shaped, material mysticalagriculture:earth_agglomeratio, elemental E inferium_essence), "
          "water_agglomeratio (water bucket + gravel + dirt + clay ball 2x2), "
          "water_seeds (shaped, material mysticalagriculture:water_agglomeratio, elemental E inferium_essence), "
          "water essence -> 1 water bucket, "
          "soulium_seeds (shaped, material mysticalagriculture:soulium_dust, tier-4 E imperium_essence), "
          "soulium essence -> 4 soulium dust, "
          "prosperity shard ring -> ingot / gemstone / seed base, "
          "prosperity storage blocks and their uncrafts, prosperity nugget recraft/uncraft, "
          "inferium storage blocks and their uncrafts, inferium gemstone, "
          "inferium nugget recraft/uncraft, "
          "inferium_growth_accelerator (4 essence + 4 stone + 1 gemstone -> 3), "
          "prudentium gemstone (prosperity gemstone + 2 prudentium essence), "
          "prudentium_growth_accelerator (4 essence + 4 stone + 1 gemstone -> 3), "
          "tertium gemstone (prosperity gemstone + 2 tertium essence), "
          "tertium_growth_accelerator (4 essence + 4 stone + 1 gemstone -> 3), "
          "imperium gemstone (prosperity gemstone + 2 imperium essence), "
          "imperium_growth_accelerator (4 essence + 4 stone + 1 gemstone -> 3), "
          "supremium gemstone (prosperity gemstone + 2 supremium essence), "
          "supremium_growth_accelerator (4 essence + 4 stone + 1 gemstone -> 3), "
          "fire_agglomeratio (lava bucket + gravel + dirt + clay ball 2x2), "
          "fire_seeds (shaped, material mysticalagriculture:fire_agglomeratio, elemental E inferium_essence), "
          "fire essence -> lava bucket / sand / red sand / flint / tuff / soul sand, "
          "inferium_farmland, prudentium_farmland, tertium_farmland, "
          "imperium_farmland, supremium_farmland and prudentium/tertium/imperium/supremium essence "
          "uncrafts (shapeless); "
          "wrong-ingredient controls stay empty")


if __name__ == "__main__":
    main()
