#!/usr/bin/env bash
# In-game check for Mystical Agriculture slice 1: the inferium crop/essence
# loop, Minecraft 26.3 on the SDK nightly 0b14f8a.
#
# The mod is one flat `.hmod` now (the 2026-11-18 SDK format), so the game the
# scenario runs on is a **launcher-built** binary that already carries it:
#   horizon-launcher native-build ports/mysticalagriculture --instance <i> --trust-native-code
# and this script is given that binary as GAME. There is no `--dev-mod` path for
# a native package and no `content/` folder any more: `assets/` and `data/` sit
# at the package root beside `src/`.
#
#   1. the package loads and the crop binds age 0..7;
#   2. inferium seeds plant an age-0 crop on farmland (the item's
#      `block`); a stick on farmland places nothing;
#   3. growth is the pin's random tick: with `random_tick_speed 0` the same
#      crops do not change, then with the speed up they advance stages;
#   4. bone meal is refused on our crop (age stays, one meal spent) while the
#      vanilla wheat control grows (the differential);
#   5. a survival break of an age-7 crop drops 1 essence + 1 seed, an age-0
#      crop drops a seed and no essence, and vanilla wheat drops its own items;
#   6. the shaped seeds recipe and the shapeless ingot recipe craft in a real
#      table, with wrong-ingredient controls staying empty;
#   7. unknown ids are refused.
#
# NEGATIVE=1 keeps the scenario but expects the age-0 crop to drop essence:
# the run MUST fail, proving the drop assertion is not vacuous.
# SELFTEST=1 flips the ripe-crop drop assertion (it must FAIL).
# STOCK=<unmodified horizon-client>: first run the same scenario checks against a
# game with no mod, where every id must be unknown — the counterfactual that
# proves the ids came from this package (optional; skipped when unset).
#
# TABLE=1 is the carried loot table's own leg, and it needs the code to be
# **absent** (the mod's `loot_drops` hook replaces the rolled table for this
# crop, so a native game can never exercise it). The pin refuses a native
# package as a content candidate — `horizon-mod-package/src/selection.rs`:
# "Native packages are not content candidates, even through a development path"
# — so this leg mounts a content-only *copy* of the package (the same
# `assets/`/`data/` bytes, `[native]` dropped) as `--dev-mod` on the unmodded
# game (`CONTROL_GAME`, from `hosted workflow env (gh-slice.sh)`). It then breaks a ripe and
# a young crop and asserts the table's own drops. `SOURCE=` names the package
# copied (default `$PORT/mysticalagriculture.hmod`); pointing it at the previous
# package is the counterfactual: the 1.21.1 table drops nothing, so the leg must
# FAIL.
set -Eeuo pipefail

SELFTEST=${SELFTEST:-0}
TABLE=${TABLE:-0}
DEV_MOD=${DEV_MOD:-}

# Resolve the port from this script's own location: the campaign tree
# (ports/mysticalagriculture) and a hosted checkout of the port's repo (the
# package root) both work, so the harness does not depend on the campaign's
# absolute path (run 50443462259 failed at the manifest check on a
# GitHub-hosted runner because it was hardcoded).
PORT=$(cd "$(dirname "$0")/.." && pwd)
CLONE=$(cd "$PORT/../.." && pwd)
SHARED=$CLONE/ports/_shared/bin/horizon-11cd443
CTL=${CTL:-$SHARED/horizon-ctl}
# A launcher-built game carrying the package; there is no dev-mod path for a native `.hmod`.
GAME=${GAME:-}
RES=${RES:-${HORIZON_RES:-/home/adlf/Desktop/horizon/.local/horizon-client/26.3}}
SOCK=${SOCK:-/tmp/opencode/mysticalagriculture-e2e.sock}
NEGATIVE=${NEGATIVE:-0}
MOD=mysticalagriculture
CROP=$MOD:inferium_crop
ESSENCE=$MOD:inferium_essence
SEEDS=$MOD:inferium_seeds
WORLD=MysticalAgricultureE2E

[ -n "$GAME" ] || {
    echo "GAME must be a launcher-built horizon-client carrying this mod:" >&2
    echo "  horizon-launcher native-build $PORT --instance <i> --trust-native-code" >&2
    exit 1
}
[ -x "$CTL" ] || { echo "missing horizon-ctl: $CTL" >&2; exit 1; }
[ -x "$GAME" ] || { echo "missing horizon-client: $GAME" >&2; exit 1; }
[ -d "$RES/assets" ] || { echo "missing prepared resources: $RES" >&2; exit 1; }
[ -f "$PORT/horizon-mod.toml" ] || { echo "missing manifest: $PORT/horizon-mod.toml" >&2; exit 1; }
[ -f "$PORT/$MOD.hmod" ] || { echo "missing package: $PORT/$MOD.hmod" >&2; exit 1; }

say() { echo "== $* =="; }
fail() { echo "FAIL: $*" >&2; exit 1; }

SCRATCH=$(mktemp -d "${E2E_TMP:-/tmp/opencode}"/mysticalagriculture-home.XXXXXX)
export HORIZON_HOME=$SCRATCH/game
export HORIZON_LAUNCHER_HOME=$SCRATCH/launcher
export XDG_DATA_HOME=$SCRATCH/data
export XDG_CONFIG_HOME=$SCRATCH/config
export HORIZON_NO_AUDIO=1
mkdir -p "$(dirname "$SOCK")"
rm -f "$SOCK"
cd "$SCRATCH"

ctl() { "$CTL" --socket "$SOCK" "$@"; }
end() { ctl command "execute in minecraft:the_end run $1"; }
# The End arena's stone floor at y=119 can lose blocks during a long run (a
# stray aim, a chunk reload): the player then falls below it and every aim
# misses (run 50210608793: ctl break out of reach from y=111, then the craft
# table unreachable from y=98). Re-assert the floor layer before the legs that
# depend on it; a no-op while it is intact.
floor() { end "fill 24 119 0 64 119 16 minecraft:stone" >/dev/null 2>&1 || true; }
block_state() { ctl block "$1" "$2" "$3" | jq -r '.state // "unknown"'; }
block_name() { ctl block "$1" "$2" "$3" | jq -r '.block // "unknown"'; }
prop() { echo "$1" | grep -o "$2=[A-Za-z0-9_]*" | head -1 | cut -d= -f2 || true; }
assert_prop() {
    local state=$1 key=$2 want=$3 got
    got=$(prop "$state" "$key")
    [ "$got" = "$want" ] || fail "$state: $key is '$got', expected '$want'"
}
settle() {
    local last=-1 cur pend i
    for i in $(seq 1 60); do
        cur=$(ctl state | jq -r '.chunks // 0')
        pend=$(ctl state | jq -r '.streaming.queued // 0')
        [ "$cur" = "$last" ] && [ "$pend" = 0 ] && return 0
        last=$cur
        ctl wait 10 >/dev/null
    done
}
readback() { # x y z expected-block-id
    local x=$1 y=$2 z=$3 want=$4 st i
    for i in 1 2 3 4 5 6 7 8; do
        st=$(block_state "$x" "$y" "$z")
        case "$st" in "$want"*) echo "$st"; return 0 ;; esac
        ctl wait 5 >/dev/null
    done
    echo "$st"
}
age_at() { prop "$(block_state "$1" "$2" "$3")" age; }

cleanup() {
    local status=$?
    ctl quit >/dev/null 2>&1 || true
    sleep 1
    if [ "${KEEP:-0}" = 1 ]; then
        echo "kept scratch: $SCRATCH" >&2
    else
        rm -rf "$SCRATCH" || true
    fi
    # Last line of every run: `check-e2e-logs.py` reads it as the verdict.
    echo "EXIT:$status"
}
trap cleanup EXIT

launch() { # launch [WORLD]
    local world=${1:-$WORLD}
    rm -f "$SOCK"
    # No `--dev-mod` for a native `.hmod`: it is compiled in by the launcher's native
    # build. The table leg sets DEV_MOD to a content-only copy.
    local args=(--game "$GAME" --world "$world" --seed 20261108 --creative --offscreen --wait
                --game-dir "$SCRATCH/game" --resources "$RES" --render-distance 4)
    [ -z "$DEV_MOD" ] || args+=(--dev-mod "$DEV_MOD")
    "$CTL" --socket "$SOCK" launch "${args[@]}"
    ctl wait-ready 180
    if ctl logs --lines 4000 2>/dev/null | grep -q "content mods not loaded"; then
        ctl logs --lines 4000 | grep "content mods not loaded" >&2
        fail "the package did not load"
    fi
    local pid cwd
    pid=$(ctl state | jq -r '.launch.pid // empty')
    cwd=$(readlink "/proc/$pid/cwd" 2>/dev/null || true)
    echo "the package is built into the game; pid $pid runs in ${cwd:-?}"
    ctl logs --lines 4000 2>/dev/null | grep -E "content from [0-9]+ mod" || true
}

arena() {
    say "The End arena: stone floor at 119, a 7x5 wet-farmland plot at 120, glowstone ceiling"
    end "forceload add 24 0 64 16"
    end "fill 24 119 0 64 119 16 minecraft:stone"
    end "fill 40 120 2 46 120 6 minecraft:farmland[moisture=7]"
    # A stone-ringed water source keeps every plot cell within farmland's 4-block
    # water scan, so a random tick never dries or reverts the farmland.
    end "setblock 43 120 4 minecraft:water"
    end "setblock 42 120 4 minecraft:stone"
    end "setblock 44 120 4 minecraft:stone"
    end "setblock 43 120 3 minecraft:stone"
    end "setblock 43 120 5 minecraft:stone"    # The End has no skylight; wheat needs light 9, so a glowstone ceiling three
    # blocks up supplies 12 at every crop cell.
    end "fill 38 124 0 48 124 8 minecraft:glowstone"
    end "tp @s 43.5 121 12.5"
    end "difficulty peaceful"
    end "gamerule spawn_mobs false"
    end "gamerule random_tick_speed 0"
    # The Ender Dragon hunts the arena (run 49945026655: "killed by Ender Dragon
    # using magic") and a death mid-leg poisons every later break. Resistance caps
    # at immunity and does not touch drops; the kill is best-effort (the dragon
    # may be unloaded).
    end "effect give @s minecraft:resistance 999999 255 true" >/dev/null 2>&1 || true
    end "kill @e[type=minecraft:ender_dragon]" >/dev/null 2>&1 || true
    for _ in $(seq 1 30); do
        [ "$(ctl state | jq -r '.dimension')" = minecraft:the_end ] && break
        ctl wait 10
    done
    [ "$(ctl state | jq -r '.dimension')" = minecraft:the_end ] \
        || fail "the player is in $(ctl state | jq -r '.dimension'), not The End"
    ctl wait-ready 180 >/dev/null
    ctl wait 20 >/dev/null
    settle
    echo "player in the_end at $(ctl state | jq -c '.player.position'), chunks settled"
}

# The plot refills (`fill 40 120 2 46 120 6 farmland`) overwrite the arena's
# stone-ringed water source, so the farmland was actually dry and a random tick
# could revert it to dirt and pop the crop standing on it (run 50427928638: the
# ripe deepslate crop vanished between its growth check and its break).
# Re-assert the water and its ring after every refill.
hydrate() {
    end "setblock 43 120 4 minecraft:water" >/dev/null 2>&1 || true
    end "setblock 42 120 4 minecraft:stone" >/dev/null 2>&1 || true
    end "setblock 44 120 4 minecraft:stone" >/dev/null 2>&1 || true
    end "setblock 43 120 3 minecraft:stone" >/dev/null 2>&1 || true
    end "setblock 43 120 5 minecraft:stone" >/dev/null 2>&1 || true
}

# STOCK=<unmodified horizon-client>: the counterfactual. The same checks against a game
# with no mod must find the ids unknown, so a passing default run proves the crop and its
# items came from this package and not from the engine.
stock_leg() {
    echo "== control: the same checks on a game with no mod =="
    local mod_game=$GAME
    GAME=$STOCK
    launch MysticalAgricultureControl
    arena
    ctl command "item replace entity @s hotbar.0 with $SEEDS 1" >/dev/null || true
    ctl wait 4 >/dev/null
    ctl inventory | jq -e --arg i "$SEEDS" '[.hotbar[], .main[] | select(.item == $i)] | length == 0' >/dev/null \
        || fail "the stock game has the seed item, so the ids came from somewhere else: $(ctl inventory | jq -c '{hotbar,main}')"
    ctl command "execute in minecraft:the_end run setblock 44 121 2 $CROP" >/dev/null || true
    ctl wait 4 >/dev/null
    local name
    name=$(block_name 44 121 2)
    [ "$name" = "minecraft:air" ] || fail "the stock game holds $name, so the crop block id was known"
    echo "  without the mod: no seed item, the crop block stayed $name"
    ctl quit >/dev/null 2>&1 || true
    sleep 2
    GAME=$mod_game
    rm -f "$SOCK"
}


# A content-only copy of a package: the same `assets/`/`data/` bytes with `[native]`
# removed from the manifest. The pin refuses a native package as a content candidate
# (`horizon-mod-package/src/selection.rs`: "Native packages are not content candidates,
# even through a development path"), so this copy is how the carried loot table is
# rolled with the mod's code absent. `tree` (the port) is compared file by file, so the
# leg's claim is about the delivered bytes and not about a hand-edited copy.
stage_content_only() { # source(.hmod|dir) dest [tree]
    local source=$1 dest=$2 tree=${3:-}
    rm -rf "$dest"
    mkdir -p "$dest"
    python3 - "$source" "$dest" "$tree" <<'PY' || fail "cannot stage a content-only copy of $source"
import hashlib, sys, zipfile
from pathlib import Path

source, dest, tree = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
if source.is_dir():
    def read(name: str) -> bytes:
        return (source / name).read_bytes()
    names = sorted(p.relative_to(source).as_posix() for p in source.rglob("*")
                   if p.is_file()
                   and p.relative_to(source).as_posix().split("/")[0] in ("assets", "data"))
else:
    archive = zipfile.ZipFile(source)
    names = sorted(n for n in archive.namelist()
                   if not n.endswith("/") and n.split("/")[0] in ("assets", "data"))

    def read(name: str) -> bytes:
        return archive.read(name)

text = read("horizon-mod.toml").decode()
head, sep, _native = text.partition("\n[native]")
if not sep:
    raise SystemExit(f"{source}: no [native] block to drop")
(dest / "horizon-mod.toml").write_text(head.rstrip("\n") + "\n")
digest = hashlib.sha256()
tree_digest = hashlib.sha256()
for name in names:
    data = read(name)
    (dest / name).parent.mkdir(parents=True, exist_ok=True)
    (dest / name).write_bytes(data)
    digest.update(name.encode() + b"\0" + hashlib.sha256(data).digest())
    if tree:
        tree_file = Path(tree) / name
        if not tree_file.is_file() or tree_file.read_bytes() != data:
            raise SystemExit(f"{name}: the package's bytes differ from {tree_file}")
        tree_digest.update(name.encode() + b"\0" + hashlib.sha256(data).digest())
print(f"content-only copy of {source}: {len(names)} file(s), data sha256 {digest.hexdigest()}")
if tree:
    print(f"  the tree's data/ is the same {len(names)} file(s): sha256 {tree_digest.hexdigest()}")
PY
}

# TABLE=1: break a ripe and a young crop on the unmodded game with the package's data
# mounted as content, and assert the table's own drops. The mod's `loot_drops` hook is
# absent here (no code), which is the only way the rolled table is reachable.
break_crop() { # x z — clears the hand, holds the hoe, stands on the crop and mines it
    # A hosted break can miss once (runs 49900205193 young wood, 49913258670 stone):
    # re-give, re-aim and retry up to five times, keeping the failing reply
    # visible instead of discarding it, and respawn a dead player first.
    local x=$1 z=$2 out t px pz
    floor
    for t in 1 2 3 4 5; do
        # Vary the standing cell after a miss: a systematic dead angle from one
        # spot should not fail the leg when an adjacent cell reaches the block.
        case $t in
            1|2) px=$x.5;        pz=$z.5 ;;
            3)   px=$x.5;        pz=$((z + 1)).5 ;;
            4)   px=$((x + 1)).5; pz=$z.5 ;;
            5)   px=$((x - 1)).5; pz=$z.5 ;;
        esac
        ctl command "clear @s" >/dev/null
        ctl give minecraft:iron_hoe 1 >/dev/null || fail "give hoe"
        ctl wait 3 >/dev/null
        ctl select minecraft:iron_hoe >/dev/null
        ctl tp "$px" 121 "$pz" >/dev/null
        ctl wait 4 >/dev/null
        if out=$(ctl break "$x" 121 "$z"); then
            # A break can answer ok yet leave the block (run 49943639671: the
            # young inferium crop stayed, drops {}): accept only a removed block.
            after=$(block_name "$x" 121 "$z")
            if [ "$after" = minecraft:air ]; then printf '%s\n' "$out"; return 0; fi
            echo "  ctl break $x 121 $z left the block (try $t): $after; reply: $out" >&2
        else
            echo "  ctl break $x 121 $z failed (try $t): $out" >&2
        fi
        echo "  player: $(ctl state | jq -c '.player')" >&2
        # jq -e: health is a float (0.0), so a string compare against 0 misses.
        if ! ctl state 2>/dev/null | jq -e '.player.health > 0' >/dev/null 2>&1; then
            echo "  player dead; respawning" >&2
            echo "  recent events: $(ctl events --limit 6 2>/dev/null | tail -c 600)" >&2
            ctl respawn >/dev/null 2>&1 || true
            ctl wait 3 >/dev/null
            # Respawn lands at the world spawn (the Overworld): go back to the End arena.
            ctl command "gamemode survival @s" >/dev/null 2>&1 || true
            ctl command "execute in minecraft:the_end run tp @s 43.5 121 12.5" >/dev/null 2>&1 || true
            ctl wait 5 >/dev/null
            echo "  after respawn: $(ctl state | jq -c '{dim:.dimension,pos:.player.position,hp:.player.health}')" >&2
        fi
        ctl wait 10 >/dev/null
    done
    return 1
}

# The plain-break farmland loops re-place a block and break it 20 times; under
# hosted load one `ctl break` can miss (runs 49647088544 imperium 1,
# 49875777558 supremium 12). Re-place, re-aim and retry up to five times,
# keeping the failing reply visible instead of discarding it. The teleport
# comes BEFORE the block is re-placed and one block above it: the old
# place-then-fall order left the player inside the cell the next setblock
# filled, and they suffocated (run 49878797385 answered "the player is dead").
break_farmland() { # x y z block-id
    local x=$1 y=$2 z=$3 block=$4 out t
    # The arena floor at y=119 can lose a block during a long run (run
    # 50425660221: the player fell under it and every break from y=111
    # answered "out of reach"). Re-assert it before the leg and again after a
    # failed break, together with a teleport back over it, so a fallen player
    # recovers instead of failing the whole run.
    floor
    for t in 1 2 3 4 5; do
        ctl tp "$x.5" "$((y + 2))" "$z.5" >/dev/null
        ctl wait 2 >/dev/null
        if ! ctl setblock "$x" "$y" "$z" "$block[moisture=7]" >/dev/null; then
            echo "  setblock $block at $x $y $z failed (try $t)" >&2
            ctl wait 10 >/dev/null
            continue
        fi
        ctl wait 2 >/dev/null
        if out=$(ctl break "$x" "$y" "$z"); then
            after=$(block_name "$x" "$y" "$z")
            if [ "$after" = minecraft:air ]; then printf '%s\n' "$out"; return 0; fi
            echo "  ctl break $x $y $z left the block (try $t): $after; reply: $out" >&2
        else
            echo "  ctl break $x $y $z failed (try $t): $out" >&2
        fi
        echo "  player: $(ctl state | jq -c '.player')" >&2
        # jq -e: health is a float (0.0), so a string compare against 0 misses.
        if ! ctl state 2>/dev/null | jq -e '.player.health > 0' >/dev/null 2>&1; then
            echo "  player dead; respawning" >&2
            echo "  recent events: $(ctl events --limit 6 2>/dev/null | tail -c 600)" >&2
            ctl respawn >/dev/null 2>&1 || true
            ctl wait 3 >/dev/null
            # Respawn lands at the world spawn (the Overworld): go back to the End arena.
            ctl command "gamemode survival @s" >/dev/null 2>&1 || true
            ctl command "execute in minecraft:the_end run tp @s 43.5 121 12.5" >/dev/null 2>&1 || true
            ctl wait 5 >/dev/null
            echo "  after respawn: $(ctl state | jq -c '{dim:.dimension,pos:.player.position,hp:.player.health}')" >&2
        else
            # Alive but out of reach: the floor under the target may be gone
            # and the player below it. Restore the floor, then stand back on
            # the arena anchor (the next try teleports to the target again).
            floor
            ctl command "execute in minecraft:the_end run tp @s 43.5 121 12.5" >/dev/null 2>&1 || true
            ctl wait 3 >/dev/null
        fi
        ctl wait 10 >/dev/null
    done
    return 1
}

# A plain-break farmland loop calls this: one `ctl break` can answer ok, remove
# the block and still drop nothing (run 50473977078: "plain tertium break 25
# dropped 0 dirt"). Re-place and re-break up to five times; the plain table
# always drops one dirt, so an empty reply is a flake, never a verdict.
break_plain_farmland() { # x y z block-id
    local x=$1 y=$2 z=$3 block=$4 out t
    for t in 1 2 3 4 5; do
        out=$(break_farmland "$x" "$y" "$z" "$block") || continue
        if [ "$(echo "$out" | jq -r '.drops["minecraft:dirt"] // 0')" -ge 1 ]; then
            printf '%s\n' "$out"
            return 0
        fi
        echo "  plain break at $x $y $z dropped no dirt (try $t): $out" >&2
    done
    return 1
}

