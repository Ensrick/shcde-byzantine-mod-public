"""Headless, native-size eight-facing review of planted rest A/B candidates."""

import json
import sys
from pathlib import Path

from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import b1_common as b1
import b2_common as b2

HERE = Path(__file__).resolve().parent
PHASES = (1, 6, 12, 22, 32)


def main():
    ctx = b1.Ctx()
    b2.attach_spear_to_palm(ctx)
    data = json.loads((HERE / "rest.json").read_text(encoding="utf-8"))
    act = data["actions"]["Hoplite_B5_Rest_Planted_Phases"]
    poses = [{name: (Quaternion(act["rotation_quaternion"][name][i]),
                     Vector(act["location"][name][i]) if name in act["location"] else Vector())
              for name in b1.BODY} for i in range(32)]
    mats = [Matrix([flat[j:j + 4] for j in range(0, 16, 4)]) for flat in
            data["meta"]["objects_armature_space_4x4_row_major"][b2.SHIELD]]
    refs = b1.references(ctx)
    old = {s: Vector(refs["canonical_ankles"][s]) for s in "lr"}
    narrow = {"l": old["l"] + Vector((-0.06, 0, 0)),
              "r": old["r"] + Vector((0.06, 0, 0))}
    print("## ANKLE WIDTH A", (old["l"] - old["r"]).length,
          "B", (narrow["l"] - narrow["r"]).length, flush=True)
    views = tuple(f"g{i}" for i in range(8))
    ppm = b2.game_ppm(ctx, refs["guard_pose"])
    b1.WORK = b2.WORK = HERE / "work"
    def narrow_pose(pose, phase, progressive):
        t = min(max((phase - 1) / 7.0, 0.0), 1.0) if progressive else 1.0
        t = t * t * (3 - 2 * t)
        targets = {s: old[s].lerp(narrow[s], t) for s in "lr"}
        return b1.place_feet(ctx, pose, targets) if t else pose

    manifests = []
    for variant in ("A_planted_unchanged", "B_narrow_6cm_each", "C_lateral_ease_phase2_8"):
        chosen = [poses[i - 1] for i in PHASES]
        if variant.startswith("B"):
            chosen = [narrow_pose(p, i, False) for p, i in zip(chosen, PHASES)]
        elif variant.startswith("C"):
            chosen = [narrow_pose(p, i, True) for p, i in zip(chosen, PHASES)]
        extras = b2.PhaseObjects(ctx, {ctx.props[b2.SHIELD]: [mats[i - 1] for i in PHASES]})
        block = b1.render_views(ctx, variant, chosen, [str(p) for p in PHASES],
                                views=views, tag="native", ppm={v: ppm for v in views},
                                hook=extras)
        extras.restore()
        manifests.append(block)
    motion = [narrow_pose(p, i, True) for i, p in enumerate(poses, 1)]
    extras = b2.PhaseObjects(ctx, {ctx.props[b2.SHIELD]: mats})
    clip = b1.render_views(ctx, "C_motion", motion, [str(i) for i in range(1, 33)],
                           views=("g3",), tag="native", ppm={"g3": ppm}, hook=extras)
    extras.restore()
    extras = b2.PhaseObjects(ctx, {ctx.props[b2.SHIELD]: mats})
    old_clip = b1.render_views(ctx, "A_motion", poses, [str(i) for i in range(1, 33)],
                               views=("g3",), tag="native", ppm={"g3": ppm}, hook=extras)
    extras.restore()
    (HERE / "review_manifest.json").write_text(json.dumps({"blocks": manifests, "C_motion": clip,
                                                            "A_motion": old_clip}, indent=2), encoding="utf-8")
    print("## REVIEW", HERE / "review_manifest.json", flush=True)


if __name__ == "__main__":
    main()
