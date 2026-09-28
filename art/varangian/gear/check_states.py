"""Varangian: every state of every loadout, posed exactly as the in-game atlas renderer poses it
(runtime/preview/tools/unit_varangian.py, Posing, which puts on the downloaded gear with gear_models.wear_core_kit),
checked for crossings: intersecting triangle pairs of the weapon and the shield with the body and the arms.

The weapon against the arms leaves out the hands that hold it; a held shield against the arms leaves out the
strapped left arm, whose sleeve meets the board's back by design (gear/NOTES.md). The dead's props are checked
too. Writes art/varangian/gear/state_crossings.json (with VARANGIAN_GEAR=procedural, the old props on the same
data: state_crossings_procedural.json); Varangian_Core.blend is opened read only, never saved.

  pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend \
       -Script art/varangian/gear/check_states.py -Tag check_states
"""

import json
import sys
import time
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(REPO / "runtime" / "preview" / "tools"))
import varangian_core_common as core  # noqa: E402
import gear_models  # noqa: E402
import unit_varangian as uv  # noqa: E402

b1, b2, vc = core.b1, core.b2, core.vc


def main():
    t0 = time.time()
    ctx = b1.Ctx()
    assert ctx.uniform, "open art/varangian/Varangian_Core.blend"
    posing = uv.Posing(wear=False)        # his body under the outfit's shapes; armour_check.py checks the armour
    arms, masks = vc.hand_masks(ctx)
    sleeves = {s: bpy.data.objects[n] for s, n in b2.SLEEVE.items() if n in bpy.data.objects}
    skip = (b2.ARMS_MESH, *b2.SLEEVE.values())
    report = {"worn": posing.worn, "blocks": {}}
    for block in uv.BLOCKS:
        loadout, state = uv.split(block)
        kit = posing.kit[loadout]
        weapon, shield = kit["weapon"], kit["shield"]
        hands = masks["hand_r"] | (masks["hand_l"] if loadout == "danish_axe" else False)
        held = loadout != "danish_axe"                  # the Danish loadout's shield rides his back
        seen, rows = set(), []
        for phase, _facing, alt, _slot in uv.frames(block):
            if (phase, alt) in seen:
                continue
            seen.add((phase, alt))
            posing.pose(block, phase, alt)
            bpy.context.view_layer.update()
            row = {"phase": phase, "alt": alt,
                   "weapon_body": sum(vc.overlaps(ctx, weapon, skip=skip).values()),
                   "weapon_arms": b2.overlap_count(weapon, arms, ~hands)
                   + sum(b2.overlap_count(weapon, s) for s in sleeves.values()),
                   "shield_body": sum(vc.overlaps(ctx, shield, skip=skip).values()),
                   "shield_arms": b2.overlap_count(shield, arms, ~masks["arm_l"] if held else None)
                   + sum(b2.overlap_count(shield, s) for k, s in sleeves.items() if not (held and k == "l")),
                   "weapon_shield": b2.overlap_count(weapon, shield)}
            rows.append(row)
        worst = {k: max(r[k] for r in rows) for k in rows[0] if k not in ("phase", "alt")}
        where = {k: [(r["phase"], r["alt"]) for r in rows if r[k]] for k in worst if worst[k]}
        report["blocks"][block] = {"frames": len(rows), "max_pairs": worst, "where": where}
        print(f"## {block}: {worst} {where if where else ''} ({time.time() - t0:.0f} s)", flush=True)
    out = HERE / ("state_crossings.json" if gear_models.GEAR["source"] == "model" else "state_crossings_procedural.json")
    core.backup(out)
    out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", out)


main()