table_leg() {
    local ripe ripe_seeds young young_seeds wheat_item broken
    say "launch (unmodded game, the package's data as --dev-mod: the table is what rolls)"
    launch MysticalAgricultureTable
    arena
    ctl command "gamemode survival @s" >/dev/null
    ctl setblock 42 121 3 "$CROP[age=7]" >/dev/null || fail "setblock ripe crop"
    ctl setblock 44 121 5 "$CROP[age=0]" >/dev/null || fail "setblock young crop"
    ctl wait 6
    [ "$(block_name 42 121 3)" = "$CROP" ] || fail "the table leg's ripe crop did not place"
    [ "$(block_name 44 121 5)" = "$CROP" ] || fail "the table leg's young crop did not place"
    broken=$(break_crop 42 3) || fail "cannot break the ripe crop"
    echo "$broken" | jq -c '{scenario:"table age=7",block,block_before,drops}'
    ripe=$(echo "$broken" | jq -r --arg i "$ESSENCE" '.drops[$i] // 0')
    ripe_seeds=$(echo "$broken" | jq -r --arg i "$SEEDS" '.drops[$i] // 0')
    if [ "$SELFTEST" = 1 ]; then
        echo "(selftest, must fail) (selftest: must fail) asserting the table's age-7 crop dropped no essence"
        [ "$ripe" = 0 ] || fail "the table's age-7 crop dropped $ripe essence (selftest expects 0)"
    else
        [ "$ripe" -ge 1 ] || fail "the table's age-7 crop dropped $ripe essence"
    fi
    [ "$ripe_seeds" -ge 1 ] || fail "the table's age-7 crop dropped $ripe_seeds seeds"
    broken=$(break_crop 44 5) || fail "cannot break the young crop"
    echo "$broken" | jq -c '{scenario:"table age=0",block,block_before,drops}'
    young=$(echo "$broken" | jq -r --arg i "$ESSENCE" '.drops[$i] // 0')
    young_seeds=$(echo "$broken" | jq -r --arg i "$SEEDS" '.drops[$i] // 0')
    [ "$young" = 0 ] || fail "the table's age-0 crop dropped $young essence, expected 0"
    [ "$young_seeds" -ge 1 ] || fail "the table's age-0 crop dropped $young_seeds seeds"
    # The differential: vanilla wheat's own table rolls 1 item beside ours.
    ctl setblock 45 121 5 "minecraft:wheat[age=7]" >/dev/null || fail "setblock wheat control"
    ctl wait 6
    broken=$(break_crop 45 5) || fail "cannot break the wheat control"
    echo "$broken" | jq -c '{scenario:"table wheat age=7",block,block_before,drops}'
    wheat_item=$(echo "$broken" | jq -r '.drops["minecraft:wheat"] // 0')
    [ "$wheat_item" -ge 1 ] || fail "the vanilla wheat control dropped $wheat_item wheat"
    ctl command "gamemode creative @s" >/dev/null
    echo "PASS: the carried table rolled by itself — age 7 -> $ripe essence + $ripe_seeds seeds, age 0 -> $young essence + $young_seeds seeds, and vanilla wheat beside it dropped $wheat_item wheat"
}


if [ "$TABLE" = 1 ]; then
    [ -n "${CONTROL_GAME:-}" ] \
        || fail "TABLE=1 needs CONTROL_GAME: an unmodded Nightly (hosted workflow env (gh-slice.sh) prints it)"
    [ -x "$CONTROL_GAME" ] || fail "CONTROL_GAME is not executable: $CONTROL_GAME"
    GAME=$CONTROL_GAME
    SOURCE=${SOURCE:-$PORT/$MOD.hmod}
    [ -f "$SOURCE" ] || fail "no package at $SOURCE"
    sha256sum "$SOURCE"
    if [ "$SOURCE" = "$PORT/$MOD.hmod" ]; then
        stage_content_only "$SOURCE" "$SCRATCH/content" "$PORT"
    else
        echo "(counterfactual: not the delivered package, so its bytes are not compared to the tree)"
        stage_content_only "$SOURCE" "$SCRATCH/content"
    fi
    DEV_MOD=$SCRATCH/content
    table_leg
    exit 0
fi

# --------------------------------------------------------------- launch
say "launch (offscreen renderer, The End, a launcher-built game carrying the package)"
if [ -n "${STOCK:-}" ]; then stock_leg; fi
launch
arena

# --------------------------------------------------------------- registry
say "the inferium crop binds every age 0..7"
# A second wet-farmland band for the age read-back (random ticks are off, so it
# only has to be support).
end "fill 28 120 8 35 120 8 minecraft:farmland[moisture=7]"
for age in 0 1 2 3 4 5 6 7; do
    x=$((28 + age))
    ctl setblock "$x" 121 8 "$CROP[age=$age]" >/dev/null || fail "setblock age $age"
done
ctl wait 5
for age in 0 1 2 3 4 5 6 7; do
    x=$((28 + age))
    assert_prop "$(readback "$x" 121 8 "$CROP")" age "$age"
done
echo "crop PASS: ages 0..7 read back"

# --------------------------------------------------------------- planting
say "inferium seeds plant an age-0 crop on farmland; a stick places nothing"
plant() { # x z item expected-block
    floor
    ctl command "clear @s" >/dev/null
    ctl give "$3" 4 >/dev/null || fail "cannot give $3"
    ctl wait 3 >/dev/null
    ctl select "$3" >/dev/null || fail "cannot select $3"
    # Hosted flake (run 50203907990: the amethyst crop vanished at poll 13 and
    # the replant's interact answered non-zero): retry the click, re-placing
    # the farmland it clicks in case a random tick dried it to dirt, and accept
    # only a read-back that matches the expected block (a click can answer ok
    # yet place nothing; the stick control expects air, so it still clicks once).
    local attempt st clicked=0
    for attempt in 1 2 3 4 5; do
        ctl tp "$1.5" 121 "$2.5" >/dev/null
        ctl wait 4 >/dev/null
        ctl look 0 60 >/dev/null
        ctl wait 4 >/dev/null
        if ctl interact "$1" 120 "$2" up >/dev/null; then
            ctl wait 5 >/dev/null
            st=$(readback "$1" 121 "$2" "$4")
            case "$st" in "$4"*) echo "$st"; return 0 ;; esac
            echo "  plant: interact $3 on $1,$2 placed nothing (try $attempt): $st" >&2
        else
            echo "  plant: interact $3 on $1,$2 failed (try $attempt); block below: $(block_name "$1" 120 "$2")" >&2
        fi
        end "setblock $1 120 $2 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
        ctl wait 10 >/dev/null
    done
    fail "cannot click farmland with $3 (last block: ${st:-unknown})"
}
planted=$(plant 40 2 "$SEEDS" "$CROP")
echo "$SEEDS on farmland -> $planted"
case "$planted" in "$CROP"*) ;; *) fail "the seed did not place its crop: $planted" ;; esac
assert_prop "$planted" age 0
planted_stick=$(plant 41 2 minecraft:stick minecraft:air)
[ "$(block_name 41 121 2)" = minecraft:air ] || fail "a stick placed $(block_name 41 121 2)"
echo "seed planting PASS: inferium_crop[age=0] placed; a stick places nothing"

# ---------------------------------------------------------------- growth
say "growth is the random tick: speed 0 keeps the stages, then the crops advance"
ctl setblock 42 121 2 "$CROP[age=3]" >/dev/null || fail "setblock growth crop"
ctl wait 5
a0=$(age_at 40 121 2)
b0=$(age_at 42 121 2)
[ "$a0" = 0 ] && [ "$b0" = 3 ] || fail "growth crops start at $a0/$b0, expected 0/3"
for _ in $(seq 1 10); do ctl wait 20 >/dev/null; done
ctl wait 100 >/dev/null
a1=$(age_at 40 121 2)
b1=$(age_at 42 121 2)
[ "$a1" = 0 ] && [ "$b1" = 3 ] \
    || fail "with random_tick_speed 0 the crops changed: $a0->$a1, $b0->$b1"
echo "control PASS: random_tick_speed 0 keeps ages $a0 and $b0 for 300 ticks"
end "gamerule random_tick_speed 400"
grown=0
for i in $(seq 1 60); do
    ctl wait 20 >/dev/null
    # keep the plot wet even if the engine's drying differs from vanilla's
    end "fill 40 120 2 46 120 6 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    hydrate
    a2=$(age_at 40 121 2)
    b2=$(age_at 42 121 2)
    if [ -n "$a2" ] && [ -n "$b2" ] && [ "$a2" -gt "$a0" ] && [ "$b2" -gt "$b0" ]; then
        grown=$i; break
    fi
done
a2=$(age_at 40 121 2)
b2=$(age_at 42 121 2)
[ "$grown" -gt 0 ] || fail "the crops did not advance under random ticks ($a0->$a2, $b0->$b2)"
echo "growth PASS after $((grown * 20)) ticks: age 0->$a2 and age 3->$b2"
# Let the planted crop reach 7 so the harvest phase reads a real growth result.
for _ in $(seq 1 40); do
    a3=$(age_at 40 121 2)
    [ "$a3" = 7 ] && break
    ctl wait 20 >/dev/null
    end "fill 40 120 2 46 120 6 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    hydrate
done
a3=$(age_at 40 121 2)
echo "the planted crop reached age $a3 of 7 under random ticks"
end "gamerule random_tick_speed 0"

# --------------------------------------------------------------- bone meal
say "bone meal is refused on our crop; the vanilla wheat control grows"
ctl command "gamemode survival @s" >/dev/null
ctl setblock 40 121 3 "$CROP[age=0]" >/dev/null || fail "setblock meal crop"
ctl setblock 41 121 3 "minecraft:wheat[age=0]" >/dev/null || fail "setblock wheat control"
ctl wait 5
[ "$(block_name 40 121 3)" = "$CROP" ] || fail "the meal crop did not place"
[ "$(block_name 41 121 3)" = "minecraft:wheat" ] || fail "the wheat control did not place"
ctl command "clear @s" >/dev/null
ctl give minecraft:bone_meal 8 >/dev/null || fail "give bone meal"
ctl wait 3
ctl select minecraft:bone_meal >/dev/null || fail "select bone meal"
# A right-click at the crosshair (look-at the low part of the crop, then
# use-item) is how the probe applied the meal reliably to a short crop.
meal() { # x z
    ctl tp "$1.5" 121 "$2.5" >/dev/null
    ctl wait 4
    ctl look-at "$1.5" 121.1 "$2.5" >/dev/null
    ctl wait 3
    ctl use-item >/dev/null || fail "use-item on $1,$2 failed"
    ctl wait 10
}
before=$(ctl state | jq -r '.held.count // 0')
meal 40 3
after=$(ctl state | jq -r '.held.count // 0')
ours=$(age_at 40 121 3)
[ "$ours" = 0 ] || fail "bone meal grew our crop to age $ours"
[ "$after" -lt "$before" ] || fail "bone meal was not spent on our crop ($before -> $after)"
echo "our crop PASS: age 0 after bone meal, meal $before -> $after"
# The control: vanilla wheat on the same plot must grow, so the refusal is ours.
meal 41 3
wheat=$(age_at 41 121 3)
[ -n "$wheat" ] && [ "$wheat" -gt 0 ] || fail "the vanilla wheat control did not grow (age $wheat)"
echo "wheat control PASS: bone meal grew vanilla wheat to age $wheat"

# ---------------------------------------------------------- nature crop (slice 29)
# The tier-2 nature crop, same generic MysticalCropBlock formula (the gate read
# the jar): its material is the mod's own ITEM
# mysticalagriculture:nature_agglomeratio (ModCrops.java:35 - itself crafted
# from vanilla pumpkin, potato, cactus and sugar cane), its tier is TWO (so its
# seed recipe's essence is prudentium, CropComponentIngredient:70), and its
# harvest item is nature_essence, never an agglomeratio. Placed before the
# prismarine phase so SELFTEST=1 fails here first, naming the nature drops.
# x=42 z=7 (ripe) and x=43 z=7 (young) are outside the arena's 7x5 plot but
# within farmland's 4-block water scan from 43,120,4 and unused by every other
# phase.
say "nature crop: nature_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
NATURE_CROP=$MOD:nature_crop
NATURE_ESSENCE=$MOD:nature_essence
NATURE_SEEDS=$MOD:nature_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 42 120 7 minecraft:farmland[moisture=7]"
ctl wait 4
planted_na=$(plant 42 7 "$NATURE_SEEDS" "$NATURE_CROP")
echo "nature_seeds on farmland -> $planted_na"
case "$planted_na" in "$NATURE_CROP"*) ;; *) fail "nature_seeds did not place its crop: $planted_na" ;; esac
assert_prop "$planted_na" age 0
end "gamerule random_tick_speed 400"
nagrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 42 120 7 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    na_age=$(age_at 42 121 7)
    if [ "$na_age" = 7 ]; then nagrown=$i; break; fi
    # Same replant-on-loss guard as the other crops (run 49658813950).
    if [ -z "$na_age" ] && [ "$(block_name 42 121 7)" != "$NATURE_CROP" ]; then
        echo "nature crop missing at poll $i (block $(block_name 42 121 7)); replanting"
        end "setblock 42 120 7 minecraft:farmland[moisture=7]" >/dev/null
        planted_na=$(plant 42 7 "$NATURE_SEEDS" "$NATURE_CROP")
        case "$planted_na" in "$NATURE_CROP"*) ;; *) fail "nature_seeds did not replant its crop: $planted_na" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$nagrown" -gt 0 ] || fail "the nature crop did not reach age 7 under random ticks (age $na_age, block $(block_state 42 121 7))"
echo "nature growth PASS after $((nagrown * 20)) ticks: age 0->7"
# The visual check, inside this same leg: frame the grown crop, capture one
# screenshot; the hosted e2e-shots artifact exports it and it is read-open
# locally afterwards (verdict + sha256 recorded, PNG deleted).
SHOT_DIR=${SHOT_DIR:-$PORT/e2e-shots}
mkdir -p "$SHOT_DIR"
ctl tp 41.5 121 7.5 >/dev/null
ctl wait 3 >/dev/null
ctl look-at 42.5 121.4 7.5 >/dev/null
ctl wait 3 >/dev/null
if ctl screenshot "$SHOT_DIR/nature-crop-age7.png" >/dev/null 2>&1; then
    echo "screenshot: nature-crop-age7.png ($(stat -c %s "$SHOT_DIR/nature-crop-age7.png") bytes)"
else
    echo "screenshot FAILED: ctl screenshot returned non-zero; no visual claim"
fi
broken=$(break_crop 42 7) || { echo "break reply: $broken"; fail "cannot break the ripe nature crop"; }
echo "$broken" | jq -c '{scenario:"nature age=7",block,block_before,drops}'
na_essence=$(echo "$broken" | jq -r --arg i "$NATURE_ESSENCE" '.drops[$i] // 0')
na_seeds=$(echo "$broken" | jq -r --arg i "$NATURE_SEEDS" '.drops[$i] // 0')
na_agglomeratio=$(echo "$broken" | jq -r '.drops["mysticalagriculture:nature_agglomeratio"] // 0')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the nature age-7 crop dropped no nature_essence"
    [ "$na_essence" = 0 ] || fail "the nature age-7 crop dropped $na_essence nature_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$na_essence" -ge 1 ] || fail "the nature age-7 crop dropped $na_essence nature_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$na_seeds" -ge 1 ] || fail "the nature age-7 crop dropped $na_seeds nature_seeds"
[ "$na_agglomeratio" = 0 ] || fail "the nature crop dropped $na_agglomeratio nature_agglomeratio, expected none"
echo "nature loot PASS: age 7 -> $na_essence nature_essence + $na_seeds nature_seeds, 0 agglomeratio"
end "setblock 43 120 7 minecraft:farmland[moisture=7]"
ctl setblock 43 121 7 "$NATURE_CROP[age=0]" >/dev/null || fail "setblock young nature crop"
ctl wait 6
broken=$(break_crop 43 7) || { echo "break reply: $broken"; fail "cannot break the young nature crop"; }
echo "$broken" | jq -c '{scenario:"nature age=0",block,block_before,drops}'
nay_essence=$(echo "$broken" | jq -r --arg i "$NATURE_ESSENCE" '.drops[$i] // 0')
nay_seeds=$(echo "$broken" | jq -r --arg i "$NATURE_SEEDS" '.drops[$i] // 0')
[ "$nay_essence" = 0 ] || fail "the young nature crop dropped $nay_essence nature_essence, expected 0"
[ "$nay_seeds" -ge 1 ] || fail "the young nature crop dropped $nay_seeds nature_seeds"
echo "nature young PASS: age 0 -> 0 nature_essence + $nay_seeds nature_seeds"
ctl command "gamemode creative @s" >/dev/null

# ------------------------------------------------------ prismarine crop (slice 28)
# The eighth tier-3 crop, same generic MysticalCropBlock formula (the gate read
# the jar): its material is the mod's own ITEM
# mysticalagriculture:prismarine_agglomeratio (ModCrops.java:58 - itself crafted
# from vanilla prismarine crystals + shards), its tier is THREE (so its seed
# recipe's essence is tertium, CropComponentIngredient:70), and its harvest item
# is prismarine_essence, never a prismarine shard. Placed before the netherite/
# emerald/... phases so SELFTEST=1 fails here first, naming the prismarine drops.
# x=40 z=7 (ripe) and x=41 z=7 (young) are outside the arena's 7x5 plot but
# within farmland's 4-block water scan from 43,120,4 and unused by every other
# phase.
say "prismarine crop: prismarine_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
PRISMARINE_CROP=$MOD:prismarine_crop
PRISMARINE_ESSENCE=$MOD:prismarine_essence
PRISMARINE_SEEDS=$MOD:prismarine_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 40 120 7 minecraft:farmland[moisture=7]"
ctl wait 4
planted_pr=$(plant 40 7 "$PRISMARINE_SEEDS" "$PRISMARINE_CROP")
echo "prismarine_seeds on farmland -> $planted_pr"
case "$planted_pr" in "$PRISMARINE_CROP"*) ;; *) fail "prismarine_seeds did not place its crop: $planted_pr" ;; esac
assert_prop "$planted_pr" age 0
end "gamerule random_tick_speed 400"
prgrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 40 120 7 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    pr_age=$(age_at 40 121 7)
    if [ "$pr_age" = 7 ]; then prgrown=$i; break; fi
    # Same replant-on-loss guard as the other crops (run 49658813950).
    if [ -z "$pr_age" ] && [ "$(block_name 40 121 7)" != "$PRISMARINE_CROP" ]; then
        echo "prismarine crop missing at poll $i (block $(block_name 40 121 7)); replanting"
        end "setblock 40 120 7 minecraft:farmland[moisture=7]" >/dev/null
        planted_pr=$(plant 40 7 "$PRISMARINE_SEEDS" "$PRISMARINE_CROP")
        case "$planted_pr" in "$PRISMARINE_CROP"*) ;; *) fail "prismarine_seeds did not replant its crop: $planted_pr" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$prgrown" -gt 0 ] || fail "the prismarine crop did not reach age 7 under random ticks (age $pr_age, block $(block_state 40 121 7))"
echo "prismarine growth PASS after $((prgrown * 20)) ticks: age 0->7"
# The visual check, inside this same leg: frame the grown crop, capture one
# screenshot; the hosted e2e-shots artifact exports it and it is read-open
# locally afterwards (verdict + sha256 recorded, PNG deleted).
SHOT_DIR=${SHOT_DIR:-$PORT/e2e-shots}
mkdir -p "$SHOT_DIR"
ctl tp 39.5 121 7.5 >/dev/null
ctl wait 3 >/dev/null
ctl look-at 40.5 121.4 7.5 >/dev/null
ctl wait 3 >/dev/null
if ctl screenshot "$SHOT_DIR/prismarine-crop-age7.png" >/dev/null 2>&1; then
    echo "screenshot: prismarine-crop-age7.png ($(stat -c %s "$SHOT_DIR/prismarine-crop-age7.png") bytes)"
else
    echo "screenshot FAILED: ctl screenshot returned non-zero; no visual claim"
fi
broken=$(break_crop 40 7) || { echo "break reply: $broken"; fail "cannot break the ripe prismarine crop"; }
echo "$broken" | jq -c '{scenario:"prismarine age=7",block,block_before,drops}'
pr_essence=$(echo "$broken" | jq -r --arg i "$PRISMARINE_ESSENCE" '.drops[$i] // 0')
pr_seeds=$(echo "$broken" | jq -r --arg i "$PRISMARINE_SEEDS" '.drops[$i] // 0')
pr_shard=$(echo "$broken" | jq -r '.drops["minecraft:prismarine_shard"] // 0')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the prismarine age-7 crop dropped no prismarine_essence"
    [ "$pr_essence" = 0 ] || fail "the prismarine age-7 crop dropped $pr_essence prismarine_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$pr_essence" -ge 1 ] || fail "the prismarine age-7 crop dropped $pr_essence prismarine_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$pr_seeds" -ge 1 ] || fail "the prismarine age-7 crop dropped $pr_seeds prismarine_seeds"
[ "$pr_shard" = 0 ] || fail "the prismarine crop dropped $pr_shard prismarine shards, expected the jar's prismarine_essence"
echo "prismarine loot PASS: age 7 -> $pr_essence prismarine_essence + $pr_seeds prismarine_seeds, 0 prismarine shards"
end "setblock 41 120 7 minecraft:farmland[moisture=7]"
ctl setblock 41 121 7 "$PRISMARINE_CROP[age=0]" >/dev/null || fail "setblock young prismarine crop"
ctl wait 6
broken=$(break_crop 41 7) || { echo "break reply: $broken"; fail "cannot break the young prismarine crop"; }
echo "$broken" | jq -c '{scenario:"prismarine age=0",block,block_before,drops}'
pry_essence=$(echo "$broken" | jq -r --arg i "$PRISMARINE_ESSENCE" '.drops[$i] // 0')
pry_seeds=$(echo "$broken" | jq -r --arg i "$PRISMARINE_SEEDS" '.drops[$i] // 0')
[ "$pry_essence" = 0 ] || fail "the young prismarine crop dropped $pry_essence prismarine_essence, expected 0"
[ "$pry_seeds" -ge 1 ] || fail "the young prismarine crop dropped $pry_seeds prismarine_seeds"
echo "prismarine young PASS: age 0 -> 0 prismarine_essence + $pry_seeds prismarine_seeds"
ctl command "gamemode creative @s" >/dev/null

