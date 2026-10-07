"""Approved shield inventory on the current R48/R39 + R61 Sentinel, RAM only."""
import hashlib, importlib.util, inspect, json, math, sys
from pathlib import Path
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
UNIT = HERE.parents[1]
OUT = Path('D:/CodexArtReviews/sentinel_shields_team_r62/out')
OUT.mkdir(parents=True, exist_ok=True)
sp = importlib.util.spec_from_file_location('shield_preview_r61', HERE.parent/'belt_axe_rest_r61/r61.py')
r61 = importlib.util.module_from_spec(sp)
sp.loader.exec_module(r61)
r60 = r61.r60
r60.use_r60()
belt, a, root = r60.belt, r60.a, r60.root
sen = belt.setup()
sen.tt.rotation_euler.z = 0
holder, fit = r60.holder_for(sen)
axe = belt.belt_object(sen)
p = belt.play(sen, 'Sentinel_Alert_Idle_R39', 0)
sen.rig.animation_data.action = None
w, _ = holder.world()
rel = r60.lean_swing(sen, w, belt.targets(sen))[0]
axe.matrix_basis = belt.tt_local(sen, w @ rel)
f = a.frame(sen, p, 'walk', 0)
root.old.show(sen, f)
bpy.context.view_layer.update()

if '--probe' in sys.argv:
    print('ROOT', root.__file__, inspect.getsource(root.render), flush=True)
    print('SHIELDS', [(o.name, o.type, [s.material.name for s in o.material_slots]) for o in sen.review_shield], flush=True)
    print('TEAM', [(m.name, [(n.name, str(n.get('team_preview'))) for n in m.node_tree.nodes if n.get('team_preview') or n.name=='SHCDE_Team_Color']) for m in bpy.data.materials if m.use_nodes and any(n.get('team_preview') or n.name=='SHCDE_Team_Color' for n in m.node_tree.nodes)], flush=True)
    print('RENDER', bpy.context.scene.render.engine, bpy.context.scene.cycles.device, flush=True)
    raise SystemExit(0)

inventory = json.loads((UNIT/'shield_patterns_r15/APPROVED_PATTERNS.json').read_text())['patterns']
target = next(o for o in sen.review_shield if 'VikingShieldWood_Circle.000' in o.name)
base = target.data
def signature(mesh):
    return (tuple(tuple(v.co) for v in mesh.vertices), tuple(tuple(p.vertices) for p in mesh.polygons))
protected_pose = {b.name: tuple(v for row in b.matrix_basis for v in row) for b in sen.rig.pose.bones}
records = []
for item in inventory:
    source = UNIT/item['candidate']
    assert hashlib.sha256(source.read_bytes()).hexdigest() == item['candidate_sha256']
    with bpy.data.libraries.load(str(source), link=False) as (available, loaded):
        names = [n for n in available.objects if 'VikingShieldWood_Circle.000' in n]
        assert len(names)==1, names
        loaded.objects = names
    donor = loaded.objects[0]
    mesh = donor.data
    assert signature(mesh)==signature(base), 'Shield geometry differs'
    target.data = mesh
    records.append({'key':item['key'], 'source':item['candidate'], 'sha256':item['candidate_sha256'], 'geometry_exact':True})
    for color, rgb in [('red',(.68,.055,.04)), ('blue',(.04,.17,.68))]:
        for mat in bpy.data.materials:
            if not mat.use_nodes:
                continue
            for node in mat.node_tree.nodes:
                if node.get('team_preview'):
                    node.inputs[2].default_value=(*rgb,1)
                if node.name=='SHCDE_Team_Color':
                    node.outputs[0].default_value=(*(v*.67 for v in rgb),1)
        scene = bpy.context.scene
        root.old.show(sen,f)
        assert protected_pose=={b.name: tuple(v for row in b.matrix_basis for v in row) for b in sen.rig.pose.bones}
        cam = bpy.data.objects['Sentinel_Body_Review_Camera']
        scene.camera=cam
        scene.render.engine='CYCLES'
        scene.cycles.samples=32
        scene.render.resolution_percentage=100
        scene.render.film_transparent=True
        scene.render.image_settings.file_format='PNG'
        views = [('full',135,2.5,(0,-.1,1.05),(370,460)),('close',180,.72,(0,0,1.13),(360,360))]
        if item['number']==1:
            views.append(('front',45,2.5,(0,-.1,1.05),(370,460)))
        for view, angle, scale, center, size in views:
            sen.tt.rotation_euler.z=math.radians(angle)
            cam.data.ortho_scale=scale
            cam.location=(0,-8,2.2) if view=='close' else (0,-8,3.9)
            cam.rotation_euler=(Vector(center)-cam.location).to_track_quat('-Z','Y').to_euler()
            scene.render.resolution_x, scene.render.resolution_y=size
            scene.render.filepath=str(OUT/f'{item["number"]}_{color}_{view}.png')
            bpy.context.view_layer.update()
            bpy.ops.render.render(write_still=True)
            print('PREVIEW',item['key'],color,view,flush=True)
    if '--one' in sys.argv:
        break
(HERE/'checks.json').write_text(json.dumps({'baseline':str(a.SOURCE),'pose':'Sentinel_Alert_Idle_R39 at start','belt_axe':'approved R61','patterns':records,'body_pose_unchanged':True,'render':'Cycles, inherited sprite lighting; red/blue historical review tints','scope':'RAM-only shield mesh/material swap, exact source geometry. No native saves, motion changes, sprites or install.'},indent=2)+'\n')
