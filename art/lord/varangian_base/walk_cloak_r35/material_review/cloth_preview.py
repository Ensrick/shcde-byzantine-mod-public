"""Scoped, reversible render-only cloak tint, preserving native wool PBR.

Do not save these preview clones into a native source/candidate. Do not call
game_team_tint.apply after this helper: that would flatten cloth again.
The caller explicitly supplies ONLY newly created R35 garment object names.
"""
import bpy

SOURCE_MATERIAL = 'team_colour_varangian_cloak_red'
TEAM_GREY = .84
PALETTE = {1: (.800, .109, .219), 2: (.058, .572, .831)}


def _linear(value):
    return value / 12.92 if value <= .04045 else ((value + .055) / 1.055) ** 2.4


def apply(object_names, player=1):
    """Return receipt and restore token; player=None previews neutral .84 grey.

Only the unlinked Base Color of one private native material copy changes.
All existing original nodes/defaults, bump, sheen and roughness remain intact.
No all-model team scan; fixed R33 purple/metal material assignments untouched.
"""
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
               'native_saves': 0}
    return receipt, (saved, clone)


def restore(token):
    saved, clone = token
    for slot, link, material in saved:
        slot.link = link
        slot.material = material
    assert clone.users == 0, 'Preview clone has unexpected users; do not remove automatically'
    bpy.data.materials.remove(clone)