# ------------------------------------------------------ netherite crop (slice 26)
# The third tier-5 crop, same generic MysticalCropBlock formula (the gate read
# the jar): its material is the ITEM minecraft:netherite_ingot
# (ModCrops.java:78, so no c: tag is needed), its tier is FIVE (so its seed
# recipe's essence is supremium, CropComponentIngredient:70), and its harvest
# item is netherite_essence, never a netherite item. Placed before the emerald/
# diamond/... phases so SELFTEST=1 fails here first, naming the netherite drops.
# x=45 z=7 (ripe) and x=44 z=7 (young) are outside the arena's 7x5 plot but
# within farmland's 4-block water scan from 43,120,4 and unused by every other
# phase.
say "netherite crop: netherite_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
NETHERITE_CROP=$MOD:netherite_crop
NETHERITE_ESSENCE=$MOD:netherite_essence
NETHERITE_SEEDS=$MOD:netherite_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 45 120 7 minecraft:farmland[moisture=7]"
ctl wait 4
planted_nt=$(plant 45 7 "$NETHERITE_SEEDS" "$NETHERITE_CROP")
echo "netherite_seeds on farmland -> $planted_nt"
case "$planted_nt" in "$NETHERITE_CROP"*) ;; *) fail "netherite_seeds did not place its crop: $planted_nt" ;; esac
assert_prop "$planted_nt" age 0
end "gamerule random_tick_speed 400"
ntgrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 45 120 7 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    nt_age=$(age_at 45 121 7)
    if [ "$nt_age" = 7 ]; then ntgrown=$i; break; fi
    # Same replant-on-loss guard as the other crops (run 49658813950).
    if [ -z "$nt_age" ] && [ "$(block_name 45 121 7)" != "$NETHERITE_CROP" ]; then
        echo "netherite crop missing at poll $i (block $(block_name 45 121 7)); replanting"
        end "setblock 45 120 7 minecraft:farmland[moisture=7]" >/dev/null
        planted_nt=$(plant 45 7 "$NETHERITE_SEEDS" "$NETHERITE_CROP")
        case "$planted_nt" in "$NETHERITE_CROP"*) ;; *) fail "netherite_seeds did not replant its crop: $planted_nt" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$ntgrown" -gt 0 ] || fail "the netherite crop did not reach age 7 under random ticks (age $nt_age, block $(block_state 45 121 7))"
echo "netherite growth PASS after $((ntgrown * 20)) ticks: age 0->7"
# The visual check, inside this same leg: frame the grown crop, capture one
# screenshot; the hosted e2e-shots artifact exports it and it is read-open
# locally afterwards (verdict + sha256 recorded, PNG deleted).
SHOT_DIR=${SHOT_DIR:-$PORT/e2e-shots}
mkdir -p "$SHOT_DIR"
ctl tp 44.5 121 7.5 >/dev/null
ctl wait 3 >/dev/null
ctl look-at 45.5 121.4 7.5 >/dev/null
ctl wait 3 >/dev/null
if ctl screenshot "$SHOT_DIR/netherite-crop-age7.png" >/dev/null 2>&1; then
    echo "screenshot: netherite-crop-age7.png ($(stat -c %s "$SHOT_DIR/netherite-crop-age7.png") bytes)"
else
    echo "screenshot FAILED: ctl screenshot returned non-zero; no visual claim"
fi
broken=$(break_crop 45 7) || { echo "break reply: $broken"; fail "cannot break the ripe netherite crop"; }
echo "$broken" | jq -c '{scenario:"netherite age=7",block,block_before,drops}'
nt_essence=$(echo "$broken" | jq -r --arg i "$NETHERITE_ESSENCE" '.drops[$i] // 0')
nt_seeds=$(echo "$broken" | jq -r --arg i "$NETHERITE_SEEDS" '.drops[$i] // 0')
nt_ingot=$(echo "$broken" | jq -r '.drops["minecraft:netherite_ingot"] // 0')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the netherite age-7 crop dropped no netherite_essence"
    [ "$nt_essence" = 0 ] || fail "the netherite age-7 crop dropped $nt_essence netherite_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$nt_essence" -ge 1 ] || fail "the netherite age-7 crop dropped $nt_essence netherite_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$nt_seeds" -ge 1 ] || fail "the netherite age-7 crop dropped $nt_seeds netherite_seeds"
[ "$nt_ingot" = 0 ] || fail "the netherite crop dropped $nt_ingot netherite ingots, expected the jar's netherite_essence"
echo "netherite loot PASS: age 7 -> $nt_essence netherite_essence + $nt_seeds netherite_seeds, 0 netherite items"
end "setblock 44 120 7 minecraft:farmland[moisture=7]"
ctl setblock 44 121 7 "$NETHERITE_CROP[age=0]" >/dev/null || fail "setblock young netherite crop"
ctl wait 6
broken=$(break_crop 44 7) || { echo "break reply: $broken"; fail "cannot break the young netherite crop"; }
echo "$broken" | jq -c '{scenario:"netherite age=0",block,block_before,drops}'
nty_essence=$(echo "$broken" | jq -r --arg i "$NETHERITE_ESSENCE" '.drops[$i] // 0')
nty_seeds=$(echo "$broken" | jq -r --arg i "$NETHERITE_SEEDS" '.drops[$i] // 0')
[ "$nty_essence" = 0 ] || fail "the young netherite crop dropped $nty_essence netherite_essence, expected 0"
[ "$nty_seeds" -ge 1 ] || fail "the young netherite crop dropped $nty_seeds netherite_seeds"
echo "netherite young PASS: age 0 -> 0 netherite_essence + $nty_seeds netherite_seeds"
ctl command "gamemode creative @s" >/dev/null

# -------------------------------------------------------- emerald crop (slice 25)
# The second tier-5 crop, same generic MysticalCropBlock formula
# (gate-emeraldcrop.log): its material is the TAG c:gems/emerald
# (ModCrops.java:77, declared by this package because 26.3 ships no c tags),
# its tier is FIVE (so its seed recipe's essence is supremium,
# CropComponentIngredient:70), and its harvest item is emerald_essence, never
# an emerald item. Placed before the diamond/lapis/gold/... phases so SELFTEST=1
# fails here first, naming the emerald drops.
# x=47 z=6 (ripe) and x=46 z=6 (young) are inside the arena's wet plot (the
# water at 43,120,4 hydrates both) and unused by the phases before this one; the
# later lapis phase re-places its own farmland there, so reuse is safe.
say "emerald crop: emerald_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
EMERALD_CROP=$MOD:emerald_crop
EMERALD_ESSENCE=$MOD:emerald_essence
EMERALD_SEEDS=$MOD:emerald_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 47 120 6 minecraft:farmland[moisture=7]"
ctl wait 4
planted_em=$(plant 47 6 "$EMERALD_SEEDS" "$EMERALD_CROP")
echo "emerald_seeds on farmland -> $planted_em"
case "$planted_em" in "$EMERALD_CROP"*) ;; *) fail "emerald_seeds did not place its crop: $planted_em" ;; esac
assert_prop "$planted_em" age 0
end "gamerule random_tick_speed 400"
emgrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 47 120 6 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    em_age=$(age_at 47 121 6)
    if [ "$em_age" = 7 ]; then emgrown=$i; break; fi
    # Same replant-on-loss guard as the other crops (run 49658813950).
    if [ -z "$em_age" ] && [ "$(block_name 47 121 6)" != "$EMERALD_CROP" ]; then
        echo "emerald crop missing at poll $i (block $(block_name 47 121 6)); replanting"
        end "setblock 47 120 6 minecraft:farmland[moisture=7]" >/dev/null
        planted_em=$(plant 47 6 "$EMERALD_SEEDS" "$EMERALD_CROP")
        case "$planted_em" in "$EMERALD_CROP"*) ;; *) fail "emerald_seeds did not replant its crop: $planted_em" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$emgrown" -gt 0 ] || fail "the emerald crop did not reach age 7 under random ticks (age $em_age, block $(block_state 47 121 6))"
echo "emerald growth PASS after $((emgrown * 20)) ticks: age 0->7"
# The visual check, inside this same leg: frame the grown crop, capture one
# screenshot; the hosted e2e-shots artifact exports it and it is read-open
# locally afterwards (verdict + sha256 recorded, PNG deleted).
SHOT_DIR=${SHOT_DIR:-$PORT/e2e-shots}
mkdir -p "$SHOT_DIR"
ctl tp 46.5 121 6.5 >/dev/null
ctl wait 3 >/dev/null
ctl look-at 47.5 121.4 6.5 >/dev/null
ctl wait 3 >/dev/null
if ctl screenshot "$SHOT_DIR/emerald-crop-age7.png" >/dev/null 2>&1; then
    echo "screenshot: emerald-crop-age7.png ($(stat -c %s "$SHOT_DIR/emerald-crop-age7.png") bytes)"
else
    echo "screenshot FAILED: ctl screenshot returned non-zero; no visual claim"
fi
broken=$(break_crop 47 6) || { echo "break reply: $broken"; fail "cannot break the ripe emerald crop"; }
echo "$broken" | jq -c '{scenario:"emerald age=7",block,block_before,drops}'
em_essence=$(echo "$broken" | jq -r --arg i "$EMERALD_ESSENCE" '.drops[$i] // 0')
em_seeds=$(echo "$broken" | jq -r --arg i "$EMERALD_SEEDS" '.drops[$i] // 0')
em_emerald=$(echo "$broken" | jq -r '.drops["minecraft:emerald"] // 0')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the emerald age-7 crop dropped no emerald_essence"
    [ "$em_essence" = 0 ] || fail "the emerald age-7 crop dropped $em_essence emerald_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$em_essence" -ge 1 ] || fail "the emerald age-7 crop dropped $em_essence emerald_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$em_seeds" -ge 1 ] || fail "the emerald age-7 crop dropped $em_seeds emerald_seeds"
[ "$em_emerald" = 0 ] || fail "the emerald crop dropped $em_emerald emerald, expected the jar's emerald_essence"
echo "emerald loot PASS: age 7 -> $em_essence emerald_essence + $em_seeds emerald_seeds, 0 emerald items"
ctl setblock 46 121 6 "$EMERALD_CROP[age=0]" >/dev/null || fail "setblock young emerald crop"
ctl wait 6
broken=$(break_crop 46 6) || { echo "break reply: $broken"; fail "cannot break the young emerald crop"; }
echo "$broken" | jq -c '{scenario:"emerald age=0",block,block_before,drops}'
emy_essence=$(echo "$broken" | jq -r --arg i "$EMERALD_ESSENCE" '.drops[$i] // 0')
emy_seeds=$(echo "$broken" | jq -r --arg i "$EMERALD_SEEDS" '.drops[$i] // 0')
[ "$emy_essence" = 0 ] || fail "the young emerald crop dropped $emy_essence emerald_essence, expected 0"
[ "$emy_seeds" -ge 1 ] || fail "the young emerald crop dropped $emy_seeds emerald_seeds"
echo "emerald young PASS: age 0 -> 0 emerald_essence + $emy_seeds emerald_seeds"
ctl command "gamemode creative @s" >/dev/null

# ------------------------------------------------------ diamond crop (slice 24)
# The first tier-5 crop, same generic MysticalCropBlock formula
# (gate-diamondcrop.log): its material is the TAG c:gems/diamond
# (ModCrops.java:76, declared by this package because 26.3 ships no c tags),
# its tier is FIVE (so its seed recipe's essence is supremium,
# CropComponentIngredient:70), and its harvest item is diamond_essence, never
# a diamond item. Placed before the lapis/gold/... phases so SELFTEST=1 fails
# here first, naming the diamond drops.
# x=47 z=4 (ripe) and x=47 z=5 (young) are inside the arena's wet plot (the
# water at 43,120,4 hydrates both) and unused by the other phases.
say "diamond crop: diamond_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
DIAMOND_CROP=$MOD:diamond_crop
DIAMOND_ESSENCE=$MOD:diamond_essence
DIAMOND_SEEDS=$MOD:diamond_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 47 120 4 minecraft:farmland[moisture=7]"
ctl wait 4
planted_dm=$(plant 47 4 "$DIAMOND_SEEDS" "$DIAMOND_CROP")
echo "diamond_seeds on farmland -> $planted_dm"
case "$planted_dm" in "$DIAMOND_CROP"*) ;; *) fail "diamond_seeds did not place its crop: $planted_dm" ;; esac
assert_prop "$planted_dm" age 0
end "gamerule random_tick_speed 400"
dmgrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 47 120 4 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    dm_age=$(age_at 47 121 4)
    if [ "$dm_age" = 7 ]; then dmgrown=$i; break; fi
    # Same replant-on-loss guard as the other crops (run 49658813950).
    if [ -z "$dm_age" ] && [ "$(block_name 47 121 4)" != "$DIAMOND_CROP" ]; then
        echo "diamond crop missing at poll $i (block $(block_name 47 121 4)); replanting"
        end "setblock 47 120 4 minecraft:farmland[moisture=7]" >/dev/null
        planted_dm=$(plant 47 4 "$DIAMOND_SEEDS" "$DIAMOND_CROP")
        case "$planted_dm" in "$DIAMOND_CROP"*) ;; *) fail "diamond_seeds did not replant its crop: $planted_dm" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$dmgrown" -gt 0 ] || fail "the diamond crop did not reach age 7 under random ticks (age $dm_age, block $(block_state 47 121 4))"
echo "diamond growth PASS after $((dmgrown * 20)) ticks: age 0->7"
# The visual check, inside this same leg: frame the grown crop, capture one
# screenshot; the hosted e2e-shots artifact exports it and it is read-open
# locally afterwards (verdict + sha256 recorded, PNG deleted).
SHOT_DIR=${SHOT_DIR:-$PORT/e2e-shots}
mkdir -p "$SHOT_DIR"
ctl tp 46.5 121 4.5 >/dev/null
ctl wait 3 >/dev/null
ctl look-at 47.5 121.4 4.5 >/dev/null
ctl wait 3 >/dev/null
if ctl screenshot "$SHOT_DIR/diamond-crop-age7.png" >/dev/null 2>&1; then
    echo "screenshot: diamond-crop-age7.png ($(stat -c %s "$SHOT_DIR/diamond-crop-age7.png") bytes)"
else
    echo "screenshot FAILED: ctl screenshot returned non-zero; no visual claim"
fi
broken=$(break_crop 47 4) || { echo "break reply: $broken"; fail "cannot break the ripe diamond crop"; }
echo "$broken" | jq -c '{scenario:"diamond age=7",block,block_before,drops}'
dm_essence=$(echo "$broken" | jq -r --arg i "$DIAMOND_ESSENCE" '.drops[$i] // 0')
dm_seeds=$(echo "$broken" | jq -r --arg i "$DIAMOND_SEEDS" '.drops[$i] // 0')
dm_diamond=$(echo "$broken" | jq -r '.drops["minecraft:diamond"] // 0')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the diamond age-7 crop dropped no diamond_essence"
    [ "$dm_essence" = 0 ] || fail "the diamond age-7 crop dropped $dm_essence diamond_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$dm_essence" -ge 1 ] || fail "the diamond age-7 crop dropped $dm_essence diamond_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$dm_seeds" -ge 1 ] || fail "the diamond age-7 crop dropped $dm_seeds diamond_seeds"
[ "$dm_diamond" = 0 ] || fail "the diamond crop dropped $dm_diamond diamond, expected the jar's diamond_essence"
echo "diamond loot PASS: age 7 -> $dm_essence diamond_essence + $dm_seeds diamond_seeds, 0 diamond items"
ctl setblock 47 121 5 "$DIAMOND_CROP[age=0]" >/dev/null || fail "setblock young diamond crop"
ctl wait 6
broken=$(break_crop 47 5) || { echo "break reply: $broken"; fail "cannot break the young diamond crop"; }
echo "$broken" | jq -c '{scenario:"diamond age=0",block,block_before,drops}'
dmy_essence=$(echo "$broken" | jq -r --arg i "$DIAMOND_ESSENCE" '.drops[$i] // 0')
dmy_seeds=$(echo "$broken" | jq -r --arg i "$DIAMOND_SEEDS" '.drops[$i] // 0')
[ "$dmy_essence" = 0 ] || fail "the young diamond crop dropped $dmy_essence diamond_essence, expected 0"
[ "$dmy_seeds" -ge 1 ] || fail "the young diamond crop dropped $dmy_seeds diamond_seeds"
echo "diamond young PASS: age 0 -> 0 diamond_essence + $dmy_seeds diamond_seeds"
ctl command "gamemode creative @s" >/dev/null

# ------------------------------------------------------ lapis lazuli crop (slice 23)
# The second tier-4 crop, same generic MysticalCropBlock formula
# (gate-lapiscrop.log): its material is the TAG c:gems/lapis (ModCrops.java:68,
# declared by this package because 26.3 ships no c tags), its tier is FOUR (so
# its seed recipe's essence is imperium, CropComponentIngredient:70), and its
# harvest item is lapis_lazuli_essence, never a lapis item. Placed before the
# gold/sculk/... phases so SELFTEST=1 fails here first, naming the lapis
# drops.
# x=47 z=6 (ripe) and x=46 z=6 (young) are inside the arena's wet plot (the
# water at 43,120,4 hydrates both) and unused by the other phases.
say "lapis crop: lapis_lazuli_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
LAPIS_CROP=$MOD:lapis_lazuli_crop
LAPIS_ESSENCE=$MOD:lapis_lazuli_essence
LAPIS_SEEDS=$MOD:lapis_lazuli_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 47 120 6 minecraft:farmland[moisture=7]"
ctl wait 4
planted_ll=$(plant 47 6 "$LAPIS_SEEDS" "$LAPIS_CROP")
echo "lapis_lazuli_seeds on farmland -> $planted_ll"
case "$planted_ll" in "$LAPIS_CROP"*) ;; *) fail "lapis_lazuli_seeds did not place its crop: $planted_ll" ;; esac
assert_prop "$planted_ll" age 0
end "gamerule random_tick_speed 400"
llgrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 47 120 6 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    ll_age=$(age_at 47 121 6)
    if [ "$ll_age" = 7 ]; then llgrown=$i; break; fi
    # Same replant-on-loss guard as the other crops (run 49658813950).
    if [ -z "$ll_age" ] && [ "$(block_name 47 121 6)" != "$LAPIS_CROP" ]; then
        echo "lapis crop missing at poll $i (block $(block_name 47 121 6)); replanting"
        end "setblock 47 120 6 minecraft:farmland[moisture=7]" >/dev/null
        planted_ll=$(plant 47 6 "$LAPIS_SEEDS" "$LAPIS_CROP")
        case "$planted_ll" in "$LAPIS_CROP"*) ;; *) fail "lapis_lazuli_seeds did not replant its crop: $planted_ll" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$llgrown" -gt 0 ] || fail "the lapis crop did not reach age 7 under random ticks (age $ll_age, block $(block_state 47 121 6))"
echo "lapis growth PASS after $((llgrown * 20)) ticks: age 0->7"
# The visual check, inside this same leg: frame the grown crop, capture one
# screenshot; the hosted e2e-shots artifact exports it and it is read-open
# locally afterwards (verdict + sha256 recorded, PNG deleted).
SHOT_DIR=${SHOT_DIR:-$PORT/e2e-shots}
mkdir -p "$SHOT_DIR"
ctl tp 46.5 121 6.5 >/dev/null
ctl wait 3 >/dev/null
ctl look-at 47.5 121.4 6.5 >/dev/null
ctl wait 3 >/dev/null
if ctl screenshot "$SHOT_DIR/lapis-crop-age7.png" >/dev/null 2>&1; then
    echo "screenshot: lapis-crop-age7.png ($(stat -c %s "$SHOT_DIR/lapis-crop-age7.png") bytes)"
else
    echo "screenshot FAILED: ctl screenshot returned non-zero; no visual claim"
fi
broken=$(break_crop 47 6) || { echo "break reply: $broken"; fail "cannot break the ripe lapis crop"; }
echo "$broken" | jq -c '{scenario:"lapis_lazuli age=7",block,block_before,drops}'
ll_essence=$(echo "$broken" | jq -r --arg i "$LAPIS_ESSENCE" '.drops[$i] // 0')
ll_seeds=$(echo "$broken" | jq -r --arg i "$LAPIS_SEEDS" '.drops[$i] // 0')
ll_lapis=$(echo "$broken" | jq -r '.drops["minecraft:lapis_lazuli"] // 0')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the lapis age-7 crop dropped no lapis_lazuli_essence"
    [ "$ll_essence" = 0 ] || fail "the lapis age-7 crop dropped $ll_essence lapis_lazuli_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$ll_essence" -ge 1 ] || fail "the lapis age-7 crop dropped $ll_essence lapis_lazuli_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$ll_seeds" -ge 1 ] || fail "the lapis age-7 crop dropped $ll_seeds lapis_lazuli_seeds"
[ "$ll_lapis" = 0 ] || fail "the lapis crop dropped $ll_lapis lapis lazuli, expected the jar's lapis_lazuli_essence"
echo "lapis loot PASS: age 7 -> $ll_essence lapis_lazuli_essence + $ll_seeds lapis_lazuli_seeds, 0 lapis items"
ctl setblock 46 121 6 "$LAPIS_CROP[age=0]" >/dev/null || fail "setblock young lapis crop"
ctl wait 6
broken=$(break_crop 46 6) || { echo "break reply: $broken"; fail "cannot break the young lapis crop"; }
echo "$broken" | jq -c '{scenario:"lapis_lazuli age=0",block,block_before,drops}'
lly_essence=$(echo "$broken" | jq -r --arg i "$LAPIS_ESSENCE" '.drops[$i] // 0')
lly_seeds=$(echo "$broken" | jq -r --arg i "$LAPIS_SEEDS" '.drops[$i] // 0')
[ "$lly_essence" = 0 ] || fail "the young lapis crop dropped $lly_essence lapis_lazuli_essence, expected 0"
[ "$lly_seeds" -ge 1 ] || fail "the young lapis crop dropped $lly_seeds lapis_lazuli_seeds"
echo "lapis young PASS: age 0 -> 0 lapis_lazuli_essence + $lly_seeds lapis_lazuli_seeds"
ctl command "gamemode creative @s" >/dev/null

