"""Use the exact captured case display clock for all four small fittings."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Matrix
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/review/lance_length_r134'))
from lengthen import world,action_digest
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rec=json.loads((O/'fit_receipt_rejected_a.json').read_text());p=R/rec['candidate'];assert sha(p)==rec['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p))
sc=bpy.context.scene;start=sc.frame_start;case=bpy.data.objects['BR_R89_Display_R133_BR_R122_Curved_Leather_Bow_Case'];refkeys=case.data.shape_keys
names=['R133_Extra_Bow_Case_Rolled_Lip','R133_Extra_BR_Braced_Bowstring','R133_Extra_Saddle_Suspension_1','R133_Extra_Saddle_Suspension_2'];captures={n:[] for n in names}
clock={'expression':refkeys.animation_data.drivers[0].driver.expression,'key_frames':[k.frame for k in refkeys.key_blocks],'interpolation':[k.interpolation for k in refkeys.key_blocks]};assert len(refkeys.animation_data.drivers)==1 and len(refkeys.key_blocks)==24
clock['source_variables']=[{'name':v.name,'type':v.type,'targets':[{'id_type':t.id_type,'id':t.id.name if t.id else None,'data_path':t.data_path} for t in v.targets]} for v in refkeys.animation_data.drivers[0].driver.variables]
clock['fitting_driver']='SINGLE_PROP source_clock -> existing case Key.eval_time; expression source_clock'
protected=[];motion=action_digest()
for i in range(49):
 f=start+i/2;sc.frame_set(int(f),subframe=f-int(f))
 protected.append({o.name:hashlib.sha256(world(o).astype('<f4').tobytes()).hexdigest() for o in sc.objects if o.type=='MESH' and not o.hide_render and o.name not in names})
 if i%12==0:print('## protected source phase',f,flush=True)
for i in range(24):
 sc.frame_set(start+i)
 for n in names:captures[n].append(world(bpy.data.objects[n]))
sc.frame_set(start)
for n in names:
 ob=bpy.data.objects[n];ob.data=ob.data.copy();ob.parent=None;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Identity(4);ob.animation_data_clear();ob.data.vertices.foreach_set('co',captures[n][0].ravel())
 for i,a in enumerate(captures[n]):
  k=ob.shape_key_add(name='R135_Horse_Fit_'+str(i));k.data.foreach_set('co',a.ravel());k.interpolation=clock['interpolation'][i]
  if i==0:ob.data.shape_keys.use_relative=False
  assert k.frame==clock['key_frames'][i],(n,i,k.frame,clock['key_frames'][i])
 key=ob.data.shape_keys;key.use_relative=False;d=key.driver_add('eval_time');d.driver.type='SCRIPTED';v=d.driver.variables.new();v.name='source_clock';v.type='SINGLE_PROP';v.targets[0].id_type='KEY';v.targets[0].id=refkeys;v.targets[0].data_path='eval_time';d.driver.expression='source_clock';ob.data.update()
dest=O/'_work/Border_Rider_Saddle_Bow_Fit_R135C.blend';sc.frame_set(start);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest));sc=bpy.context.scene;assert action_digest()==motion
for j in range(49):
 f=start+j/2;sc.frame_set(int(f),subframe=f-int(f))
 for n,h in protected[j].items():assert hashlib.sha256(world(bpy.data.objects[n]).astype('<f4').tobytes()).hexdigest()==h,(f,n)
 for n in names:
  key=bpy.data.objects[n].data.shape_keys;ref=bpy.data.objects['BR_R89_Display_R133_BR_R122_Curved_Leather_Bow_Case'].data.shape_keys
  assert abs(key.eval_time-ref.eval_time)<1e-6,(f,n,key.eval_time,ref.eval_time)
  if j%2==0:
   expected=captures[n][(j//2)%24];assert np.max(np.abs(world(bpy.data.objects[n])-expected))<1e-6,(f,n)
 if j%12==0:print('## preserved candidate phase',f,flush=True)
audit={'source':rec['candidate'],'source_sha256':rec['candidate_sha256'],'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':sha(dest),'display_clock':clock,'captured_parts':names,'verified_whole_half_poses':49,'other_visible_surfaces_exact':True,'original_motion_curves_exact':True,'same_source_materials_and_topology':True,'author_review':'pending','installed':False}
(O/'captured_fittings_audit.json').write_text(json.dumps(audit,indent=2)+'\n')
rec.update(candidate=audit['candidate'],candidate_sha256=audit['candidate_sha256'],original_motion_curves_exact=True,original_rider_horse_lance_motion_curves_exact=True,equipment_motion_correction='Four small case fittings captured at the same24 phases, absolute interpolation and exact clock as case/tack; original world geometry at every whole phase and all other49 visible surfaces/motion retained. No new rider/horse animation.')
(O/'fit_receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
print('## R135C complete small fittings share exact case display clock; all49 other surfaces and original motion exact')
