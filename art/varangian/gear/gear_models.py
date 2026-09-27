"""The Varangian's downloaded gear models (gear/NOTES.md) as Blender meshes, with no other dependency, so any
process can put them on: the B3 builders (through b3/var_common.py), the core states, and the in-game atlas
renderer (runtime/preview/tools/unit_varangian.py), which only needs wear_core_kit().

gear/prepare_gear.py frames each model like the procedural prop it replaces and saves it to the git-ignored
gear/_source/prepared/<key>.blend. The models' licences allow our renders, not the model files, so these meshes
must never reach a committed .blend: var_common.strip_models() removes them before any save.

GEAR["source"] "procedural" (or the environment's VARANGIAN_GEAR=procedural) turns the models off.
"""

import os
from pathlib import Path

import bpy
from mathutils import Matrix

PREPARED = Path(__file__).resolve().parent / "_source" / "prepared"
FILES = {k: PREPARED / f"{k}.blend" for k in ("hand_axe", "danish_axe", "sword", "round_shield")}
SHIELD_RIM = 0.006        # the procedural shield's rim band stands this far outside its board
GEAR = {"source": os.environ.get("VARANGIAN_GEAR", "model")}     # "model" or "procedural"
# each core loadout's weapon model and shield board radius (varangian_core_common.LOADOUTS)
LOADOUT_WEAPON = {"danish_axe": "danish_axe", "sword_shield": "sword", "one_hand_axe": "hand_axe"}
LOADOUT_SHIELD_RADIUS = {"danish_axe": 0.43, "sword_shield": 0.40, "one_hand_axe": 0.40}
_MODELS = {}


def model_mesh(key, radius=None):
    """The prepared model's mesh, appended once per process; the shield scaled from the board radius it was
    prepared for (0.40 m) to `radius`, its rim's outer edge SHIELD_RIM outside the board as the procedural
    shield's. The scaled copy keeps Blender's own .001-style name, so the identity renderer's gear record, which
    finds a prepared file by mesh name without that suffix, lists round_shield.blend for it too. Missing file:
    run art/varangian/gear/prepare_gear.py (gear/NOTES.md)."""
    if key not in _MODELS:
        path = FILES[key]
        if not path.exists():
            raise FileNotFoundError(f"{path} is missing: run art/varangian/gear/prepare_gear.py, or set "
                                    f"VARANGIAN_GEAR=procedural")
        with bpy.data.libraries.load(str(path), link=False) as (src, dst):
            dst.meshes = list(src.meshes)
        me = dst.meshes[0]
        me.use_fake_user = False
        _MODELS[key] = me
        print(f"## gear {key}: {me.name} from {path.name} ({me.get('gear_source')})")
    me = _MODELS[key]
    if key != "round_shield" or radius is None or abs(radius - me["gear_reference_radius"]) < 1e-6:
        return me
    if (key, radius) not in _MODELS:
        scaled = me.copy()
        scaled.transform(Matrix.Scale((radius + SHIELD_RIM) / (me["gear_reference_radius"] + SHIELD_RIM), 4))
        scaled["gear_radius"] = radius
        _MODELS[(key, radius)] = scaled
    return _MODELS[(key, radius)]


def clear():
    _MODELS.clear()


def wear_core_kit():
    """In a process that opened art/varangian/Varangian_Core.blend (never to be saved): give every loadout's
    saved weapon and shield (Varangian_Core_<loadout>_Weapon and _Shield) the models' meshes. A no-op with
    procedural gear. Returns {object name: mesh name}."""
    if GEAR["source"] != "model":
        return {}
    worn = {}
    for loadout, weapon in LOADOUT_WEAPON.items():
        for suffix, mesh in (("Weapon", model_mesh(weapon)),
                             ("Shield", model_mesh("round_shield", LOADOUT_SHIELD_RADIUS[loadout]))):
            obj = bpy.data.objects[f"Varangian_Core_{loadout}_{suffix}"]
            obj.data = mesh
            worn[obj.name] = mesh.name
    return worn
