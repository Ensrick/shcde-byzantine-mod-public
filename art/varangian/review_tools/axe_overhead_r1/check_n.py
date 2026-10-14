"""Actual saved complete attack: source preservation, guarded limbs and surfaces."""
import bpy,json,sys,hashlib,math,ast
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';sys.path[:0]=[str(R/'art/tools'),str(H),str(R/'art/varangian/review/danish_straight_legs_r5')]
import controls,migrate_e as migrate_c,geometry
from grip_proxy import displayed_hand
from rigid_grip_b import RigidGrasp
# Reuse exact implemented native surface/material serializers, not a mock.
tree=ast.parse((R/'art/varangian/review_tools/axe_combat_idle_r1/check_a.py').read_text());names={'md','surface','signature','image_signature','material_signature','contacts','legs_crossing'}

for node in tree.body:
 if isinstance(node,ast.FunctionDef) and node.name=='contacts':
  code=ast.unparse(node);old='body_tris = [tri for j, tri in enumerate(torso_t) if j not in set(sleeve_ids)]';assert code.count(old)==1;code=code.replace(old, 'body_tris = [tri for tri in torso_t if max(sum(torso_w[i].get(g,0) for g in armgroups if not gmap[g].startswith("clavicle")) for i in tri)<=.01]');node.body=ast.parse(code).body[0].body
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),'<pinned native check helpers>','exec'))
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();read=lambda p:json.loads(p.read_text());b=read(O/'build_receipt_n.json');pre=read(O/'prekey_m.json');S=R/b['source'];C=O/b['candidate'];assert sha(S)==b['source_sha256'] and sha(C)==b['candidate_sha256'];build={};source_shape_names={}
def scene(p):
 bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();return sc,bpy.data.objects['Shared_Humanoid_CC0_Rig']
