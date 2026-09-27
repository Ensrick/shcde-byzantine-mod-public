"""Isolated Border Rider death polish; never used by the installed atlas.

Run ``--python this_file -- death`` or ``-- death_arrow`` on the usual uniform
scale base.  The output is under ``_work/death_polish``.  The approved builder
and its existing 2,848 private frames are not altered by these experiments.
"""

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import build_idle_death as original  # noqa: E402
import render_private_frames as private  # noqa: E402

br, bm, hc = original.br, original.bm, original.hc
OUT = HERE / "_work" / "death_polish"
ARROW_SCALE = 0.78                 # 0.70 m long, 26 mm across, from the 0.90 m review arrow
BLOOD_FIRST = 19
BLOOD_RADIUS = (0.40, 0.30)        # chief pool, below the fallen rider
BLOOD_SECONDARY = (0.24, 0.34, -0.60)  # connected lobe below the horse's shoulder
BLOOD_COLOURS = ((0.82, 0.0, 0.0, 1.0), (0.68, 0.0, 0.0, 1.0))
# The original outward launch sent the shaft through the falling barrel at
# phases 9-11.  The actual BVH sweep found this modest back/opposite-side
# launch clear of both horse and rider at every phase, with a 0.08 m first step.
SPEAR_OUTWARD_MPS = -1.6
SPEAR_FORE_MPS = 2.0
SPEAR_LIFT_MPS = 1.2
# The arrow-struck fall moves the horse differently during the late phases.
# The same sweep found this slightly faster rearward release clear through the
# final corpse frame, while keeping the first step under 0.15 m.
ARROW_SPEAR_OUTWARD_MPS = -2.4
ARROW_SPEAR_FORE_MPS = 0.0
ARROW_SPEAR_LIFT_MPS = 0.5
PROOF_PHASES = (7, 8, 9, 10, 11, 12, 13, 16, 18, 19, 20, 21, 22, 23, 24)


def blood_pool(stage, frames):
    """Flat, irregular blood under the rider, authored in the horse layer.

    The Horse Archer draws its horse layer first and its rider layer second.
    This patch therefore belongs with the horse, whose geometry will occlude
    the pool correctly; a pool on the rider layer could paint across the horse.
    """
    last = frames[-1]["pose"]
    centre = last.head("spine_02")
    bm_ = bmesh.new()
    for mat_index, (rx, ry, cy, n, phase) in enumerate(((*BLOOD_RADIUS, 0.0, 32, 0.5),
                                                        (*BLOOD_SECONDARY, 24, 1.7))):
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            wave = 1.0 + 0.10 * math.sin(3 * a + phase) + 0.055 * math.sin(7 * a + 1.9)
            ring.append(bm_.verts.new((rx * wave * math.cos(a),
                                       cy + ry * wave * math.sin(a), hc.GROUND_Z + 0.002)))
        bm_.faces.new(ring).material_index = mat_index
    materials = []
    for name, colour in zip(("BR_Death_Blood_Rider", "BR_Death_Blood_Horse"), BLOOD_COLOURS):
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        mat.diffuse_color = colour
        materials.append(mat)
    obj = br.mesh_object("BR_Death_Blood", bm_, materials, parent=stage.sc.tt)
    obj.hide_render = True
    obj.matrix_basis = Matrix.Translation((centre.x, centre.y, 0.0))
    stage.blood = obj
    stage.blood_centre = (centre.x, centre.y)
    return obj


