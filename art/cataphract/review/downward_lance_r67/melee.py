from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3]
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/downward_lance_r67');W.mkdir(parents=True,exist_ok=True)
driver=R/'art/cataphract/review/mace_swing_r55/melee.py'
import hashlib
# Import json before inspecting the reviewed helper fingerprint.
import json
case=json.loads((H/'case.json').read_text(encoding='utf-8'));assert hashlib.sha256(driver.read_bytes()).hexdigest()==case['infrastructure_sources']['art/cataphract/review/mace_swing_r55/melee.py']
code=driver.read_text(encoding='utf-8').split("if MODE == 'axes':")[0]
code=code.replace("H = Path(__file__).resolve().parent; R = H.parents[3]",'H=NEW_H;R=NEW_R').replace("W = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/mace_swing_r55'); W.mkdir(parents=True, exist_ok=True)",'W=NEW_W')
ns={'__file__':str(driver),'NEW_H':H,'NEW_R':R,'NEW_W':W};exec(compile(code,str(driver),'exec'),ns)
globals().update({k:v for k,v in ns.items() if k not in ['__file__','H','R','W','code','ns']})

# Approved donor timing and proportional shaft grip; original Cataphract gear.
FRAMES=100;FPS=40;HITS=(34,)
def horse_frame(f):return 30*(.5-.5*math.cos(2*math.pi*(f%FRAMES)/FRAMES))
ns['FRAMES']=FRAMES;ns['horse_frame']=horse_frame
donor=json.loads((H/'donor_samples.json').read_text(encoding='utf-8'))
assert c.sha(R/donor['source'])==donor['sha256']
assert len(donor['samples'])==FRAMES+1
lance=bpy.data.objects['Cataphract_Lance'];mace.hide_render=True;mace.hide_set(True);lance.hide_render=False;lance.hide_set(False)
grip=mace.matrix_basis@Vector((0,0,.12))
STATION=1.375 # exact author-approved R66 shaft station, not a new grip fit
rotation=Vector((0,0,1)).rotation_difference(MACE_AXIS).to_matrix().to_4x4();rotation.translation=grip-rotation.to_3x3()@Vector((0,0,STATION))
lance.parent=socket;lance.matrix_parent_inverse=Matrix.Identity(4);lance.matrix_basis=rotation
LANCE_MOUNT=rotation.copy()
FINGERS=[n for n in base if any(t in n.lower() for t in ['thumb','index','middle','ring','pinky'])]
MATERIALS={m.name:c.material_hash(m) for m in bpy.data.materials}
BODY=['pelvis','spine_01','spine_02','spine_03','clavicle_r','clavicle_l','neck_01','Head','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r']
REST_BONES={n:list(map(list,rig.data.bones[n].matrix_local)) for n in rig.data.bones.keys()}
ORIGINAL_APPLY=apply_body
REST_AXES={n:rig.data.bones[n].matrix_local.to_quaternion().inverted()@Matrix(donor['rest_bones'][n]).to_quaternion() for n in BODY}
FIRST_Q={n:Matrix(donor['samples'][0]['bones'][n]['basis']).to_quaternion() for n in BODY}
def body(f):
 # Native local rotation deltas, never translated thigh sockets or scaled limbs.
 seat=ORIGINAL_APPLY(f,(0,0,0),(0,0));t=max(0,min(FRAMES,float(f)));i=int(t);j=min(i+1,FRAMES);a=t-i
 for n in BODY:
  qs=[Matrix(donor['samples'][k]['bones'][n]['basis']).to_quaternion() for k in [i,j]]
  delta=FIRST_Q[n].inverted()@qs[0].slerp(qs[1],a);axis=REST_AXES[n]
  loc,q,sc=base[n].decompose();rig.pose.bones[n].matrix_basis=Matrix.LocRotScale(loc,q@(axis@delta@axis.inverted()),sc)
 bpy.context.view_layer.update();return seat
apply_body=lambda f,torso=None,head=None:body(f)
def hand_state():
 m=socket.matrix_world;return m@grip,(m.to_3x3()@MACE_AXIS).normalized()
KEYS=[]
for i in sorted(set(range(0,FRAMES+1,5))|{24,26,28,32,34,36}):
 row=donor['samples'][i];b=row['bones'];shoulder=np.array(b['upperarm_r']['head'])
 KEYS.append({'frame':i,'hand':(np.array(row['palm'])-shoulder+np.array([.035,0,0])).tolist(),'elbow':(np.array(b['lowerarm_r']['head'])-shoulder+np.array([.035,0,0])).tolist(),'direction':row['direction'],'torso':[0,0,0],'head':[0,0]})
