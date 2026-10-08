"""Propagate approved R135 fitting through exact saddle display clocks.

Original scenes/actions/fists/cloth stay immutable. Raw assets remain private.
"""
import bpy,sys,json,hashlib,os,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/review/lance_length_r134'))
from lengthen import world,coords,fit,mesh_digest,tree
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
DN=['BR_R89_Display_R133_BR_R122_Curved_Leather_Bow_Case','BR_R89_Display_R133_BR_R122_Cased_Cavalry_Bow','R133_Extra_Bow_Case_Rolled_Lip','R133_Extra_BR_Braced_Bowstring','R133_Extra_Saddle_Suspension_1','R133_Extra_Saddle_Suspension_2']
NN=['R136_Case','R136_Cased_Bow','R136_Case_Lip','R136_Case_String','R136_Saddle_Strap_1','R136_Saddle_Strap_2']
def apply_m(a,m):return a@np.array(m)[:3,:3].T+np.array(m)[:3,3]
def rigid(a,b):
 q,t,e=fit(a,b);m=np.eye(4);m[:3,:3]=q;m[:3,3]=t;return Matrix(m),e
def visible():return [o for o in bpy.context.scene.objects if o.type in ('MESH','CURVE') and not o.hide_render]
def hide(o):
 if o.animation_data:
  for d in list(o.animation_data.drivers):
   if d.data_path=='hide_render':o.driver_remove('hide_render')
 if o.animation_data and o.animation_data.action:
  o.animation_data.action=o.animation_data.action.copy()
  for fc in list(o.animation_data.action.fcurves):
   if fc.data_path=='hide_render':o.animation_data.action.fcurves.remove(fc)
 o.hide_render=True
def actions():
 return {a.name:hashlib.sha256(json.dumps([[fc.data_path,fc.array_index,[[*p.co,*p.handle_left,*p.handle_right,p.interpolation] for p in fc.keyframe_points]] for fc in a.fcurves]).encode()).hexdigest() for a in bpy.data.actions}
