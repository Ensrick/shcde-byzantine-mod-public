"""In-memory material IDs for exact horse-coat sprite recolouring.

The three Quaternius coat materials become R/G/B. Lower-leg faces become
white (R+G+B), which a compositor can distinguish from the three coat IDs.
All tack, rider, barding, hair, hooves, eyes, muzzle and other props stay
black while still occluding the horse. Only the horse mesh is recoloured;
no source .blend is saved.
"""

from collections import Counter

import bpy

COAT_IDS = {"Main": (1.0, 0.0, 0.0, 1.0),
            "Main_Dark": (0.0, 1.0, 0.0, 1.0),
            "Main_Light": (0.0, 0.0, 1.0, 1.0)}
LOWER_LEGS = {"FrontLowerLeg.L", "FrontLowerLeg.R",
              "BackLowerLeg.L", "BackLowerLeg.R"}


def prepare_scene(horse_name="Horse"):
    horse = bpy.data.objects[horse_name]
    assert horse.type == "MESH"
    original = [m.name for m in horse.data.materials]
    assert all(name in original for name in COAT_IDS), original
    for material in bpy.data.materials:
        material.diffuse_color = (0.0, 0.0, 0.0, 1.0)
    ids = {}
    for name, rgba in COAT_IDS.items():
        material = bpy.data.materials.new("Horse_Coat_ID_" + name)
        material.diffuse_color = rgba
        ids[name] = len(horse.data.materials)
        horse.data.materials.append(material)
    white = bpy.data.materials.new("Horse_Coat_ID_LowerLeg")
    white.diffuse_color = (1.0, 1.0, 1.0, 1.0)
    lower_index = len(horse.data.materials)
    horse.data.materials.append(white)
    names = {group.index: group.name for group in horse.vertex_groups}
    counts = Counter()
    for poly in horse.data.polygons:
        material_name = original[poly.material_index]
        if material_name not in COAT_IDS:
            continue
        votes = []
        for vertex_index in poly.vertices:
            groups = horse.data.vertices[vertex_index].groups
            if groups:
                votes.append(names[max(groups, key=lambda g: g.weight).group] in LOWER_LEGS)
        if votes and sum(votes) >= len(votes) / 2:
            poly.material_index = lower_index
            counts["lower"] += 1
        else:
            poly.material_index = ids[material_name]
            counts[material_name] += 1
    assert counts["lower"] >= 40, counts
    assert sum(counts.values()) >= 800, counts
    set_flat_shading()
    return dict(counts)


def blacken_late_materials():
    for material in bpy.data.materials:
        if not material.name.startswith("Horse_Coat_ID_"):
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