def solve_target(key,start):
 apply_body(key['frame']);seat=horse.matrix_world@horse.pose.bones['Torso2'].matrix
 S=rig.matrix_world@rig.pose.bones['upperarm_r'].head
 target=S+seat.to_3x3()@Vector(key['hand']);etarget=S+seat.to_3x3()@Vector(key['elbow']);tdir=(seat.to_3x3()@Vector(key['direction'])).normalized()
 # All 7 values stay within existing native limits, with continuity regularizer.
 def cost(v):
  set_arm(clamp(v));p,d=hand_state();e=rig.matrix_world@rig.pose.bones['lowerarm_r'].head
  return ((p-target).length/.02)**2+((e-etarget).length/.04)**2+(math.degrees(d.angle(tdir))/1)**2+1e-5*float(((v-start)**2).sum())
 candidates=[start,rest_controls(),INITIAL_SEED,start+np.array([20,0,20,-15,0,0,0]),start+np.array([-20,0,-20,15,0,0,0])]
 results=[]
 for candidate in candidates:
  simplex=[clamp(candidate)]+[clamp(candidate+np.eye(7)[i]*10) for i in range(7)];values=[cost(v) for v in simplex]
  for iteration in range(650):
   order=np.argsort(values);simplex=[simplex[i] for i in order];values=[values[i] for i in order]
   if values[-1]-values[0]<.001:break
   center=np.mean(simplex[:-1],axis=0);xr=clamp(center+(center-simplex[-1]));fr=cost(xr)
   if fr<values[0]:
    xe=clamp(center+2*(xr-center));fe=cost(xe);simplex[-1],values[-1]=(xe,fe) if fe<fr else (xr,fr)
   elif fr<values[-2]:simplex[-1],values[-1]=xr,fr
   else:
    xc=clamp(center+.5*((xr if fr<values[-1] else simplex[-1])-center));fc=cost(xc)
    if fc<min(fr,values[-1]):simplex[-1],values[-1]=xc,fc
    else:
     simplex=[simplex[0]]+[clamp(simplex[0]+.5*(v-simplex[0])) for v in simplex[1:]];values=[cost(v) for v in simplex]
  best=int(np.argmin(values));results.append((simplex[best],values[best]))
 v,value=min(results,key=lambda x:x[1]);v=clamp(v);set_arm(v);p,d=hand_state()
 return v,{'hand_error_m':(p-target).length,'shaft_aim_error_deg':math.degrees(d.angle(tdir)),'cost':float(value)}
def inspect_native_arm():
 # The speed path hides deforming meshes; containment requires actual skin.
 fast(False);set_arm(rest_controls());report=guard.inspect(rig);fast(True)
 return report

if MODE=='solve':
 fast(True);start=rest_controls();INITIAL_SEED=start.copy();solved=[]
 for key in KEYS:
  v,err=solve_target(key,start)
  report=inspect_native_arm();faults=[s for s in report['failures'] if s!='rest elbow too high']
  initial_hand=key['hand'][0];initial_elbow=key['elbow'][0]
  for offset in [.015,.03,.045,.06]:
   if not faults:break
   key['hand'][0]=initial_hand+offset;key['elbow'][0]=initial_elbow+offset
   v,err=solve_target(key,v);report=inspect_native_arm();faults=[s for s in report['failures'] if s!='rest elbow too high']
  assert not faults,('No safe native arm fit',key['frame'],report)
  err['outward_clearance_adjustment_m']=key['hand'][0]-initial_hand
  err['native_guard']=report
  start=v
  if not solved:INITIAL_SEED=v.copy()
  solved.append({**key,'controls':v.tolist(),'fit':err});print('## lance key',key['frame'],err,flush=True)
 # Explicit duplicate endpoint: prevent an independently solved identical pose
 # from introducing a different control branch at the repeat boundary.
 for k in solved:
  if k['frame']>=90:k['controls']=solved[0]['controls'].copy()
 fast(False);(H/'keys.json').write_text(json.dumps({'donor':{k:donor[k] for k in ['source','sha256','approval','range']},'source_scene_sha256':ref['scene_sha256'],'mount':list(map(list,LANCE_MOUNT)),'keys':solved},indent=2));sys.exit(0)

