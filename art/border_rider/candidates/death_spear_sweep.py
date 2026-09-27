"""Headless, no-render collision sweep for the Border Rider's dropped death spear.

Run on the approved uniform-scale base after the game is closed.  This script
does not save the blend or touch any atlas.  It tests small launch velocities
and temporary outward offsets against the actual horse and rider meshes at
all death phases, so an edit is not accepted by eye alone.
"""

import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import build_idle_death as d  # noqa: E402


def count(stage, spear, f, horse_tree, rider_tree):
    spear.matrix_basis = f
    bpy.context.view_layer.update()
    return d.bm.crossings([spear], horse_tree), d.bm.crossings([spear], rider_tree), stage.lowest([spear])


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["death"]
    arrow = args[0] == "death_arrow"
    assert args[0] in ("death", "death_arrow"), args
    stage = d.Stage()
    frames, _ = d.death_frames(stage, arrow)
    d.props_for_deaths(stage, frames, arrow)
    spear = stage.kit["spear"]
    trees = {}
    for f in frames:
        stage.horse_pose(f["action"], f["frame"], 0.0)
        stage.sc.horse_tt.matrix_basis = f["rear"] @ stage.horse_tt_rest
        bpy.context.view_layer.update()
        stage.apply(f["pose"])
        trees[f["p"]] = (d.bm.tree_of([stage.sc.horse_mesh]), d.bm.tree_of(stage.sc.body))
    first = d.SPEAR_OFF
    dt = d.DEATH_DELAY / d.hc.UPDATES_PER_S
    let = frames[first - 2]["spear"]
    before = frames[first - 3]["spear"]
    drift = (let.translation - before.translation) / dt
    out = frames[-1]["S"].to_3x3().col[2].copy()
    out.z = 0.0
    out.normalize()
    print("## release", tuple(round(v, 3) for v in let.translation),
          "drift", tuple(round(v, 3) for v in drift),
          "outward", tuple(round(v, 3) for v in out), flush=True)
    baseline = []
    for f in frames:
        h, r, low = count(stage, spear, f["spear"], *trees[f["p"]])
        baseline.append((f["p"], h, r, round(low, 3)))
    print("## baseline", baseline, flush=True)

    flat = Matrix.Rotation(__import__("math").radians(-90.0), 3, "X") @ Matrix.Rotation(__import__("math").radians(20.0), 3, "Y")
    rows = []
    for speed in (-4.0, -3.2, -2.4, -1.6, 0.0, 1.6, 2.4, 3.2, 4.0, 4.8):
        for front in (-2.0, -1.0, 0.0, 1.0, 2.0):
            for lift in (0.5, 1.2, 2.0):
                v = drift + out * speed + Vector((0.0, front, lift))
                values = []
                matrices = []
                for f in frames[first - 1:]:
                    p = f["p"]
                    m = d.drop(let, v, (p - first + 1) * dt, 0.02, flat, 0.5)
                    matrices.append(m)
                    values.append((p, *count(stage, spear, m, *trees[p])))
                horse_sum = sum(row[1] for row in values)
                rider_sum = sum(row[2] for row in values)
                low = min(row[3] for row in values)
                # Keep the corpse's spear near enough to belong to the figure.
                end_gap = (m.translation - frames[-1]["spear"].translation).length
                start_step = (matrices[0].translation - let.translation).length
                max_step = max((b.translation - a.translation).length for a, b in zip(matrices, matrices[1:]))
                rows.append((horse_sum, rider_sum, round(end_gap, 2), round(start_step, 2),
                             round(max_step, 2), round(low, 3), speed, front, lift,
                             [(p, h, r) for p, h, r, _z in values if h or r]))
    rows.sort(key=lambda row: (row[0] > 0, row[0], row[1] > 0, row[1], row[2], row[3]))
    print("## best ballistic", *rows[:20], sep="\n", flush=True)

    # The alternative keeps the original ballistic destination while opening
    # a short corridor around the falling barrel.  The recorded offset can be
    # baked as a smooth path only if the phase-by-phase checks pass.
    shapes = ((0.0, 1.0, 1.0, 0.6, 0.3, 0.0),
              (0.0, 1.0, 1.0, 0.8, 0.5, 0.0),
              (0.0, 1.0, 0.8, 0.5, 0.2, 0.0))
    offset_rows = []
    for sign in (-1.0, 1.0):
        for distance in (0.15, 0.25, 0.35, 0.45, 0.6):
            for shape in shapes:
                values = []
                for p in range(9, 15):
                    m = Matrix.Translation(sign * out * distance * shape[p - 9]) @ frames[p - 1]["spear"]
                    values.append((p, *count(stage, spear, m, *trees[p])))
                offset_rows.append((sum(row[1] for row in values), sum(row[2] for row in values),
                                    round(min(row[3] for row in values), 3), sign, distance, shape,
                                    [(p, h, r) for p, h, r, _z in values if h or r]))
    offset_rows.sort(key=lambda row: (row[0] > 0, row[0], row[1] > 0, row[1], row[4]))
    print("## best temporary offset", *offset_rows[:20], sep="\n", flush=True)

    # If the sling can stay on the sliding rider for a few more phases, a
    # later release may be more natural than throwing the spear at high speed.
    # Reuse the same body and horse poses; props_for_deaths recomputes only gear.
    release_rows = []
    for release in range(9, 16):
        d.SPEAR_OFF = release
        d.props_for_deaths(stage, frames, arrow)
        values = [(f["p"], *count(stage, spear, f["spear"], *trees[f["p"]])) for f in frames]
        release_rows.append((release, sum(row[1] for row in values), sum(row[2] for row in values),
                             round(min(row[3] for row in values), 3),
                             [(p, h, r) for p, h, r, _z in values if h or r]))
    d.SPEAR_OFF = first
    print("## release phase", *release_rows, sep="\n", flush=True)


if __name__ == "__main__":
    main()
