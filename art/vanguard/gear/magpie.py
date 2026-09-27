"""The Vanguard's sword as the author's "Magpie" (NOTES.md): the prepared mesh (prepare_magpie.py) put on the
sword props of Vanguard_Actions.blend, and taken off before any save.

The Sketchfab licence forbids redistributing the model, so it never reaches a committed .blend: the saved
props keep the procedural sword (build_vanguard.sword), install() swaps the Magpie onto them for the run,
and a save handler puts the saved meshes back and removes the model's mesh, material and texture before
any save (and swaps the Magpie on again after it). Each prop keeps its object, frame, parent and actions;
the new mesh is in the same frame (origin at the fist's centre, +Z to the point, +X along the guard).

  import magpie             # art/vanguard/gear on sys.path
  magpie.install()          # before rendering; use_magpie.py does this as a --python pre-script
"""

from pathlib import Path

import bpy
from bpy.app.handlers import persistent

HERE = Path(__file__).resolve().parent
MODEL = HERE / "_source" / "prepared" / "magpie.blend"
KEY = "magpie"
# the sword in his hand, the deaths' falling copy and the shared motions' one sheathed on his back
PROPS = ("Vanguard_Sword", "Vanguard_Death_Sword", "SM_Vanguard_Sword_Sheathed")
_SAVED, _MESH = {}, []


def model():
    """The prepared mesh with its material and texture, appended once per process. Missing: unzip
    magpie.zip and run prepare_magpie.py (NOTES.md)."""
    if not _MESH:
        if not MODEL.exists():
            raise FileNotFoundError(f"{MODEL} is missing: unzip magpie.zip into art/vanguard/gear/_source/magpie/ and "
                                    f"run art/vanguard/gear/prepare_magpie.py (art/vanguard/gear/NOTES.md)")
        with bpy.data.libraries.load(str(MODEL), link=False) as (src, dst):
            dst.meshes = [n for n in src.meshes if n.startswith("Magpie")]
        me = dst.meshes[0]
        me.use_fake_user = False
        _MESH.append(me)
        print(f"## magpie: {me.name} from {MODEL.name} ({me.get('gear_source')})")
    return _MESH[0]


def install():
    """Every sword prop on the Magpie; returns the props. The save guard is registered."""
    done = []
    for name in PROPS:
        obj = bpy.data.objects.get(name)
        if obj is None:
            continue
        if obj.data.get("gear_model") != KEY:
            _SAVED[name] = obj.data
        obj.data = model()
        done.append(name)
    for handlers, fn in ((bpy.app.handlers.save_pre, _before_save), (bpy.app.handlers.save_post, _after_save)):
        if fn not in handlers:
            handlers.append(fn)
    bpy.context.view_layer.update()
    return done


def strip():
    """Every sword prop back on the mesh it was saved with; the model's mesh, material and texture leave
    bpy.data."""
    for name, me in list(_SAVED.items()):
        obj = bpy.data.objects.get(name)
        if obj is not None:
            obj.data = me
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
        install()
