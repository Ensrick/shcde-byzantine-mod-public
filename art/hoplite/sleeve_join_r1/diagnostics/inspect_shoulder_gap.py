"""Inventory the R16 shoulder region and render diagnostic close-ups of the sleeve gap.

Read-only against the R16 scene: nothing is saved. Run headless:
blender --background --factory-startup -t 2 R16.blend --python inspect_shoulder_gap.py
"""
import bpy, json
from pathlib import Path
from mathutils import Vector

H = Path(__file__).resolve().parent
OUT = H / 'out' / 'gap_inspection'
OUT.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
scene.frame_set(1)
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
dg = bpy.context.evaluated_depsgraph_get()
pb = rig.pose.bones
shoulder = {s: rig.matrix_world @ pb['upperarm_' + s].head for s in 'lr'}
elbow = {s: rig.matrix_world @ pb['lowerarm_' + s].head for s in 'lr'}

rows = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render:
        continue
    e = o.evaluated_get(dg)
    m = e.to_mesh()
    near = {}
    for s in 'lr':
        c = 0
        for v in m.vertices:
            if (e.matrix_world @ v.co - shoulder[s]).length < .12:
                c += 1
        near[s] = c
    rows[o.name] = {
        'verts': len(o.data.vertices), 'eval_verts': len(m.vertices),
        'materials': [x.name if x else None for x in o.data.materials],
        'modifiers': [(x.name, x.type, x.show_render) for x in o.modifiers],
        'parent': o.parent.name if o.parent else None,
        'groups_sample': [g.name for g in o.vertex_groups][:40],
        'verts_within_12cm_of_shoulder': near,
    }
    e.to_mesh_clear()
(OUT / 'inventory.json').write_text(json.dumps({'shoulder': {s: list(v) for s, v in shoulder.items()}, 'elbow': {s: list(v) for s, v in elbow.items()}, 'objects': rows}, indent=1))
print('INVENTORY', json.dumps({k: (v['verts_within_12cm_of_shoulder'], v['materials'], [m[1] for m in v['modifiers']]) for k, v in rows.items() if sum(v['verts_within_12cm_of_shoulder'].values())}), flush=True)

# Close-up renders around each shoulder.
cam = scene.camera
scene.render.resolution_x = 560
scene.render.resolution_y = 560
scene.cycles.samples = 16
scene.render.threads_mode = 'FIXED'
scene.render.threads = 2
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == 'OPTIX'
scene.cycles.device = 'GPU'
for o in bpy.data.objects:
    if o.name.startswith('B3_Soil'):
        o.hide_render = True


def shoot(tag, focus, offset, scale=.42):
    off = Vector(offset)
    cam.location = focus + off
    cam.rotation_euler = (-off).to_track_quat('-Z', 'Y').to_euler()
    cam.data.ortho_scale = scale
    scene.render.filepath = str(OUT / f'{tag}.png')
    bpy.ops.render.render(write_still=True)


views = {'front': (0, -4, .4), 'side': (4, 0, .3), 'top': (0, -2, 4), 'back': (0, 4, 1.5)}
for s in 'lr':
    side = (4 if s == 'l' else -4, 0, .3)
    views_s = dict(views, side=side)
    for name, off in views_s.items():
        shoot(f'prod_{s}_{name}', shoulder[s], off)

# Diagnostic flat colours per object to identify which surface is which.
palette = [(1, 0, 0, 1), (0, .8, 0, 1), (0, .3, 1, 1), (1, .8, 0, 1), (1, 0, 1, 1), (0, 1, 1, 1), (1, .5, 0, 1), (.5, 0, 1, 1), (.6, .6, .6, 1), (.2, .1, 0, 1)]
legend = {}
i = 0
for name, r in rows.items():
    if not sum(r['verts_within_12cm_of_shoulder'].values()):
        continue
    o = bpy.data.objects[name]
    mat = bpy.data.materials.new('DIAG_' + name)
    mat.use_nodes = True
    b = mat.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = palette[i % len(palette)]
    b.inputs['Roughness'].default_value = .8
    legend[name] = palette[i % len(palette)]
    i += 1
    for slot in o.material_slots:
        slot.material = mat
(OUT / 'diag_legend.json').write_text(json.dumps(legend, indent=1))
print('LEGEND', legend, flush=True)
for s in 'lr':
    side = (4 if s == 'l' else -4, 0, .3)
    for name, off in dict(views, side=side).items():
        shoot(f'diag_{s}_{name}', shoulder[s], off)
print('GAP_INSPECTION_DONE', flush=True)