# ------------------------------------------------------------ gold crop (slice 22)
# The first tier-4 crop, same generic MysticalCropBlock formula
# (gate-goldcrop.log): its material is the TAG c:ingots/gold (ModCrops.java:67,
# declared by this package because 26.3 ships no c tags), its tier is FOUR (so
# its seed recipe's essence is imperium, CropComponentIngredient:70), and its
# harvest item is gold_essence, never a gold ingot item. Placed before the
# sculk/redstone/... phases so SELFTEST=1 fails here first, naming the gold
# drops.
# x=42 z=6 (ripe) and x=40 z=6 (young) are inside the arena's wet plot and
# unused by the other phases.
say "gold crop: gold_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
GOLD_CROP=$MOD:gold_crop
GOLD_ESSENCE=$MOD:gold_essence
GOLD_SEEDS=$MOD:gold_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 42 120 6 minecraft:farmland[moisture=7]"
ctl wait 4
planted_gd=$(plant 42 6 "$GOLD_SEEDS" "$GOLD_CROP")
echo "gold_seeds on farmland -> $planted_gd"
case "$planted_gd" in "$GOLD_CROP"*) ;; *) fail "gold_seeds did not place its crop: $planted_gd" ;; esac
assert_prop "$planted_gd" age 0
end "gamerule random_tick_speed 400"
gdgrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 42 120 6 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    gd_age=$(age_at 42 121 6)
    if [ "$gd_age" = 7 ]; then gdgrown=$i; break; fi
    # Same replant-on-loss guard as the other crops (run 49658813950).
    if [ -z "$gd_age" ] && [ "$(block_name 42 121 6)" != "$GOLD_CROP" ]; then
        echo "gold crop missing at poll $i (block $(block_name 42 121 6)); replanting"
        end "setblock 42 120 6 minecraft:farmland[moisture=7]" >/dev/null
        planted_gd=$(plant 42 6 "$GOLD_SEEDS" "$GOLD_CROP")
        case "$planted_gd" in "$GOLD_CROP"*) ;; *) fail "gold_seeds did not replant its crop: $planted_gd" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$gdgrown" -gt 0 ] || fail "the gold crop did not reach age 7 under random ticks (age $gd_age, block $(block_state 42 121 6))"
echo "gold growth PASS after $((gdgrown * 20)) ticks: age 0->7"
# The visual check, inside this same leg: frame the grown crop, capture one
# screenshot; the hosted e2e-shots artifact exports it and it is read-open
# locally afterwards (verdict + sha256 recorded, PNG deleted).
SHOT_DIR=${SHOT_DIR:-$PORT/e2e-shots}
mkdir -p "$SHOT_DIR"
ctl tp 41.5 121 6.5 >/dev/null
ctl wait 3 >/dev/null
ctl look-at 42.5 121.4 6.5 >/dev/null
ctl wait 3 >/dev/null
if ctl screenshot "$SHOT_DIR/gold-crop-age7.png" >/dev/null 2>&1; then
    echo "screenshot: gold-crop-age7.png ($(stat -c %s "$SHOT_DIR/gold-crop-age7.png") bytes)"
else
    echo "screenshot FAILED: ctl screenshot returned non-zero; no visual claim"
fi
broken=$(break_crop 42 6) || { echo "break reply: $broken"; fail "cannot break the ripe gold crop"; }
echo "$broken" | jq -c '{scenario:"gold age=7",block,block_before,drops}'
gd_essence=$(echo "$broken" | jq -r --arg i "$GOLD_ESSENCE" '.drops[$i] // 0')
gd_seeds=$(echo "$broken" | jq -r --arg i "$GOLD_SEEDS" '.drops[$i] // 0')
gd_ingots=$(echo "$broken" | jq -r '.drops["minecraft:gold_ingot"] // 0')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the gold age-7 crop dropped no gold_essence"
    [ "$gd_essence" = 0 ] || fail "the gold age-7 crop dropped $gd_essence gold_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$gd_essence" -ge 1 ] || fail "the gold age-7 crop dropped $gd_essence gold_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$gd_seeds" -ge 1 ] || fail "the gold age-7 crop dropped $gd_seeds gold_seeds"
[ "$gd_ingots" = 0 ] || fail "the gold crop dropped $gd_ingots gold ingots, expected the jar's gold_essence"
echo "gold loot PASS: age 7 -> $gd_essence gold_essence + $gd_seeds gold_seeds, 0 gold ingots"
ctl setblock 40 121 6 "$GOLD_CROP[age=0]" >/dev/null || fail "setblock young gold crop"
ctl wait 6
broken=$(break_crop 40 6) || { echo "break reply: $broken"; fail "cannot break the young gold crop"; }
echo "$broken" | jq -c '{scenario:"gold age=0",block,block_before,drops}'
gdy_essence=$(echo "$broken" | jq -r --arg i "$GOLD_ESSENCE" '.drops[$i] // 0')
gdy_seeds=$(echo "$broken" | jq -r --arg i "$GOLD_SEEDS" '.drops[$i] // 0')
[ "$gdy_essence" = 0 ] || fail "the young gold crop dropped $gdy_essence gold_essence, expected 0"
[ "$gdy_seeds" -ge 1 ] || fail "the young gold crop dropped $gdy_seeds gold_seeds"
echo "gold young PASS: age 0 -> 0 gold_essence + $gdy_seeds gold_seeds"
ctl command "gamemode creative @s" >/dev/null

# ---------------------------------------------------------- sculk crop (slice 21)
# The seventh tier-3 crop, same generic MysticalCropBlock formula
# (gate-sculkcrop.log): its material is the ITEM minecraft:sculk (ModCrops.java:59,
# not a tag), its tier is THREE (so its seed recipe's essence is tertium,
# CropComponentIngredient:70), and its harvest item is sculk_essence, never a
# sculk block item. Placed before the redstone/glowstone/nether quartz/obsidian/
# iron/copper/amethyst/coal/deepslate/ice/wood/stone/dirt phases so SELFTEST=1
# fails here first, naming the sculk drops.
# x=44 z=6 (ripe) and x=45 z=6 (young) are inside the arena's wet plot and
# unused by the other phases.
say "sculk crop: sculk_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
SCULK_CROP=$MOD:sculk_crop
SCULK_ESSENCE=$MOD:sculk_essence
SCULK_SEEDS=$MOD:sculk_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 44 120 6 minecraft:farmland[moisture=7]"
ctl wait 4
planted_sc=$(plant 44 6 "$SCULK_SEEDS" "$SCULK_CROP")
echo "sculk_seeds on farmland -> $planted_sc"
case "$planted_sc" in "$SCULK_CROP"*) ;; *) fail "sculk_seeds did not place its crop: $planted_sc" ;; esac
assert_prop "$planted_sc" age 0
end "gamerule random_tick_speed 400"
scgrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 44 120 6 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    sc_age=$(age_at 44 121 6)
    if [ "$sc_age" = 7 ]; then scgrown=$i; break; fi
    # Same replant-on-loss guard as the other crops (run 49658813950).
    if [ -z "$sc_age" ] && [ "$(block_name 44 121 6)" != "$SCULK_CROP" ]; then
        echo "sculk crop missing at poll $i (block $(block_name 44 121 6)); replanting"
        end "setblock 44 120 6 minecraft:farmland[moisture=7]" >/dev/null
        planted_sc=$(plant 44 6 "$SCULK_SEEDS" "$SCULK_CROP")
        case "$planted_sc" in "$SCULK_CROP"*) ;; *) fail "sculk_seeds did not replant its crop: $planted_sc" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$scgrown" -gt 0 ] || fail "the sculk crop did not reach age 7 under random ticks (age $sc_age, block $(block_state 44 121 6))"
echo "sculk growth PASS after $((scgrown * 20)) ticks: age 0->7"
# The visual check, inside this same leg: frame the grown crop, capture one
# screenshot; the hosted e2e-shots artifact exports it and it is read-open
# locally afterwards (verdict + sha256 recorded, PNG deleted).
SHOT_DIR=${SHOT_DIR:-$PORT/e2e-shots}
mkdir -p "$SHOT_DIR"
ctl tp 43.5 121 6.5 >/dev/null
ctl wait 3 >/dev/null
ctl look-at 44.5 121.4 6.5 >/dev/null
ctl wait 3 >/dev/null
if ctl screenshot "$SHOT_DIR/sculk-crop-age7.png" >/dev/null 2>&1; then
    echo "screenshot: sculk-crop-age7.png ($(stat -c %s "$SHOT_DIR/sculk-crop-age7.png") bytes)"
else
    echo "screenshot FAILED: ctl screenshot returned non-zero; no visual claim"
fi
broken=$(break_crop 44 6) || { echo "break reply: $broken"; fail "cannot break the ripe sculk crop"; }
echo "$broken" | jq -c '{scenario:"sculk age=7",block,block_before,drops}'
sc_essence=$(echo "$broken" | jq -r --arg i "$SCULK_ESSENCE" '.drops[$i] // 0')
sc_seeds=$(echo "$broken" | jq -r --arg i "$SCULK_SEEDS" '.drops[$i] // 0')
sc_items=$(echo "$broken" | jq -r '.drops["minecraft:sculk"] // 0')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the sculk age-7 crop dropped no sculk_essence"
    [ "$sc_essence" = 0 ] || fail "the sculk age-7 crop dropped $sc_essence sculk_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$sc_essence" -ge 1 ] || fail "the sculk age-7 crop dropped $sc_essence sculk_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$sc_seeds" -ge 1 ] || fail "the sculk age-7 crop dropped $sc_seeds sculk_seeds"
[ "$sc_items" = 0 ] || fail "the sculk crop dropped $sc_items minecraft:sculk items, expected the jar's sculk_essence"
echo "sculk loot PASS: age 7 -> $sc_essence sculk_essence + $sc_seeds sculk_seeds, 0 minecraft:sculk"
ctl setblock 45 121 6 "$SCULK_CROP[age=0]" >/dev/null || fail "setblock young sculk crop"
ctl wait 6
broken=$(break_crop 45 6) || { echo "break reply: $broken"; fail "cannot break the young sculk crop"; }
echo "$broken" | jq -c '{scenario:"sculk age=0",block,block_before,drops}'
scy_essence=$(echo "$broken" | jq -r --arg i "$SCULK_ESSENCE" '.drops[$i] // 0')
scy_seeds=$(echo "$broken" | jq -r --arg i "$SCULK_SEEDS" '.drops[$i] // 0')
[ "$scy_essence" = 0 ] || fail "the young sculk crop dropped $scy_essence sculk_essence, expected 0"
[ "$scy_seeds" -ge 1 ] || fail "the young sculk crop dropped $scy_seeds sculk_seeds"
echo "sculk young PASS: age 0 -> 0 sculk_essence + $scy_seeds sculk_seeds"
ctl command "gamemode creative @s" >/dev/null

# ---------------------------------------------------------- redstone crop (slice 20)
# The sixth tier-3 crop, same generic MysticalCropBlock formula
# (gate-redstonecrop.log): its material is the TAG c:dusts/redstone
# (ModCrops.java:56, declared by this package because 26.3 ships no c tags),
# its tier is THREE (so its seed recipe's essence is tertium,
# CropComponentIngredient:70), and its harvest item is redstone_essence,
# never a redstone dust item. Placed before the glowstone/nether quartz/
# obsidian/iron/copper/amethyst/coal/deepslate/ice/wood/stone/dirt phases so
# SELFTEST=1 fails here first, naming the redstone drops.
# x=46 z=2 (ripe) and x=45 z=2 (young) are inside the arena's wet plot and
# unused by the other phases.
say "redstone crop: redstone_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
REDSTONE_CROP=$MOD:redstone_crop
REDSTONE_ESSENCE=$MOD:redstone_essence
REDSTONE_SEEDS=$MOD:redstone_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 46 120 2 minecraft:farmland[moisture=7]"
ctl wait 4
planted_rs=$(plant 46 2 "$REDSTONE_SEEDS" "$REDSTONE_CROP")
echo "redstone_seeds on farmland -> $planted_rs"
case "$planted_rs" in "$REDSTONE_CROP"*) ;; *) fail "redstone_seeds did not place its crop: $planted_rs" ;; esac
assert_prop "$planted_rs" age 0
end "gamerule random_tick_speed 400"
rsgrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 46 120 2 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    rs_age=$(age_at 46 121 2)
    if [ "$rs_age" = 7 ]; then rsgrown=$i; break; fi
    # Same replant-on-loss guard as the other crops (run 49658813950).
    if [ -z "$rs_age" ] && [ "$(block_name 46 121 2)" != "$REDSTONE_CROP" ]; then
        echo "redstone crop missing at poll $i (block $(block_name 46 121 2)); replanting"
        end "setblock 46 120 2 minecraft:farmland[moisture=7]" >/dev/null
        planted_rs=$(plant 46 2 "$REDSTONE_SEEDS" "$REDSTONE_CROP")
        case "$planted_rs" in "$REDSTONE_CROP"*) ;; *) fail "redstone_seeds did not replant its crop: $planted_rs" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$rsgrown" -gt 0 ] || fail "the redstone crop did not reach age 7 under random ticks (age $rs_age, block $(block_state 46 121 2))"
echo "redstone growth PASS after $((rsgrown * 20)) ticks: age 0->7"
# The visual check, inside this same leg: frame the grown crop, capture one
# screenshot; the hosted e2e-shots artifact exports it and it is read-open
# locally afterwards (verdict + sha256 recorded, PNG deleted).
SHOT_DIR=${SHOT_DIR:-$PORT/e2e-shots}
mkdir -p "$SHOT_DIR"
ctl tp 45.5 121 2.5 >/dev/null
ctl wait 3 >/dev/null
ctl look-at 46.5 121.4 2.5 >/dev/null
ctl wait 3 >/dev/null
if ctl screenshot "$SHOT_DIR/redstone-crop-age7.png" >/dev/null 2>&1; then
    echo "screenshot: redstone-crop-age7.png ($(stat -c %s "$SHOT_DIR/redstone-crop-age7.png") bytes)"
else
    echo "screenshot FAILED: ctl screenshot returned non-zero; no visual claim"
fi
broken=$(break_crop 46 2) || { echo "break reply: $broken"; fail "cannot break the ripe redstone crop"; }
echo "$broken" | jq -c '{scenario:"redstone age=7",block,block_before,drops}'
rs_essence=$(echo "$broken" | jq -r --arg i "$REDSTONE_ESSENCE" '.drops[$i] // 0')
rs_seeds=$(echo "$broken" | jq -r --arg i "$REDSTONE_SEEDS" '.drops[$i] // 0')
rs_items=$(echo "$broken" | jq -r '.drops["minecraft:redstone"] // 0')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the redstone age-7 crop dropped no redstone_essence"
    [ "$rs_essence" = 0 ] || fail "the redstone age-7 crop dropped $rs_essence redstone_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$rs_essence" -ge 1 ] || fail "the redstone age-7 crop dropped $rs_essence redstone_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$rs_seeds" -ge 1 ] || fail "the redstone age-7 crop dropped $rs_seeds redstone_seeds"
[ "$rs_items" = 0 ] || fail "the redstone crop dropped $rs_items redstone dust items, expected the jar's redstone_essence"
echo "redstone loot PASS: age 7 -> $rs_essence redstone_essence + $rs_seeds redstone_seeds, 0 redstone dust items"
ctl setblock 45 121 2 "$REDSTONE_CROP[age=0]" >/dev/null || fail "setblock young redstone crop"
ctl wait 6
broken=$(break_crop 45 2) || { echo "break reply: $broken"; fail "cannot break the young redstone crop"; }
echo "$broken" | jq -c '{scenario:"redstone age=0",block,block_before,drops}'
rsy_essence=$(echo "$broken" | jq -r --arg i "$REDSTONE_ESSENCE" '.drops[$i] // 0')
rsy_seeds=$(echo "$broken" | jq -r --arg i "$REDSTONE_SEEDS" '.drops[$i] // 0')
[ "$rsy_essence" = 0 ] || fail "the young redstone crop dropped $rsy_essence redstone_essence, expected 0"
[ "$rsy_seeds" -ge 1 ] || fail "the young redstone crop dropped $rsy_seeds redstone_seeds"
echo "redstone young PASS: age 0 -> 0 redstone_essence + $rsy_seeds redstone_seeds"
ctl command "gamemode creative @s" >/dev/null

# ---------------------------------------------------------- glowstone crop (slice 19)
# The fifth tier-3 crop, same generic MysticalCropBlock formula
# (gate-glowstonecrop.log): its material is the TAG c:dusts/glowstone
# (ModCrops.java:55, declared by this package because 26.3 ships no c tags),
# its tier is THREE (so its seed recipe's essence is tertium,
# CropComponentIngredient:70), and its harvest item is glowstone_essence,
# never a glowstone dust item. Placed before the nether quartz/obsidian/iron/
# copper/amethyst/coal/deepslate/ice/wood/stone/dirt phases so SELFTEST=1
# fails here first, naming the glowstone drops.
# x=43 z=6 (ripe) and x=45 z=5 (young) are inside the arena's wet plot and
# unused by the other phases.
say "glowstone crop: glowstone_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
GLOWSTONE_CROP=$MOD:glowstone_crop
GLOWSTONE_ESSENCE=$MOD:glowstone_essence
GLOWSTONE_SEEDS=$MOD:glowstone_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 43 120 6 minecraft:farmland[moisture=7]"
ctl wait 4
planted_gs=$(plant 43 6 "$GLOWSTONE_SEEDS" "$GLOWSTONE_CROP")
echo "glowstone_seeds on farmland -> $planted_gs"
case "$planted_gs" in "$GLOWSTONE_CROP"*) ;; *) fail "glowstone_seeds did not place its crop: $planted_gs" ;; esac
assert_prop "$planted_gs" age 0
end "gamerule random_tick_speed 400"
gsgrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 43 120 6 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    gs_age=$(age_at 43 121 6)
    if [ "$gs_age" = 7 ]; then gsgrown=$i; break; fi
    # Same replant-on-loss guard as the other crops (run 49658813950).
    if [ -z "$gs_age" ] && [ "$(block_name 43 121 6)" != "$GLOWSTONE_CROP" ]; then
        echo "glowstone crop missing at poll $i (block $(block_name 43 121 6)); replanting"
        end "setblock 43 120 6 minecraft:farmland[moisture=7]" >/dev/null
        planted_gs=$(plant 43 6 "$GLOWSTONE_SEEDS" "$GLOWSTONE_CROP")
        case "$planted_gs" in "$GLOWSTONE_CROP"*) ;; *) fail "glowstone_seeds did not replant its crop: $planted_gs" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$gsgrown" -gt 0 ] || fail "the glowstone crop did not reach age 7 under random ticks (age $gs_age, block $(block_state 43 121 6))"
echo "glowstone growth PASS after $((gsgrown * 20)) ticks: age 0->7"
# The visual check, inside this same leg: frame the grown crop, capture one
# screenshot; the hosted e2e-shots artifact exports it and it is read-open
# locally afterwards (verdict + sha256 recorded, PNG deleted).
SHOT_DIR=${SHOT_DIR:-$PORT/e2e-shots}
mkdir -p "$SHOT_DIR"
ctl tp 42.5 121 5.5 >/dev/null
ctl wait 3 >/dev/null
ctl look-at 43.5 121.4 6.5 >/dev/null
ctl wait 3 >/dev/null
if ctl screenshot "$SHOT_DIR/glowstone-crop-age7.png" >/dev/null 2>&1; then
    echo "screenshot: glowstone-crop-age7.png ($(stat -c %s "$SHOT_DIR/glowstone-crop-age7.png") bytes)"
else
    echo "screenshot FAILED: ctl screenshot returned non-zero; no visual claim"
fi
broken=$(break_crop 43 6) || { echo "break reply: $broken"; fail "cannot break the ripe glowstone crop"; }
echo "$broken" | jq -c '{scenario:"glowstone age=7",block,block_before,drops}'
gs_essence=$(echo "$broken" | jq -r --arg i "$GLOWSTONE_ESSENCE" '.drops[$i] // 0')
gs_seeds=$(echo "$broken" | jq -r --arg i "$GLOWSTONE_SEEDS" '.drops[$i] // 0')
gs_items=$(echo "$broken" | jq -r '.drops["minecraft:glowstone_dust"] // 0')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the glowstone age-7 crop dropped no glowstone_essence"
    [ "$gs_essence" = 0 ] || fail "the glowstone age-7 crop dropped $gs_essence glowstone_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$gs_essence" -ge 1 ] || fail "the glowstone age-7 crop dropped $gs_essence glowstone_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$gs_seeds" -ge 1 ] || fail "the glowstone age-7 crop dropped $gs_seeds glowstone_seeds"
[ "$gs_items" = 0 ] || fail "the glowstone crop dropped $gs_items glowstone dust items, expected the jar's glowstone_essence"
echo "glowstone loot PASS: age 7 -> $gs_essence glowstone_essence + $gs_seeds glowstone_seeds, 0 glowstone dust items"
ctl setblock 45 121 5 "$GLOWSTONE_CROP[age=0]" >/dev/null || fail "setblock young glowstone crop"
ctl wait 6
broken=$(break_crop 45 5) || { echo "break reply: $broken"; fail "cannot break the young glowstone crop"; }
echo "$broken" | jq -c '{scenario:"glowstone age=0",block,block_before,drops}'
gsy_essence=$(echo "$broken" | jq -r --arg i "$GLOWSTONE_ESSENCE" '.drops[$i] // 0')
gsy_seeds=$(echo "$broken" | jq -r --arg i "$GLOWSTONE_SEEDS" '.drops[$i] // 0')
[ "$gsy_essence" = 0 ] || fail "the young glowstone crop dropped $gsy_essence glowstone_essence, expected 0"
[ "$gsy_seeds" -ge 1 ] || fail "the young glowstone crop dropped $gsy_seeds glowstone_seeds"
echo "glowstone young PASS: age 0 -> 0 glowstone_essence + $gsy_seeds glowstone_seeds"
ctl command "gamemode creative @s" >/dev/null

