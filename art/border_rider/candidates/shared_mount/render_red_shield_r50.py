"""View the existing arm shield, gold Chi-Rho on its native red team field.

Camera/display-copy review only. Never saves or changes the source scene.
"""
import sys, json, hashlib
from pathlib import Path
import bpy
from mathutils import Vector, Matrix

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import straight_jab_r47 as jab
base = jab.base
OUT = base.ART / 'border_rider/review/red_shield_r50'

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def main():
    source = Path(bpy.data.filepath)
    source_hash = sha(source)
    assert source_hash == '57ab1a783d41278846de1b9c5559bd583fa47adc42004ded57e5842b8b870ec7'
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    shield = bpy.data.objects['BR_Chi_Rho_Shield_Arm']
    assert not shield.hide_render
    import idle_padded_r6
    import team_cloth_r29
    meshes = {o.name: team_cloth_r29.geometry_digest(o)
              for o in bpy.data.objects if o.type == 'MESH'}
    materials = {m.name: idle_padded_r6.material_signature(m)
                 for m in bpy.data.materials if m.use_nodes and m.node_tree}
    world = shield.matrix_world.copy()
    visible = {o.name: o.hide_render for o in bpy.data.objects}
    copy = shield.copy()
    copy.data = shield.data.copy()
    copy.name = 'R50_Shield_Display_Copy'
    bpy.context.scene.collection.objects.link(copy)
    copy.parent = None
    copy.animation_data_clear()
    for i, mat in enumerate(copy.data.materials):
        if mat.get('team_colour'):
            copy.data.materials[i] = mat.copy()
    base.cs.tint(copy, base.cs.RED)
    # Native attachment/orientation first, shown on the rider in place of original.
    shield.hide_render = True
    copy.matrix_world = world
    base.rs.setup_render(base.CFG, 24)
    base.rs.setup_lights(base.CFG, base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads = 2
    cam = base.hc.gk.ensure_camera('R50_ChiRho_Shield_Camera')
    normal = world.to_3x3().col[2].normalized()
    centre = world.translation
    toward_camera = (normal + Vector((0, -.20, .15))).normalized()
    base.hc.gk.aim_camera(cam, centre + Vector((0, 0, .16)), -toward_camera, 1.70)
    if not (OUT / 'rider_red_shield.png').exists():
        base.hc.gk.render_png(cam, OUT / 'rider_red_shield.png', (720, 720))
    # Separate upright display of that exact mesh, keeping inherited dimensions.
    for o in bpy.data.objects:
        if o.type == 'MESH' and o != copy:
            o.hide_render = True
    scale = Matrix.Diagonal((*[world.to_3x3().col[i].length for i in range(3)], 1.0))
    copy.matrix_world = base.cs.frame((0, 0, 1), (0, -1, 0), (0, 0, 1)) @ scale
    bpy.context.view_layer.update()
    bounds = [copy.matrix_world @ Vector(v) for v in copy.bound_box]
    extent = max(max(v[i] for v in bounds) - min(v[i] for v in bounds) for i in (0, 2))
    for name, direction in [('front', (0, 1, 0)), ('quarter', (-.48, 1, -.16))]:
        base.hc.gk.aim_camera(cam, (0, 0, 1), direction, extent * 1.16)
        base.hc.gk.render_png(cam, OUT / f'shield_red_{name}.png', (640, 640))
    for name, hidden in visible.items():
        bpy.data.objects[name].hide_render = hidden
    for name, digest in meshes.items():
        assert team_cloth_r29.geometry_digest(bpy.data.objects[name]) == digest, name
    for name, digest in materials.items():
        assert idle_padded_r6.material_signature(bpy.data.materials[name]) == digest, name
    assert shield.matrix_world == world
    assert sha(source) == source_hash
    receipt = {'source_scene': str(source), 'source_sha256': source_hash,
        'scope': 'Existing shield display only; native red team field, gold Chi-Rho unchanged.',
        'original_meshes_checked': len(meshes), 'original_materials_checked': len(materials),
        'source_unchanged': True, 'saved_scene': False, 'installed': False,
        'views': ['rider context', 'shield face', 'shield three-quarter'],
        'lighting': 'Atlas Cycles lights, 24 samples', 'author_review': 'pending',
        'limitations': 'Static frame 1 review only; no animation or runtime checks.'}
    (OUT / 'receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    print('## R50 red shield views complete; source preserved', flush=True)

if __name__ == '__main__':
    main()
