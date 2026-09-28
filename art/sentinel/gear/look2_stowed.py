"""Look 2 in the shared motions (art/shared_motions/: the dig, the ladder climb and the fall off a ladder), which render
on his outfit (art/outfits/outfit_sentinel.blend) with sm_common's stowed kit: Faolan's helmet with its skirt and the
hip quiver on its strap, as every other state wears them; the bow stays slung across the shield on his back.

At render time only (Sol's and hoplite-actions' files are not touched; the outfit is never saved):
- the helmet and its skirt: faolan_helmet.install, the skirt built as there in the design pose (the walk's first frame,
  its action appended from Sentinel_Actions.blend, read only) on the same body, where the drape feels Sol's shield
  (Sentinel_Shield_Back) the kit's copy of it, still at Sol's place when this runs (stow_kit moves it after);
- the quiver: sm_common's copy of Sol's (its model arrows already in, sentinel_gear.use_quiver) made the slim case
  and hung as hip_quiver.install hangs it, its strap laid on his coat from it, but at the motion's own place
  (data/stowed_place.json, stowed_place.py): at the hip quiver's place his right arm crosses it on the ladder as the
  hand goes to the lower rungs, and the dig's bend brings his coat's hem into it. On the ladder it stays the kit's
  "quiver", so the fall takes it off with the shield and the bow (sm_common.FALL_GROUP; lying on his back he would
  be on it), the strap staying on him; in the dig it joins the kit as "hip_quiver", its place already clear of him,
  so sm_dig.fit_swing leaves it where it is.
stowed_check.py compares the helmet, skirt, strap and quiver with dress()'s on Sentinel_Actions.blend and checks them
over the motions.

  import look2_stowed; look2_stowed.install(kit)     # (sentinel_gear.dress_stowed does this when SENTINEL_LOOK=2)
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sentinel_gear as sg  # noqa: E402
import hip_quiver as hq  # noqa: E402
import faolan_helmet as fh  # noqa: E402

ACTIONS_BLEND = HERE.parent / "Sentinel_Actions.blend"
PLACES = HERE / "data" / "stowed_place.json"
KIT_SHIELD = "SM_Sentinel_Shield_Back"          # sm_common._stow's copy of Sol's shield
_STATE = {}


def motion():
    """The shared motion this Blender sets up: its builder (unit_shared_motions.builder) is imported before the kit is
    stowed, and a Blender sets up one motion."""
    found = [m for m, name in (("ladder", "sm_ladder"), ("dig", "sm_dig")) if name in sys.modules]
    if len(found) != 1:
        raise SystemExit(f"look2_stowed: which shared motion is this? builders imported: {found}")
    return found[0]


def design_action():
    """faolan_helmet.DESIGN's action (the walk), appended from Sentinel_Actions.blend when the open file has none."""
    name = fh.DESIGN[0]
    if bpy.data.actions.get(name) is None:
        with bpy.data.libraries.load(str(ACTIONS_BLEND), link=False) as (src, dst):
            dst.actions = [name]
    return bpy.data.actions[name]


def at_rest(rig):
    """The rig put at rest (no action, every bone's basis the identity); returns a function that puts back its action,
    the frame and its pose."""
    scene = bpy.context.scene
    ad = rig.animation_data
    action, slot = (ad.action, ad.action_slot) if ad else (None, None)
    frame = scene.frame_current
    pose = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    if ad:
        ad.action = None
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()

    def back():
        if ad:
            ad.action = action
            if action is not None and slot is not None:
                ad.action_slot = slot
        scene.frame_set(frame)
        for name, m in pose.items():
            rig.pose.bones[name].matrix_basis = m
        bpy.context.view_layer.update()
    return back


def hang(rig, quiver, place):
    """The quiver hung at the hip quiver's place moved by `place` (stowed_place.json's) and its strap laid from it, as
    hip_quiver.install does at its own. Returns the strap."""
    saved = dict(hq.PLACE)
    m = saved["mouth"]
    hq.PLACE.update(mouth=(m[0] + place["dx"], m[1] + place["dy"], m[2] + place["dz"]),
                    forward_deg=place["forward_deg"], in_deg=place["in_deg"])
    back = at_rest(rig)
    try:
        quiver.matrix_world = rig.matrix_world @ hq.case_frame()
        return hq.strap(rig)
    finally:
        hq.PLACE.clear()
        hq.PLACE.update(saved)
        back()


def install(kit):
    """Look 2 on the stowed kit (sm_common._stow's, after sentinel_gear.dress_stowed's models). Returns what changed."""
    rig = bpy.data.objects.get(fh.RIG)
    if rig is None or "quiver" not in kit or _STATE:
        return []
    where = motion()
    quiver = kit["quiver"]
    sg.rb.use_mesh(quiver, hq.slim_mesh(quiver))
    strap = hang(rig, quiver, json.loads(PLACES.read_text(encoding="utf-8"))[where])
    if where == "dig":
        kit["hip_quiver"] = kit.pop("quiver")
    design_action()
    drape = fh.DRAPE_ON
    fh.DRAPE_ON = tuple(KIT_SHIELD if n == "Sentinel_Shield_Back" else n for n in drape)
    try:
        helmet = fh.install()
    finally:
        fh.DRAPE_ON = drape
    # his own helmet stays out of the render, but in the viewport: the builders' checks count it as his head wherever
    # it is (var_common.visible_body), and hidden there it would stay where it was hidden, in the standing pose
    old = bpy.data.objects.get(fh.HELMET)
    if old is not None:
        old.hide_viewport = False
    _STATE["kit"] = [quiver.name, strap.name] + helmet
    return list(_STATE["kit"])
