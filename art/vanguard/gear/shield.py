"""The Vanguard's kite shield as the author's download (mypPi's "Kite Shield", NOTES.md): the prepared mesh
(prepare_kite_shield.py) put on the kite shield props of Vanguard_Actions.blend and of the shared motions'
back gear, its leather and wood in team colour, and taken off before any save (as sulitsa.py and magpie.py:
the committed .blend keeps the procedural shield).

Team colour (the author, 2026-09-27: "Make sure the shield surface uses team color for the non metallic
parts"), as the Cataphract's plume: the team materials and the shield objects carry team_colour = 1, which
the atlas's mask pass marks. install(team) shows them "sample" (palette 1, as the game would tint them: the
reviews) or "neutral" (their grey, TEAM_BASE at the middle: the atlas's colour pass).

  import shield             # art/vanguard/gear on sys.path
  shield.install("sample")  # or "neutral"
"""

from pathlib import Path

import bpy
from bpy.app.handlers import persistent

HERE = Path(__file__).resolve().parent
MODEL = HERE / "_source" / "prepared" / "kite_shield.blend"
KEY = "kite_shield"
# the shield on his arm, the sword attacks' own copy, the deaths' falling copy and the shared motions' one on
# his back (art/shared_motions/sm_common.py)
PROPS = ("Vanguard_Kite_Shield", "Vanguard_Kite_Shield_Melee", "Vanguard_Death_Shield", "SM_Vanguard_Kite_Back")
# slung on his back its arm straps would lie flat under it; standing out 66 mm they sank into his back, hidden
# under the board, so the stowed shield goes without them
STOWED = ("SM_Vanguard_Kite_Back",)
STRAPS = "Kite_Shield_Straps"
_SAVED, _MESH, _STATE = {}, [], {"team": "sample"}


def stowed_model():
    """The model without its arm straps' faces (for STOWED), made once per process."""
    if len(_MESH) < 2:
        import bmesh
        me = model().copy()
        # a numeric suffix: the identity atlas renderer (runtime/preview/tools/render_identity_sprites.py, base_name)
        # then traces the copy to its prepared file for the release gate
        me.name = model().name + ".900"
        me["gear_stowed"] = 1
        index = [m.name for m in me.materials].index(STRAPS)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == index], context="FACES")
        bm.to_mesh(me)
        bm.free()
        me["gear_model"] = KEY
        _MESH.append(me)
    return _MESH[1]


def model():
    """The prepared mesh with its materials and images, appended once per process. Missing: unzip
    kite-shield.zip and run prepare_kite_shield.py (NOTES.md)."""
    if not _MESH:
        if not MODEL.exists():
            raise FileNotFoundError(f"{MODEL} is missing: unzip kite-shield.zip into art/vanguard/gear/_source/kite_shield/ "
                                    f"and run art/vanguard/gear/prepare_kite_shield.py (art/vanguard/gear/NOTES.md)")
        with bpy.data.libraries.load(str(MODEL), link=False) as (src, dst):
            dst.meshes = [n for n in src.meshes if n.startswith("Kite_Shield")]
            dst.images = list(src.images)
        me = dst.meshes[0]
        me.use_fake_user = False
        for img in dst.images:
            img.use_fake_user = False
        _MESH.append(me)
        print(f"## shield: {me.name} from {MODEL.name} ({me.get('gear_source')})")
    return _MESH[0]


def team_colour(team="sample"):
    """The team materials' texture: "sample" (palette 1) or "neutral" (the atlas's grey)."""
    _STATE["team"] = team
    for mat in model().materials:
        images = mat.get("team_images")
        if not images:
            continue
        tex = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
        tex.image = bpy.data.images[images[team]]


def team_objects():
    """The shield props now on the model: what the atlas's mask pass marks (with their team materials)."""
    return [o for o in bpy.data.objects if o.type == "MESH" and o.data.get("gear_model") == KEY]


def install(team="sample"):
    """Every kite shield prop there is on the model, tagged team_colour = 1; the save guard is registered."""
    done = []
    for name in PROPS:
        obj = bpy.data.objects.get(name)
        if obj is None:
            continue
        if obj.data.get("gear_model") != KEY:
            _SAVED[name] = obj.data
        obj.data = stowed_model() if name in STOWED else model()
        obj["team_colour"] = 1.0
        done.append(name)
    team_colour(team)
    for handlers, fn in ((bpy.app.handlers.save_pre, _before_save), (bpy.app.handlers.save_post, _after_save)):
        if fn not in handlers:
            handlers.append(fn)
    bpy.context.view_layer.update()
    return done


def strip():
    """Every shield prop back on the mesh it was saved with, untagged; the model's mesh, materials and images
    leave bpy.data."""
    for name, me in list(_SAVED.items()):
        obj = bpy.data.objects.get(name)
        if obj is not None:
            obj.data = me
            if "team_colour" in obj:
                del obj["team_colour"]
    for blocks in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for block in [b for b in blocks if b.get("gear_model") == KEY]:
            blocks.remove(block)
    _MESH.clear()


@persistent
def _before_save(_path):
    strip()


@persistent
def _after_save(_path):
    if _SAVED:
        install(_STATE["team"])
