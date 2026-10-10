"""Separate receiver prototypes: exact body/props first, own back kit second."""
import bpy,sys,json,hashlib,math,importlib.util
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;ROOT=H.parents[3];sys.path.insert(0,str(ROOT/'art/shared_motions'))
from apply_dense_human_dig import transfer,sha,err,geometry
unit=sys.argv[sys.argv.index('--')+1];assert unit in ('vanguard','sentinel');inventory=json.loads((H/'out/source_inventory.json').read_bytes());source=Path(inventory[unit]['path']);assert sha(source)==inventory[unit]['sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;scene.frame_set(1);rig=bpy.data.objects[inventory[unit]['actual_rig']]
report=transfer(ROOT/'art/shared_motions/banks/dig_r47_approved.json',rig.name);scene=bpy.context.scene;rig=bpy.data.objects[report['rig']];scene.frame_set(1)
print('DENSE_BODY_TRANSFER_PASS',unit,report['sample_count'],report['body_matrix_error_max'],flush=True)
def mod(name,p):
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
if unit=='vanguard':
 # Same approved paint/brightness recipes used by this unit's current R135 export.
 paint=mod('_r48_van_paint',ROOT/'art/vanguard/appearance_r132/pattern_adapter.py');dark=mod('_r48_van_dark',ROOT/'art/vanguard/team_review_r134/materials.py');pattern=next(r for r in json.loads((ROOT/'art/vanguard/appearance_r127/artwork_manifest.json').read_bytes()) if r['key']=='chi_rho_gold');paint.install(pattern);dark.apply();paint.set_team(None)
 shield_objects=[bpy.data.objects['Vanguard_Kite_Shield']];hide_prefixes=('Vanguard_Javelin','Vanguard_Sword','Vanguard_Belt_Scabbard','Vanguard_r5_Scabbard')
else:
 # Only the visible actor assembly, never the excluded reference duplicate.
 shield_objects=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith('Sentinel_Alt_Round_R8_') and not o.hide_render and o.visible_get()];hide_prefixes=('Sentinel_Arrow',)
assert shield_objects
# A PCA face frame rotates each existing shield assembly rigidly. Its dimensions,
# paint and individual component offsets are retained; no donor board substitution.
def face_frame(points,body,up=None,normal=None):
 p=np.array(points);mean=p.mean(axis=0);_,vec=np.linalg.eigh((p-mean).T@(p-mean));N=Vector(vec[:,0]);C=Vector(mean)
 if N.dot(normal if normal is not None else C-body)<0:N=-N
 Z=up if up is not None else Vector((0,0,1));Z=(Z-N*Z.dot(N)).normalized();X=N.cross(Z).normalized();B=Matrix((X,N,Z)).transposed();local=(p-mean)@np.array(B);centre=Vector([(local[:,i].min()+local[:,i].max())/2 for i in range(3)]);F=B.to_4x4();F.translation=C+B@centre;return F
with bpy.data.libraries.load(str(ROOT/'art/hoplite/actions/dig_smooth_dump_r47/out/hoplite_tgrip_motion.blend'),link=False) as (a,b):b.objects=['Byzantine_Left_Forearm_Shield']
template=b.objects[0];template.matrix_world=Matrix(inventory['hoplite']['objects']['Byzantine_Left_Forearm_Shield']['matrix']);spine=rig.matrix_world@rig.pose.bones['spine_02'].matrix
target_frame=face_frame([list(template.matrix_world@v.co) for v in template.data.vertices],spine.translation);bpy.data.objects.remove(template,do_unlink=True)
original={o.name:o.matrix_world.copy() for o in shield_objects};pts=[list(o.matrix_world@v.co) for o in shield_objects for v in o.data.vertices]
if unit=='vanguard':
 board=shield_objects[0];paint_normal=sum((p.normal*p.area for p in board.data.polygons if p.material_index==1),Vector()).normalized();held_frame=face_frame(pts,spine.translation,board.matrix_world.to_3x3()@Vector((0,0,1)),board.matrix_world.to_3x3()@paint_normal)
else:held_frame=face_frame(pts,spine.translation)
target_frame.translation+=target_frame.to_3x3().col[1]*(.035 if unit=='vanguard' else .025);D=target_frame@held_frame.inverted();mounts={n:spine.inverted()@D@M for n,M in original.items()}
for o in shield_objects:o.animation_data_clear();o.parent=None;o.rotation_mode='QUATERNION';o.hide_render=False
# Native Sentinel keeps its bow on the back. String follows the same rigid move.
if unit=='sentinel':
 bow=bpy.data.objects['Sentinel_Bow'];string=bpy.data.objects['Sentinel_B3_String'];bow_M=bow.matrix_world.copy();F=target_frame.copy();F.translation+=target_frame.to_3x3().col[1]*.10
 F=F@Matrix.Rotation(math.pi/2,4,'Y');F.translation=target_frame.translation+target_frame.to_3x3().col[1]*.10;move=F@bow_M.inverted()
 for o in (bow,string):
  mounts[o.name]=spine.inverted()@move@o.matrix_world;o.animation_data_clear();o.parent=None;o.rotation_mode='QUATERNION';o.hide_render=False
hidden=[];removed=[]
for o in list(bpy.data.objects):
 if o.name in ('Ground','R13_Review_Ground'):
  removed.append(o.name);bpy.data.objects.remove(o,do_unlink=True)
 elif o.name.startswith(hide_prefixes):o.hide_render=True;hidden.append(o.name)
prior={}
for f in range(1,386):
 scene.frame_set(f);spine=rig.matrix_world@rig.pose.bones['spine_02'].matrix
 for n,M in mounts.items():
  o=bpy.data.objects[n];o.matrix_world=spine@M
  if n in prior and o.rotation_quaternion.dot(prior[n])<0:o.rotation_quaternion.negate()
  prior[n]=o.rotation_quaternion.copy()
  for path in ('location','rotation_quaternion','scale'):o.keyframe_insert(path,frame=f)
for n in mounts:
 for fc in bpy.data.objects[n].animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
scene.frame_set(1);scene['shared_motion']='Author-approved R47 body/dirt; receiver equipped fitting REVIEW_PENDING';scene['dig_receiving_unit']=unit;dest=H/'out'/f'{unit}_dig_trial2.blend';assert not dest.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
report.update(candidate={'path':dest.relative_to(ROOT).as_posix(),'sha256':sha(dest)},shield_parts=[o.name for o in shield_objects],spine_mounts={n:[list(r) for r in M] for n,M in mounts.items()},hidden_weapons=hidden,removed_ground=removed,equipped_author_approved=False,appearance_source='Approved Sentinel R65 / approved Vanguard R135 paint+brightness recipes; original receiving geometry retained except its approved boss recipe.',scope=report['scope']+' Receiver own shield/back kit fitted with one fixed spine-local assembly. No ground; own weapons hidden per native dig convention. Exact final saved motion and kit clearances still checked separately.')
(H/'out'/f'{unit}_transfer.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print('RECEIVER_TRIAL',unit,report['body_matrix_error_max'],report['shield_parts'],flush=True)
