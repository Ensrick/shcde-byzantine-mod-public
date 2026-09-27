"""The Vanguard's javelins as the author's sulitsa (NOTES.md): the prepared mesh (prepare_sulitsa.py) put on
every javelin prop of Vanguard_Actions.blend, and taken off before any save.

The CGTrader licence forbids passing the model on, so it never reaches a committed .blend: the saved
props keep the procedural javelin (build_vanguard.javelin), install() swaps the sulitsa onto them for the
run, and a save handler puts the saved meshes back and removes the model's data before any save (and
swaps the sulitsa on again after it). Each prop keeps its object, frame, parent and actions; the new mesh
is in the same frame (origin at the grip, +Z to the point); the shield-hand bundle's spares, whose own
meshes sit 31 mm either side of the middle one, sit SPREAD either side.

  import sulitsa            # art/vanguard/gear on sys.path
  sulitsa.install()         # before rendering; use_sulitsa.py does this as a --python pre-script
"""

from pathlib import Path

import bpy
from bpy.app.handlers import persistent
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
MODEL = HERE / "_source" / "prepared" / "sulitsa.blend"
KEY = "sulitsa"
# every javelin prop: the throwing javelin, the three in the shield hand, the deaths' falling copies and the
# shared motions' three strapped on his back (art/shared_motions/sm_common.py)
PROPS = ("Vanguard_Javelin_Throw", "Vanguard_Javelin_Left_A", "Vanguard_Javelin_Left_B", "Vanguard_Javelin_Left_C",
         "Vanguard_Death_Javelin", "Vanguard_Death_Spare_b", "Vanguard_Death_Spare_c",
         "SM_Vanguard_Javelin_0", "SM_Vanguard_Javelin_1", "SM_Vanguard_Javelin_2")
# the shield-hand bundle's spares: build_vanguard set them 31 mm either side of the middle one (a 33 mm
# procedural shaft); the sulitsa's 31 mm grip bindings, side by side at the fist, need SPREAD to clear each other
SPREAD = 0.033
# the model's two materials become the Vanguard's own, where the open file has them
OWN = {"Sulitsa_Wood": "Vanguard_Javelin_Wood", "Sulitsa_Iron": "Vanguard_Weapon_Steel",
       "Sulitsa_Leather": "Vanguard_Shield_Leather"}
_SAVED, _MESHES = {}, {}


def model(xoff=0.0):
    """The prepared mesh shifted `xoff` m along x, appended once per process. Missing: run
    convert_sulitsa.py (Blender 5.2) and prepare_sulitsa.py (NOTES.md)."""
    key = round(xoff, 4)
    if key in _MESHES:
        return _MESHES[key]
    if 0.0 not in _MESHES:
        if not MODEL.exists():
            raise FileNotFoundError(f"{MODEL} is missing: run art/vanguard/gear/convert_sulitsa.py (Blender 5.2), "
                                    f"then prepare_sulitsa.py (art/vanguard/gear/NOTES.md)")
        with bpy.data.libraries.load(str(MODEL), link=False) as (src, dst):
            dst.meshes = [n for n in src.meshes if n.startswith("Sulitsa")]
        me = dst.meshes[0]
        me.use_fake_user = False
        for i, mat in enumerate(me.materials):
            own = bpy.data.materials.get(OWN.get(mat.name, ""))
            if own is not None:
                me.materials[i] = own
                bpy.data.materials.remove(mat)
        _MESHES[0.0] = me
        print(f"## sulitsa: {me.name} from {MODEL.name} ({me.get('gear_source')})")
    if key not in _MESHES:
        me = _MESHES[0.0].copy()
        # a numeric suffix: the identity atlas renderer (runtime/preview/tools/render_identity_sprites.py, base_name)
        # then traces the copy to its prepared file for the release gate
        me.name = f"{_MESHES[0.0].name}.{900 + len(_MESHES)}"
        me["gear_offset_m"] = key
        me.transform(Matrix.Translation((key, 0.0, 0.0)))
        _MESHES[key] = me
    return _MESHES[key]


def install():
    """Every javelin prop on the sulitsa; returns {prop: x shift}. The save guard is registered."""
    done = {}
    for name in PROPS:
        obj = bpy.data.objects.get(name)
        if obj is None:
            continue
        if "gear_model" not in obj.data:
            _SAVED[name] = obj.data
        own = _SAVED[name]
        xs = [v.co.x for v in own.vertices]
        xoff = round((min(xs) + max(xs)) / 2.0, 4)
        if abs(xoff) > 1e-3:
            xoff = SPREAD if xoff > 0 else -SPREAD
        obj.data = model(xoff)
        done[name] = xoff
    for handlers, fn in ((bpy.app.handlers.save_pre, _before_save), (bpy.app.handlers.save_post, _after_save)):
        if fn not in handlers:
            handlers.append(fn)
    bpy.context.view_layer.update()
    return done


def strip():
    """Every javelin prop back on the mesh it was saved with; the model's meshes and materials leave bpy.data."""
    for name, me in list(_SAVED.items()):
        obj = bpy.data.objects.get(name)
        if obj is not None:
            obj.data = me
    for blocks in (bpy.data.meshes, bpy.data.materials):
        for block in [b for b in blocks if b.get("gear_model") == KEY]:
            blocks.remove(block)
    _MESHES.clear()


@persistent
def _before_save(_path):
    strip()


@persistent
def _after_save(_path):
    if _SAVED:
        install()
