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

    def check(label, items, placements, want_item, want_count, take=False, consumed=()):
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
                run("click-slot", "200")
                wait(5)
                run("click-slot", "9")
                wait(3)
                counts = run("inventory")["counts"]
                made = counts.get(want_item, 0)
                if made < want_count:
                    failures.append(
                        f"{label}: the crafted stack reached the inventory as {made}")
                # The parity rule asks that the ingredients were consumed, not just that
                # the product appeared: every one is given exactly its recipe amount.
                leftover = {item: counts.get(item, 0) for item in consumed if counts.get(item, 0)}
                if leftover:
                    failures.append(f"{label}: ingredients left over {leftover}")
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
          "inferium_farmland, prudentium_farmland, tertium_farmland, "
          "imperium_farmland, supremium_farmland and prudentium/tertium/imperium/supremium essence "
          "uncrafts (shapeless); "
          "wrong-ingredient controls stay empty")


if __name__ == "__main__":
    main()