keys=json.loads((H/'keys.json').read_text(encoding='utf-8'))['keys'];CTRL=[(k['frame'],k['controls']) for k in keys[:-1]];TORSO=[(0,[0,0,0])];HEAD=[(0,[0,0])]
# Checked R65 capture/contact machinery, isolated at this round's period/recipe.
tail=driver.read_text(encoding='utf-8');tail=tail[tail.index('CLOTH = None'):]
tail=tail.replace('tri_tree(mace)','tri_tree(lance)').replace('mace_triangle_pairs','lance_triangle_pairs').replace('head_w = socket.matrix_world @ MACE_HEAD','head_w = lance.matrix_world @ Vector((0,0,3.3))')
tail=tail.replace("'Cataphract_Mace_Swing_R55'","'Cataphract_Downward_Lance_R67'")
tail=tail.replace('((0, -.02, 1.35), (1, 0, -.16), 3.6)','((-.18,-.15,1.45),(1,0,-.16),5.2)').replace('((0, -.02, 1.35), (.72, .7, -.24), 3.6)','((-.18,-.15,1.45),(.72,.7,-.24),5.2)')
tail=tail.replace("frames = [int(x)","VIEWS['arm']=((-.38,-.25,1.95),(1,.15,-.14),1.9)\nframes = [int(x)")
tail=tail.replace("cfg = json.loads","if MODE=='check':\n    rows=[]\n    for f in range(FRAMES):\n        pose(f);rows.append(attack_checks(f));safe_pose.controls.validate(rig,setup)\n    faults=[x['frame'] for x in rows if x['arm_guard_failures'] or any(x['lance_triangle_pairs'].values())]\n    (H/'geometry_preflight.json').write_text(json.dumps({'checks':rows,'fault_frames':faults},indent=2),encoding='utf-8')\n    print('## complete preflight',faults,flush=True);sys.exit(0)\ncfg = json.loads")
tail=tail.replace('(640, 640)','(540,540)')
tail=tail.replace("HANDS = [n", "CLEAR['saddle']=[o.name for o in scene.objects if o.type=='MESH' and 'Curved_' in o.name and not o.hide_render]\nCLEAR['horse head armor']=['Cataphract_R9_Joined_Poll_Face_Armor']\nassert all(bpy.data.objects.get(n) is not None for names in CLEAR.values() for n in names), 'Missing contact surface'\nif CLOTH is not None:\n    CLEAR['cape']=[cloth.name]\n    CLEAR['plume']=['Cataphract_Plume']\nHANDS = [n")
tail=tail.replace("pose(f); checks.append(attack_checks(f))", "pose(f); checks.append(attack_checks(f))\n    safe_pose.controls.validate(rig,setup)\n    finger_error=max(abs(a-b) for n in FINGERS for x,y in zip(rig.pose.bones[n].matrix_basis,base[n]) for a,b in zip(x,y))\n    checks[-1]['finger_error']=finger_error;assert finger_error<1e-6\n    checks[-1]['grip_station_m']=STATION\n    checks[-1]['grip_world_error_m']=((lance.matrix_world@Vector((0,0,STATION)))-(socket.matrix_world@grip)).length")

if 'cloth' in OPT:
 sys.path.insert(0,str(H));import plume_equivalence
 tail=tail.replace("seat = (horse.matrix_world @ horse.pose.bones['Torso2'].matrix) @ horse0.inverted()\n    loc = lambda", "plume_proof=plume_equivalence.verify(f,CLOTH['plume'][f%FRAMES,:10].mean(0)) if CLOTH is not None else None\n    seat = (horse.matrix_world @ horse.pose.bones['Torso2'].matrix) @ horse0.inverted()\n    loc = lambda")
 tail=tail.replace("return {'frame': f,", "return {'plume_source_proof':plume_proof,'frame': f,")
 tail=tail.replace("any(x['lance_triangle_pairs'].values())", "any(v for k,v in x['lance_triangle_pairs'].items() if k!='plume vs helmet beyond root')")
 tail=tail.replace("cfg = json.loads", "if MODE=='review':\n    preflight=[]\n    for f in range(FRAMES):\n        pose(f);preflight.append(attack_checks(f));safe_pose.controls.validate(rig,setup)\n    fault_frames=[x['frame'] for x in preflight if x['arm_guard_failures'] or any(v for k,v in x['lance_triangle_pairs'].items() if k!='plume vs helmet beyond root')]\n    (H/'equipped_preflight.json').write_text(json.dumps({'checks':preflight,'fault_frames':fault_frames},indent=2),encoding='utf-8')\n    assert not fault_frames,('Equipped preflight failed',fault_frames)\ncfg = json.loads")

