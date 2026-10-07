"""R122 horse-mounted Mameluke bow case. Equipment only; preserve full action.

Run headlessly with -- <donor.blend> [action ID ...]. Native donor case and
case lip are copied verbatim, with its 35-degree aft pose. Saved motion/cloth
is never retimed. A rigid horse Torso2 surface fit transports the assembly,
independent of rider spine, pelvis, arms and hands. Original sources immutable.
Private native bow remains only in ignored scenes; renders may be shared.
"""
import sys,json,hashlib,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[3]
OUT=R/'art/border_rider/review/bow_case_r122';WORK=OUT/'_work'
DONOR_SHA='0ac7e271d7114a93c65e4ef30d19688fd9120fa9308798212bb73300a1ebb4d5'
HORSE='Kenchoo_Body_CC0_Gaits_PROOF'
PARTS=['Mameluke_R38_Curved_Leather_Bow_Case','Mameluke_R38_Bow_Case_Rolled_Lip','Mameluke_R38_BR_Braced_Bowstring']
EXCLUDE={'BR_Bow','Warrior_Bow_String','BR_R89_Display_BR_Bow','BR_R89_Display_Warrior_Bow_String'}
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def world_co(o):
 d=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(d);me=ev.to_mesh()
 try:
  a=np.empty((len(me.vertices),3));me.vertices.foreach_get('co',a.ravel())
  w=np.array(ev.matrix_world);return a@w[:3,:3].T+w[:3,3]
 finally:ev.to_mesh_clear()

def rigid(a,b):
 ac=a.mean(0);bc=b.mean(0);u,s,v=np.linalg.svd((a-ac).T@(b-bc));q=v.T@u.T
 if np.linalg.det(q)<0:v[-1]*=-1;q=v.T@u.T
 m=np.eye(4);m[:3,:3]=q;m[:3,3]=bc-q@ac
 error=float(np.linalg.norm(a@q.T+m[:3,3]-b,axis=1).max())
 assert error<.00005,('horse Torso2 no longer rigid',error)
 return Matrix(m),error

def hide(o):
 if o.animation_data and o.animation_data.action:
  action=o.animation_data.action.copy();o.animation_data.action=action
  for fc in list(action.fcurves):
   if fc.data_path=='hide_render':action.fcurves.remove(fc)
 o.hide_render=True

def mesh_object(name,verts,faces,mat):
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.materials.append(mat)
 o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
 for p in me.polygons:p.use_smooth=True
 return o

def strap(name,points,mat):
 curve=bpy.data.curves.new(name,'CURVE');curve.dimensions='3D';curve.bevel_depth=.007;curve.bevel_resolution=3
 sp=curve.splines.new('POLY');sp.points.add(len(points)-1)
 for p,c in zip(sp.points,points):p.co=(*c,1)
 o=bpy.data.objects.new(name,curve);bpy.context.scene.collection.objects.link(o);o.data.materials.append(mat)
 return o

def protected_samples(start,end):
 rows=[]
 protected=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.name not in EXCLUDE and not o.name.startswith('BR_R122_')]
 for f in range(start,end+1):
  bpy.context.scene.frame_set(f)
  rows.append({o.name:hashlib.sha256(world_co(o).astype('<f4').tobytes()).hexdigest() for o in protected})
 return rows,sorted(o.name for o in protected)