# ------------------------------------------------------ nether quartz crop (slice 18)
# The fourth tier-3 crop, same generic MysticalCropBlock formula
# (gate-netherquartzcrop.log): its material is the TAG c:gems/quartz
# (ModCrops.java:54, declared by this package because 26.3 ships no c tags),
# its tier is THREE (so its seed recipe's essence is tertium,
# CropComponentIngredient:70), and its harvest item is nether_quartz_essence,
# never a quartz item. Placed before the obsidian/iron/copper/amethyst/coal/
# deepslate/ice/wood/stone/dirt phases so SELFTEST=1 fails here first, naming
# the nether quartz drops.
# x=40 z=4 (ripe) and x=41 z=6 (young) are inside the arena's wet plot and
# unused by the other phases.
say "nether quartz crop: nether_quartz_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
NETHER_QUARTZ_CROP=$MOD:nether_quartz_crop
NETHER_QUARTZ_ESSENCE=$MOD:nether_quartz_essence
NETHER_QUARTZ_SEEDS=$MOD:nether_quartz_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 40 120 4 minecraft:farmland[moisture=7]"
ctl wait 4
planted_nq=$(plant 40 4 "$NETHER_QUARTZ_SEEDS" "$NETHER_QUARTZ_CROP")
echo "nether_quartz_seeds on farmland -> $planted_nq"
case "$planted_nq" in "$NETHER_QUARTZ_CROP"*) ;; *) fail "nether_quartz_seeds did not place its crop: $planted_nq" ;; esac
assert_prop "$planted_nq" age 0
end "gamerule random_tick_speed 400"
nqgrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 40 120 4 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    nq_age=$(age_at 40 121 4)
    if [ "$nq_age" = 7 ]; then nqgrown=$i; break; fi
    # Same replant-on-loss guard as the other crops (run 49658813950).
    if [ -z "$nq_age" ] && [ "$(block_name 40 121 4)" != "$NETHER_QUARTZ_CROP" ]; then
        echo "nether quartz crop missing at poll $i (block $(block_name 40 121 4)); replanting"
        end "setblock 40 120 4 minecraft:farmland[moisture=7]" >/dev/null
        planted_nq=$(plant 40 4 "$NETHER_QUARTZ_SEEDS" "$NETHER_QUARTZ_CROP")
        case "$planted_nq" in "$NETHER_QUARTZ_CROP"*) ;; *) fail "nether_quartz_seeds did not replant its crop: $planted_nq" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$nqgrown" -gt 0 ] || fail "the nether quartz crop did not reach age 7 under random ticks (age $nq_age, block $(block_state 40 121 4))"
echo "nether quartz growth PASS after $((nqgrown * 20)) ticks: age 0->7"
# The visual check, inside this same leg: frame the grown crop, capture one
# screenshot; the hosted e2e-shots artifact exports it and it is read-open
# locally afterwards (verdict + sha256 recorded, PNG deleted).
SHOT_DIR=${SHOT_DIR:-$PORT/e2e-shots}
mkdir -p "$SHOT_DIR"
ctl tp 40.5 121 5.5 >/dev/null
ctl wait 3 >/dev/null
ctl look-at 40.5 121.4 4.5 >/dev/null
ctl wait 3 >/dev/null
if ctl screenshot "$SHOT_DIR/nether-quartz-crop-age7.png" >/dev/null 2>&1; then
    echo "screenshot: nether-quartz-crop-age7.png ($(stat -c %s "$SHOT_DIR/nether-quartz-crop-age7.png") bytes)"
else
    echo "screenshot FAILED: ctl screenshot returned non-zero; no visual claim"
fi
broken=$(break_crop 40 4) || { echo "break reply: $broken"; fail "cannot break the ripe nether quartz crop"; }
echo "$broken" | jq -c '{scenario:"nether_quartz age=7",block,block_before,drops}'
nq_essence=$(echo "$broken" | jq -r --arg i "$NETHER_QUARTZ_ESSENCE" '.drops[$i] // 0')
nq_seeds=$(echo "$broken" | jq -r --arg i "$NETHER_QUARTZ_SEEDS" '.drops[$i] // 0')
nq_items=$(echo "$broken" | jq -r '.drops["minecraft:quartz"] // 0')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the nether quartz age-7 crop dropped no nether_quartz_essence"
    [ "$nq_essence" = 0 ] || fail "the nether quartz age-7 crop dropped $nq_essence nether_quartz_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$nq_essence" -ge 1 ] || fail "the nether quartz age-7 crop dropped $nq_essence nether_quartz_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$nq_seeds" -ge 1 ] || fail "the nether quartz age-7 crop dropped $nq_seeds nether_quartz_seeds"
[ "$nq_items" = 0 ] || fail "the nether quartz crop dropped $nq_items quartz items, expected the jar's nether_quartz_essence"
echo "nether quartz loot PASS: age 7 -> $nq_essence nether_quartz_essence + $nq_seeds nether_quartz_seeds, 0 quartz items"
ctl setblock 41 121 6 "$NETHER_QUARTZ_CROP[age=0]" >/dev/null || fail "setblock young nether quartz crop"
ctl wait 6
broken=$(break_crop 41 6) || { echo "break reply: $broken"; fail "cannot break the young nether quartz crop"; }
echo "$broken" | jq -c '{scenario:"nether_quartz age=0",block,block_before,drops}'
nqy_essence=$(echo "$broken" | jq -r --arg i "$NETHER_QUARTZ_ESSENCE" '.drops[$i] // 0')
nqy_seeds=$(echo "$broken" | jq -r --arg i "$NETHER_QUARTZ_SEEDS" '.drops[$i] // 0')
[ "$nqy_essence" = 0 ] || fail "the young nether quartz crop dropped $nqy_essence nether_quartz_essence, expected 0"
[ "$nqy_seeds" -ge 1 ] || fail "the young nether quartz crop dropped $nqy_seeds nether_quartz_seeds"
echo "nether quartz young PASS: age 0 -> 0 nether_quartz_essence + $nqy_seeds nether_quartz_seeds"
ctl command "gamemode creative @s" >/dev/null

# ---------------------------------------------------------- obsidian crop (slice 17)
# The third tier-3 crop, same generic MysticalCropBlock formula
# (gate-obsidiancrop.log): its material is the ITEM minecraft:obsidian
# (ModCrops.java:57), its tier is THREE (so its seed recipe's essence is
# tertium, CropComponentIngredient:70), and its harvest item is
# obsidian_essence, never an obsidian block. Placed before the iron/copper/
# amethyst/coal/deepslate/ice/wood/stone/dirt phases so SELFTEST=1 fails here
# first, naming the obsidian drops.
# x=42/41 z=4 are inside the arena's wet plot and unused by the other phases.
say "obsidian crop: obsidian_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
OBSIDIAN_CROP=$MOD:obsidian_crop
OBSIDIAN_ESSENCE=$MOD:obsidian_essence
OBSIDIAN_SEEDS=$MOD:obsidian_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 42 120 4 minecraft:farmland[moisture=7]"
ctl wait 4
planted_obsidian=$(plant 42 4 "$OBSIDIAN_SEEDS" "$OBSIDIAN_CROP")
echo "obsidian_seeds on farmland -> $planted_obsidian"
case "$planted_obsidian" in "$OBSIDIAN_CROP"*) ;; *) fail "obsidian_seeds did not place its crop: $planted_obsidian" ;; esac
assert_prop "$planted_obsidian" age 0
end "gamerule random_tick_speed 400"
obgrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 42 120 4 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    ob_age=$(age_at 42 121 4)
    if [ "$ob_age" = 7 ]; then obgrown=$i; break; fi
    # Same replant-on-loss guard as the other crops (run 49658813950).
    if [ -z "$ob_age" ] && [ "$(block_name 42 121 4)" != "$OBSIDIAN_CROP" ]; then
        echo "obsidian crop missing at poll $i (block $(block_name 42 121 4)); replanting"
        end "setblock 42 120 4 minecraft:farmland[moisture=7]" >/dev/null
        planted_obsidian=$(plant 42 4 "$OBSIDIAN_SEEDS" "$OBSIDIAN_CROP")
        case "$planted_obsidian" in "$OBSIDIAN_CROP"*) ;; *) fail "obsidian_seeds did not replant its crop: $planted_obsidian" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$obgrown" -gt 0 ] || fail "the obsidian crop did not reach age 7 under random ticks (age $ob_age, block $(block_state 42 121 4))"
echo "obsidian growth PASS after $((obgrown * 20)) ticks: age 0->7"
# The visual check, inside this same leg: frame the grown crop, capture one
# screenshot; the hosted e2e-shots artifact exports it and it is read-open
# locally afterwards (verdict + sha256 recorded, PNG deleted).
SHOT_DIR=${SHOT_DIR:-$PORT/e2e-shots}
mkdir -p "$SHOT_DIR"
ctl tp 41.5 121 4.5 >/dev/null
ctl wait 3 >/dev/null
ctl look-at 42.5 121.4 4.5 >/dev/null
ctl wait 3 >/dev/null
if ctl screenshot "$SHOT_DIR/obsidian-crop-age7.png" >/dev/null 2>&1; then
    echo "screenshot: obsidian-crop-age7.png ($(stat -c %s "$SHOT_DIR/obsidian-crop-age7.png") bytes)"
else
    echo "screenshot FAILED: ctl screenshot returned non-zero; no visual claim"
fi
broken=$(break_crop 42 4) || { echo "break reply: $broken"; fail "cannot break the ripe obsidian crop"; }
echo "$broken" | jq -c '{scenario:"obsidian age=7",block,block_before,drops}'
ob_essence=$(echo "$broken" | jq -r --arg i "$OBSIDIAN_ESSENCE" '.drops[$i] // 0')
ob_seeds=$(echo "$broken" | jq -r --arg i "$OBSIDIAN_SEEDS" '.drops[$i] // 0')
ob_blocks=$(echo "$broken" | jq -r '.drops["minecraft:obsidian"] // 0')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the obsidian age-7 crop dropped no obsidian_essence"
    [ "$ob_essence" = 0 ] || fail "the obsidian age-7 crop dropped $ob_essence obsidian_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$ob_essence" -ge 1 ] || fail "the obsidian age-7 crop dropped $ob_essence obsidian_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$ob_seeds" -ge 1 ] || fail "the obsidian age-7 crop dropped $ob_seeds obsidian_seeds"
[ "$ob_blocks" = 0 ] || fail "the obsidian crop dropped $ob_blocks obsidian blocks, expected the jar's obsidian_essence"
echo "obsidian loot PASS: age 7 -> $ob_essence obsidian_essence + $ob_seeds obsidian_seeds, 0 obsidian items"
ctl setblock 41 121 4 "$OBSIDIAN_CROP[age=0]" >/dev/null || fail "setblock young obsidian crop"
ctl wait 6
broken=$(break_crop 41 4) || { echo "break reply: $broken"; fail "cannot break the young obsidian crop"; }
echo "$broken" | jq -c '{scenario:"obsidian age=0",block,block_before,drops}'
oby_essence=$(echo "$broken" | jq -r --arg i "$OBSIDIAN_ESSENCE" '.drops[$i] // 0')
oby_seeds=$(echo "$broken" | jq -r --arg i "$OBSIDIAN_SEEDS" '.drops[$i] // 0')
[ "$oby_essence" = 0 ] || fail "the young obsidian crop dropped $oby_essence obsidian_essence, expected 0"
[ "$oby_seeds" -ge 1 ] || fail "the young obsidian crop dropped $oby_seeds obsidian_seeds"
echo "obsidian young PASS: age 0 -> 0 obsidian_essence + $oby_seeds obsidian_seeds"
ctl command "gamemode creative @s" >/dev/null

# ------------------------------------------------------------ iron crop (slice 16)
# The second tier-3 crop, same generic MysticalCropBlock formula
# (gate-ironcrop.log): its material is the TAG c:ingots/iron (ModCrops.java:52,
# declared by this package because 26.3 ships no c tags), its tier is THREE (so
# its seed recipe's essence is tertium, CropComponentIngredient:70), and its
# harvest item is iron_essence, never an iron ingot. Placed before the copper/
# amethyst/coal/deepslate/ice/wood/stone/dirt phases so SELFTEST=1 fails here
# first, naming the iron drops.
# x=46 z=4/5 are inside the arena's wet plot and unused by the other phases.
say "iron crop: iron_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
IRON_CROP=$MOD:iron_crop
IRON_ESSENCE=$MOD:iron_essence
IRON_SEEDS=$MOD:iron_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 46 120 4 minecraft:farmland[moisture=7]"
ctl wait 4
planted_iron=$(plant 46 4 "$IRON_SEEDS" "$IRON_CROP")
echo "iron_seeds on farmland -> $planted_iron"
case "$planted_iron" in "$IRON_CROP"*) ;; *) fail "iron_seeds did not place its crop: $planted_iron" ;; esac
assert_prop "$planted_iron" age 0
end "gamerule random_tick_speed 400"
irgrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 46 120 4 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    ir_age=$(age_at 46 121 4)
    if [ "$ir_age" = 7 ]; then irgrown=$i; break; fi
    # Same replant-on-loss guard as the other crops (run 49658813950).
    if [ -z "$ir_age" ] && [ "$(block_name 46 121 4)" != "$IRON_CROP" ]; then
        echo "iron crop missing at poll $i (block $(block_name 46 121 4)); replanting"
        end "setblock 46 120 4 minecraft:farmland[moisture=7]" >/dev/null
        planted_iron=$(plant 46 4 "$IRON_SEEDS" "$IRON_CROP")
        case "$planted_iron" in "$IRON_CROP"*) ;; *) fail "iron_seeds did not replant its crop: $planted_iron" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$irgrown" -gt 0 ] || fail "the iron crop did not reach age 7 under random ticks (age $ir_age, block $(block_state 46 121 4))"
echo "iron growth PASS after $((irgrown * 20)) ticks: age 0->7"
# The visual check, inside this same leg: frame the grown crop, capture one
# screenshot; the hosted e2e-shots artifact exports it and it is read-open
# locally afterwards (verdict + sha256 recorded, PNG deleted).
SHOT_DIR=${SHOT_DIR:-$PORT/e2e-shots}
mkdir -p "$SHOT_DIR"
ctl tp 45.5 121 4.5 >/dev/null
ctl wait 3 >/dev/null
ctl look-at 46.5 121.4 4.5 >/dev/null
ctl wait 3 >/dev/null
if ctl screenshot "$SHOT_DIR/iron-crop-age7.png" >/dev/null 2>&1; then
    echo "screenshot: iron-crop-age7.png ($(stat -c %s "$SHOT_DIR/iron-crop-age7.png") bytes)"
else
    echo "screenshot FAILED: ctl screenshot returned non-zero; no visual claim"
fi
broken=$(break_crop 46 4) || { echo "break reply: $broken"; fail "cannot break the ripe iron crop"; }
echo "$broken" | jq -c '{scenario:"iron age=7",block,block_before,drops}'
ir_essence=$(echo "$broken" | jq -r --arg i "$IRON_ESSENCE" '.drops[$i] // 0')
ir_seeds=$(echo "$broken" | jq -r --arg i "$IRON_SEEDS" '.drops[$i] // 0')
ir_ingots=$(echo "$broken" | jq -r '.drops["minecraft:iron_ingot"] // 0')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the iron age-7 crop dropped no iron_essence"
    [ "$ir_essence" = 0 ] || fail "the iron age-7 crop dropped $ir_essence iron_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$ir_essence" -ge 1 ] || fail "the iron age-7 crop dropped $ir_essence iron_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$ir_seeds" -ge 1 ] || fail "the iron age-7 crop dropped $ir_seeds iron_seeds"
[ "$ir_ingots" = 0 ] || fail "the iron crop dropped $ir_ingots iron ingots, expected the jar's iron_essence"
echo "iron loot PASS: age 7 -> $ir_essence iron_essence + $ir_seeds iron_seeds, 0 iron ingots"
ctl setblock 46 121 5 "$IRON_CROP[age=0]" >/dev/null || fail "setblock young iron crop"
ctl wait 6
broken=$(break_crop 46 5) || { echo "break reply: $broken"; fail "cannot break the young iron crop"; }
echo "$broken" | jq -c '{scenario:"iron age=0",block,block_before,drops}'
iry_essence=$(echo "$broken" | jq -r --arg i "$IRON_ESSENCE" '.drops[$i] // 0')
iry_seeds=$(echo "$broken" | jq -r --arg i "$IRON_SEEDS" '.drops[$i] // 0')
[ "$iry_essence" = 0 ] || fail "the young iron crop dropped $iry_essence iron_essence, expected 0"
[ "$iry_seeds" -ge 1 ] || fail "the young iron crop dropped $iry_seeds iron_seeds"
echo "iron young PASS: age 0 -> 0 iron_essence + $iry_seeds iron_seeds"
ctl command "gamemode creative @s" >/dev/null

# ---------------------------------------------------------- copper crop (slice 15)
# The first tier-3 crop, but the same generic MysticalCropBlock formula
# (gate-coppercrop.log): its material is the ITEM minecraft:copper_ingot
# (ModCrops.java:53), its tier is THREE (so its seed recipe's essence is
# tertium, CropComponentIngredient:70), and its harvest item is copper_essence,
# never a copper ingot. Placed before the amethyst/coal/deepslate/ice/wood/stone/
# dirt phases so SELFTEST=1 fails here first, naming the copper drops.
# x=44/45 z=4 are inside the arena's wet plot and unused by the other phases.
say "copper crop: copper_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
COPPER_CROP=$MOD:copper_crop
COPPER_ESSENCE=$MOD:copper_essence
COPPER_SEEDS=$MOD:copper_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 44 120 4 minecraft:farmland[moisture=7]"
ctl wait 4
planted_copper=$(plant 44 4 "$COPPER_SEEDS" "$COPPER_CROP")
echo "copper_seeds on farmland -> $planted_copper"
case "$planted_copper" in "$COPPER_CROP"*) ;; *) fail "copper_seeds did not place its crop: $planted_copper" ;; esac
assert_prop "$planted_copper" age 0
end "gamerule random_tick_speed 400"
cpgrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 44 120 4 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    cp_age=$(age_at 44 121 4)
    if [ "$cp_age" = 7 ]; then cpgrown=$i; break; fi
    # Same replant-on-loss guard as the other crops (run 49658813950).
    if [ -z "$cp_age" ] && [ "$(block_name 44 121 4)" != "$COPPER_CROP" ]; then
        echo "copper crop missing at poll $i (block $(block_name 44 121 4)); replanting"
        end "setblock 44 120 4 minecraft:farmland[moisture=7]" >/dev/null
        planted_copper=$(plant 44 4 "$COPPER_SEEDS" "$COPPER_CROP")
        case "$planted_copper" in "$COPPER_CROP"*) ;; *) fail "copper_seeds did not replant its crop: $planted_copper" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$cpgrown" -gt 0 ] || fail "the copper crop did not reach age 7 under random ticks (age $cp_age, block $(block_state 44 121 4))"
echo "copper growth PASS after $((cpgrown * 20)) ticks: age 0->7"
# The visual check, inside this same leg: frame the grown crop, capture one
# screenshot; the hosted e2e-shots artifact exports it and it is read-open
# locally afterwards (verdict + sha256 recorded, PNG deleted).
SHOT_DIR=${SHOT_DIR:-$PORT/e2e-shots}
mkdir -p "$SHOT_DIR"
ctl tp 45.5 121 4.5 >/dev/null
ctl wait 3 >/dev/null
ctl look-at 44.5 121.4 4.5 >/dev/null
ctl wait 3 >/dev/null
if ctl screenshot "$SHOT_DIR/copper-crop-age7.png" >/dev/null 2>&1; then
    echo "screenshot: copper-crop-age7.png ($(stat -c %s "$SHOT_DIR/copper-crop-age7.png") bytes)"
else
    echo "screenshot FAILED: ctl screenshot returned non-zero; no visual claim"
fi
broken=$(break_crop 44 4) || { echo "break reply: $broken"; fail "cannot break the ripe copper crop"; }
echo "$broken" | jq -c '{scenario:"copper age=7",block,block_before,drops}'
cp_essence=$(echo "$broken" | jq -r --arg i "$COPPER_ESSENCE" '.drops[$i] // 0')
cp_seeds=$(echo "$broken" | jq -r --arg i "$COPPER_SEEDS" '.drops[$i] // 0')
cp_ingots=$(echo "$broken" | jq -r '.drops["minecraft:copper_ingot"] // 0')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the copper age-7 crop dropped no copper_essence"
    [ "$cp_essence" = 0 ] || fail "the copper age-7 crop dropped $cp_essence copper_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$cp_essence" -ge 1 ] || fail "the copper age-7 crop dropped $cp_essence copper_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$cp_seeds" -ge 1 ] || fail "the copper age-7 crop dropped $cp_seeds copper_seeds"
[ "$cp_ingots" = 0 ] || fail "the copper crop dropped $cp_ingots copper ingots, expected the jar's copper_essence"
echo "copper loot PASS: age 7 -> $cp_essence copper_essence + $cp_seeds copper_seeds, 0 copper ingots"
ctl setblock 45 121 4 "$COPPER_CROP[age=0]" >/dev/null || fail "setblock young copper crop"
ctl wait 6
broken=$(break_crop 45 4) || { echo "break reply: $broken"; fail "cannot break the young copper crop"; }
echo "$broken" | jq -c '{scenario:"copper age=0",block,block_before,drops}'
cpy_essence=$(echo "$broken" | jq -r --arg i "$COPPER_ESSENCE" '.drops[$i] // 0')
cpy_seeds=$(echo "$broken" | jq -r --arg i "$COPPER_SEEDS" '.drops[$i] // 0')
[ "$cpy_essence" = 0 ] || fail "the young copper crop dropped $cpy_essence copper_essence, expected 0"
[ "$cpy_seeds" -ge 1 ] || fail "the young copper crop dropped $cpy_seeds copper_seeds"
echo "copper young PASS: age 0 -> 0 copper_essence + $cpy_seeds copper_seeds"
ctl command "gamemode creative @s" >/dev/null