# Reuse the just-computed complete equipped preflight at unchanged deterministic phases.
tail=tail.replace('pose(f); checks.append(attack_checks(f))',"pose(f); checks.append(dict(preflight[f]) if MODE=='review' and CLOTH is not None else attack_checks(f))")
tail=tail[:tail.index('cfg = json.loads')] if MODE in ['proxy','plume_audit'] else tail
exec(compile(tail,str(driver),'exec'),globals())

if MODE=='review' and OPT.get('persist')=='1':
 assert not bad, 'Unresolved equipped contact or native arm failures'
 assert all(c.material_hash(bpy.data.materials[n])==v for n,v in MATERIALS.items())
 sys.path.insert(0,str(H));import save_scene
 save_scene.save(globals(),W/'Cataphract_Downward_Lance_R67_Preview.blend')
 (H/'preservation.json').write_text(json.dumps({'protected_materials':MATERIALS,'protected_rest_bones':{rig.name:REST_BONES},'finger_bones':FINGERS,'original_finger_basis':{n:list(map(list,base[n])) for n in FINGERS},'lance_fixed_mount':list(map(list,LANCE_MOUNT)),'original_body_translation_scale':{n:{'location':list(base[n].to_translation()),'scale':list(base[n].to_scale())} for n in BODY},'status':'Original fists, native limits, rest bones, body segment scales/local joint translations and appearance retained'},indent=2),encoding='utf-8')

if MODE=='proxy':
 capture=np.load(W/'capture.npz');ob=bpy.data.objects['Cataphract_Varangian_Torso_R1'];names={g.index:g.name for g in ob.vertex_groups}
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();core=[v.index for v in me.vertices if sum(g.weight for g in v.groups if names[g.group] in ['pelvis','spine_01','spine_02','spine_03'])>.75];e.to_mesh_clear()
 assert len(core)>100
 arms=[]
 for f in range(FRAMES):
  pose(f);arms.append([[list(rig.matrix_world@rig.pose.bones[n+'_'+side].head) for n in ['upperarm','lowerarm','hand']] for side in ['r','l']])
 np.savez_compressed(W/'body_proxy.npz',core_indices=np.array(core),arms=np.array(arms))
 print('## torso proxy',len(core),flush=True)

if MODE=='plume_audit':
 def ev(ob):
  e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();q=np.array([list(e.matrix_world@v.co) for v in me.vertices]);faces=[list(p.vertices) for p in me.loop_triangles];e.to_mesh_clear();return q,faces
 baseline=np.load(W/'plume_render_baseline.npz');meta=json.loads((H/'plume_render_baseline.json').read_text(encoding='utf-8'));rows=[]
 for f in range(FRAMES):
  pose(f);pq,pf=ev(bpy.data.objects['Cataphract_Plume']);hq,hf=ev(bpy.data.objects['Cataphract_Helmet'])
  actual=set(BVHTree.FromPolygons(pq.tolist(),pf,all_triangles=True).overlap(BVHTree.FromPolygons(hq.tolist(),hf,all_triangles=True)))
  original=set(BVHTree.FromPolygons(baseline['plume'][f].tolist(),pf,all_triangles=True).overlap(BVHTree.FromPolygons(baseline['helmet'][f].tolist(),hf,all_triangles=True)))
  root=CLOTH['plume'][f,:10].mean(0);beyond={p for p in actual if np.linalg.norm(pq[np.array(pf[p[0]])].mean(0)-root)>.04}
  old_beyond={tuple(p) for p in meta['phases'][f]['beyond_root_pairs']}
  rows.append({'frame':f,'actual_total':len(actual),'source_total':len(original),'actual_beyond':len(beyond),'added_all':[list(p) for p in sorted(actual-original)],'removed_all':[list(p) for p in sorted(original-actual)],'added_beyond':[list(p) for p in sorted(beyond-old_beyond)],'new_beyond_was_source_root':[list(p) for p in sorted((beyond-old_beyond)&original)]})
 (H/'plume_anchor_audit.json').write_text(json.dumps(rows,indent=2),encoding='utf-8');print('## plume changes',[(x['frame'],len(x['added_all']),len(x['removed_all']),len(x['added_beyond']),len(x['new_beyond_was_source_root'])) for x in rows if x['added_all'] or x['removed_all'] or x['added_beyond']],flush=True)