def library():
 a=json.loads((R/'art/border_rider/review/bow_mount_r135/approval.json').read_text());src=R/a['candidate'];assert sha(src)==a['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;sc.frame_set(sc.frame_start)
 ref=world(bpy.data.objects['BR_R89_Display_BR_Tack']);objects=[];data={}
 dg=bpy.context.evaluated_depsgraph_get()
 for n,new in zip(DN,NN):
  old=bpy.data.objects[n];me=bpy.data.meshes.new_from_object(old.evaluated_get(dg),depsgraph=dg);me.vertices.foreach_set('co',world(old).ravel());ob=bpy.data.objects.new(new,me);objects.append(ob);data[new]=coords(me.vertices)
 p=O/'_work/Approved_R135_Saddle_Equipment.blend';bpy.data.libraries.write(str(p),set(objects),compress=True)
 return ref,data,p,a
def run(row,ref,data,lib,approval):
 src=R/row['source'];assert sha(src)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;start,end=sc.frame_start,sc.frame_end;sc.frame_set(start)
 for a in bpy.data.actions:a.use_fake_user=True
 old=[o for o in visible() if any(w in o.name for w in ('Bow_Case','Cased_Cavalry_Bow','Braced_Bowstring','Saddle_Suspension'))]
 old_case=next((o for o in old if 'Curved_Leather_Bow_Case' in o.name),None)
 death=row['id'] in ('death','arrow_death');assert not death or old_case
 allowed={o.name for o in old};originals=visible();protected=[o for o in originals if o.name not in allowed];action_hash=actions()
 # Every original mesh datum/shape key/UV/material is unchanged. Independent
 # evaluated whole/half phase samples additionally exercise the actual drivers.
 structure={o.name:mesh_digest(o) for o in protected if o.type=='MESH'}
 sample_frames=sorted(set([float(start),float(end)]+[start+(end-start)*i/8 for i in range(1,8)]+[end-.5]))
 samples=[]
 for f in sample_frames:
  sc.frame_set(int(f),subframe=f-int(f));samples.append({o.name:hashlib.sha256(world(o).astype('<f4').tobytes()).hexdigest() for o in protected})
 sc.frame_set(start);tack_name='BR_Tack' if row['native'] else 'BR_R89_Display_BR_Tack';tack=bpy.data.objects[tack_name];initial,e=rigid(ref,world(tack))
 if death:case_ref=world(old_case);old_initial=apply_m(data['R136_Case'],initial);case_offset=(old_initial-case_ref).mean(0);assert np.max(np.linalg.norm(old_initial-case_ref-case_offset,axis=1))<.00001
 keep=NN if row['stowed'] else [n for n in NN if n not in ('R136_Cased_Bow','R136_Case_String')]
 with bpy.data.libraries.load(str(lib),link=False) as (a,b):b.objects=list(keep)
 parts={}
 for ob in b.objects:sc.collection.objects.link(ob);ob.hide_render=False;parts[ob.name]=ob
 protected_curves=action_hash.copy()
 for ob in old:hide(ob)
 max_fit=e
 if row['native']:
  rig=bpy.data.objects['AnimalArmature'];anchor=rig.matrix_world@rig.pose.bones['Torso2'].matrix
  root=bpy.data.objects.new('R136_Bow_Saddle_Mount',None);sc.collection.objects.link(root);root.matrix_basis=anchor.inverted()
  c=root.constraints.new('COPY_TRANSFORMS');c.target=rig;c.subtarget='Torso2';c.owner_space=c.target_space='WORLD';c.mix_mode='BEFORE_FULL'
  for n,ob in parts.items():ob.data.vertices.foreach_set('co',apply_m(data[n],initial).ravel());ob.parent=root;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Identity(4)
  if row['stowed']:
   for n in ('BR_Bow','Warrior_Bow_String'):
    if n in bpy.data.objects:hide(bpy.data.objects[n]);allowed.add(n);structure.pop(n,None)
   protected=[o for o in protected if o.name not in allowed]
 else:
  keys=tack.data.shape_keys;assert keys and not keys.use_relative;mat=tack.matrix_world.copy();count=len(keys.key_blocks)
  captures={n:[] for n in keep};released=start+10
  count=end-start+1 if death else count
  for i in range(count):
   if death:sc.frame_set(start+i);saddle=world(tack)
   else:saddle=apply_m(coords(keys.key_blocks[i].data),mat)
   m,err=rigid(ref,saddle);max_fit=max(max_fit,err)
   if death:
    f=min(start+i,end);sc.frame_set(f);m,err=rigid(case_ref,world(old_case));u=max(0.,min(1.,(f-released)/12));u=u*u*(3-2*u)
    # Preserve the established grounded end exactly; blend only new gear offset
    # out while the already-approved death/drop completes.
    for n in keep:
     if f<=released:
      sm,se=rigid(ref,saddle);captures[n].append(apply_m(data[n],sm))
     else:captures[n].append(apply_m(apply_m(data[n],initial)-case_offset*u,m))
   else:
    for n in keep:captures[n].append(apply_m(data[n],m))
  sc.frame_set(start)
  for n,ob in parts.items():
   ob.data.vertices.foreach_set('co',captures[n][0].ravel())
   for i,pts in enumerate(captures[n]):
    key=ob.shape_key_add(name='R136_Saddle_Phase_'+str(i));key.data.foreach_set('co',pts.ravel());key.interpolation='KEY_LINEAR' if death else keys.key_blocks[i].interpolation
    if i==0:ob.data.shape_keys.use_relative=False
    # Blender accumulates float32 absolute-key time (.00196 by key145).
    # Frame is read-only: key the clock to each actual generated key time.
    assert abs(key.frame-i*10)<.005 if death else key.frame==keys.key_blocks[i].frame
   if death:
    for i,key in enumerate(ob.data.shape_keys.key_blocks):
     ob.data.shape_keys.eval_time=key.frame;ob.data.shape_keys.keyframe_insert('eval_time',frame=start+i)
    for fc in ob.data.shape_keys.animation_data.action.fcurves:
     for p in fc.keyframe_points:p.interpolation='LINEAR'
   else:
    d=ob.data.shape_keys.driver_add('eval_time');d.driver.type='SCRIPTED';v=d.driver.variables.new();v.name='saddle_clock';v.type='SINGLE_PROP';v.targets[0].id_type='KEY';v.targets[0].id=keys;v.targets[0].data_path='eval_time';d.driver.expression='saddle_clock'
   ob.data.update()
  if death:
   # Original dropped suspension follows the untouched Bullet result. Do not
   # tether the settled equipment to the fallen horse or leave new straps afloat.
   for ob in [o for o in old if 'Suspension' in o.name]:
    ob.hide_render=True;ob.keyframe_insert('hide_render',frame=start);ob.hide_render=False;ob.keyframe_insert('hide_render',frame=released)
    for fc in ob.animation_data.action.fcurves:
     if fc.data_path=='hide_render':
      for p in fc.keyframe_points:p.interpolation='CONSTANT'
   for n in ('R136_Saddle_Strap_1','R136_Saddle_Strap_2'):
    ob=parts[n];ob.hide_render=False;ob.keyframe_insert('hide_render',frame=start);ob.hide_render=True;ob.keyframe_insert('hide_render',frame=released)
    for fc in ob.animation_data.action.fcurves:
     if fc.data_path=='hide_render':
      for p in fc.keyframe_points:p.interpolation='CONSTANT'
 protected_names=[o.name for o in protected]
 dest=O/'_work'/('Border_Rider_'+row['id']+'_Saddle_Fit_R136'+os.environ.get('BR_R136_TAG','E')+'.blend');assert not dest.exists();sc.frame_set(start);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 bpy.ops.wm.open_mainfile(filepath=str(dest));sc=bpy.context.scene
 protected=[bpy.data.objects[n] for n in protected_names]
 assert all(mesh_digest(bpy.data.objects[n])==h for n,h in structure.items()),'Original mesh/UV/material/keys changed'
 after=actions();assert all(after.get(n)==h for n,h in protected_curves.items()),'Original motion curves changed'
 coverage=[];contacts={};gap_max=0.;endpoint_max=0.
 for f,before in zip(sample_frames,samples):
  sc.frame_set(int(f),subframe=f-int(f))
  for n,h in before.items():
   if n not in allowed:assert hashlib.sha256(world(bpy.data.objects[n]).astype('<f4').tobytes()).hexdigest()==h,(row['id'],f,n)
  if death and f>=released:continue
  case=bpy.data.objects['R136_Case'];ct=tree(case);tt=tree(bpy.data.objects[tack_name]);horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF' if row['native'] else 'BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF'];ht=tree(horse)
  gap=min(float(ht.find_nearest(p)[3]) for p in world(case)[::6]);gap_max=max(gap_max,gap)
  for n in ('R136_Saddle_Strap_1','R136_Saddle_Strap_2'):
   pts=world(bpy.data.objects[n]);endpoint_max=max(endpoint_max,float(tt.find_nearest(pts[:4].mean(0))[3]),float(ct.find_nearest(pts[-4:].mean(0))[3]))
  targets=[o for o in protected if not o.hide_render and o.type=='MESH' and any(s in o.name for s in ('Warrior_Part_Leg_L','Warrior_Part_Skirt_L','Warrior_Part_Upper','Loop_Fitted_Cloth','VikingShiel'))]
  for n in keep:
   bt=tree(bpy.data.objects[n])
   for target in targets:
    hits=len(bt.overlap(tree(target)))
    if hits:contacts[n+' / '+target.name]=max(contacts.get(n+' / '+target.name,0),hits)
  coverage.append(f)
 # Surface contacts are reported before promotion; preserve any failed candidate.
 rec={**row,'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':sha(dest),'donor_sha256':approval['candidate_sha256'],'frame_range':[start,end],'fps':sc.render.fps,'added_parts':keep,'hidden_old_equipment':sorted(allowed),'original_motion_curves_exact':True,'original_mesh_uv_material_keys_exact':len(structure),'evaluated_protected_phases':sample_frames,'max_saddle_rigid_fit_error_m':max_fit,'sampled_case_horse_gap_m':gap_max,'max_strap_endpoint_gap_m':endpoint_max,'sampled_equipment_contacts':contacts,'attachment_checked_phases':coverage,'death_release':released if death else None,'death_note':'Original Bullet drop retained; fitted offset fades over12 release frames; original grounded suspension/end retained.' if death else None,'author_review':'pending','installed':False}
 (O/(row['id']+'_receipt.json')).write_text(json.dumps(rec,indent=2)+'\n')
 assert endpoint_max<.0005,(row['id'],'strap endpoints',endpoint_max)
 assert gap_max<.04,(row['id'],'case gap',gap_max)
 assert not contacts,(row['id'],'new equipment intersections',contacts)
 print('## R136 fitted',row['id'],'original motion preserved; gap',round(gap_max,4),'endpoint',endpoint_max,flush=True)
 return rec
if __name__=='__main__':
 ref,data,lib,approval=library();rows=json.loads((O/'inputs.json').read_text());wanted=set(sys.argv[sys.argv.index('--')+1:]) if '--' in sys.argv else set()
 for row in rows:
  if wanted and row['id'] not in wanted:continue
  run(row,ref,data,lib,approval)
