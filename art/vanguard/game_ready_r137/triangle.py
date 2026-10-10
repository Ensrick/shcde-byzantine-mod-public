"""Render-session triangular gear adapter; no motion edits or scene saves.

Seven existing Cataphract paintings have native long-kite libraries. Flower
and crescent layouts deliberately refuse until their new boundary is reviewed.
This is a prepared provider, not an activated export or complete action check.
"""
import hashlib
import importlib.util
import json
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix

H = Path(__file__).resolve().parent
R = H.parents[2]
FIT = R/'art/vanguard/dig_shared_r136/out/triangle_v2.json'
FIT_SHA = 'db1e271e90a3f935276154cbfb7975d9a4c5fd9be716ca3e8f1aa1d460b1b246'
SUPPORTED = ('chevrons_white', 'chevrons_gold', 'diagonal_white',
             'diagonal_gold', 'cross_bs_gold', 'four_discs_gold', 'chi_rho_gold')


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def approved_fit():
    assert hashlib.sha256(FIT.read_bytes()).hexdigest() == FIT_SHA, 'Changed approved fit metadata'
    fit = json.loads(FIT.read_text())
    approval = json.loads((FIT.parent.parent/'AUTHOR_APPROVAL_2026-10-10.json').read_text())
    candidate = fit['candidate']
    assert any(x['path'] == candidate['path'] and x['sha256'] == candidate['sha256']
               for x in approval['approved']), 'Missing exact shape source approval'
    assert fit['uniform_scale'] == 1.164540453859694
    return fit


def material_gain(objects):
    """Apply the approved gain once to newly appended team board only."""
    # Use the production node identifier rather than guessing its spelling.
    dark = module('_r137_dark', H.parent/'team_review_r134/materials.py')
    name = dark.NODE
    materials = {m for ob in (objects['board'], objects['paint'])
                 for m in ob.data.materials if m and m.get('team_colour')}
    assert materials, 'Empty donor team material selection'
    for mat in materials:
        nt = mat.node_tree
        assert name not in nt.nodes, 'Repeated donor brightness adjustment'
        bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        field = bs.inputs['Base Color'].links[0].from_socket
        node = nt.nodes.new('ShaderNodeMixRGB')
        node.name = name; node.blend_type = 'MULTIPLY'
        node.inputs[0].default_value = 1
        node.inputs[2].default_value = (.8, .8, .8, 1)
        nt.links.new(field, node.inputs[1])
        nt.links.new(node.outputs[0], bs.inputs['Base Color'])
        mat['team_mask_strength'] = .94


def install(key, carrier):
    assert key in SUPPORTED, ('Triangular layout not yet prepared/reviewed', key)
    assert carrier.name == 'Vanguard_Kite_Shield'
    fit = approved_fit()
    actual = [(min(v.co[i] for v in carrier.data.vertices),
               max(v.co[i] for v in carrier.data.vertices)) for i in range(3)]
    assert max(abs(actual[i][j]-fit['old_local_bounds'][i][j])
               for i in range(3) for j in range(2)) < 2e-5, 'Different carrier geometry'
    native_visible = not carrier.hide_render
    assert not any(ob.name.startswith('Vanguard_R137_Triangle')
                   for ob in bpy.context.scene.objects), 'Repeated gear binding'
    straps = carrier.copy(); straps.data = carrier.data.copy()
    straps.name = 'Vanguard_R137_Triangle_Original_Straps'
    straps.animation_data_clear()
    straps.parent = carrier; straps.parent_type = 'OBJECT'; straps.parent_bone = ''
    straps.matrix_parent_inverse = Matrix.Identity(4)
    straps.matrix_basis = Matrix.Identity(4)
    bpy.context.scene.collection.objects.link(straps)
    bm = bmesh.new(); bm.from_mesh(straps.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index not in (4, 5)], context='FACES')
    bm.to_mesh(straps.data); bm.free()
    assert straps.data.polygons, 'Empty original strap/pad selection'
    for modifier in list(straps.modifiers): straps.modifiers.remove(modifier)
    loader = module('_r137_shield_loader', R/'art/cataphract/shields/load.py')
    objects = loader.append_variant('long_kite/'+key, carrier)
    objects['anchor'].matrix_basis = Matrix(fit['carrier_local_matrix'])
    loader.tint_variant(objects, None)
    material_gain(objects)
    objects['straps'] = straps
    bpy.context.view_layer.update()
    return Gear(carrier, objects, native_visible)


class Gear:
    def __init__(self, carrier, objects, native_visible):
        self.carrier = carrier; self.objects = objects
        self.native_visible = native_visible
        action = carrier.animation_data.action if carrier.animation_data else None
        self.animated_visibility = bool(action and any(
            c.data_path == 'hide_render' for c in action.fcurves))

    def refresh(self):
        """Call after each frame_set, before geometry/render passes.

        Preserve native equipped/stowed hide keys; root hide_render does not
        propagate to child meshes in Blender. No source keys are removed.
        """
        visible = not self.carrier.hide_render if self.animated_visibility else self.native_visible
        self.carrier.hide_render = True
        for role in ('board', 'paint', 'straps'):
            self.objects[role].hide_render = not visible
        return visible


def mask_material(source):
    """Preserve keyed decal transparency and the approved .94 mask gain."""
    original = module('_r137_vanguard_mask', H.parent/'appearance_r125/material_adapter.py')
    if not (source and source.get('team_mask_preserve_alpha')):
        return original.mask_material(source)
    mat = source.copy(); mat.name = 'R137_AlphaMask_'+source.name
    nt = mat.node_tree
    assert any(n.type == 'BSDF_TRANSPARENT' for n in nt.nodes)
    opaque = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']
    assert opaque, 'No opaque branch in keyed donor paint'
    node = nt.nodes.new('ShaderNodeEmission')
    strength = float(source.get('team_mask_strength', .94)) if source.get('team_colour') else 0
    node.inputs['Color'].default_value = (strength, 0, 0, 1)
    for bs in opaque:
        destinations = [link.to_socket for link in nt.links if link.from_socket == bs.outputs['BSDF']]
        assert destinations
        for socket in destinations: nt.links.new(node.outputs[0], socket)
    return mat


def apply_mask(objects):
    originals = {ob.data: tuple(ob.data.materials) for ob in objects}
    for mesh, mats in originals.items():
        if not mats: mesh.materials.append(mask_material(None))
        else:
            for i, mat in enumerate(mats): mesh.materials[i] = mask_material(mat)
    return originals

