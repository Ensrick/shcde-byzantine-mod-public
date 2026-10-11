"""Source-only native team-color calibration; call after appearance setup.

Each route selects a named team branch, keeping art coverage and gold/metal
separate. Never apply these gains to a baked PNG or to the runtime palette.
"""
import hashlib
import importlib.util
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
spec = importlib.util.spec_from_file_location('source_color_patches', HERE.parent / 'yellow_r1/materials.py')
art = importlib.util.module_from_spec(spec)
spec.loader.exec_module(art)

# Pilot values, verified against actual renders before promotion.
HOPLITE_TEAM_GAIN = .38
SENTINEL_SHIELD_ALBEDO = .18
SENTINEL_FIELD_AMBIENT_MIX = .55
SENTINEL_FIELD_AMBIENT_LINEAR = .30
ICON_TEAM_GAIN = .60 / .374
ICON_BANNER_TEAM_GAIN = .46 / .374
KITE_TEAM_GAIN = 1.65
TRIANGLE_TEAM_GAIN = .47 / .8
KITE_PAINT_GRAIN_RETENTION = .20


class FieldPatch(art.Patch):
    """Also restores replaced shader links, which have no default_value."""
    def __init__(self, mat):
        super().__init__(mat)
        self.shader_links = []

    def replace_shader(self, socket, new_source):
        self.shader_links.append((socket, [l.from_socket for l in socket.links]))
        self.nt.links.new(new_source, socket)

    def restore(self):
        for socket, sources in reversed(self.shader_links):
            for link in list(socket.links):
                self.nt.links.remove(link)
            for source in sources:
                self.nt.links.new(source, socket)
        self.shader_links.clear()
        super().restore()


def geometry_digest():
    return hashlib.sha256(repr([(o.name, tuple(v for row in o.matrix_world for v in row),
        tuple((b.name, tuple(v for row in b.matrix_basis for v in row)) for b in o.pose.bones) if o.type == 'ARMATURE' else None,
        (len(o.data.vertices), len(o.data.polygons)) if o.type == 'MESH' else None)
        for o in bpy.context.scene.objects]).encode()).hexdigest()


def scaled(patch, socket, gain, gray=False, label='Team'):
    assert len(socket.links) == 1, (patch.mat.name, socket.name, 'expected source branch')
    source = socket.links[0].from_socket
    patch.sockets.append((socket, tuple(socket.default_value), [source]))
    if gray:
        bw = patch.new('ShaderNodeRGBToBW', label + '_Neutral')
        patch.nt.links.new(source, bw.inputs['Color'])
        source = bw.outputs[0]
    mul = patch.new('ShaderNodeMixRGB', label + '_Calibration')
    mul.blend_type = 'MULTIPLY'
    mul.inputs[0].default_value = 1
    mul.inputs[2].default_value = (gain, gain, gain, 1)
    patch.nt.links.new(source, mul.inputs[1])
    patch.nt.links.new(mul.outputs[0], socket)


def hoplite_neutral(material):
    """After the motif's neutralize_team hook: change only its team branch."""
    nodes = material.node_tree.nodes
    mixes = [n for n in nodes if n.name in ('Downloaded_Gold_Paint', 'Reference_Pattern_Paint', 'Star_Pattern_Paint')]
    if not mixes:
        # Pattern names differ, but these branches all carry this semantic key.
        mixes = [n for n in nodes if n.type == 'MIX_RGB' and any(l.from_node.name.startswith('Hoplite_Pale_Cream_Gold') for l in n.inputs[2].links)]
    assert len(mixes) == 1, (material.name, [n.name for n in mixes], 'missing isolated team branch')
    p = art.Patch(material)
    scaled(p, mixes[0].inputs[1], HOPLITE_TEAM_GAIN, label='Hoplite_Field')
    return p


