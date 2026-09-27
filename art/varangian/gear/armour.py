"""The Varangian's armour at render time: nordwar's "Viking lamellar armor" (gear/prepare_armour.py) worn on his rig
in place of the outfit's coat, mail, sleeves and helmet, and over his body, which it hides. Only his own hands stay,
in the gloves' leather, so the B3 power grip on every haft is unchanged.

In memory only (the prepared file's licence forbids passing the model on): strip_armour() takes it all off before
any save, and puts the outfit, the hands' materials and modifiers back as they were.

  import armour; armour.wear_armour()      # after the .blend is open and the rig is posed or not
"""

from pathlib import Path

import bpy
from mathutils import Matrix

PREPARED = Path(__file__).resolve().parent / "_source" / "prepared"
FILE = PREPARED / "varangian_armour.blend"
KEY = "varangian_armour"
RIG = "Shared_Humanoid_CC0_Rig"
# the outfit and body it replaces, hidden while it is worn
HIDDEN = ("Sol_Lamellar_Coat", "Sol_Lamellar_Plates", "Byzantine_Fitted_Helmet", "Byzantine_Mail_Gorget",
          "Byzantine_Mail_Front_Slit_Liner", "Byzantine_Padded_Sleeve_L", "Byzantine_Padded_Sleeve_R",
          "Shared_Humanoid_Rectangular_Buckle", "Male_Peasant_Body", "Male_Peasant_Legs", "Male_Peasant_Feet",
          "CC0_Head_Only", "CC0_Eyes", "CC0_Eyebrows")
HANDS = "Male_Peasant_Arms"                    # his arms mesh: only the hands stay
HAND_BONES = ("hand_", "index_", "middle_", "ring_", "pinky_", "thumb_")
GLOVE = {"srgb": (0.25, 0.208, 0.184), "roughness": 0.6}      # the gloves' leather: the BG map's mean colour
MASK, GROUP = "Varangian_Armour_Hands_Only", "Varangian_Armour_Hands"
_WORN = {}


def _linear(c):
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def glove_material():
    mat = bpy.data.materials.get("Varangian_Armour_Glove") or bpy.data.materials.new("Varangian_Armour_Glove")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    colour = (*_linear(GLOVE["srgb"]), 1.0)
    bsdf.inputs["Base Color"].default_value = colour
    bsdf.inputs["Roughness"].default_value = GLOVE["roughness"]
    mat.diffuse_color, mat.roughness = colour, GLOVE["roughness"]
    mat["gear_model"] = KEY
    return mat


def wear_armour():
    """Link the prepared armour to the rig (Armature modifiers), hide the outfit and body it replaces, keep only his
    hands in the gloves' leather. Returns the armour's objects."""
    if _WORN:
        return _WORN["objects"]
    if not FILE.exists():
        raise FileNotFoundError(f"{FILE} is missing: run art/varangian/gear/prepare_armour.py")
    with bpy.data.libraries.load(str(FILE), link=False) as (src, dst):
        dst.objects = list(src.objects)
    rig = bpy.data.objects[RIG]
    coll = rig.users_collection[0]
    objs = []
    for obj in dst.objects:
        coll.objects.link(obj)
        obj.parent = rig
        obj.matrix_parent_inverse = Matrix.Identity(4)
        obj.matrix_basis = Matrix.Identity(4)
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = rig
        obj.hide_render = obj.hide_viewport = False
        objs.append(obj)
    hidden = {}
    for name in HIDDEN:
        obj = bpy.data.objects.get(name)
        if obj is not None:
            hidden[name] = obj.hide_render
            obj.hide_render = True
    arms = bpy.data.objects[HANDS]
    names = {g.index: g.name for g in arms.vertex_groups}
    keep = []
    for v in arms.data.vertices:
        hand = sum(g.weight for g in v.groups if names.get(g.group, "").startswith(HAND_BONES))
        total = sum(g.weight for g in v.groups) or 1.0
        if hand / total >= 0.5:
            keep.append(v.index)
    group = arms.vertex_groups.new(name=GROUP)
    group.add(keep, 1.0, "REPLACE")
    mask = arms.modifiers.new(MASK, "MASK")
    mask.vertex_group = GROUP
    arms.modifiers.move(len(arms.modifiers) - 1, 0)          # before the Armature modifier
    glove = glove_material()
    slots = []
    for i, slot in enumerate(arms.material_slots):
        slots.append((i, slot.link, slot.material))
        slot.link = "OBJECT"
        slot.material = glove
    _WORN.update({"objects": objs, "hidden": hidden, "slots": slots})
    return objs


def strip_armour():
    """Before any save: the armour's objects, meshes, materials and images out of bpy.data; the outfit, his arms'
    materials, vertex groups and modifiers as they were."""
    if not _WORN:
        return
    for name, was in _WORN["hidden"].items():
        bpy.data.objects[name].hide_render = was
    arms = bpy.data.objects[HANDS]
    for i, link, mat in _WORN["slots"]:
        arms.material_slots[i].material = None
        arms.material_slots[i].link = link
    if MASK in arms.modifiers:
        arms.modifiers.remove(arms.modifiers[MASK])
    if GROUP in arms.vertex_groups:
        arms.vertex_groups.remove(arms.vertex_groups[GROUP])
    for obj in _WORN["objects"]:
        bpy.data.objects.remove(obj, do_unlink=True)
    for blocks in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for block in [b for b in blocks if b.get("gear_model") == KEY]:
            blocks.remove(block)
    _WORN.clear()