sc,rig=scene(S);source_shape_names={o.name:[k.name for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else [] for o in bpy.data.objects if o.type=='MESH'};assets={o.name:signature(o) for o in bpy.data.objects if o.type=='MESH'};materials={m.name:material_signature(m) for m in bpy.data.materials};images={i.name:image_signature(i) for i in bpy.data.images};visibility={o.name:(o.hide_render,o.hide_viewport) for o in bpy.data.objects if o.type=='MESH'};rest={n:p.bone.matrix_local.copy() for n,p in rig.pose.bones.items()};parents={n:p.parent.name if p.parent else None for n,p in rig.pose.bones.items()};basis={n:p.matrix_basis.copy() for n,p in rig.pose.bones.items()};arms=bpy.data.objects['Male_Peasant_Arms'];av,at,aw=surface(arms);groupnames={g.index:g.name for g in arms.vertex_groups};indices={};skin={}
for s in 'lr':
 indices[s]=[i for i,w in enumerate(aw) if sum(v for g,v in w.items() if groupnames[g]=='hand_'+s or (groupnames[g].endswith('_'+s) and groupnames[g].startswith(('index','middle','ring','pinky','thumb'))))>=.99999];assert len(indices[s])>900;inv=(rig.matrix_world@rig.pose.bones['hand_'+s].matrix).inverted();skin[s]=np.array([inv@av[i] for i in indices[s]])
board=bpy.data.objects['Varangian_Core_sword_shield_Shield'];weapon=bpy.data.objects[b['weapon']];hardware=read(R/'art/varangian/review/left_arm_connection_r1/manifest_e.json')['new_hardware'];targets=['Varangian_Armour_BG','Varangian_Armour_Torso','CC0_Head_Only','Walk R2 cloak | Shoulder wrap','Walk R2 cloak | Back mantle'];baseline,baseline_surfs=contacts();baselegs=legs_crossing();prop_mounts={n:Matrix(d['mount']) for n,d in b['props'].items()};hm={n:board.matrix_world.inverted()@bpy.data.objects[n].matrix_world for n in hardware};feet={s:rig.matrix_world@rig.pose.bones['foot_'+s].matrix for s in 'lr'};soles=read(R/'art/varangian/review/danish_straight_legs_r5/sole_regions.json')
build={'fitting_key':b['new_shape_key']};sc,rig=scene(C);board=bpy.data.objects[board.name if False else 'Varangian_Core_sword_shield_Shield'];weapon=bpy.data.objects[b['weapon']];fail=[]
def demand(ok,msg):
 if not ok and msg not in fail:fail.append(msg)
for name,actual,expected in [('asset mesh/UV/weights/shape/modifier signatures',{o.name:signature(o) for o in bpy.data.objects if o.type=='MESH'},assets),('materials',{m.name:material_signature(m) for m in bpy.data.materials},materials),('packed images',{i.name:image_signature(i) for i in bpy.data.images},images),('mesh visibility',{o.name:(o.hide_render,o.hide_viewport) for o in bpy.data.objects if o.type=='MESH'},visibility),('bone parents',{n:p.parent.name if p.parent else None for n,p in rig.pose.bones.items()},parents)]:demand(actual==expected,name+' changed')
demand(max(md(rest[n],p.bone.matrix_local) for n,p in rig.pose.bones.items())<1e-6,'Bind rest changed')
patch=read(O/b['fitting_report']);key=bpy.data.objects[patch['mesh']].data.shape_keys.key_blocks[patch['new_shape_key']];base=bpy.data.objects[patch['mesh']].data.shape_keys.key_blocks[0]
demand(patch['support_vertices']<=150 and patch['maximum_world_displacement_m']<=.025,'Bounded sleeve fit escaped declared support')
for i,v in enumerate(key.data):demand((v.co-base.data[i].co-Vector(patch['local_delta'].get(str(i),(0,0,0)))).length<2e-6,'New garment key payload escaped frozen support')
allowed=set(b['allowed_body_bones'])|set(b['profile']['names'].values())|{n for n in basis if n.startswith('VG_ANAT')};protected=set(basis)-allowed
def cloth_anatomy(surf):
 v,t,w=surf['Varangian_Armour_Torso'];o=bpy.data.objects['Varangian_Armour_Torso'];groups={g.index for g in o.vertex_groups if g.name.endswith(('_r','_l')) and g.name.startswith(('upperarm','lowerarm','hand'))};body=[tri for tri in t if max(sum(w[i].get(g,0) for g in groups) for i in tri)<=.01];assert len(body)>100;tree=BVHTree.FromPolygons(v,body,all_triangles=True);out={}
 for name in ['Walk R2 cloak | Shoulder wrap','Walk R2 cloak | Back mantle']:
  cv,ct,cw=surf[name];out[name]=len(BVHTree.FromPolygons(cv,ct,all_triangles=True).overlap(tree))
 return out
baseline['cloak_true_body']=cloth_anatomy(baseline_surfs)
def flat(x,path=''):
 for k,v in x.items():
  if isinstance(v,dict):yield from flat(v,path+'/'+k)
  else:yield path+'/'+k,v
baseflat=dict(flat(baseline));rows=[];last=None;seam=None;maxima={}
with displayed_hand(bpy.data.objects['Male_Peasant_Arms']) as (proxy,proof):
 grasp=RigidGrasp(rig,proxy,weapon)
 for j in range(129):
  f=j/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();demand(abs(key.value-patch['rows'][j]['key_value'])<2e-6,'Garment fit envelope differs from frozen native checks');pr=pre['rows'][j];sh=rig.pose.bones[b['profile']['names']['Shoulder']];prop_error=max(abs(sh[k]-pr['controls'][k]) for k in ['swing_x','swing_z','twist']);wrist_error=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).translation-Vector(pr['actual_wrist']);demand(prop_error<3e-7 and wrist_error.length<5e-6,'Saved animation differs from pre-key pose')
  g=geometry.elbow_report(rig)
  try:arm=migrate_c.validate(rig,b['profile'],g)
  except ValueError as e:demand(False,str(e));arm=migrate_c.migrate_b.original.observe(rig,b['profile'])
  try:gr=grasp.check()
  except AssertionError as e:demand(False,'Grip '+str(e));gr={'passes_enclosure_gate':False}
  for s,p in b['leg_profiles'].items():controls.validate(rig,p)
  pe=max(md(basis[n],rig.pose.bones[n].matrix_basis) for n in protected);demand(pe<4e-6,'Undeclared local pose/wrist/digit channel changed')
  me=max(md((rig.matrix_world@rig.pose.bones[b['props'][n]['bone']].matrix).inverted()@bpy.data.objects[n].matrix_world,m) for n,m in prop_mounts.items());he=max(md(board.matrix_world.inverted()@bpy.data.objects[n].matrix_world,m) for n,m in hm.items());demand(max(me,he)<2e-5,'Prop/cloth/shield hardware attachment drift')
  actual,surf=contacts();actual['cloak_true_body']=cloth_anatomy(surf);v,t,w=surf['Male_Peasant_Arms'];skinerr={s:float(np.max(np.linalg.norm(np.array([(rig.matrix_world@rig.pose.bones['hand_'+s].matrix).inverted()@v[i] for i in indices[s]])-skin[s],axis=1))) for s in 'lr'};demand(max(skinerr.values())<5e-6,'Pure fists changed shape')
  av,at,_=surf[weapon.name];pairs=BVHTree.FromPolygons(av,at,all_triangles=True).overlap(BVHTree.FromPolygons(v,t,all_triangles=True));unexpected=[p for p in pairs if not all(i in set(indices['r']) for i in t[p[1]])];demand(not unexpected,'Axe intersects arm outside pure fist')
  increases={}
  for path,n in flat(actual):
   maxima[path]=max(maxima.get(path,0),n)
   if n>baseflat[path]:increases[path]=n
   if path.startswith('/cloak/') or path=='/weapon/Male_Peasant_Arms' or (path.startswith('/forearm_body/') and path.endswith('/Varangian_Armour_Torso')) or path.startswith('/forearm_sleeve_layer/'):continue
   demand(n<=baseflat[path],'New surface contact '+path)
  lc=legs_crossing();demand(lc['left_right_pairs']<=baselegs['left_right_pairs'],'New leg surface crossing');fd=md(rig.matrix_world@rig.pose.bones['foot_l'].matrix,feet['l']);demand(fd<.0005,'Planted left foot drift');bv,_,_=surf['Varangian_Armour_BG'];z={s:min(bv[i].z for i in soles[s]['all_ids']) for s in 'lr'};demand(min(z.values())>-.004,'Foot below floor');demand(abs(z['l'])<.004,'Left sole detached from floor')
  qs={n:p.matrix.to_quaternion() for n,p in rig.pose.bones.items()};step=max(math.degrees(2*math.acos(min(1.,abs(last[n].normalized().dot(q.normalized()))))) for n,q in qs.items()) if last else 0;last=qs;demand(step<22,'Half-frame rotation jump above22deg')
  if seam is None:seam={n:p.matrix.copy() for n,p in rig.pose.bones.items()}
  rows.append({'frame':f,'controls':arm,'geometry':g,'grasp':gr,'property_error':prop_error,'saved_wrist_error_m':wrist_error.length,'protected_basis_error':pe,'pure_hand_skin_error_m':skinerr,'prop_mount_error':me,'shield_hardware_mount_error':he,'contacts':actual,'surface_increases':increases,'unexpected_axe_arm_pairs':unexpected,'minimum_sole_z':z,'planted_left_foot_error':fd,'leg_crossings':lc,'max_half_frame_step_deg':step,'head':list(weapon.matrix_world@Vector((0,.20,.55))),'shaft_axis':list((weapon.matrix_world.to_3x3()@Vector((0,0,1))).normalized()),'plane_normal':list((weapon.matrix_world.to_3x3()@Vector((1,0,0))).normalized())})
  if j%16==0:print('ACTUAL_SAVED_ATTACK',f,len(fail),flush=True)
