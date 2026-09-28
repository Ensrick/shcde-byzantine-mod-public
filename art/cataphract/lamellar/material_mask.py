"""Workbench material IDs for the Cataphract's metal lamellar plates.

Red is the rider's light plates, green the rider's dark plates, and blue the
horse barding plates. With HELMET_GOLD the helmet's metal (its steel and its
scale aventail) is red too, so the gold finish gilds it with the plates. Every
other visible surface occludes them in black. The source outfit and meshes are
only read; no Blender file is saved.
"""

from collections import Counter

import bpy


# the author, 2026-09-27: "The helmets on the gold lamellar cataphracts are not
# gold". The helmet's steel (bowl, face mask, finial) and its aventail take the
# light plates' ID; its team plume stays exact (recolor_lamellar's team mask).
# Must match recolor_lamellar.HELMET_GOLD (check_lamellar_masks compares IDS).
HELMET_GOLD = True
HELMET = {
    "Cataphract_Helmet_Steel": (1.0, 0.0, 0.0, 1.0),
    "Cataphract_Helmet_Scales": (1.0, 0.0, 0.0, 1.0),
}
IDS = {
    "Sol_Lamellar_Light": (1.0, 0.0, 0.0, 1.0),
    "Sol_Lamellar_Dark": (0.0, 1.0, 0.0, 1.0),
    "cat_barding_1": (0.0, 0.0, 1.0, 1.0),
    **(HELMET if HELMET_GOLD else {}),
}
PREFIX = "Cataphract_Lamellar_ID_"


def prepare_scene():
    """Replace only target material slots with ID materials in this scene."""
    found = Counter()
    ids = {}
    for name, rgba in IDS.items():
        mat = bpy.data.materials.new(PREFIX + name)
        mat.diffuse_color = rgba
        ids[name] = mat
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        for slot in obj.material_slots:
            if slot.material is not None and slot.material.name in ids:
                name = slot.material.name
                found[name] += len(obj.data.polygons)
                # Object slots avoid modifying a shared mesh or the read-only
                # source outfit while still following the posed geometry.
                slot.link = "OBJECT"
                slot.material = ids[name]
    missing = set(IDS) - set(found)
    assert not missing, f"lamellar materials not found: {sorted(missing)}"
    blacken_late_materials()
    set_flat_shading()
    return dict(found)


def blacken_late_materials():
    """Pose builders can create more materials after the first mask frame."""
    for material in bpy.data.materials:
        if not material.name.startswith(PREFIX):
            material.diffuse_color = (0.0, 0.0, 0.0, 1.0)


def set_flat_shading():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.film_transparent = True
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.light = "FLAT"
    scene.display.shading.show_shadows = False
    scene.display.shading.show_cavity = False
    scene.display.shading.show_object_outline = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
