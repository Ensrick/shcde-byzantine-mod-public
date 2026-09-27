"""The Varangian's downloaded gear models (gear/NOTES.md) as Blender meshes, with no other dependency, so any
process can put them on: the B3 builders (through b3/var_common.py), the core states, and the in-game atlas
renderer (runtime/preview/tools/unit_varangian.py), which only needs wear_core_kit().

gear/prepare_gear.py frames each model like the procedural prop it replaces and saves it to the git-ignored
gear/_source/prepared/<key>.blend. The models' licences allow our renders, not the model files, so these meshes
must never reach a committed .blend: var_common.strip_models() removes them before any save.

GEAR["source"] "procedural" (or the environment's VARANGIAN_GEAR=procedural) turns the models off.

steel_look() gives the outfit's helmet and mail their polished steel at render time, for the reviews and the atlases
alike; plain_look() takes it off before any save.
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


# The author (2026-09-27): "All the troops helmets should look metallic". The outfit's helmet bowl, the mail skirt on
# its sides and back, and the mail at the neck (gorget, front-slit liner) become polished steel at render time; the
# outfit .blend is never changed. Materials by name prefix, per object.
STEEL = {"metallic": 0.9, "roughness": 0.3}
STEEL_PARTS = {"Byzantine_Fitted_Helmet": ("Sol_Varangian_Helmet", "mail"),
               "Byzantine_Mail_Gorget": ("mail",), "Byzantine_Mail_Front_Slit_Liner": ("mail",)}
_PLAIN = {}               # material name -> its own (node metallic, node roughness, display metallic, display roughness)


def _bsdf(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def steel_look():
    """Render time only: the helmet and the mail (STEEL_PARTS) as polished steel (STEEL), their colours and textures
    kept. Sets the Principled BSDF's metallic and roughness, which Cycles renders the in-game atlases from, and the
    material's display values, which Workbench renders the review sheets and movies from. plain_look() puts the
    materials' own values back before any save. Returns {material: its own values}."""
    for obj_name, prefixes in STEEL_PARTS.items():
        obj = bpy.data.objects.get(obj_name)
        if obj is None:
            continue
        for slot in obj.material_slots:
            mat = slot.material
            if mat is None or not mat.name.startswith(prefixes) or mat.name in _PLAIN:
                continue
            metal, rough = _bsdf(mat).inputs["Metallic"], _bsdf(mat).inputs["Roughness"]
            assert not (metal.is_linked or rough.is_linked), f"{mat.name}: metallic or roughness comes from a node"
            _PLAIN[mat.name] = (metal.default_value, rough.default_value, mat.metallic, mat.roughness)
            metal.default_value = mat.metallic = STEEL["metallic"]
            rough.default_value = mat.roughness = STEEL["roughness"]
    return {name: tuple(round(v, 3) for v in own) for name, own in _PLAIN.items()}


_SHOWN = {}               # material name -> its own (display metallic, display roughness), for review_look


def review_look():
    """For the Workbench reviews with the specular highlight on (var_common.varangian_look): every other material's
    display metallic and roughness follow its Principled BSDF, its look in Cycles, and are matte (0, 0.8) where a
    texture drives them. Without this, Workbench's default roughness of 0.4 makes cloth and skin glossy.
    plain_look() puts them back."""
    for mat in bpy.data.materials:
        if mat.name in _PLAIN or mat.name in _SHOWN or not mat.use_nodes:
            continue
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        metal, rough = bsdf.inputs["Metallic"], bsdf.inputs["Roughness"]
        _SHOWN[mat.name] = (mat.metallic, mat.roughness)
        mat.metallic = 0.0 if metal.is_linked else metal.default_value
        mat.roughness = 0.8 if rough.is_linked else rough.default_value


def plain_look():
    """Before any save: the steel parts' materials get their own values back (steel_look), and every other
    material its own display values (review_look)."""
    for name, (metal, rough, shown_metal, shown_rough) in _PLAIN.items():
        mat = bpy.data.materials[name]
        _bsdf(mat).inputs["Metallic"].default_value, _bsdf(mat).inputs["Roughness"].default_value = metal, rough
        mat.metallic, mat.roughness = shown_metal, shown_rough
    for name, (shown_metal, shown_rough) in _SHOWN.items():
        mat = bpy.data.materials.get(name)
        if mat is not None:
            mat.metallic, mat.roughness = shown_metal, shown_rough
    _PLAIN.clear()
    _SHOWN.clear()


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