def apply(unit, materials=None, shape=None):
    mats = list(dict.fromkeys(m for m in (materials if materials is not None else bpy.data.materials) if m and m.use_nodes))
    before_geometry = geometry_digest()
    before = {m: art.material_digest(m) for m in bpy.data.materials if m.use_nodes}
    patches = []
    for mat in mats:
        nt = mat.node_tree
        p = None
        if unit == 'Sentinel' and 'Team_Shield_Depth_R65' in nt.nodes:
            p = FieldPatch(mat)
            factor = SENTINEL_SHIELD_ALBEDO / .67
            p.set(nt.nodes['Team_Shield_Depth_R65'].inputs[2], (factor, factor, factor, 1))
            # A vertical painted plate has a much wider angular response than
            # the stock cloth reference. Keep 45% original physical shading,
            # with a bounded neutral ambient contribution in team field only.
            signals = [n for n in nt.nodes if n.name.startswith('Sprite_Team_Mask_R')]
            assert len(signals) == 1, (mat.name, 'missing actual artwork-excluding field coverage')
            out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
            assert len(out.inputs['Surface'].links) == 1
            original = out.inputs['Surface'].links[0].from_socket
            ambient = p.new('ShaderNodeEmission', 'Sentinel_Field_Ambient')
            ambient.inputs['Color'].default_value = (SENTINEL_FIELD_AMBIENT_LINEAR,) * 3 + (1,)
            strength = p.new('ShaderNodeMath', 'Sentinel_Field_Ambient_Coverage')
            strength.operation = 'MULTIPLY'
            strength.inputs[1].default_value = SENTINEL_FIELD_AMBIENT_MIX
            nt.links.new(signals[0].outputs[0], strength.inputs[0])
            mix = p.new('ShaderNodeMixShader', 'Sentinel_Field_Shading')
            nt.links.new(strength.outputs[0], mix.inputs[0])
            nt.links.new(original, mix.inputs[1])
            nt.links.new(ambient.outputs[0], mix.inputs[2])
            p.replace_shader(out.inputs['Surface'], mix.outputs[0])
        elif unit == 'IconBearer' and mat.get('team_colour'):
            p = art.Patch(mat)
            gain = ICON_BANNER_TEAM_GAIN if mat.name.split('.')[0] == 'IB_Banner_Team' else ICON_TEAM_GAIN
            bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
            if bs.inputs['Base Color'].is_linked:
                scaled(p, bs.inputs['Base Color'], gain, label='Icon_Team')
            else:
                old = tuple(bs.inputs['Base Color'].default_value)
                p.set(bs.inputs['Base Color'], tuple(v * gain for v in old[:3]) + (old[3],))
        elif unit == 'Vanguard' and shape == 'kite' and 'R125_PaintedLeather' in nt.nodes:
            p = art.Patch(mat)
            scaled(p, nt.nodes['R125_PaintedLeather'].inputs[1], KITE_TEAM_GAIN, gray=True, label='Kite_Field')
            grain = nt.nodes['R125_PaintGrain'].inputs[1]
            assert len(grain.links) == 1
            source = grain.links[0].from_socket
            p.sockets.append((grain, tuple(grain.default_value), [source]))
            blend = p.new('ShaderNodeMixRGB', 'Kite_Opaque_Paint_Grain')
            blend.inputs[0].default_value = KITE_PAINT_GRAIN_RETENTION
            blend.inputs[1].default_value = (.85, .85, .85, 1)
            nt.links.new(source, blend.inputs[2])
            nt.links.new(blend.outputs[0], grain)
        elif unit == 'Vanguard' and shape == 'triangular' and mat.get('team_colour'):
            p = art.Patch(mat)
            bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
            scaled(p, bs.inputs['Base Color'], TRIANGLE_TEAM_GAIN, gray=True, label='Triangle_Field')
        if p:
            patches.append(p)
    assert patches, ('No actual team material selected', unit, shape)
    allowed = {p.mat for p in patches}
    assert geometry_digest() == before_geometry, 'Geometry/pose changed'
    assert all(art.material_digest(m) == digest for m, digest in before.items() if m not in allowed)
    return patches, {'unit': unit, 'shape': shape, 'object_and_bone_transforms_exact': True,
                     'other_materials_exact': len(before) - len(allowed),
                     'edits': [p.receipt() for p in patches]}


def full_strength(materials):
    """Keep the same artwork/field mask coverage; use native full tint strength."""
    records = []
    for mat in dict.fromkeys(materials):
        if mat and mat.get('team_colour') and 'team_mask_strength' in mat:
            records.append({'material': mat.name, 'before': float(mat['team_mask_strength']), 'after': 1.0})
            mat['team_mask_strength'] = 1.0
    return records
