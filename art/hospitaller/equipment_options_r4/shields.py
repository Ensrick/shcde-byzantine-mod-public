"""Four authored shield silhouettes with independent, surface-bound heraldry."""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from components import components
spec = importlib.util.spec_from_file_location('r4_appearance', HERE.parent / 'cosmetics_r12/appearance.py')
appearance = importlib.util.module_from_spec(spec)
spec.loader.exec_module(appearance)
CATALOG = json.loads((HERE / 'catalog.json').read_text())


def append(source, names):
    with bpy.data.libraries.load(str(source), link=False) as (available, loaded):
        assert set(names) <= set(available.objects)
        loaded.objects = list(names)
    for obj in loaded.objects:
        bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return loaded.objects


def paint(glyph, cross, pattern, grain):
    mat = bpy.data.materials.new('R4 paint | ' + cross + '/' + pattern)
    mat.use_nodes = True
    mat.use_fake_user = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = .76
    uv = nodes.new('ShaderNodeUVMap')
    uv.uv_map = 'Emblem UV'
    tex = nodes.new('ShaderNodeTexImage')
    tex.image = glyph
    tex.extension = 'CLIP'
    links.new(uv.outputs[0], tex.inputs['Vector'])
    field = appearance.team_field(nodes, links, pattern, tex.outputs['Color'])
    color = appearance.mix(nodes, links, field, (.8, .8, .8, 1), (appearance.linear(.32),) * 3 + (1,))
    links.new(color, bsdf.inputs['Base Color'])
    appearance.mask_node(mat, field)
    grain_uv = nodes.new('ShaderNodeUVMap')
    grain_uv.uv_map = 'R4 paint grain UV'
    grain_tex = nodes.new('ShaderNodeTexImage')
    grain_tex.image = grain
    links.new(grain_uv.outputs[0], grain_tex.inputs['Vector'])
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .2
    bump.inputs['Distance'].default_value = .001
    links.new(grain_tex.outputs['Color'], bump.inputs['Height'])
    links.new(bump.outputs[0], bsdf.inputs['Normal'])
    mat['r4_cross'] = cross
    mat['r4_pattern'] = pattern
    return mat


def project(obj, center, width, height, size):
    obj.data = obj.data.copy()
    for name in ('Emblem UV', 'Jerusalem quarter UV', 'R4 paint grain UV'):
        layer = obj.data.uv_layers.get(name) or obj.data.uv_layers.new(name=name)
        for loop in obj.data.loops:
            p = obj.matrix_world @ obj.data.vertices[loop.vertex_index].co
            if name == 'Emblem UV':
                # Both axes use the same world scale; changing shield aspect cannot stretch the cross.
                scale = appearance.span(GLYPHS['hospitaller']) / size
                uv = (.5 + p.x * scale, .5 + (p.z - center) * scale)
            elif name == 'Jerusalem quarter UV':
                uv = (.5 + p.x / width, .5 + (p.z - center) / height)
            else:
                uv = (.5 + p.x / width, .5 + p.z / height)
            layer.data[loop.index].uv = uv


def select(scene, shape, cross, pattern):
    bank = json.loads(scene['r4_shield_bank'])
    if shape not in bank['shapes'] or cross + '/' + pattern not in bank['materials']:
        raise ValueError('Unknown R4 shield/cross/pattern')
    material = bpy.data.materials[bank['materials'][cross + '/' + pattern]]
    for option, record in bank['shapes'].items():
        for name in record['objects']:
            obj = bpy.data.objects[name]
            obj.hide_render = obj.hide_viewport = option != shape
            obj.hide_set(option != shape)
        bpy.data.objects[record['board']].data.materials[record['paint_slot']] = material
    # Each glyph has a different padded image extent, but the physical print size is shared.
    chosen_span = appearance.span(GLYPHS[cross]) if GLYPHS else bank['glyph_spans'][cross]
    reference = bank['glyph_spans']['hospitaller']
    mat = material
    mapping = mat.node_tree.nodes.get('R4 glyph padding correction')
    mapping.inputs['Scale'].default_value = chosen_span / reference
    scene['r4_selection'] = json.dumps(dict(shape=shape, cross=cross, pattern=pattern))
    bpy.context.view_layer.update()


