"""R35 render-resume tint, with guarded private-clone lifetime cleanup.

The original cloth_preview.py and its render evidence remain frozen.
This version preserves the same apply API and shader/color/slot assignments.
restore handles ONLY the known private preview clone's inherited fake user.
No source data, native save, render settings, or shader inputs are changed.
"""
import bpy

SOURCE_MATERIAL = 'team_colour_varangian_cloak_red'
TEAM_GREY = .84
PALETTE = {1: (.800, .109, .219), 2: (.058, .572, .831)}


def _linear(value):
    return value / 12.92 if value <= .04045 else ((value + .055) / 1.055) ** 2.4


def apply(object_names, player=1):
    """Return receipt and restore token; same native tint as frozen v1."""
    names = tuple(object_names)
    assert names and len(names) == len(set(names)), 'Explicit unique R35 cloak objects required'
    assert all(name.startswith('Lord_R35_') for name in names), 'Source objects cannot be preview-overridden'
    assert player is None or player in PALETTE, 'Only reviewed red/blue or neutral previews'
    original = bpy.data.materials[SOURCE_MATERIAL]
    bsdf = original.node_tree.nodes.get('Principled BSDF')
    assert bsdf and not bsdf.inputs['Base Color'].is_linked
    assert original.get('team_colour') and not original.animation_data and not original.node_tree.animation_data
    saved = []
    for name in names:
        ob = bpy.data.objects[name]
        assert ob.type == 'MESH' and not ob.hide_render
        assert len(ob.material_slots) and all(slot.material is original for slot in ob.material_slots)
        saved.extend((slot, slot.link, slot.material) for slot in ob.material_slots)
    clone = original.copy()
    clone.name = 'R35 preview cloth neutral' if player is None else f'R35 preview cloth player {player}'
    assert clone.node_tree is not original.node_tree
    color = (TEAM_GREY,) * 3 if player is None else tuple(TEAM_GREY * _linear(v) for v in PALETTE[player])
    clone.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*color, 1)
    clone['r35_render_only'] = True
    for slot, _, _ in saved:
        slot.link = 'OBJECT'
        slot.material = clone
    receipt = {'objects': list(names), 'player': player, 'source_material': original.name,
               'preview_material': clone.name, 'base_color_linear': list(color),
               'team_grey': TEAM_GREY,
               'scope': 'Only explicitly named new R35 garment slots; original shaders/R33 purple unaffected',
               'preserved': 'Original roughness, metallic, normal, grain, alpha, sheen and every inherited node/link',
               'source_use_fake_user': original.use_fake_user,
               'preview_use_fake_user': clone.use_fake_user,
               'preview_users_after_override': clone.users,
               'native_saves': 0}
    return receipt, (saved, clone)


def restore(token):
    """Restore all owner links, reject real users, then clear clone fake user.

Return counts for the resume receipt; this is not whole-model/native QA.
Do not use user_clear or do_unlink to hide unexpected ownership.
"""
    saved, clone = token
    original = bpy.data.materials[SOURCE_MATERIAL]
    assert clone is not original and bpy.data.materials.get(clone.name) is clone
    assert clone.name.startswith('R35 preview cloth ') and clone.get('r35_render_only') is True
    assert clone.node_tree is not original.node_tree
    assert saved and all(material is original for _, _, material in saved)
    original_fake_user = original.use_fake_user
    clone_name = clone.name
    for slot, link, material in saved:
        assert link in ('DATA', 'OBJECT')
        assert slot.material is clone or slot.material is material, 'Owner slot changed unexpectedly'
        if slot.link == 'OBJECT':
            # Clear the private OBJECT override before returning to DATA.
            # The source/native DATA material is never assigned or replaced.
            slot.material = material
        else:
            assert slot.material is material, 'Native DATA material was changed elsewhere'
        slot.link = link
        assert slot.material is material and slot.link == link
    inherited_fake_user = bool(clone.use_fake_user)
    users_after_restore = clone.users
    real_users = users_after_restore - int(inherited_fake_user)
    assert real_users == 0, ('Private preview clone has unexpected real users',
                             clone_name, users_after_restore, inherited_fake_user)
    # Only this explicitly identified private clone may lose its fake user.
    # The source flag and source shader remain unchanged.
    if inherited_fake_user:
        clone.use_fake_user = False
    assert clone.users == 0, 'Private preview clone still has unexpected users'
    assert original.use_fake_user == original_fake_user, 'Source fake-user flag changed'
    receipt = {'preview_material': clone_name, 'source_material': original.name,
               'source_use_fake_user': original_fake_user,
               'preview_use_fake_user_before_cleanup': inherited_fake_user,
               'preview_users_after_owner_restore': users_after_restore,
               'preview_real_users_after_owner_restore': real_users,
               'preview_users_after_fake_user_clear': clone.users,
               'restored_slots': len(saved), 'native_saves': 0}
    bpy.data.materials.remove(clone)
    return receipt