# --------------------------------------------------------- amethyst crop (slice 14)
# The second tier-2 crop, but the same generic MysticalCropBlock formula
# (gate-amethystcrop.log): its material is the ITEM minecraft:amethyst_shard
# (ModCrops.java:41), its tier is TWO (so its seed recipe's essence is
# prudentium, CropComponentIngredient:70), and its harvest item is
# amethyst_essence, never an amethyst shard. Placed before the coal/deepslate/
# ice/wood/stone/dirt phases so SELFTEST=1 fails here first, naming the amethyst
# drops.
# x=42/43 z=5 are inside the arena's wet plot and unused by the other phases.
say "amethyst crop: amethyst_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
AMETHYST_CROP=$MOD:amethyst_crop
AMETHYST_ESSENCE=$MOD:amethyst_essence
AMETHYST_SEEDS=$MOD:amethyst_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 42 120 5 minecraft:farmland[moisture=7]"
ctl wait 4
planted_amethyst=$(plant 42 5 "$AMETHYST_SEEDS" "$AMETHYST_CROP")
echo "amethyst_seeds on farmland -> $planted_amethyst"
case "$planted_amethyst" in "$AMETHYST_CROP"*) ;; *) fail "amethyst_seeds did not place its crop: $planted_amethyst" ;; esac
assert_prop "$planted_amethyst" age 0
end "gamerule random_tick_speed 400"
amgrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 42 120 5 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    amage=$(age_at 42 121 5)
    if [ "$amage" = 7 ]; then amgrown=$i; break; fi
    # Same replant-on-loss guard as the other crops (run 49658813950).
    if [ -z "$amage" ] && [ "$(block_name 42 121 5)" != "$AMETHYST_CROP" ]; then
        echo "amethyst crop missing at poll $i (block $(block_name 42 121 5)); replanting"
        end "setblock 42 120 5 minecraft:farmland[moisture=7]" >/dev/null
        planted_amethyst=$(plant 42 5 "$AMETHYST_SEEDS" "$AMETHYST_CROP")
        case "$planted_amethyst" in "$AMETHYST_CROP"*) ;; *) fail "amethyst_seeds did not replant its crop: $planted_amethyst" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$amgrown" -gt 0 ] || fail "the amethyst crop did not reach age 7 under random ticks (age $amage, block $(block_state 42 121 5))"
echo "amethyst growth PASS after $((amgrown * 20)) ticks: age 0->7"
# The visual check, inside this same leg: frame the grown crop, capture one
# screenshot; the hosted e2e-shots artifact exports it and it is read-open
# locally afterwards (verdict + sha256 recorded, PNG deleted).
SHOT_DIR=${SHOT_DIR:-$PORT/e2e-shots}
mkdir -p "$SHOT_DIR"
ctl tp 43.5 121 5.5 >/dev/null
ctl wait 3 >/dev/null
ctl look-at 42.5 121.4 5.5 >/dev/null
ctl wait 3 >/dev/null
if ctl screenshot "$SHOT_DIR/amethyst-crop-age7.png" >/dev/null 2>&1; then
    echo "screenshot: amethyst-crop-age7.png ($(stat -c %s "$SHOT_DIR/amethyst-crop-age7.png") bytes)"
else
    echo "screenshot FAILED: ctl screenshot returned non-zero; no visual claim"
fi
broken=$(break_crop 42 5) || { echo "break reply: $broken"; fail "cannot break the ripe amethyst crop"; }
echo "$broken" | jq -c '{scenario:"amethyst age=7",block,block_before,drops}'
am_essence=$(echo "$broken" | jq -r --arg i "$AMETHYST_ESSENCE" '.drops[$i] // 0')
am_seeds=$(echo "$broken" | jq -r --arg i "$AMETHYST_SEEDS" '.drops[$i] // 0')
am_shards=$(echo "$broken" | jq -r '[.drops["minecraft:amethyst_shard"] // 0] | add')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the amethyst age-7 crop dropped no amethyst_essence"
    [ "$am_essence" = 0 ] || fail "the amethyst age-7 crop dropped $am_essence amethyst_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$am_essence" -ge 1 ] || fail "the amethyst age-7 crop dropped $am_essence amethyst_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$am_seeds" -ge 1 ] || fail "the amethyst age-7 crop dropped $am_seeds amethyst_seeds"
[ "$am_shards" = 0 ] || fail "the amethyst crop dropped $am_shards amethyst shards, expected the jar's amethyst_essence"
echo "amethyst loot PASS: age 7 -> $am_essence amethyst_essence + $am_seeds amethyst_seeds, 0 amethyst shards"
ctl setblock 43 121 5 "$AMETHYST_CROP[age=0]" >/dev/null || fail "setblock young amethyst crop"
ctl wait 6
broken=$(break_crop 43 5) || { echo "break reply: $broken"; fail "cannot break the young amethyst crop"; }
echo "$broken" | jq -c '{scenario:"amethyst age=0",block,block_before,drops}'
amy_essence=$(echo "$broken" | jq -r --arg i "$AMETHYST_ESSENCE" '.drops[$i] // 0')
amy_seeds=$(echo "$broken" | jq -r --arg i "$AMETHYST_SEEDS" '.drops[$i] // 0')
[ "$amy_essence" = 0 ] || fail "the young amethyst crop dropped $amy_essence amethyst_essence, expected 0"
[ "$amy_seeds" -ge 1 ] || fail "the young amethyst crop dropped $amy_seeds amethyst_seeds"
echo "amethyst young PASS: age 0 -> 0 amethyst_essence + $amy_seeds amethyst_seeds"
ctl command "gamemode creative @s" >/dev/null

# ------------------------------------------------------------ coal crop (slice 13)
# The first tier-2 crop, but the same generic MysticalCropBlock formula
# (gate-coalcrop.log): its material is the ITEM minecraft:coal (ModCrops.java:38),
# its tier is TWO (so its seed recipe's essence is prudentium,
# CropComponentIngredient:70), and its harvest item is coal_essence, never a coal
# item. Placed before the deepslate/ice/wood/stone/dirt phases so SELFTEST=1
# fails here first, naming the coal drops.
# x=40/41 z=5 are inside the arena's wet plot and unused by the other phases.
say "coal crop: coal_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
COAL_CROP=$MOD:coal_crop
COAL_ESSENCE=$MOD:coal_essence
COAL_SEEDS=$MOD:coal_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 40 120 5 minecraft:farmland[moisture=7]"
ctl wait 4
planted_coal=$(plant 40 5 "$COAL_SEEDS" "$COAL_CROP")
echo "coal_seeds on farmland -> $planted_coal"
case "$planted_coal" in "$COAL_CROP"*) ;; *) fail "coal_seeds did not place its crop: $planted_coal" ;; esac
assert_prop "$planted_coal" age 0
end "gamerule random_tick_speed 400"
cgrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 40 120 5 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    cage=$(age_at 40 121 5)
    if [ "$cage" = 7 ]; then cgrown=$i; break; fi
    # Same replant-on-loss guard as the other crops (run 49658813950).
    if [ -z "$cage" ] && [ "$(block_name 40 121 5)" != "$COAL_CROP" ]; then
        echo "coal crop missing at poll $i (block $(block_name 40 121 5)); replanting"
        end "setblock 40 120 5 minecraft:farmland[moisture=7]" >/dev/null
        planted_coal=$(plant 40 5 "$COAL_SEEDS" "$COAL_CROP")
        case "$planted_coal" in "$COAL_CROP"*) ;; *) fail "coal_seeds did not replant its crop: $planted_coal" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$cgrown" -gt 0 ] || fail "the coal crop did not reach age 7 under random ticks (age $cage, block $(block_state 40 121 5))"
echo "coal growth PASS after $((cgrown * 20)) ticks: age 0->7"
# The visual check, inside this same leg: frame the grown crop, capture one
# screenshot; the hosted e2e-shots artifact exports it and it is read-open
# locally afterwards (verdict + sha256 recorded, PNG deleted).
SHOT_DIR=${SHOT_DIR:-$PORT/e2e-shots}
mkdir -p "$SHOT_DIR"
ctl tp 41.5 121 5.5 >/dev/null
ctl wait 3 >/dev/null
ctl look-at 40.5 121.4 5.5 >/dev/null
ctl wait 3 >/dev/null
if ctl screenshot "$SHOT_DIR/coal-crop-age7.png" >/dev/null 2>&1; then
    echo "screenshot: coal-crop-age7.png ($(stat -c %s "$SHOT_DIR/coal-crop-age7.png") bytes)"
else
    echo "screenshot FAILED: ctl screenshot returned non-zero; no visual claim"
fi
broken=$(break_crop 40 5) || { echo "break reply: $broken"; fail "cannot break the ripe coal crop"; }
echo "$broken" | jq -c '{scenario:"coal age=7",block,block_before,drops}'
c_essence=$(echo "$broken" | jq -r --arg i "$COAL_ESSENCE" '.drops[$i] // 0')
c_seeds=$(echo "$broken" | jq -r --arg i "$COAL_SEEDS" '.drops[$i] // 0')
c_coal=$(echo "$broken" | jq -r '[.drops["minecraft:coal"] // 0, .drops["minecraft:charcoal"] // 0] | add')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the coal age-7 crop dropped no coal_essence"
    [ "$c_essence" = 0 ] || fail "the coal age-7 crop dropped $c_essence coal_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$c_essence" -ge 1 ] || fail "the coal age-7 crop dropped $c_essence coal_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$c_seeds" -ge 1 ] || fail "the coal age-7 crop dropped $c_seeds coal_seeds"
[ "$c_coal" = 0 ] || fail "the coal crop dropped $c_coal coal items, expected the jar's coal_essence"
echo "coal loot PASS: age 7 -> $c_essence coal_essence + $c_seeds coal_seeds, 0 coal items"
ctl setblock 41 121 5 "$COAL_CROP[age=0]" >/dev/null || fail "setblock young coal crop"
ctl wait 6
broken=$(break_crop 41 5) || { echo "break reply: $broken"; fail "cannot break the young coal crop"; }
echo "$broken" | jq -c '{scenario:"coal age=0",block,block_before,drops}'
cy_essence=$(echo "$broken" | jq -r --arg i "$COAL_ESSENCE" '.drops[$i] // 0')
cy_seeds=$(echo "$broken" | jq -r --arg i "$COAL_SEEDS" '.drops[$i] // 0')
[ "$cy_essence" = 0 ] || fail "the young coal crop dropped $cy_essence coal_essence, expected 0"
[ "$cy_seeds" -ge 1 ] || fail "the young coal crop dropped $cy_seeds coal_seeds"
echo "coal young PASS: age 0 -> 0 coal_essence + $cy_seeds coal_seeds"
ctl command "gamemode creative @s" >/dev/null

# --------------------------------------------------------- deepslate crop (slice 12)
# Same generic MysticalCropBlock shape as stone/dirt/wood/ice
# (gate-deepslatecrop.log): its material is the ITEM minecraft:deepslate
# (ModCrops.java:33), and its harvest item is deepslate_essence, never a
# deepslate block. Placed before the ice phase so SELFTEST=1 fails here first,
# naming the deepslate drops.
# x=43 is inside the arena's wet plot (water at 43 120 4 reaches 4 blocks).
say "deepslate crop: deepslate_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
DEEPSLATE_CROP=$MOD:deepslate_crop
DEEPSLATE_ESSENCE=$MOD:deepslate_essence
DEEPSLATE_SEEDS=$MOD:deepslate_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 43 120 2 minecraft:farmland[moisture=7]"
ctl wait 4
planted_deepslate=$(plant 43 2 "$DEEPSLATE_SEEDS" "$DEEPSLATE_CROP")
echo "deepslate_seeds on farmland -> $planted_deepslate"
case "$planted_deepslate" in "$DEEPSLATE_CROP"*) ;; *) fail "deepslate_seeds did not place its crop: $planted_deepslate" ;; esac
assert_prop "$planted_deepslate" age 0
end "gamerule random_tick_speed 400"
dlgrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 43 120 2 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    dlage=$(age_at 43 121 2)
    if [ "$dlage" = 7 ]; then dlgrown=$i; break; fi
    # Same replant-on-loss guard as the stone/dirt/wood/ice crops (run 49658813950).
    if [ -z "$dlage" ] && [ "$(block_name 43 121 2)" != "$DEEPSLATE_CROP" ]; then
        echo "deepslate crop missing at poll $i (block $(block_name 43 121 2)); replanting"
        end "setblock 43 120 2 minecraft:farmland[moisture=7]" >/dev/null
        planted_deepslate=$(plant 43 2 "$DEEPSLATE_SEEDS" "$DEEPSLATE_CROP")
        case "$planted_deepslate" in "$DEEPSLATE_CROP"*) ;; *) fail "deepslate_seeds did not replant its crop: $planted_deepslate" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$dlgrown" -gt 0 ] || fail "the deepslate crop did not reach age 7 under random ticks (age $dlage, block $(block_state 43 121 2))"
echo "deepslate growth PASS after $((dlgrown * 20)) ticks: age 0->7"
# The visual check, inside this same leg: frame the grown crop, capture one
# screenshot; the hosted e2e-shots artifact exports it and it is read-open
# locally afterwards (verdict + sha256 recorded, PNG deleted).
SHOT_DIR=${SHOT_DIR:-$PORT/e2e-shots}
mkdir -p "$SHOT_DIR"
ctl tp 42.5 121 2.5 >/dev/null
ctl wait 3 >/dev/null
ctl look-at 43.5 121.4 2.5 >/dev/null
ctl wait 3 >/dev/null
if ctl screenshot "$SHOT_DIR/deepslate-crop-age7.png" >/dev/null 2>&1; then
    echo "screenshot: deepslate-crop-age7.png ($(stat -c %s "$SHOT_DIR/deepslate-crop-age7.png") bytes)"
else
    echo "screenshot FAILED: ctl screenshot returned non-zero; no visual claim"
fi
broken=$(break_crop 43 2) || { echo "break reply: $broken"; fail "cannot break the ripe deepslate crop"; }
echo "$broken" | jq -c '{scenario:"deepslate age=7",block,block_before,drops}'
dl_essence=$(echo "$broken" | jq -r --arg i "$DEEPSLATE_ESSENCE" '.drops[$i] // 0')
dl_seeds=$(echo "$broken" | jq -r --arg i "$DEEPSLATE_SEEDS" '.drops[$i] // 0')
dl_blocks=$(echo "$broken" | jq -r '[.drops["minecraft:deepslate"] // 0, .drops["minecraft:cobbled_deepslate"] // 0] | add')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the deepslate age-7 crop dropped no deepslate_essence"
    [ "$dl_essence" = 0 ] || fail "the deepslate age-7 crop dropped $dl_essence deepslate_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$dl_essence" -ge 1 ] || fail "the deepslate age-7 crop dropped $dl_essence deepslate_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$dl_seeds" -ge 1 ] || fail "the deepslate age-7 crop dropped $dl_seeds deepslate_seeds"
[ "$dl_blocks" = 0 ] || fail "the deepslate crop dropped $dl_blocks deepslate items, expected the jar's deepslate_essence"
echo "deepslate loot PASS: age 7 -> $dl_essence deepslate_essence + $dl_seeds deepslate_seeds, 0 deepslate items"
ctl setblock 43 121 3 "$DEEPSLATE_CROP[age=0]" >/dev/null || fail "setblock young deepslate crop"
ctl wait 6
broken=$(break_crop 43 3) || { echo "break reply: $broken"; fail "cannot break the young deepslate crop"; }
echo "$broken" | jq -c '{scenario:"deepslate age=0",block,block_before,drops}'
dly_essence=$(echo "$broken" | jq -r --arg i "$DEEPSLATE_ESSENCE" '.drops[$i] // 0')
dly_seeds=$(echo "$broken" | jq -r --arg i "$DEEPSLATE_SEEDS" '.drops[$i] // 0')
[ "$dly_essence" = 0 ] || fail "the young deepslate crop dropped $dly_essence deepslate_essence, expected 0"
[ "$dly_seeds" -ge 1 ] || fail "the young deepslate crop dropped $dly_seeds deepslate_seeds"
echo "deepslate young PASS: age 0 -> 0 deepslate_essence + $dly_seeds deepslate_seeds"
ctl command "gamemode creative @s" >/dev/null

# -------------------------------------------------------------- ice crop (slice 11)
# Same generic MysticalCropBlock shape as stone/dirt/wood (gate-icecrop.log): its
# material is the ITEM minecraft:ice (ModCrops.java:32), and its harvest item is
# ice_essence, never an ice block. Placed before the wood phase so SELFTEST=1
# fails here first, naming the ice drops.
# x=44 is inside the arena's wet plot (water at 43 120 4 reaches 4 blocks).
say "ice crop: ice_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
ICE_CROP=$MOD:ice_crop
ICE_ESSENCE=$MOD:ice_essence
ICE_SEEDS=$MOD:ice_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 44 120 2 minecraft:farmland[moisture=7]"
ctl wait 4
planted_ice=$(plant 44 2 "$ICE_SEEDS" "$ICE_CROP")
echo "ice_seeds on farmland -> $planted_ice"
case "$planted_ice" in "$ICE_CROP"*) ;; *) fail "ice_seeds did not place its crop: $planted_ice" ;; esac
assert_prop "$planted_ice" age 0
end "gamerule random_tick_speed 400"
igrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 44 120 2 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    iage=$(age_at 44 121 2)
    if [ "$iage" = 7 ]; then igrown=$i; break; fi
    # Same replant-on-loss guard as the stone/dirt/wood crops (run 49658813950).
    if [ -z "$iage" ] && [ "$(block_name 44 121 2)" != "$ICE_CROP" ]; then
        echo "ice crop missing at poll $i (block $(block_name 44 121 2)); replanting"
        end "setblock 44 120 2 minecraft:farmland[moisture=7]" >/dev/null
        planted_ice=$(plant 44 2 "$ICE_SEEDS" "$ICE_CROP")
        case "$planted_ice" in "$ICE_CROP"*) ;; *) fail "ice_seeds did not replant its crop: $planted_ice" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$igrown" -gt 0 ] || fail "the ice crop did not reach age 7 under random ticks (age $iage, block $(block_state 44 121 2))"
echo "ice growth PASS after $((igrown * 20)) ticks: age 0->7"
# The visual check, inside this same leg: frame the grown crop, capture one
# screenshot; the hosted e2e-shots artifact exports it and it is read-open
# locally afterwards (verdict + sha256 recorded, PNG deleted).
SHOT_DIR=${SHOT_DIR:-$PORT/e2e-shots}
mkdir -p "$SHOT_DIR"
ctl tp 43.5 121 2.5 >/dev/null
ctl wait 3 >/dev/null
ctl look-at 44.5 121.4 2.5 >/dev/null
ctl wait 3 >/dev/null
if ctl screenshot "$SHOT_DIR/ice-crop-age7.png" >/dev/null 2>&1; then
    echo "screenshot: ice-crop-age7.png ($(stat -c %s "$SHOT_DIR/ice-crop-age7.png") bytes)"
else
    echo "screenshot FAILED: ctl screenshot returned non-zero; no visual claim"
fi
broken=$(break_crop 44 2) || { echo "break reply: $broken"; fail "cannot break the ripe ice crop"; }
echo "$broken" | jq -c '{scenario:"ice age=7",block,block_before,drops}'
i_essence=$(echo "$broken" | jq -r --arg i "$ICE_ESSENCE" '.drops[$i] // 0')
i_seeds=$(echo "$broken" | jq -r --arg i "$ICE_SEEDS" '.drops[$i] // 0')
i_ice=$(echo "$broken" | jq -r '[.drops["minecraft:ice"] // 0, .drops["minecraft:packed_ice"] // 0, .drops["minecraft:blue_ice"] // 0] | add')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the ice age-7 crop dropped no ice_essence"
    [ "$i_essence" = 0 ] || fail "the ice age-7 crop dropped $i_essence ice_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$i_essence" -ge 1 ] || fail "the ice age-7 crop dropped $i_essence ice_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$i_seeds" -ge 1 ] || fail "the ice age-7 crop dropped $i_seeds ice_seeds"
[ "$i_ice" = 0 ] || fail "the ice crop dropped $i_ice ice items, expected the jar's ice_essence"
echo "ice loot PASS: age 7 -> $i_essence ice_essence + $i_seeds ice_seeds, 0 ice items"
ctl setblock 44 121 3 "$ICE_CROP[age=0]" >/dev/null || fail "setblock young ice crop"
ctl wait 6
broken=$(break_crop 44 3) || { echo "break reply: $broken"; fail "cannot break the young ice crop"; }
echo "$broken" | jq -c '{scenario:"ice age=0",block,block_before,drops}'
iy_essence=$(echo "$broken" | jq -r --arg i "$ICE_ESSENCE" '.drops[$i] // 0')
iy_seeds=$(echo "$broken" | jq -r --arg i "$ICE_SEEDS" '.drops[$i] // 0')
[ "$iy_essence" = 0 ] || fail "the young ice crop dropped $iy_essence ice_essence, expected 0"
[ "$iy_seeds" -ge 1 ] || fail "the young ice crop dropped $iy_seeds ice_seeds"
echo "ice young PASS: age 0 -> 0 ice_essence + $iy_seeds ice_seeds"
ctl command "gamemode creative @s" >/dev/null

# ------------------------------------------------------------- wood crop (slice 10)
# Same generic MysticalCropBlock shape as stone/dirt (gate-woodcrop.log): its
# material is the TAG #minecraft:logs, and its harvest item is wood_essence, never
# a log. Placed before the stone phase so SELFTEST=1 fails here first, naming the
# wood drops.
# x=45, not 48: the arena's wet farmland is the 40..46 plot around the water at
# 43 120 4, and run 49900205193 failed "cannot break the young wood crop" at
# x=48 - outside the 4-block water scan the farmland dried to dirt, the crop
# above popped, and the break hit air. Inside the plot the ground stays wet.
say "wood crop: wood_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
WOOD_CROP=$MOD:wood_crop
WOOD_ESSENCE=$MOD:wood_essence
WOOD_SEEDS=$MOD:wood_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 45 120 2 minecraft:farmland[moisture=7]"
ctl wait 4
planted_wood=$(plant 45 2 "$WOOD_SEEDS" "$WOOD_CROP")
echo "wood_seeds on farmland -> $planted_wood"
case "$planted_wood" in "$WOOD_CROP"*) ;; *) fail "wood_seeds did not place its crop: $planted_wood" ;; esac
assert_prop "$planted_wood" age 0
end "gamerule random_tick_speed 400"
wgrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 45 120 2 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    wage=$(age_at 45 121 2)
    if [ "$wage" = 7 ]; then wgrown=$i; break; fi
    # Same replant-on-loss guard as the stone/dirt crops (run 49658813950).
    if [ -z "$wage" ] && [ "$(block_name 45 121 2)" != "$WOOD_CROP" ]; then
        echo "wood crop missing at poll $i (block $(block_name 45 121 2)); replanting"
        end "setblock 45 120 2 minecraft:farmland[moisture=7]" >/dev/null
        planted_wood=$(plant 45 2 "$WOOD_SEEDS" "$WOOD_CROP")
        case "$planted_wood" in "$WOOD_CROP"*) ;; *) fail "wood_seeds did not replant its crop: $planted_wood" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$wgrown" -gt 0 ] || fail "the wood crop did not reach age 7 under random ticks (age $wage, block $(block_state 45 121 2))"
