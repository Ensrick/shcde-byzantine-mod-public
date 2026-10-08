"""R64 review renders (Cycles, preserved scene lighting and materials).

mode=gif        candidate assembly, the approved review cameras over the approved 3.2 s cloth loop (every 2nd of 128
                frames, 540 px): canter = R54 quarter/side/rear, followed by eight final head-detail stills.
mode=closeup    which=approved|candidate: the close-ups listed in closeups_<gait>.json (poll/neck and moved shell),
                each also with the horse skin as flat magenta (in memory only) so any skin showing through is obvious.
mode=partition  candidate, phase 0: rigid R6/R7 shell, R8 neck and R9 poll/face orange, hanging cloth and its leather
                edges blue (temporary flat materials, in memory only).
Never saves a .blend. Frames go to W/frames/<gait>/..., stills to W/stills/<gait>/....
"""
import bpy, json, sys
import numpy as np
from pathlib import Path
from mathutils import Vector
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import common_r57 as C
sys.path[:0] = [str(C.REPO / 'art/tools')]
import gear_kit as gk

ARGS = dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []))
gait = ARGS['gait']; mode = ARGS['mode']; which = ARGS.get('which', 'candidate'); G = C.GAITS[gait]
if which == 'approved':
    path = Path(G['preview']); assert C.sha(path) == G['preview_sha256']
else:
    build = json.loads((H / f'build_{gait}.json').read_text()); path = Path(build['scene']); assert C.sha(path) == build['sha256']
bpy.ops.wm.open_mainfile(filepath=str(path))
scene = bpy.context.scene; cam = scene.camera
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']; horse_rig = bpy.data.objects['AnimalArmature']
TARGET = Vector((0, -.02, 1.28))
VIEWS = {'canter': {'quarter': (-.72, .7, -.24), 'side': (1, 0, -.16), 'rear': (-.5, -.8, -.33)},       # R54 render.py
         'walk': {'game': (-.612, .612, -.5), 'quarter': (-.72, .7, -.24), 'side': (1, 0, -.16)}}       # R50 render.py
receipt = {'gait': gait, 'mode': mode, 'which': which, 'scene': str(path), 'sha256': C.sha(path), 'images': []}


def shot(target, direction, ortho, out, res=640):
    before = {o.name: {b.name: b.matrix.copy() for b in o.pose.bones} for o in (rig, horse_rig)}
    gk.aim_camera(cam, target, direction, ortho); out.parent.mkdir(parents=True, exist_ok=True)
    gk.render_png(cam, out, (res, res)); bpy.context.view_layer.update()
    drift = max(max(abs(o.pose.bones[n].matrix[i][j] - m[i][j]) for i in range(4) for j in range(4)) for o in (rig, horse_rig) for n, m in before[o.name].items())
    assert drift < 2e-6, ('render changed the pose', out, drift)
    receipt['images'].append(str(out))


if mode == 'head':
    scene.cycles.samples=16;scene.render.use_persistent_data=True
    head=bpy.data.objects[C.R9]
    for f in [0,8,16,27]:
        scene.frame_set(f);bpy.context.view_layer.update()
        e=head.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
        q=np.array([e.matrix_world@v.co for v in me.vertices]);e.to_mesh_clear()
        target=Vector((q.min(0)+q.max(0))*.5)
        for v,direction in {'side':(1,0,-.08),'quarter':(-.72,.7,-.24)}.items():
            shot(target,direction,.95,C.W/'head'/which/v/f'p{f:03d}.png',600)
        print('## R64 head',which,f,flush=True)
elif mode == 'probe':
    scene.cycles.samples=8
    for f in [0,8,16,24]:
        scene.frame_set(f);bpy.context.view_layer.update()
        shot(Vector((0,.2,1.1)),(-1,-.15,-.15),2.3,C.W/'probe'/f'p{f:03d}.png',600)
