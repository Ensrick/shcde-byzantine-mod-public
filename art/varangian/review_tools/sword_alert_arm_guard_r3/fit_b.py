"""Fit the22 contact vertices' right-shoulder patch; keep collar/back seam fixed."""
import bpy,json,sys,hashlib,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_arm_guard_r3';sys.path.insert(0,str(H));import arm_controls as arm;import geometry
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();a=json.loads((O/'build_receipt_a.json').read_text());S=O/a['candidate'];expected=sha(S);assert expected==a['candidate_sha256'];C=O/'candidate_b.blend';assert not C.exists();bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];wrap=bpy.data.objects['Walk R2 cloak | Shoulder wrap'];old=wrap.data.shape_keys.key_blocks['Relaxed idle fitted rest cloak'];basis=wrap.data.shape_keys.key_blocks[0];key=wrap.shape_key_add(name='R3 right shoulder clearance');key.value=1.;world=wrap.matrix_world.copy();inverse=world.inverted().to_3x3();weights={}
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
for i,p in enumerate(old.data):
 v=world@p.co
 # Unit right negativeX; bounded front/top shoulder patch. Collar/left/back join fixed.
 weight=(1-smooth(-.17,-.115,v.x))*smooth(-.34,-.29,v.x)*smooth(1.24,1.29,v.z)*(1-smooth(1.37,1.40,v.z))*smooth(-.15,-.09,v.y)*(1-smooth(.045,.10,v.y))
 if weight>1e-6:weights[i]=weight
assert 15<len(weights)<400,len(weights)
base=[p.co.copy() for p in basis.data];attempts=[];selected=None
def crossings():
 cv,ct,cw=geometry.surface(wrap.name);av,at,aw=geometry.surface('Varangian_Armour_Torso');return len(BVHTree.FromPolygons(cv,ct,all_triangles=True).overlap(BVHTree.FromPolygons(av,at,all_triangles=True)))
for amplitude in [.004,.008,.012,.016,.020,.024]:
 for i,p in enumerate(key.data):p.co=base[i]+inverse@Vector((0,0,amplitude*weights.get(i,0)))
 wrap.data.update();counts={}
 for f in [0,.5,22,45,68,89]:
  sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();counts[str(f)]=crossings()
 attempts.append({'amplitude_m':amplitude,'counts':counts});print('SHOULDER_PATCH_TRIAL',amplitude,counts,flush=True)
 if max(counts.values())==0:selected=amplitude;break
assert selected is not None,'No bounded shoulder patch; preserve trials before alternate fitting'
sc.frame_set(0);bpy.context.view_layer.update();arm.validate(rig,a['profile'],geometry.elbow_report(rig));delta={str(i):list(key.data[i].co-base[i]) for i in weights};bounds=[[min((world@old.data[i].co)[k] for i in weights),max((world@old.data[i].co)[k] for i in weights)] for k in range(3)]
fit={'state':'BOUNDED_SHOULDER_PATCH_FULL_CHECK_PENDING','source_sha256':expected,'mesh':wrap.name,'new_shape_key':key.name,'vertex_count':len(weights),'selected_world_bounds':bounds,'maximum_world_displacement_m':selected,'weights':{str(k):v for k,v in weights.items()},'local_delta':delta,'trials':attempts,'anchors':'Collar X>-.115, left side and back Y>=.10 fixed; original wrap/back seam meshes/materials/UV/skin/shape keys unchanged.','limits':'Static shape clearance fit, inherited kinematic cloth; complete saved native contacts and fitted appearance still required.'};(O/'fitting_b.json').write_text(json.dumps(fit,indent=2)+'\n');b={**a,'candidate':C.name,'intermediate_guard_source':S.relative_to(R).as_posix(),'intermediate_guard_sha256':expected,'fitting_key':key.name,'fitting_report':'fitting_b.json','state':'PROPOSED_GUARDED_SHOULDER_FIT_CHECK_PENDING'};bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(C),compress=False);b['candidate_sha256']=sha(C);(O/'build_receipt_b.json').write_text(json.dumps(b,indent=2)+'\n');assert sha(S)==expected;print('GUARDED_B_SAVED',b['candidate_sha256'],flush=True)