echo "wood growth PASS after $((wgrown * 20)) ticks: age 0->7"
# The visual check, inside this same leg: frame the grown crop, capture one
# screenshot; the hosted e2e-shots artifact exports it and it is read-open
# locally afterwards (verdict + sha256 recorded, PNG deleted).
SHOT_DIR=${SHOT_DIR:-$PORT/e2e-shots}
mkdir -p "$SHOT_DIR"
ctl tp 44.5 121 2.5 >/dev/null
ctl wait 3 >/dev/null
ctl look-at 45.5 121.4 2.5 >/dev/null
ctl wait 3 >/dev/null
if ctl screenshot "$SHOT_DIR/wood-crop-age7.png" >/dev/null 2>&1; then
    echo "screenshot: wood-crop-age7.png ($(stat -c %s "$SHOT_DIR/wood-crop-age7.png") bytes)"
else
    echo "screenshot FAILED: ctl screenshot returned non-zero; no visual claim"
fi
broken=$(break_crop 45 2) || { echo "break reply: $broken"; fail "cannot break the ripe wood crop"; }
echo "$broken" | jq -c '{scenario:"wood age=7",block,block_before,drops}'
w_essence=$(echo "$broken" | jq -r --arg i "$WOOD_ESSENCE" '.drops[$i] // 0')
w_seeds=$(echo "$broken" | jq -r --arg i "$WOOD_SEEDS" '.drops[$i] // 0')
w_logs=$(echo "$broken" | jq -r '[.drops | to_entries[] | select(.key | endswith("_log")) | .value] | add // 0')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the wood age-7 crop dropped no wood_essence"
    [ "$w_essence" = 0 ] || fail "the wood age-7 crop dropped $w_essence wood_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$w_essence" -ge 1 ] || fail "the wood age-7 crop dropped $w_essence wood_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$w_seeds" -ge 1 ] || fail "the wood age-7 crop dropped $w_seeds wood_seeds"
[ "$w_logs" = 0 ] || fail "the wood crop dropped $w_logs log items, expected the jar's wood_essence"
echo "wood loot PASS: age 7 -> $w_essence wood_essence + $w_seeds wood_seeds, 0 logs"
ctl setblock 45 121 3 "$WOOD_CROP[age=0]" >/dev/null || fail "setblock young wood crop"
ctl wait 6
broken=$(break_crop 45 3) || { echo "break reply: $broken"; fail "cannot break the young wood crop"; }
echo "$broken" | jq -c '{scenario:"wood age=0",block,block_before,drops}'
wy_essence=$(echo "$broken" | jq -r --arg i "$WOOD_ESSENCE" '.drops[$i] // 0')
wy_seeds=$(echo "$broken" | jq -r --arg i "$WOOD_SEEDS" '.drops[$i] // 0')
[ "$wy_essence" = 0 ] || fail "the young wood crop dropped $wy_essence wood_essence, expected 0"
[ "$wy_seeds" -ge 1 ] || fail "the young wood crop dropped $wy_seeds wood_seeds"
echo "wood young PASS: age 0 -> 0 wood_essence + $wy_seeds wood_seeds"
ctl command "gamemode creative @s" >/dev/null

# ------------------------------------------------------------- stone crop (slice 8)
# The generic MysticalCropBlock formula (gate-stonecrop.log): on plain
# farmland a ripe stone crop drops exactly its essence item (stone_essence,
# not its crafting material minecraft:stone) and one seed. Placed before the
# inferium harvest phase so SELFTEST=1 fails here, naming the stone drops.
say "stone crop: stone_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
STONE_CROP=$MOD:stone_crop
STONE_ESSENCE=$MOD:stone_essence
STONE_SEEDS=$MOD:stone_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 46 120 2 minecraft:farmland[moisture=7]"
ctl wait 4
planted_stone=$(plant 46 2 "$STONE_SEEDS" "$STONE_CROP")
echo "stone_seeds on farmland -> $planted_stone"
case "$planted_stone" in "$STONE_CROP"*) ;; *) fail "stone_seeds did not place its crop: $planted_stone" ;; esac
assert_prop "$planted_stone" age 0
end "gamerule random_tick_speed 400"
sgrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "fill 40 120 2 46 120 6 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    hydrate
    sage=$(age_at 46 121 2)
    if [ "$sage" = 7 ]; then sgrown=$i; break; fi
    # Run 49658813950's SELFTEST leg: the corner crop vanished under the
    # repeated farmland fills (age read empty) while the default leg grew
    # it in 200 ticks. Replant on loss instead of polling a missing crop.
    if [ -z "$sage" ] && [ "$(block_name 46 121 2)" != "$STONE_CROP" ]; then
        echo "stone crop missing at poll $i (block $(block_name 46 121 2)); replanting"
        end "setblock 46 120 2 minecraft:farmland[moisture=7]" >/dev/null
        planted_stone=$(plant 46 2 "$STONE_SEEDS" "$STONE_CROP")
        case "$planted_stone" in "$STONE_CROP"*) ;; *) fail "stone_seeds did not replant its crop: $planted_stone" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$sgrown" -gt 0 ] || fail "the stone crop did not reach age 7 under random ticks (age $sage, block $(block_state 46 121 2))"
echo "stone growth PASS after $((sgrown * 20)) ticks: age 0->7"
broken=$(break_crop 46 2) || fail "cannot break the ripe stone crop"
echo "$broken" | jq -c '{scenario:"stone age=7",block,block_before,drops}'
s_essence=$(echo "$broken" | jq -r --arg i "$STONE_ESSENCE" '.drops[$i] // 0')
s_seeds=$(echo "$broken" | jq -r --arg i "$STONE_SEEDS" '.drops[$i] // 0')
s_stone=$(echo "$broken" | jq -r '.drops["minecraft:stone"] // 0')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the stone age-7 crop dropped no stone_essence"
    [ "$s_essence" = 0 ] || fail "the stone age-7 crop dropped $s_essence stone_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$s_essence" -ge 1 ] || fail "the stone age-7 crop dropped $s_essence stone_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$s_seeds" -ge 1 ] || fail "the stone age-7 crop dropped $s_seeds stone_seeds"
[ "$s_stone" = 0 ] || fail "the stone crop dropped $s_stone minecraft:stone (its crafting material), expected the jar's stone_essence"
echo "stone loot PASS: age 7 -> $s_essence stone_essence + $s_seeds stone_seeds, 0 minecraft:stone"
ctl setblock 46 121 3 "$STONE_CROP[age=0]" >/dev/null || fail "setblock young stone crop"
ctl wait 6
broken=$(break_crop 46 3) || fail "cannot break the young stone crop"
echo "$broken" | jq -c '{scenario:"stone age=0",block,block_before,drops}'
sy_essence=$(echo "$broken" | jq -r --arg i "$STONE_ESSENCE" '.drops[$i] // 0')
sy_seeds=$(echo "$broken" | jq -r --arg i "$STONE_SEEDS" '.drops[$i] // 0')
[ "$sy_essence" = 0 ] || fail "the young stone crop dropped $sy_essence stone_essence, expected 0"
[ "$sy_seeds" -ge 1 ] || fail "the young stone crop dropped $sy_seeds stone_seeds"
echo "stone young PASS: age 0 -> 0 stone_essence + $sy_seeds stone_seeds"
ctl command "gamemode creative @s" >/dev/null

# ------------------------------------------------------------- dirt crop (slice 9)
# Same generic MysticalCropBlock shape as stone (gate-dirtcrop.log): its harvest
# item is dirt_essence, not its crafting material minecraft:dirt. Placed before
# the inferium harvest phase so SELFTEST=1 fails here, naming the dirt drops.
say "dirt crop: dirt_seeds plant on farmland[moisture=7], grow to age 7, break ripe"
DIRT_CROP=$MOD:dirt_crop
DIRT_ESSENCE=$MOD:dirt_essence
DIRT_SEEDS=$MOD:dirt_seeds
ctl command "gamemode survival @s" >/dev/null
end "setblock 47 120 2 minecraft:farmland[moisture=7]"
ctl wait 4
planted_dirt=$(plant 47 2 "$DIRT_SEEDS" "$DIRT_CROP")
echo "dirt_seeds on farmland -> $planted_dirt"
case "$planted_dirt" in "$DIRT_CROP"*) ;; *) fail "dirt_seeds did not place its crop: $planted_dirt" ;; esac
assert_prop "$planted_dirt" age 0
end "gamerule random_tick_speed 400"
dgrown=0
for i in $(seq 1 90); do
    ctl wait 20 >/dev/null
    end "setblock 47 120 2 minecraft:farmland[moisture=7]" >/dev/null 2>&1 || true
    dage=$(age_at 47 121 2)
    if [ "$dage" = 7 ]; then dgrown=$i; break; fi
    # Same replant-on-loss guard as the stone crop (run 49658813950).
    if [ -z "$dage" ] && [ "$(block_name 47 121 2)" != "$DIRT_CROP" ]; then
        echo "dirt crop missing at poll $i (block $(block_name 47 121 2)); replanting"
        end "setblock 47 120 2 minecraft:farmland[moisture=7]" >/dev/null
        planted_dirt=$(plant 47 2 "$DIRT_SEEDS" "$DIRT_CROP")
        case "$planted_dirt" in "$DIRT_CROP"*) ;; *) fail "dirt_seeds did not replant its crop: $planted_dirt" ;; esac
    fi
done
end "gamerule random_tick_speed 0"
[ "$dgrown" -gt 0 ] || fail "the dirt crop did not reach age 7 under random ticks (age $dage, block $(block_state 47 121 2))"
echo "dirt growth PASS after $((dgrown * 20)) ticks: age 0->7"
broken=$(break_crop 47 2) || fail "cannot break the ripe dirt crop"
echo "$broken" | jq -c '{scenario:"dirt age=7",block,block_before,drops}'
d_essence=$(echo "$broken" | jq -r --arg i "$DIRT_ESSENCE" '.drops[$i] // 0')
d_seeds=$(echo "$broken" | jq -r --arg i "$DIRT_SEEDS" '.drops[$i] // 0')
d_dirt=$(echo "$broken" | jq -r '.drops["minecraft:dirt"] // 0')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the dirt age-7 crop dropped no dirt_essence"
    [ "$d_essence" = 0 ] || fail "the dirt age-7 crop dropped $d_essence dirt_essence (selftest expects 0); observed drops: $(echo "$broken" | jq -c '.drops')"
else
    [ "$d_essence" -ge 1 ] || fail "the dirt age-7 crop dropped $d_essence dirt_essence: $(echo "$broken" | jq -c '.drops')"
fi
[ "$d_seeds" -ge 1 ] || fail "the dirt age-7 crop dropped $d_seeds dirt_seeds"
[ "$d_dirt" = 0 ] || fail "the dirt crop dropped $d_dirt minecraft:dirt (its crafting material), expected the jar's dirt_essence"
echo "dirt loot PASS: age 7 -> $d_essence dirt_essence + $d_seeds dirt_seeds, 0 minecraft:dirt"
ctl setblock 47 121 3 "$DIRT_CROP[age=0]" >/dev/null || fail "setblock young dirt crop"
ctl wait 6
broken=$(break_crop 47 3) || fail "cannot break the young dirt crop"
echo "$broken" | jq -c '{scenario:"dirt age=0",block,block_before,drops}'
dy_essence=$(echo "$broken" | jq -r --arg i "$DIRT_ESSENCE" '.drops[$i] // 0')
dy_seeds=$(echo "$broken" | jq -r --arg i "$DIRT_SEEDS" '.drops[$i] // 0')
[ "$dy_essence" = 0 ] || fail "the young dirt crop dropped $dy_essence dirt_essence, expected 0"
[ "$dy_seeds" -ge 1 ] || fail "the young dirt crop dropped $dy_seeds dirt_seeds"
echo "dirt young PASS: age 0 -> 0 dirt_essence + $dy_seeds dirt_seeds"
ctl command "gamemode creative @s" >/dev/null

# ---------------------------------------------------------------- harvest
say "a survival break drops the jar's loot: ripe = essence + seed, young = seed only"
ctl command "gamemode survival @s" >/dev/null
ctl setblock 42 121 3 "$CROP[age=7]" >/dev/null || fail "setblock ripe crop"
ctl setblock 44 121 5 "$CROP[age=0]" >/dev/null || fail "setblock young crop"
ctl wait 6
broken=$(break_crop 42 3) || fail "cannot break the ripe crop"
echo "$broken" | jq -c '{scenario:"age=7",block,block_before,drops}'
ripe=$(echo "$broken" | jq -r --arg i "$ESSENCE" '.drops[$i] // 0')
ripe_seeds=$(echo "$broken" | jq -r --arg i "$SEEDS" '.drops[$i] // 0')
if [ "$SELFTEST" = 1 ]; then
    echo "(selftest, must fail) (selftest: must fail) asserting the age-7 crop dropped no essence"
    [ "$ripe" = 0 ] || fail "the age-7 crop dropped $ripe essence (selftest expects 0)"
else
    [ "$ripe" -ge 1 ] || fail "the age-7 crop dropped $ripe essence"
fi
[ "$ripe_seeds" -ge 1 ] || fail "the age-7 crop dropped $ripe_seeds seeds"
broken=$(break_crop 44 5) || fail "cannot break the young crop"
echo "$broken" | jq -c '{scenario:"age=0",block,block_before,drops}'
young=$(echo "$broken" | jq -r --arg i "$ESSENCE" '.drops[$i] // 0')
young_seeds=$(echo "$broken" | jq -r --arg i "$SEEDS" '.drops[$i] // 0')
want_young=0
[ "$NEGATIVE" = 1 ] && want_young=1
[ "$young" = "$want_young" ] || fail "the age-0 crop dropped $young essence, expected $want_young"
[ "$young_seeds" -ge 1 ] || fail "the age-0 crop dropped $young_seeds seeds"
# The differential: vanilla wheat on the same plot drops wheat + seeds.
ctl setblock 45 121 5 "minecraft:wheat[age=7]" >/dev/null || fail "setblock wheat harvest"
ctl wait 6
broken=$(break_crop 45 5) || fail "cannot break the wheat control"
echo "$broken" | jq -c '{scenario:"wheat age=7",block,block_before,drops}'
wheat_item=$(echo "$broken" | jq -r '.drops["minecraft:wheat"] // 0')
[ "$wheat_item" -ge 1 ] || fail "the vanilla wheat control dropped $wheat_item wheat"
ctl command "gamemode creative @s" >/dev/null
echo "loot PASS: age 7 -> $ripe essence + $ripe_seeds seeds; age 0 -> $young essence + $young_seeds seeds; wheat -> $wheat_item"

# Every growth leg is done: the arena water can escape while a plot refill
# briefly overwrites its stone ring, and the escaped flow then creeps outward
# and pools beside the farmland test cells (run 50441442077: water at 38,120,6
# made the plain imperium break read `minecraft:water` after five retries).
# Drain the y=120 layer once; the farmland legs set their own blocks and the
# crafting legs set their own table.
end "fill 24 120 0 64 120 16 minecraft:air" >/dev/null 2>&1 || true

# ------------------------------------------------- inferium farmland (slice 3)
say "inferium farmland binds moisture, grows a crop, silks itself, else dirt + 25% essence"
FARMLAND=$MOD:inferium_farmland
ctl command "gamemode survival @s" >/dev/null
ctl setblock 35 120 6 "$FARMLAND[moisture=7]" >/dev/null || fail "setblock inferium farmland"
ctl wait 5
fstate=$(readback 35 120 6 "$FARMLAND")
echo "inferium farmland -> $fstate"
assert_prop "$fstate" moisture 7
# Seeds plant on it (supports_crops/grows_crops tags + the farmland template).
planted_f=$(plant 35 6 "$SEEDS" "$CROP")
case "$planted_f" in "$CROP"*) ;; *) fail "a seed did not plant on inferium farmland: $planted_f" ;; esac
assert_prop "$planted_f" age 0
echo "farmland planting PASS: inferium seed planted an age-0 crop on inferium farmland"
# Silk touch gives the farmland itself (InfusedFarmlandBlock.getDrops).
ctl command "clear @s" >/dev/null
ctl give minecraft:diamond_pickaxe 1 >/dev/null || fail "give silk pickaxe"
ctl wait 3
ctl select minecraft:diamond_pickaxe >/dev/null
ctl command "enchant @s minecraft:silk_touch" >/dev/null || fail "enchant silk touch"
ctl setblock 35 120 6 "$FARMLAND[moisture=7]" >/dev/null
ctl setblock 35 121 6 minecraft:air >/dev/null
ctl wait 4
ctl tp 35.5 121 6.5 >/dev/null
ctl wait 3
silked=$(ctl break 35 120 6) || fail "cannot break the silk farmland"
echo "$silked" | jq -c '{scenario:"farmland silk",block,block_before,drops}'
silk_farmland=$(echo "$silked" | jq -r --arg i "$FARMLAND" '.drops[$i] // 0')
silk_dirt=$(echo "$silked" | jq -r '.drops["minecraft:dirt"] // 0')
[ "$silk_farmland" = 1 ] || fail "silk touch dropped $silk_farmland inferium farmland"
[ "$silk_dirt" = 0 ] || fail "silk touch dropped $silk_dirt dirt"
# Plain breaks: dirt every time, essence about 1 in 4 (asserted over 30 breaks:
# 0 in 20 flaked once, run 49952566898, P=0.3% at the 25% table chance).
dirt_total=0; essence_total=0
for i in $(seq 1 30); do
    ctl command "clear @s" >/dev/null
    ctl give minecraft:iron_shovel 1 >/dev/null || fail "give shovel"
    ctl wait 1
    ctl select minecraft:iron_shovel >/dev/null
    broken=$(break_plain_farmland 35 120 6 "$FARMLAND") || fail "cannot break the plain farmland ($i)"
    got_dirt=$(echo "$broken" | jq -r '.drops["minecraft:dirt"] // 0')
    got_farmland=$(echo "$broken" | jq -r --arg i "$FARMLAND" '.drops[$i] // 0')
    got_essence=$(echo "$broken" | jq -r --arg i "$ESSENCE" '.drops[$i] // 0')
    [ "$got_dirt" -ge 1 ] || fail "plain break $i dropped $got_dirt dirt"
    [ "$got_farmland" = 0 ] || fail "plain break $i dropped the farmland"
    dirt_total=$((dirt_total + got_dirt)); essence_total=$((essence_total + got_essence))
done
echo "plain farmland breaks: dirt=$dirt_total essence=$essence_total in 30"
[ "$essence_total" -ge 1 ] || fail "20 plain farmland breaks dropped no inferium essence"
echo "farmland PASS: moisture=7 bound, crop planted, silk -> 1 farmland, plain -> dirt + $essence_total essence in 30"
ctl command "gamemode creative @s" >/dev/null

# ------------------------------------------- prudentium farmland (slice 4)
# The jar has no prudentium crop/seeds (gate-tier2.log: tiers 2-5 are
# essences, not crops), so the tier-2 farmland is proven with the inferium
# crop on it, exactly as tier 1 was.
say "prudentium farmland (tier 2) binds moisture, grows a crop, silks itself, else dirt + 25% prudentium essence"
PFARMLAND=$MOD:prudentium_farmland
PESSENCE=$MOD:prudentium_essence
ctl command "gamemode survival @s" >/dev/null
ctl setblock 36 120 6 "$PFARMLAND[moisture=7]" >/dev/null || fail "setblock prudentium farmland"
ctl wait 5
pfstate=$(readback 36 120 6 "$PFARMLAND")
echo "prudentium farmland -> $pfstate"
assert_prop "$pfstate" moisture 7
planted_p=$(plant 36 6 "$SEEDS" "$CROP")
case "$planted_p" in "$CROP"*) ;; *) fail "a seed did not plant on prudentium farmland: $planted_p" ;; esac
assert_prop "$planted_p" age 0
echo "prudentium farmland planting PASS: inferium seed planted an age-0 crop on prudentium farmland"
# A ripe inferium crop on tier-2 ground drops inferium essence (Ground tier 2).
ctl setblock 36 121 6 "$CROP[age=7]" >/dev/null || fail "setblock crop on prudentium farmland"
ctl wait 4
broken=$(break_crop 36 6) || fail "cannot break the crop on prudentium farmland"
echo "$broken" | jq -c '{scenario:"inferium crop on prudentium farmland age=7",block,block_before,drops}'
ic_essence=$(echo "$broken" | jq -r --arg i "$ESSENCE" '.drops[$i] // 0')
[ "$ic_essence" -ge 1 ] || fail "crop on prudentium farmland dropped $ic_essence inferium essence"
echo "tier2-ground PASS: inferium crop on prudentium farmland dropped $ic_essence inferium essence"
# Silk touch gives the tier-2 farmland itself.
ctl command "clear @s" >/dev/null
ctl give minecraft:diamond_pickaxe 1 >/dev/null || fail "give silk pickaxe"
ctl wait 3
ctl select minecraft:diamond_pickaxe >/dev/null
ctl command "enchant @s minecraft:silk_touch" >/dev/null || fail "enchant silk touch"
ctl setblock 36 120 6 "$PFARMLAND[moisture=7]" >/dev/null
ctl setblock 36 121 6 minecraft:air >/dev/null
ctl wait 4
ctl tp 36.5 121 6.5 >/dev/null
ctl wait 3
silked=$(ctl break 36 120 6) || fail "cannot break the silk prudentium farmland"
echo "$silked" | jq -c '{scenario:"prudentium farmland silk",block,block_before,drops}'
silk_pfarmland=$(echo "$silked" | jq -r --arg i "$PFARMLAND" '.drops[$i] // 0')
silk_pdirt=$(echo "$silked" | jq -r '.drops["minecraft:dirt"] // 0')
[ "$silk_pfarmland" = 1 ] || fail "silk touch dropped $silk_pfarmland prudentium farmland"
[ "$silk_pdirt" = 0 ] || fail "silk touch dropped $silk_pdirt dirt"
pdirt_total=0; pessence_total=0
for i in $(seq 1 30); do
    ctl command "clear @s" >/dev/null
    ctl give minecraft:iron_shovel 1 >/dev/null || fail "give shovel"
    ctl wait 1
    ctl select minecraft:iron_shovel >/dev/null
    broken=$(break_plain_farmland 36 120 6 "$PFARMLAND") || fail "cannot break the plain prudentium farmland ($i)"
    got_dirt=$(echo "$broken" | jq -r '.drops["minecraft:dirt"] // 0')
    got_farmland=$(echo "$broken" | jq -r --arg i "$PFARMLAND" '.drops[$i] // 0')
    got_essence=$(echo "$broken" | jq -r --arg i "$PESSENCE" '.drops[$i] // 0')
    [ "$got_dirt" -ge 1 ] || fail "plain prudentium break $i dropped $got_dirt dirt"
    [ "$got_farmland" = 0 ] || fail "plain prudentium break $i dropped the farmland"
    pdirt_total=$((pdirt_total + got_dirt)); pessence_total=$((pessence_total + got_essence))