def polish(stage, frames, arrow):
    """Keep the approved fall intact; adjust only dropped gear and corpse art."""
    original.props_for_deaths(stage, frames, arrow)
    sc = stage.sc
    dt = original.DEATH_DELAY / hc.UPDATES_PER_S
    spear_let = frames[original.SPEAR_OFF - 2]["spear"]
    spear_before = frames[original.SPEAR_OFF - 3]["spear"]
    outward = frames[-1]["S"].to_3x3().col[2].copy()
    outward.z = 0.0
    outward.normalize()
    outward_speed, fore_speed, lift_speed = (
        (ARROW_SPEAR_OUTWARD_MPS, ARROW_SPEAR_FORE_MPS, ARROW_SPEAR_LIFT_MPS)
        if arrow else (SPEAR_OUTWARD_MPS, SPEAR_FORE_MPS, SPEAR_LIFT_MPS))
    v0 = ((spear_let.translation - spear_before.translation) / dt +
          outward * outward_speed + Vector((0.0, fore_speed, lift_speed)))
    flat = Matrix.Rotation(math.radians(-90.0), 3, "X") @ Matrix.Rotation(math.radians(20.0), 3, "Y")
    for f in frames:
        p = f["p"]
        if p >= original.SPEAR_OFF:
            f["spear"] = original.drop(spear_let, v0, (p - original.SPEAR_OFF + 1) * dt,
                                       0.02, flat, 0.5)
        if arrow:
            # Keep the tip's point of entry fixed while reducing the visible shaft.
            m = f["arrow"]
            direction = m.to_3x3().col[2].normalized()
            f["arrow"] = Matrix.Translation(direction * (0.90 - 0.90 * ARROW_SCALE)) @ m
        f["blood_scale"] = original.smooth((p - BLOOD_FIRST + 1) / (25 - BLOOD_FIRST)) if p >= BLOOD_FIRST else 0.0
    if arrow:
        # Matrix-basis placement in show() replaces object scale, so shrink
        # the local mesh itself.  The original stage is discarded after this
        # isolated run; other states retain the approved arrow geometry.
        for vertex in stage.arrow.data.vertices:
            vertex.co *= ARROW_SCALE
    blood_pool(stage, frames)
    return frames


def show(stage, f):
    """Same private-frame state application plus the isolated blood object."""
    sc, kit = stage.sc, stage.kit
    stage.horse_pose(f["action"], f["frame"], 0.0)
    sc.horse_tt.matrix_basis = f["rear"] @ stage.horse_tt_rest
    bpy.context.view_layer.update()
    stage.apply(f["pose"])
    stage.bow.matrix_world = sc.tt.matrix_world @ f["bow_m"]
    kit["spear"].matrix_basis = f["spear"]
    kit["strap"].hide_render = not f["strap_on"]
    if f["strap_on"]:
        bm.set_strap(kit["strap"], f["strap"])
    bm.set_reins(kit["reins"], f["reins"])
    stage.arrow.hide_render = f["arrow"] is None
    if f["arrow"] is not None:
        stage.arrow.matrix_basis = f["arrow"]
    scale = f["blood_scale"]
    stage.blood.hide_render = scale <= 0.0
    stage.blood.matrix_basis = (Matrix.Translation((stage.blood_centre[0], stage.blood_centre[1], 0.0)) @
                                Matrix.Diagonal((scale, scale, 1.0, 1.0)))
    bpy.context.view_layer.update()


def render(mode, phases=PROOF_PHASES, mask=False):
    assert mode in ("death", "death_arrow")
    stage = original.Stage()
    frames, _land = original.death_frames(stage, mode == "death_arrow")
    polish(stage, frames, mode == "death_arrow")
    private.HORSE_KIT.add(stage.blood.name)
    writer = private.FrameWriter(OUT / "private_frames", size=private.DEATH_SIZE,
                                 resume=False, mask_pass=mask)
    try:
        for f in frames:
            if f["p"] not in phases:
                continue
            show(stage, f)
            for facing in range(8):
                writer.frame("horse", "arrow_death" if mode == "death_arrow" else "death", f["p"] - 1, facing)
                writer.frame("rider", "arrow_death" if mode == "death_arrow" else "death", f["p"] - 1, facing)
        writer.finish(mode, complete=len(phases) == 24)
    finally:
        stage.sc.horse_tt.matrix_basis = stage.horse_tt_rest


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["death"]
    options = set(args[1:])
    phases = tuple(range(1, 25)) if options & {"full", "mask-full"} else (24,) if "last" in options else PROOF_PHASES
    render(args[0], phases,
           bool(options & {"mask", "mask-full"}))
