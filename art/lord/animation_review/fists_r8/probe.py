"""Read-only inspection of the preserved native fists beneath the donor gloves."""
from pathlib import Path
R8_FILE=Path(__file__).resolve();p=R8_FILE.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(R8_FILE);HERE=R8_FILE.parent
assert sha(bpy.data.filepath)=='d4260791213d7fd975484cee255cea68405096a0feea2fc127ddd98d6ba84b2e'
arms=bpy.data.objects['Male_Peasant_Arms'];report={'scene_sha256':sha(bpy.data.filepath),
 'arm_modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in arms.modifiers],
 'glove_groups':{s:[(g.name,sum(any(x.group==g.index and x.weight>1e-7 for x in v.groups) for v in bpy.data.objects['Lord_Nordwar_Glove_'+s.upper()].data.vertices)) for g in bpy.data.objects['Lord_Nordwar_Glove_'+s.upper()].vertex_groups] for s in 'lr'},
 'finger_pose':{b.name:[list(row) for row in b.matrix_basis] for b in rig.pose.bones if b.name.startswith(('thumb_','index_','middle_','ring_','pinky_'))}}
for m in arms.modifiers:
 if m.type=='NODES' and any(n.bl_idname=='GeometryNodeDeleteGeometry' for n in m.node_group.nodes):m.show_viewport=m.show_render=False
bpy.context.view_layer.update()
for o in scene.objects:
 if o.type=='MESH':o.hide_render=o.name not in ['Male_Peasant_Arms','Lord_Drawn_Spathion','Lord_Varangian_Bracer_L','Lord_Varangian_Bracer_R']
co,_=gk.world_mesh(arms);assert len(co)==len(arms.data.vertices)
names={g.index:g.name for g in arms.vertex_groups};report['native_hands']={}
for s in 'lr':
 selected=[v.index for v in arms.data.vertices if sum(g.weight for g in v.groups if names[g.group].endswith('_'+s) and names[g.group].startswith(('hand_','thumb_','index_','middle_','ring_','pinky_')))>.90]
 assert len(selected)>10;points=co[selected]
 report['native_hands'][s]={'vertices':len(selected),'bbox':[points.min(0).tolist(),points.max(0).tolist()],
 'finger_weights':{n:sum(any(names[g.group]==n and g.weight>1e-7 for g in v.groups) for v in arms.data.vertices) for n in names.values() if n.endswith('_'+s) and n.startswith(('thumb_','index_','middle_','ring_','pinky_'))}}
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset'])
cam=gk.ensure_camera('Lord original fist probe');frames=HERE/'probe';frames.mkdir(parents=True,exist_ok=True)
for s in 'lr':
 center=Vector(np.mean(co[[v.index for v in arms.data.vertices if sum(g.weight for g in v.groups if names[g.group].endswith('_'+s) and names[g.group].startswith(('hand_','thumb_','index_','middle_','ring_','pinky_')))>.90]],axis=0))
 for tag,direction in {'front':(0,-4,.5),'side':(4 if s=='l' else -4,-2,.8)}.items():
  cam.location=center+Vector(direction);cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.36
  gk.render_png(cam,frames/(s+'_'+tag+'.png'),(600,600));print('## Original fist probe '+s+' '+tag,flush=True)
(HERE/'probe.json').write_text(json.dumps(report,indent=2))