done
echo "plain prudentium farmland breaks: dirt=$pdirt_total prudentium_essence=$pessence_total in 30"
[ "$pessence_total" -ge 1 ] || fail "20 plain prudentium breaks dropped no prudentium essence"
echo "prudentium farmland PASS: moisture=7 bound, crop planted+dropped, silk -> 1 farmland, plain -> dirt + $pessence_total prudentium essence in 30"
ctl command "gamemode creative @s" >/dev/null

# ---------------------------------------------- tertium farmland (slice 5)
say "tertium farmland (tier 3) binds moisture, grows a crop, silks itself, else dirt + 25% tertium essence"
TFARMLAND=$MOD:tertium_farmland
TESSENCE=$MOD:tertium_essence
ctl command "gamemode survival @s" >/dev/null
ctl setblock 37 120 6 "$TFARMLAND[moisture=7]" >/dev/null || fail "setblock tertium farmland"
ctl wait 5
tfstate=$(readback 37 120 6 "$TFARMLAND")
echo "tertium farmland -> $tfstate"
assert_prop "$tfstate" moisture 7
planted_t=$(plant 37 6 "$SEEDS" "$CROP")
case "$planted_t" in "$CROP"*) ;; *) fail "a seed did not plant on tertium farmland: $planted_t" ;; esac
assert_prop "$planted_t" age 0
echo "tertium farmland planting PASS: inferium seed planted an age-0 crop on tertium farmland"
ctl setblock 37 121 6 "$CROP[age=7]" >/dev/null || fail "setblock crop on tertium farmland"
ctl wait 4
broken=$(break_crop 37 6) || fail "cannot break the crop on tertium farmland"
echo "$broken" | jq -c '{scenario:"inferium crop on tertium farmland age=7",block,block_before,drops}'
ic3_essence=$(echo "$broken" | jq -r --arg i "$ESSENCE" '.drops[$i] // 0')
[ "$ic3_essence" -ge 2 ] || fail "crop on tertium farmland dropped $ic3_essence inferium essence, expected >=2 (tier-3 base)"
echo "tier3-ground PASS: inferium crop on tertium farmland dropped $ic3_essence inferium essence (>=2)"
ctl command "clear @s" >/dev/null
ctl give minecraft:diamond_pickaxe 1 >/dev/null || fail "give silk pickaxe"
ctl wait 3
ctl select minecraft:diamond_pickaxe >/dev/null
ctl command "enchant @s minecraft:silk_touch" >/dev/null || fail "enchant silk touch"
ctl setblock 37 120 6 "$TFARMLAND[moisture=7]" >/dev/null
ctl setblock 37 121 6 minecraft:air >/dev/null
ctl wait 4
ctl tp 37.5 121 6.5 >/dev/null
ctl wait 3
silked=$(ctl break 37 120 6) || fail "cannot break the silk tertium farmland"
echo "$silked" | jq -c '{scenario:"tertium farmland silk",block,block_before,drops}'
silk_tfarmland=$(echo "$silked" | jq -r --arg i "$TFARMLAND" '.drops[$i] // 0')
silk_tdirt=$(echo "$silked" | jq -r '.drops["minecraft:dirt"] // 0')
[ "$silk_tfarmland" = 1 ] || fail "silk touch dropped $silk_tfarmland tertium farmland"
[ "$silk_tdirt" = 0 ] || fail "silk touch dropped $silk_tdirt dirt"
tdirt_total=0; tessence_total=0
for i in $(seq 1 30); do
    ctl command "clear @s" >/dev/null
    ctl give minecraft:iron_shovel 1 >/dev/null || fail "give shovel"
    ctl wait 1
    ctl select minecraft:iron_shovel >/dev/null
    broken=$(break_plain_farmland 37 120 6 "$TFARMLAND") || fail "cannot break the plain tertium farmland ($i)"
    got_dirt=$(echo "$broken" | jq -r '.drops["minecraft:dirt"] // 0')
    got_farmland=$(echo "$broken" | jq -r --arg i "$TFARMLAND" '.drops[$i] // 0')
    got_essence=$(echo "$broken" | jq -r --arg i "$TESSENCE" '.drops[$i] // 0')
    [ "$got_dirt" -ge 1 ] || fail "plain tertium break $i dropped $got_dirt dirt"
    [ "$got_farmland" = 0 ] || fail "plain tertium break $i dropped the farmland"
    tdirt_total=$((tdirt_total + got_dirt)); tessence_total=$((tessence_total + got_essence))
done
echo "plain tertium farmland breaks: dirt=$tdirt_total tertium_essence=$tessence_total in 30"
[ "$tessence_total" -ge 1 ] || fail "20 plain tertium breaks dropped no tertium essence"
echo "tertium farmland PASS: moisture=7 bound, crop planted+dropped >=2, silk -> 1 farmland, plain -> dirt + $tessence_total tertium essence in 30"
ctl command "gamemode creative @s" >/dev/null

# ---------------------------------------------- imperium farmland (slice 6)
say "imperium farmland (tier 4) binds moisture, grows a crop, silks itself, else dirt + 25% imperium essence"
IFARMLAND=$MOD:imperium_farmland
IESSENCE=$MOD:imperium_essence
ctl command "gamemode survival @s" >/dev/null
ctl setblock 38 120 6 "$IFARMLAND[moisture=7]" >/dev/null || fail "setblock imperium farmland"
ctl wait 5
ifstate=$(readback 38 120 6 "$IFARMLAND")
echo "imperium farmland -> $ifstate"
assert_prop "$ifstate" moisture 7
planted_i=$(plant 38 6 "$SEEDS" "$CROP")
case "$planted_i" in "$CROP"*) ;; *) fail "a seed did not plant on imperium farmland: $planted_i" ;; esac
assert_prop "$planted_i" age 0
echo "imperium farmland planting PASS: inferium seed planted an age-0 crop on imperium farmland"
ctl setblock 38 121 6 "$CROP[age=7]" >/dev/null || fail "setblock crop on imperium farmland"
ctl wait 4
broken=$(break_crop 38 6) || fail "cannot break the crop on imperium farmland"
echo "$broken" | jq -c '{scenario:"inferium crop on imperium farmland age=7",block,block_before,drops}'
ic4_essence=$(echo "$broken" | jq -r --arg i "$ESSENCE" '.drops[$i] // 0')
[ "$ic4_essence" -ge 2 ] || fail "crop on imperium farmland dropped $ic4_essence inferium essence, expected >=2 (tier-4 base (0.5*4+0.5)=2, even-tier roll may add 1)"
echo "tier4-ground PASS: inferium crop on imperium farmland dropped $ic4_essence inferium essence (>=2)"
ctl command "clear @s" >/dev/null
ctl give minecraft:diamond_pickaxe 1 >/dev/null || fail "give silk pickaxe"
ctl wait 3
ctl select minecraft:diamond_pickaxe >/dev/null
ctl command "enchant @s minecraft:silk_touch" >/dev/null || fail "enchant silk touch"
ctl setblock 38 120 6 "$IFARMLAND[moisture=7]" >/dev/null
ctl setblock 38 121 6 minecraft:air >/dev/null
ctl wait 4
ctl tp 38.5 121 6.5 >/dev/null
ctl wait 3
silked=$(ctl break 38 120 6) || fail "cannot break the silk imperium farmland"
echo "$silked" | jq -c '{scenario:"imperium farmland silk",block,block_before,drops}'
silk_ifarmland=$(echo "$silked" | jq -r --arg i "$IFARMLAND" '.drops[$i] // 0')
silk_idirt=$(echo "$silked" | jq -r '.drops["minecraft:dirt"] // 0')
[ "$silk_ifarmland" = 1 ] || fail "silk touch dropped $silk_ifarmland imperium farmland"
[ "$silk_idirt" = 0 ] || fail "silk touch dropped $silk_idirt dirt"
idirt_total=0; iessence_total=0
for i in $(seq 1 30); do
    ctl command "clear @s" >/dev/null
    ctl give minecraft:iron_shovel 1 >/dev/null || fail "give shovel"
    ctl wait 1
    ctl select minecraft:iron_shovel >/dev/null
    broken=$(break_plain_farmland 38 120 6 "$IFARMLAND") || fail "cannot break the plain imperium farmland ($i)"
    got_dirt=$(echo "$broken" | jq -r '.drops["minecraft:dirt"] // 0')
    got_farmland=$(echo "$broken" | jq -r --arg i "$IFARMLAND" '.drops[$i] // 0')
    got_essence=$(echo "$broken" | jq -r --arg i "$IESSENCE" '.drops[$i] // 0')
    [ "$got_dirt" -ge 1 ] || fail "plain imperium break $i dropped $got_dirt dirt"
    [ "$got_farmland" = 0 ] || fail "plain imperium break $i dropped the farmland"
    idirt_total=$((idirt_total + got_dirt)); iessence_total=$((iessence_total + got_essence))
done
echo "plain imperium farmland breaks: dirt=$idirt_total imperium_essence=$iessence_total in 30"
[ "$iessence_total" -ge 1 ] || fail "20 plain imperium breaks dropped no imperium essence"
echo "imperium farmland PASS: moisture=7 bound, crop planted+dropped >=2 (tier-4 base), silk -> 1 farmland, plain -> dirt + $iessence_total imperium essence in 30"
ctl command "gamemode creative @s" >/dev/null

# ---------------------------------------------- supremium farmland (slice 7)
say "supremium farmland (tier 5) binds moisture, grows a crop, silks itself, else dirt + 25% supremium essence"
SFARMLAND=$MOD:supremium_farmland
SESSENCE=$MOD:supremium_essence
ctl command "gamemode survival @s" >/dev/null
ctl setblock 39 120 6 "$SFARMLAND[moisture=7]" >/dev/null || fail "setblock supremium farmland"
ctl wait 5
sfstate=$(readback 39 120 6 "$SFARMLAND")
echo "supremium farmland -> $sfstate"
assert_prop "$sfstate" moisture 7
planted_s=$(plant 39 6 "$SEEDS" "$CROP")
case "$planted_s" in "$CROP"*) ;; *) fail "a seed did not plant on supremium farmland: $planted_s" ;; esac
assert_prop "$planted_s" age 0
echo "supremium farmland planting PASS: inferium seed planted an age-0 crop on supremium farmland"
ctl setblock 39 121 6 "$CROP[age=7]" >/dev/null || fail "setblock crop on supremium farmland"
ctl wait 4
broken=$(break_crop 39 6) || fail "cannot break the crop on supremium farmland"
echo "$broken" | jq -c '{scenario:"inferium crop on supremium farmland age=7",block,block_before,drops}'
ic5_essence=$(echo "$broken" | jq -r --arg i "$ESSENCE" '.drops[$i] // 0')
[ "$ic5_essence" -ge 3 ] || fail "crop on supremium farmland dropped $ic5_essence inferium essence, expected >=3 (tier-5 base (0.5*5+0.5)=3, odd tier no extra)"
echo "tier5-ground PASS: inferium crop on supremium farmland dropped $ic5_essence inferium essence (>=3)"
ctl command "clear @s" >/dev/null
ctl give minecraft:diamond_pickaxe 1 >/dev/null || fail "give silk pickaxe"
ctl wait 3
ctl select minecraft:diamond_pickaxe >/dev/null
ctl command "enchant @s minecraft:silk_touch" >/dev/null || fail "enchant silk touch"
ctl setblock 39 120 6 "$SFARMLAND[moisture=7]" >/dev/null
ctl setblock 39 121 6 minecraft:air >/dev/null
ctl wait 4
ctl tp 39.5 121 6.5 >/dev/null
ctl wait 3
silked=$(ctl break 39 120 6) || fail "cannot break the silk supremium farmland"
echo "$silked" | jq -c '{scenario:"supremium farmland silk",block,block_before,drops}'
silk_sfarmland=$(echo "$silked" | jq -r --arg i "$SFARMLAND" '.drops[$i] // 0')
silk_sdirt=$(echo "$silked" | jq -r '.drops["minecraft:dirt"] // 0')
[ "$silk_sfarmland" = 1 ] || fail "silk touch dropped $silk_sfarmland supremium farmland"
[ "$silk_sdirt" = 0 ] || fail "silk touch dropped $silk_sdirt dirt"
sdirt_total=0; sessence_total=0
for i in $(seq 1 30); do
    ctl command "clear @s" >/dev/null
    ctl give minecraft:iron_shovel 1 >/dev/null || fail "give shovel"
    ctl wait 1
    ctl select minecraft:iron_shovel >/dev/null
    broken=$(break_plain_farmland 39 120 6 "$SFARMLAND") || fail "cannot break the plain supremium farmland ($i)"
    got_dirt=$(echo "$broken" | jq -r '.drops["minecraft:dirt"] // 0')
    got_farmland=$(echo "$broken" | jq -r --arg i "$SFARMLAND" '.drops[$i] // 0')
    got_essence=$(echo "$broken" | jq -r --arg i "$SESSENCE" '.drops[$i] // 0')
    [ "$got_dirt" -ge 1 ] || fail "plain supremium break $i dropped $got_dirt dirt"
    [ "$got_farmland" = 0 ] || fail "plain supremium break $i dropped the farmland"
    sdirt_total=$((sdirt_total + got_dirt)); sessence_total=$((sessence_total + got_essence))
done
echo "plain supremium farmland breaks: dirt=$sdirt_total supremium_essence=$sessence_total in 30"
[ "$sessence_total" -ge 1 ] || fail "20 plain supremium breaks dropped no supremium essence"
echo "supremium farmland PASS: moisture=7 bound, crop planted+dropped >=3 (tier-5 base), silk -> 1 farmland, plain -> dirt + $sessence_total supremium essence in 30"
# Survival, not creative: vanilla creative does not consume the crafting grid
# when a result is taken, so a stale pattern would sit in the next craft's way
# (run 49933860307: the main-diagonal wood control crafted cherry logs from the
# previous cherry pattern) - and the "ingredients consumed" parity assertion
# below is only real when the grid is actually consumed.
ctl command "gamemode survival @s" >/dev/null

# ---------------------------------------------------------------- recipes
say "crafting: inferium seeds (shaped), ingot and farmland (shapeless)"
# Return to the End arena first: a respawn or a dragon kill can leave the player
# in the Overworld (run 50087081980: y=111 while breaking farmland at y=120, no
# floor under the craft table, every interact out of reach). In the End the
# table's coordinates sit on the arena floor.
ctl command "execute in minecraft:the_end run tp @s 43.5 121 12.5" >/dev/null
ctl wait 5
# Clear the items the crop phases dropped in the arena: after ~27 minutes of
# breaks they litter the End and cost the server work. Run 50192395757 then
# answered 'playing' to 12 table interacts in the redstone setup.
ctl command "execute in minecraft:the_end run kill @e[type=minecraft:item]" >/dev/null 2>&1 || true
floor
python3 "$PORT/tools/craft_check.py" "$SOCK" "$CTL" 30 120 14 || fail "craft_check.py failed"

# ---------------------------------------------------------------- controls
say "unknown ids are refused"
if ctl give "$MOD:not_an_item" 1 >/dev/null 2>&1; then
    fail "give $MOD:not_an_item succeeded"
fi
ctl setblock 60 121 12 "$MOD:not_a_block" >/dev/null 2>&1 || true
[ "$(block_name 60 121 12)" = minecraft:air ] \
    || fail "$MOD:not_a_block became $(block_name 60 121 12)"
echo "unknown ids refused"

echo "PASS: the inferium crop binds ages 0..7; inferium farmland bound moisture=7, planted a crop, silked itself and dropped dirt+essence plain; prudentium farmland bound moisture=7, grew an inferium crop that dropped essence on tier-2 ground, silked itself and dropped dirt+prudentium essence plain; tertium farmland bound moisture=7, grew an inferium crop that dropped >=2 essence on tier-3 ground, silked itself and dropped dirt+tertium essence plain; imperium farmland bound moisture=7, grew an inferium crop that dropped >=2 essence on tier-4 ground, silked itself and dropped dirt+imperium essence plain; supremium farmland bound moisture=7, grew an inferium crop that dropped >=3 essence on tier-5 ground, silked itself and dropped dirt+supremium essence plain; seeds planted an age-0 crop and a stick did not; random_tick_speed 0 held the stages while random ticks advanced 0->$a2 and 3->$b2 (and the planted crop to age $a3); bone meal was refused on our crop but grew vanilla wheat; a prismarine crop planted on farmland[moisture=7] grew 0->7 and dropped $pr_essence prismarine_essence + $pr_seeds prismarine_seeds (0 prismarine shards), its young crop $pry_seeds prismarine_seeds and no essence; a nature crop planted on farmland[moisture=7] grew 0->7 and dropped $na_essence nature_essence + $na_seeds nature_seeds (0 agglomeratio), its young crop $nay_seeds nature_seeds and no essence; a stone crop planted on farmland[moisture=7] grew 0->7 and dropped $s_essence stone_essence + $s_seeds stone_seeds (0 minecraft:stone), its young crop $sy_seeds stone_seeds and no essence; a dirt crop planted on farmland[moisture=7] grew 0->7 and dropped $d_essence dirt_essence + $d_seeds dirt_seeds (0 minecraft:dirt), its young crop $dy_seeds dirt_seeds and no essence; a wood crop planted on farmland[moisture=7] grew 0->7 and dropped $w_essence wood_essence + $w_seeds wood_seeds (0 logs), its young crop $wy_seeds wood_seeds and no essence; an ice crop planted on farmland[moisture=7] grew 0->7 and dropped $i_essence ice_essence + $i_seeds ice_seeds (0 ice items), its young crop $iy_seeds ice_seeds and no essence; a deepslate crop planted on farmland[moisture=7] grew 0->7 and dropped $dl_essence deepslate_essence + $dl_seeds deepslate_seeds (0 deepslate items), its young crop $dly_seeds deepslate_seeds and no essence; a coal crop planted on farmland[moisture=7] grew 0->7 and dropped $c_essence coal_essence + $c_seeds coal_seeds (0 coal items), its young crop $cy_seeds coal_seeds and no essence; an amethyst crop planted on farmland[moisture=7] grew 0->7 and dropped $am_essence amethyst_essence + $am_seeds amethyst_seeds (0 amethyst shards), its young crop $amy_seeds amethyst_seeds and no essence; an iron crop planted on farmland[moisture=7] grew 0->7 and dropped $ir_essence iron_essence + $ir_seeds iron_seeds (0 iron ingots), its young crop $iry_seeds iron_seeds and no essence; a glowstone crop planted on farmland[moisture=7] grew 0->7 and dropped $gs_essence glowstone_essence + $gs_seeds glowstone_seeds (0 glowstone dust items), its young crop $gsy_seeds glowstone_seeds and no essence; a gold crop planted on farmland[moisture=7] grew 0->7 and dropped $gd_essence gold_essence + $gd_seeds gold_seeds (0 gold ingots), its young crop $gdy_seeds gold_seeds and no essence; an emerald crop planted on farmland[moisture=7] grew 0->7 and dropped $em_essence emerald_essence + $em_seeds emerald_seeds (0 emeralds), its young crop $emy_seeds emerald_seeds and no essence; a netherite crop planted on farmland[moisture=7] grew 0->7 and dropped $nt_essence netherite_essence + $nt_seeds netherite_seeds (0 netherite items), its young crop $nty_seeds netherite_seeds and no essence; a diamond crop planted on farmland[moisture=7] grew 0->7 and dropped $dm_essence diamond_essence + $dm_seeds diamond_seeds (0 diamonds), its young crop $dmy_seeds diamond_seeds and no essence; a lapis lazuli crop planted on farmland[moisture=7] grew 0->7 and dropped $ll_essence lapis_lazuli_essence + $ll_seeds lapis_lazuli_seeds (0 lapis items), its young crop $lly_seeds lapis_lazuli_seeds and no essence; a sculk crop planted on farmland[moisture=7] grew 0->7 and dropped $sc_essence sculk_essence + $sc_seeds sculk_seeds (0 minecraft:sculk), its young crop $scy_seeds sculk_seeds and no essence; a redstone crop planted on farmland[moisture=7] grew 0->7 and dropped $rs_essence redstone_essence + $rs_seeds redstone_seeds (0 redstone dust items), its young crop $rsy_seeds redstone_seeds and no essence; a nether quartz crop planted on farmland[moisture=7] grew 0->7 and dropped $nq_essence nether_quartz_essence + $nq_seeds nether_quartz_seeds (0 quartz items), its young crop $nqy_seeds nether_quartz_seeds and no essence; an obsidian crop planted on farmland[moisture=7] grew 0->7 and dropped $ob_essence obsidian_essence + $ob_seeds obsidian_seeds (0 obsidian items), its young crop $oby_seeds obsidian_seeds and no essence; a copper crop planted on farmland[moisture=7] grew 0->7 and dropped $cp_essence copper_essence + $cp_seeds copper_seeds (0 copper ingots), its young crop $cpy_seeds copper_seeds and no essence; a ripe inferium crop dropped $ripe essence + $ripe_seeds seeds and a young one $young essence + $young_seeds seeds while vanilla wheat dropped $wheat_item wheat; the shaped seeds recipes (inferium, stone, dirt), the dirt essence conversion, the deepslate essence conversion and shapeless ingot/farmland recipes crafted with empty wrong-ingredient controls; unknown ids were refused"
exit 0
