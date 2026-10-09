"""Isolated R11 gear proposal; existing objects remain animation mounts.

This does not alter production exporters or their visibility routing.
The old sword and scabbard remain intact and are hidden only in this proposal.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / 'art/shared_gear/spathion_r1'))
from append_asset import append_spathion


def fit():
    old_sword = bpy.data.objects['IB_Spathion']
    old_sheath = bpy.data.objects['IB_Scabbard']
    assert old_sword.parent_bone == 'hand_r' or old_sword.animation_data
    # The verified grip-wrap socket supplies the actual palm centre. Keep the
    # approved sword roll/blade direction, rather than reposing the hand.
    manifest = __import__('json').loads((REPO / 'art/shared_humanoid/candidates/grip_wrap_solver/'
                                       'uniform_neutral_cup/power_grip_hand_local.json').read_text())
    hand = bpy.data.objects['Shared_Humanoid_CC0_Rig'].pose.bones['hand_r']
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    palm = rig.matrix_world @ hand.matrix @ Vector(manifest['body_sockets']['right_palm_power_grip']['translation_m'])
    anchor = old_sword.matrix_world.inverted() @ palm
    # Existing Magpie has its broad blade/guard direction along Y; R11 uses X.
    roll = Matrix.Rotation(math.pi / 2, 4, 'Z')
    drawn_local = Matrix.Translation(anchor) @ roll
    # Measured original leather mouth is its minimum local Z. Preserve its
    # actual opening centre; R11's mouth is at +.096m, not at the root origin.
    leather = [i for i,m in enumerate(old_sheath.data.materials) if m and 'Leather' in m.name]
    ids = {j for p in old_sheath.data.polygons if p.material_index in leather for j in p.vertices}
    coords = [old_sheath.data.vertices[j].co for j in ids]
    mouth_z = min(v.z for v in coords)
    rim = [v for v in coords if abs(v.z - mouth_z) < 1e-5]
    mouth = Vector(((min(v.x for v in rim)+max(v.x for v in rim))/2,
                    (min(v.y for v in rim)+max(v.y for v in rim))/2, mouth_z))
    sheath_local = Matrix.Translation(mouth - Vector((0,0,.096))) @ roll
    col = bpy.data.collections.new('IB_Spathion_R11_Proposed')
    bpy.context.scene.collection.children.link(col)
    kit = append_spathion(col)
    for root, parent, local in ((kit['drawn_root'], old_sword, drawn_local),
                                (kit['sheathed_root'], old_sheath, sheath_local)):
        root.parent = parent
        root.matrix_parent_inverse = Matrix.Identity(4)
        root.matrix_basis = local
        root['unit_fit'] = 'Icon Bearer R1; proposed, not export-approved'
    for obj in kit['sheathed_sword']:
        obj.hide_render = True
        obj.hide_set(True)
    old_sword.hide_render = True
    old_sheath.hide_render = True
    # hide_set on the old mount would also hide children in some UI operations;
    # retain its viewport as a wire diagnostic, not a visible double weapon.
    old_sword.display_type = 'WIRE'
    old_sheath.display_type = 'WIRE'
    bpy.context.view_layer.update()
    return kit, dict(palm_world_m=list(palm), old_weapon_anchor_m=list(anchor),
                    old_sheath_mouth_local_m=list(mouth), rigid_roll_degrees=90,
                    new_grip_scale=[1,1,1], source_proportions_unchanged=True,
                    drawn_local=[list(r) for r in drawn_local],
                    sheath_local=[list(r) for r in sheath_local])