GLYPHS = {}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--catalog-root', type=Path, required=True)
    p.add_argument('--triangle', type=Path, required=True)
    p.add_argument('--glyph-source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    image_names = {'hospitaller': 'Cross_of_the_Knights_Hospitaller.svg.webp',
                   'templar': 'Templar original donor cross | recovered print',
                   'jerusalem': 'Mounted jerusalem own emblem'}
    with bpy.data.libraries.load(str(args.glyph_source), link=False) as (available, loaded):
        loaded.images = list(image_names.values())
    for cross, image in zip(image_names, loaded.images):
        _ = image.pixels[0]
        assert image.has_data
        image.use_fake_user = True
        GLYPHS[cross] = image
    grain_path = args.catalog_root / 'intake_a/N1/source/Shield_001/2. Textures/Wood006_2K_Color.jpg'
    if not grain_path.is_file():
        matches = list((args.catalog_root / 'intake_a/N1').rglob('Wood006*Color*'))
        assert len(matches) == 1, matches
        grain_path = matches[0]
    grain = bpy.data.images.load(str(grain_path))
    _ = grain.pixels[0]
    grain.pack()
    materials = {}
    for cross, glyph in GLYPHS.items():
        for pattern in CATALOG['patterns']:
            mat = paint(glyph, cross, pattern, grain)
            # Centered scalar UV correction preserves the glyph's original proportions.
            nodes, links = mat.node_tree.nodes, mat.node_tree.links
            tex = next(n for n in nodes if n.type == 'TEX_IMAGE' and n.image == glyph)
            vector = tex.inputs['Vector'].links[0].from_socket
            sub = nodes.new('ShaderNodeVectorMath')
            sub.operation = 'SUBTRACT'
            sub.inputs[1].default_value = (.5, .5, 0)
            links.new(vector, sub.inputs[0])
            scale = nodes.new('ShaderNodeVectorMath')
            scale.name = 'R4 glyph padding correction'
            scale.operation = 'SCALE'
            scale.inputs['Scale'].default_value = appearance.span(glyph) / appearance.span(GLYPHS['hospitaller'])
            links.new(sub.outputs[0], scale.inputs[0])
            add = nodes.new('ShaderNodeVectorMath')
            add.operation = 'ADD'
            add.inputs[1].default_value = (.5, .5, 0)
            links.new(scale.outputs[0], add.inputs[0])
            links.new(add.outputs[0], tex.inputs['Vector'])
            materials[cross + '/' + pattern] = mat.name
    jobs = [
        ('templar_heater', args.catalog_root / 'newest_c/N1_source_review.blend',
         ['Shield_Main', 'Handle', 'Strap', 'Studs', 'Studs_Middle'], 'Shield_Main', .12),
        ('medieval_heater', args.catalog_root / 'newest_c/N2_source_review.blend', ['polySurface17.001'], 'polySurface17.001', .13),
        ('crusader_kite', args.catalog_root / 'catalog_a/C_source_review.blend', ['Shield'], 'Shield', .17),
        ('triangular_kite', args.triangle, ['R20 | enlarged mounted cataphract_kite_no_boss'],
         'R20 | enlarged mounted cataphract_kite_no_boss', .16)
    ]
    records = {}
    for shape, source, names, board_name, center in jobs:
        objects = append(source, names)
        board = objects[names.index(board_name)]
        matrices = {o: o.matrix_world.copy() for o in objects}
        hashes = {o.name: hashlib.sha256(np.array([tuple(v.co) for v in o.data.vertices], dtype='<f4').tobytes()).hexdigest() for o in objects}
        for obj in objects:
            obj.parent = None
            obj.animation_data_clear()
            obj.constraints.clear()
            obj.delta_location = obj.delta_rotation_euler = (0, 0, 0)
            obj.delta_rotation_quaternion = (1, 0, 0, 0)
            obj.delta_scale = (1, 1, 1)
            obj.matrix_world = matrices[obj]
            obj.name = 'R4 shield | ' + shape + ' | ' + obj.name
        bpy.context.view_layer.update()
        pts = np.array([tuple(board.matrix_world @ v.co) for v in board.data.vertices])
        width, height = np.ptp(pts[:, 0]), np.ptp(pts[:, 2])
        assert .9 < height < 1.1 and .3 < width < .8
        project(board, center, width, height, width * .64)
        slot = len(board.data.materials)
        board.data.materials.append(bpy.data.materials[materials['hospitaller/white_on_team']])
        if shape == 'templar_heater':
            faces = [f for f in board.data.polygons if f.material_index in (2, 3)]
            assert len(faces) == 244
        else:
            group = set(max(components(board.data), key=len))
            normal = board.matrix_world.to_3x3().inverted().transposed()
            faces = [f for f in board.data.polygons if set(f.vertices) <= group and (normal @ f.normal).normalized().y < -.35]
            assert len(faces) >= 8, (shape, len(faces))
        for face in faces:
            face.material_index = slot
        for obj, old_name in zip(objects, names):
            assert hashes[old_name] == hashlib.sha256(np.array([tuple(v.co) for v in obj.data.vertices], dtype='<f4').tobytes()).hexdigest()
        records[shape] = dict(objects=[o.name for o in objects], board=board.name, paint_slot=slot,
                              painted_faces=len(faces), source_sha256=hashlib.file_digest(source.open('rb'), 'sha256').hexdigest(),
                              geometry_sha256=hashes, width=float(width), height=float(height),
                              cross_center_z=center, cross_world_extent=float(width * .64))
    bank = dict(shapes=records, materials=materials, glyph_spans={c: appearance.span(g) for c, g in GLYPHS.items()})
    bpy.context.scene['r4_shield_bank'] = json.dumps(bank)
    select(bpy.context.scene, 'templar_heater', 'hospitaller', 'white_on_team')
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    saved = args.out / 'shield_choices.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(saved), compress=True)
    bank['candidate_sha256'] = hashlib.file_digest(saved.open('rb'), 'sha256').hexdigest()
    (args.out / 'shields.json').write_text(json.dumps(bank, indent=2) + '\n')
    print('SHIELD BANK', json.dumps(records), flush=True)


if __name__ == '__main__':
    main()
