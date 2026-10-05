"""Independent reopened half-frame native/contact check of the complete R20 action."""
from pathlib import Path
P=Path(__file__).parent
p=P/'author.py';exec(compile(p.read_text().split('rows=[]\nfor phase')[0],str(p),'exec'))
OUT=Path('D:/CodexArtBackups/lord-attack-r20');meta=json.loads((OUT/'authoring_report.json').read_text())
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()
def actions():return {a.name:digest([(c.data_path,c.array_index,[(list(k.co),k.interpolation) for k in c.keyframe_points]) for c in ac.channelbag(a).fcurves]) for a in bpy.data.actions}
def meshes():return {o.name:digest(dict(vertices=[list(v.co) for v in o.data.vertices],polygons=[(list(p.vertices),p.material_index) for p in o.data.polygons],uv=[[list(d.uv) for d in u.data] for u in o.data.uv_layers],groups=[[(g.group,g.weight) for g in v.groups] for v in o.data.vertices])) for o in bpy.data.objects if o.type=='MESH'}
bpy.ops.wm.open_mainfile(filepath=meta['source']);original=actions();geometry=meshes()
bpy.ops.wm.open_mainfile(filepath=meta['candidate']);assert sha(meta['candidate'])==meta['candidate_sha256'];assert geometry==meshes();assert all(actions().get(n)==h for n,h in original.items())
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];guard.rig=rig;scene=bpy.context.scene;weapon=bpy.data.objects['Lord_Drawn_Spathion'];skin=bpy.data.objects['Male_Peasant_Arms'];torso=bpy.data.objects['Lord_R14_Lamellar_Torso']
rows=[];previous=None;failures=[];topology=set();minimum_flex=180;maximum_palm=0
for k in range(271):
 f=k/2;scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update();clock=f/1.25
 if clock<=24:u=.5*s5(clock/24)
 elif clock<=44:u=.5+.5*s5((clock-24)/20)
 elif clock<=52:u=1.
 else:u=1-s5((clock-52)/56)
 sockets['l'][2]=weaponLocal[:,2].min()+.045;sockets['r'][2]=originalSockets['r'][2]-.04*s5(u/.4)-(originalSockets['l'][2]-sockets['l'][2])
 problem=[];obs={}
 try:pose=guard.structural(previous,.5 if previous else None);obs=observe(weapon.matrix_world.copy());equipped_observation(obs)
 except MotionRejected as e:problem.append(str(e));pose=guard.pose()
 previous=pose
 if obs:
  flex=min(obs[s]['profiles']['signed_elbow_flex_deg'] for s in 'lr');minimum_flex=min(minimum_flex,flex);maximum_palm=max(maximum_palm,max(obs[s]['palm_error_mm'] for s in 'lr'))
  if flex<24.8:problem.append('New 25 degree flex target lost between keys')
 boots={s:float(gk.world_mesh(bpy.data.objects['Lord_Varangian_BootGreave_'+s.upper()])[0][:,2].min()) for s in 'lr'}
 if min(boots.values())<-.006:problem.append('Boot ground penetration')
 body=bpy.data.objects['Male_Peasant_Body'].evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=body.to_mesh();topology.add((len(mesh.vertices),len(mesh.polygons)));body.to_mesh_clear()
 row=dict(frame=f,failures=problem,arms=obs,boots_min_z=boots);rows.append(row)
 if problem:failures.append(dict(frame=f,reasons=problem))
 if k%24==0:print('## R20 reopened check',f,'failures',len(failures),flush=True)
result=dict(candidate_sha256=meta['candidate_sha256'],sample_count=len(rows),step_frames=.5,failures=failures,measured_subset_passed=not failures,all_source_mesh_uv_weights_identical=True,all_30_source_actions_identical=True,minimum_elbow_flex_deg=minimum_flex,maximum_palm_error_mm=maximum_palm,body_evaluated_topology=list(topology),samples=rows,author_approval=False,scope='Whole-cycle half-frame native seal/fists/hinge/wrist/grip/arm and mace to torso surfaces/ground; constant jacket topology. Not whole-costume collision certification or cloth simulation.')
(OUT/'verification.json').write_text(json.dumps(result,indent=2));assert len(topology)==1;assert not failures,failures[:4];print('## R20 verified',minimum_flex,maximum_palm,flush=True)