elif mode == 'gif':
    scene.cycles.samples=8;scene.render.use_persistent_data=True
    views = ARGS['views'].split('+') if 'views' in ARGS else list(VIEWS[gait])
    for f in range(0, 128, 2):
        scene.frame_set(f); bpy.context.view_layer.update()
        for v in views:
            target=Vector((0,.20,1.1)) if v=='flank' else TARGET
            direction=(-1,-.15,-.15) if v=='flank' else VIEWS[gait][v]
            shot(target,direction,2.3 if v=='flank' else 3.45,C.W/'frames'/gait/v/f'p{f:03d}.png',540)
        print('## R57 gif', gait, f, flush=True)
    # Bind final head detail to the same loaded candidate as the complete loops.
    scene.cycles.samples=16;head=bpy.data.objects[C.R9]
    for f in [0,8,16,27]:
        scene.frame_set(f);bpy.context.view_layer.update()
        e=head.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
        q=np.array([e.matrix_world@v.co for v in me.vertices]);e.to_mesh_clear()
        target=Vector((q.min(0)+q.max(0))*.5)
        for v,direction in {'side':(1,0,-.08),'quarter':(-.72,.7,-.24)}.items():
            shot(target,direction,.95,C.W/'head'/which/v/f'p{f:03d}.png',600)
        print('## R64 final head detail',f,flush=True)
elif mode == 'critical':
    for f in [67,98,99,100]:
        scene.frame_set(f);bpy.context.view_layer.update()
        shot(Vector((0,.20,1.1)),(-1,-.15,-.15),2.3,C.W/'critical'/f'p{f:03d}.png',600)
elif mode == 'closeup':
    shots = json.loads((H / f'closeups_{gait}.json').read_text())
    horse = bpy.data.objects[C.HORSE]; slots = [(s, s.link, s.material) for s in horse.material_slots]
    mag = bpy.data.materials.new('R57_Horse_Magenta'); mag.use_nodes = True; nt = mag.node_tree
    for nd in list(nt.nodes): nt.nodes.remove(nd)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (1, 0, .8, 1); em.inputs[1].default_value = 1.5
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], o.inputs[0])
    for s in shots:
        scene.frame_set(s['frame']); bpy.context.view_layer.update()
        for magenta in (False, True):
            for sl, link, m in slots:
                if magenta: sl.link = 'OBJECT'; sl.material = mag
                else: sl.link = link; sl.material = m if link == 'OBJECT' else sl.material
            out = C.W / 'stills' / gait / f"{s['name']}_{which}{'_magenta' if magenta else ''}.png"
            shot(Vector(s['target']), s['dir'], s['ortho'], out, 720)
        print('## R57 closeup', gait, which, s['name'], flush=True)
elif mode == 'partition':
    RIGID = (1., .42, .05, 1.); HANG = (.12, .38, 1., 1.)
    def flat(name, rgba=None, attr=None):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
        bsdf.inputs['Roughness'].default_value = .55
        if attr:
            a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = attr; a.attribute_type = 'GEOMETRY'
            nt.links.new(a.outputs['Color'], bsdf.inputs['Base Color'])
        else: bsdf.inputs['Base Color'].default_value = rgba
        return m
    by_attr = flat('R57_Partition_Attr', attr='R57_Partition'); hang = flat('R57_Hanging', HANG); rigid = flat('R57_Rigid_Flat', RIGID)
    for n in C.ARMOR:
        ob = bpy.data.objects[C.PHYS[n]]; g = ob.vertex_groups['R57_Rigid']
        w = np.array([next((x.weight for x in v.groups if x.group == g.index), 0.) for v in ob.data.vertices])
        col = ob.data.color_attributes.new('R57_Partition', 'FLOAT_COLOR', 'POINT')
        rgba = np.where(w[:, None] > .5, np.array(RIGID), np.array(HANG)); col.data.foreach_set('color', rgba.ravel())
        for sl in ob.material_slots: sl.link = 'OBJECT'; sl.material = by_attr
        for sl in bpy.data.objects[C.EDGES[n]].material_slots: sl.link = 'OBJECT'; sl.material = hang
    for nm in (C.R8, C.R9):
        for sl in bpy.data.objects[nm].material_slots: sl.link = 'OBJECT'; sl.material = rigid
    scene.frame_set(int(ARGS.get('frame', '0'))); bpy.context.view_layer.update()
    for v, d in {'side': (1, 0, -.16), 'high_quarter': (-.6, .6, -.55), 'rear': (-.5, -.8, -.33), 'front': (.35, 1, -.3)}.items():
        shot(TARGET, d, 3.45, C.W / 'stills' / gait / f'partition_{v}.png', 720)
(C.W / 'stills' / gait).mkdir(parents=True, exist_ok=True)
(C.W / 'stills' / gait / f'render_receipt_{mode}_{which}.json').write_text(json.dumps(receipt, indent=1))
print('## R57 render done', gait, mode, which, len(receipt['images']), flush=True)
