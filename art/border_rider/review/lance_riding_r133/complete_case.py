"""Retain curve-based case lip/string/straps with the same saddle attachment.

These rigid parts add no rider or cloth motion. Cloth is preserved and their
actual contact with its complete loop is separately measured before review.
"""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Matrix
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(O),str(R/'art/border_rider/candidates/shared_mount')]
from build import co
from check_bow_case_r122 import surface
from bow_case_r122 import rigid
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=R/'art/border_rider/review/head_target_r130/_work/Border_Rider_Medium_Target_Gaze_R130.blend'
bpy.ops.wm.open_mainfile(filepath=str(source));sc=bpy.context.scene;sc.frame_set(sc.frame_start)
ref=co(bpy.data.objects['BR_R122_Curved_Leather_Bow_Case'])
donors=[o for o in sc.objects if o.type=='CURVE' and o.name.startswith('BR_R122_')];assert len(donors)==4
parts=[]
for donor in donors:
 dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(donor.evaluated_get(dg),depsgraph=dg)
 me.transform(donor.matrix_world)
 obj=bpy.data.objects.new('R133_Extra_'+donor.name.removeprefix('BR_R122_'),me);obj.matrix_basis=Matrix.Identity(4)
 parts.append(obj)
names=[o.name for o in parts];lib=O/'_work/curve_equipment.blend';bpy.data.libraries.write(str(lib),set(parts),compress=True)
loop=json.loads((O/'riding_loop_receipt.json').read_text());p=Path(loop['candidate'])
bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene;start,end=sc.frame_start,sc.frame_end
protected=[o for o in sc.objects if o.type=='MESH' and not o.hide_render]
before=[];transforms=[]
case=bpy.data.objects['BR_R89_Display_R133_BR_R122_Curved_Leather_Bow_Case']
for f in range(start,end+1):
 sc.frame_set(f);transforms.append(rigid(ref,co(case))[0]);before.append({o.name:hashlib.sha256(co(o).astype('<f4').tobytes()).hexdigest() for o in protected})
with bpy.data.libraries.load(str(lib),link=False) as (a,b):b.objects=list(names)
root=bpy.data.objects.new('R133_Complete_Case_Details',None);sc.collection.objects.link(root);root.rotation_mode='QUATERNION'
for obj in b.objects:
 sc.collection.objects.link(obj);obj.parent=root;obj.matrix_parent_inverse=Matrix.Identity(4);obj.matrix_basis=Matrix.Identity(4);obj.hide_render=False
for f,m in zip(range(start,end+1),transforms):
 root.matrix_world=m
 for field in ('location','rotation_quaternion','scale'):root.keyframe_insert(field,frame=f)
for fc in root.animation_data.action.fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
sc.frame_set(start);dest=O/'_work/Border_Rider_Lance_Riding_R133_Complete.blend'
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest));sc=bpy.context.scene;cape=bpy.data.objects['BR_R89_Loop_Fitted_Cloth']
checks=[]
for j,f in enumerate(range(start,end+1)):
 sc.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
 for n,h in before[j].items():assert hashlib.sha256(co(bpy.data.objects[n]).astype('<f4').tobytes()).hexdigest()==h,('Protected visible geometry changed',f,n)
 cb,cc=surface(cape);pairs={}
 for n in names:
  tb,tc=surface(bpy.data.objects[n]);pairs[n]=len(cb.overlap(tb))
 checks.append({'frame':f,'cape_curve_equipment_pairs':pairs})
assert all(all(v==0 for v in x['cape_curve_equipment_pairs'].values()) for x in checks),'New rigid details intersect cloak'
(O/'complete_equipment_receipt.json').write_text(json.dumps({'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':sha(dest),'cloth_scene_sha256':loop['candidate_sha256'],'source':source.relative_to(R).as_posix(),'source_sha256':sha(source),'added_native_curve_surfaces':names,'protected_visible_meshes':len(protected),'protected_frames':len(before),'protected_world_geometry_exact':True,'cape_contacts':checks,'cloth':'Fresh R133 native simulation retained exactly; the four rigid curve details were added after baking and pass complete-loop actual cloth surface checks. They were not separate physics colliders.','author_review':'pending','installed':False},indent=2)+'\n')
print('## R133 complete case details retained; original surfaces exact; cape/detail contacts zero')
