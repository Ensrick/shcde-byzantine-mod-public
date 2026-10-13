"""R38-only team tint clone; keep native wool nodes and restore known ownership."""
import bpy

SOURCE_MATERIAL = 'team_colour_varangian_cloak_red'
TEAM_GREY = .84
PALETTE = {1: (.800, .109, .219), 2: (.058, .572, .831)}
CAPE = 'Lord_R38_Native_Cape_Replay'


def _linear(value):
    return value / 12.92 if value <= .04045 else ((value + .055) / 1.055) ** 2.4


def apply(object_names, player=1):
    names = tuple(object_names)
    assert names == (CAPE,), 'Only the exact new R38 replay may have a preview override'
    assert player in PALETTE
    original = bpy.data.materials[SOURCE_MATERIAL]
    bsdf = original.node_tree.nodes.get('Principled BSDF')
    assert bsdf and not bsdf.inputs['Base Color'].is_linked
    assert original.get('team_colour') and not original.animation_data and not original.node_tree.animation_data
    ob = bpy.data.objects[CAPE]
    assert ob.type == 'MESH' and not ob.hide_render
    saved = [(slot, slot.link, slot.material) for slot in ob.material_slots]
    assert saved and all(link == 'DATA' and material is original for _, link, material in saved)
    clone = original.copy()
    clone.name = f'R38 preview cloth player {player}'
    assert clone.node_tree is not original.node_tree
    color = tuple(TEAM_GREY * _linear(value) for value in PALETTE[player])
    clone.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*color, 1)
    clone['r38_render_only'] = True
    for slot, _, _ in saved:
        slot.link = 'OBJECT'
        slot.material = clone
    receipt = {'objects': list(names), 'player': player, 'source_material': original.name,
               'preview_material': clone.name, 'base_color_linear': list(color), 'team_grey': TEAM_GREY,
               'preserved': 'Inherited wool nodes/links, roughness, metallic, normal, grain, alpha and sheen',
               'source_use_fake_user': original.use_fake_user, 'preview_use_fake_user': clone.use_fake_user,
               'preview_users_after_override': clone.users, 'native_saves': 0}
    return receipt, (saved, clone)


def restore(token):
    saved, clone = token
    original = bpy.data.materials[SOURCE_MATERIAL]
    assert clone is not original and bpy.data.materials.get(clone.name) is clone
    assert clone.name.startswith('R38 preview cloth ') and clone.get('r38_render_only') is True
    assert clone.node_tree is not original.node_tree
    assert saved and all(material is original for _, _, material in saved)
    original_fake_user, clone_name = original.use_fake_user, clone.name
    for slot, link, material in saved:
        assert link in ('DATA', 'OBJECT') and slot.material in (clone, material)
        if slot.link == 'OBJECT':
            slot.material = material
        else:
            assert slot.material is material, 'Native DATA material changed elsewhere'
        slot.link = link
        assert slot.material is material and slot.link == link
    inherited_fake_user, users_after_restore = bool(clone.use_fake_user), clone.users
    real_users = users_after_restore - int(inherited_fake_user)
    assert real_users == 0, ('Private preview clone has unexpected real users', clone_name, real_users)
    if inherited_fake_user:
        clone.use_fake_user = False
    assert clone.users == 0 and original.use_fake_user == original_fake_user
    receipt = {'preview_material': clone_name, 'source_material': original.name,
               'source_use_fake_user': original_fake_user, 'restored_slots': len(saved),
               'preview_inherited_fake_user': inherited_fake_user, 'preview_users_after_owner_restore': users_after_restore,
               'preview_real_users_after_owner_restore': real_users, 'native_saves': 0}
    bpy.data.materials.remove(clone)
    return receipt