def main():
 args=sys.argv[sys.argv.index('--')+1:];donor=Path(args[0]);assert sha(donor)==DONOR_SHA
 bpy.ops.wm.open_mainfile(filepath=str(donor));bpy.context.scene.frame_set(0)
 horse=bpy.data.objects[HORSE];donor_rig=bpy.data.objects['AnimalArmature']
 donor_anchor=donor_rig.matrix_world@donor_rig.pose.bones['Torso2'].matrix
 raw_horse=np.array([tuple(v.co) for v in horse.data.vertices])
 bow_frame=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'].matrix_world.copy()
 bow_frame.translation.y+=.125 # nearest sampled clear aft fit on current round-shield mount
 WORK.mkdir(parents=True,exist_ok=True)
 donor_data=WORK/'mameluke_case_donor.blend'
 keep=[bpy.data.objects[n] for n in PARTS]
 # Save independent local data only. No rider rig or donor horse is copied.
 for o in keep:
  o.parent=None;o.animation_data_clear();o.matrix_world=bow_frame
 bpy.data.libraries.write(str(donor_data),set(keep),fake_user=False,compress=True)
 records=json.loads((OUT/'inputs.json').read_text());selected=set(args[1:])
 results=[]
 for rec in records:
  if selected and rec['id'] not in selected:continue
  source=R/rec['source'];assert sha(source)==rec['sha256']
  receipt=json.loads((R/rec['receipt']).read_text());baked=receipt['baked_source']
  raw=Path(baked['path']);raw=raw if raw.is_absolute() else R/raw
  assert sha(raw)==baked['sha256'],('baked action source changed',raw)
  bpy.ops.wm.open_mainfile(filepath=str(raw))
  rig=bpy.data.objects['AnimalArmature'];native=bpy.data.objects[HORSE]
  assert np.array_equal(raw_horse,np.array([tuple(v.co) for v in native.data.vertices]))
  N=rec['samples'];frames=[];expected_horse=[]
  for i in range(N):
   f=min(baked['frame_start']+i/30*baked['fps'],baked['frame_end']) if rec['one_shot'] else baked['frame_start']+((i/30)%baked['duration_s'])*baked['fps']
   bpy.context.scene.frame_set(int(f),subframe=f-int(f))
   frames.append((rig.matrix_world@rig.pose.bones['Torso2'].matrix)@donor_anchor.inverted())
   expected_horse.append(world_co(native))
  bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0
  scene=bpy.context.scene;start,end=rec['start'],rec['end'];scene.frame_set(start)
  before,names=protected_samples(start,end)
  display=bpy.data.objects['BR_R89_Display_'+HORSE];errors=[]
  for j,f in enumerate(range(start,end+1)):
   scene.frame_set(f);index=min(j,N-1) if rec['one_shot'] else j%N
   e=float(np.max(np.linalg.norm(world_co(display)-expected_horse[index],axis=1)))
   assert e<.00002,('captured horse/source phase mismatch',rec['id'],f,e)
   errors.append(e)
  frames=[frames[min(j,N-1) if rec['one_shot'] else j%N] for j in range(end-start+1)]
  with bpy.data.libraries.load(str(donor_data),link=False) as (a,b):b.objects=list(PARTS)
  parts=[]
  for o,original in zip(b.objects,PARTS):
   scene.collection.objects.link(o);o.name='BR_R122_'+original.removeprefix('Mameluke_R38_');o.parent=None;o.animation_data_clear();o.matrix_world=bow_frame;parts.append(o)
  # Current true cavalry bow and original materials, no procedural donor proxy.
  bow=bpy.data.objects['BR_Bow'].copy();bow.data=bpy.data.objects['BR_Bow'].data.copy()
  bow.name='BR_R122_Cased_Cavalry_Bow';scene.collection.objects.link(bow)
  bow.parent=None;bow.animation_data_clear();bow.constraints.clear()
  for mod in list(bow.modifiers):bow.modifiers.remove(mod)
  if bow.data.shape_keys:bow.shape_key_clear()
  bow.hide_render=False;bow.hide_set(False);bow.matrix_world=bow_frame;parts.append(bow)
  root=bpy.data.objects.new('BR_R122_Horse_Saddle_Bow_Mount',None);scene.collection.objects.link(root)
  root.rotation_mode='QUATERNION';root['attachment_role']='Rigid horse Torso2 saddle mount; never rider/body/hand'
  # Strap anchors terminate on the saddle; never on the rider's moving sash.
  leather=parts[0].data.materials[0]
  for i,(startpoint,endpoint) in enumerate([((.29,-.15,1.43),(.026,-.045,-.045)),((.30,.13,1.43),(.026,-.035,-.23))]):
   a=Vector(startpoint);b=bow_frame@Vector(endpoint);mid=(a+b)/2;mid.z-=.012
   o=strap('BR_R122_Saddle_Suspension_'+str(i+1),[a,mid,b],leather);o.matrix_world=Matrix.Identity(4);parts.append(o)
  for o in parts:o.parent=root;o.matrix_parent_inverse=Matrix.Identity(4)
  hidden=[]
  for name in EXCLUDE:
   o=bpy.data.objects.get(name)
   if o:hide(o);hidden.append(name)
  for f,m in zip(range(start,end+1),frames):
   root.matrix_world=m
   root.keyframe_insert(data_path='location',frame=f);root.keyframe_insert(data_path='rotation_quaternion',frame=f);root.keyframe_insert(data_path='scale',frame=f)
  for fc in root.animation_data.action.fcurves:
   for p in fc.keyframe_points:p.interpolation='LINEAR'
  scene.frame_start=start;scene.frame_end=end;scene.frame_set(start)
  dest=WORK/(rec['id']+'_horse_cased_r122.blend');assert not dest.exists()
  reference={o.name:np.array(o.matrix_local) for o in parts};root_name=root.name
  bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
  # Reopen and verify actual complete saved display, including original cloak.
  bpy.ops.wm.open_mainfile(filepath=str(dest));after,after_names=protected_samples(start,end)
  assert names==after_names and before==after,('protected motion/cloth changed',rec['id'])
  root=bpy.data.objects[root_name];mount_error=0.;local_error=0.
  for f,m in zip(range(start,end+1),frames):
   scene=bpy.context.scene;scene.frame_set(f);mount_error=max(mount_error,float(np.max(np.abs(np.array(root.matrix_world)-np.array(m)))))
   for name,w in reference.items():local_error=max(local_error,float(np.max(np.abs(np.array(bpy.data.objects[name].matrix_local)-w))))
   assert all(bpy.data.objects[n].hide_render for n in hidden)
  assert mount_error<2e-6 and local_error<2e-6,(mount_error,local_error)
  result={**rec,'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':sha(dest),'donor_sha256':DONOR_SHA,'donor_case_objects':PARTS,'donor_mount_world':list(map(list,bow_frame)),'clearance_adaptation_rearward_m':.125,
   'mount':'Exact native horse Torso2 bone, saddle suspension; independent of every rider bone','horse_anchor_bone':'AnimalArmature/Torso2','captured_horse_source_phase_max_error_m':max(errors),
   'fresh_saved_mount_max_abs':mount_error,'fresh_saved_equipment_local_error':local_error,'protected_visible_meshes':len(names),'protected_frames':len(before),'protected_world_geometry_exact':True,
   'hidden_rider_bows':sorted(hidden),'added_objects':list(reference),'cloth':'Original complete cached cape exactly preserved; new case collision separately reviewed, not resimulated',
   'pose_motion_changed':False,'sprite_exported':False,'installed':False,'state':'PROPOSED'}
  (OUT/(rec['id']+'_receipt.json')).write_text(json.dumps(result,indent=2),encoding='utf-8')
  results.append(result);print('## R122 saved and verified',rec['id'],len(before),'frames',len(names),'protected meshes',flush=True)
 return results

if __name__=='__main__':main()