seamerr=max(md(seam[n],p.matrix) for n,p in rig.pose.bones.items());demand(seamerr<4e-6,'Guard return seam changed');r={'state':'CHECK_FAILED' if fail else 'COMPLETE_NATIVE_CHECKS_AUTHOR_PENDING','candidate':b['candidate'],'candidate_sha256':sha(C),'source_sha256':sha(S),'sampled_poses':129,'failures':fail,'rows':rows,'maximum_contacts':maxima,'source_contacts':baseline,'pure_hand_counts':{s:len(i) for s,i in indices.items()},'loop_seam_error':seamerr,'grip_proxy':proof,'limits':['129 actual saved half-frame poses; named triangle crossings, no continuous collision/solid containment certification.','Original normal wrist/finger channels and pure fist skin protected. Frozen attack-specific hinge/cone/roll/property bounds, not universal clinical ROM.','Inherited source garment sleeve layering disclosed separately from body surface contacts.','Cloak fitted kinematic chest attachment retained; no new cloth simulation.','All source mesh/material/image payload and bind hierarchy checked.','Raw cloak/arm-joint garment crossings remain disclosed separately. Zero true-body crossings is not proof of cloth clearance or physical draping; complete visual review required and clothing-layer physical fit stays pending.','Author review pending; no sprite/export/install/runtime/game/desktop changes.']};(O/'manifest_n.json').write_text(json.dumps(r,indent=2)+'\n');print('SAVED_ATTACK_RESULT',fail,flush=True)
if fail:raise RuntimeError('Preserve failed saved candidate and report before correction')
