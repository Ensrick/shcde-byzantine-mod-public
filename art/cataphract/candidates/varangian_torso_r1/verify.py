"""Reopen the saved proof; verify source preservation and actual baked geometry."""
import sys,json,hashlib
from pathlib import Path
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from fit import OUT,R
sys.path.insert(0,str(R/'art/tools'))
import anim_cookbook as ac
native=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1'];torso=bpy.data.objects['Cataphract_Varangian_Torso_R1']
report=json.loads((OUT/'preservation.json').read_text())
matches={}
for name,sha in report['protected_geometry'].items():
 ob=bpy.data.objects[name];matches[name]=hashlib.sha256(np.array([list(v.co) for v in ob.data.vertices],dtype=np.float64).tobytes()).hexdigest()==sha
assert all(matches.values()),matches
with np.load(OUT/'_work/native_cloak_idle_raw.npz') as data:raw=data['raw'].copy();physics=json.loads(str(data['report']))
actual=np.array([list(v.co) for v in native.data.vertices]);assert np.array_equal(actual,raw[0].astype(np.float32))
with np.load(OUT/'_work/protected_poses.npz') as data:poses=data['poses']
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];basis=np.array([list(map(list,b.matrix_basis)) for b in rig.pose.bones])
assert np.array_equal(basis,poses[0])
cloth=native.modifiers.get('Native_Blender_Cloth_no_wind');assert cloth and cloth.type=='CLOTH'
assert not cloth.show_viewport and not cloth.show_render
assert cloth.settings.effector_weights.wind==0 and cloth.settings.effector_weights.turbulence==0
assert native.data.shape_keys is None
assert sum(torso.data.materials[f.material_index].get('team_colour',False) for f in torso.data.polygons)==960
proxy_motion={};old_frame=bpy.context.scene.frame_current
for ob in bpy.context.scene.objects:
 if not ob.name.startswith('Native_cloak_collider_'):continue
 bpy.context.scene.frame_set(1);bpy.context.view_layer.update();a,_=ac.world_mesh(ob)
 bpy.context.scene.frame_set(4);bpy.context.view_layer.update();b,_=ac.world_mesh(ob)
 travel=float(np.linalg.norm(b-a,axis=1).max()*1000)
 assert travel>.001,('Collision proxy failed to move with the source',ob.name,travel)
 assert not ob.data.shape_keys.animation_data.drivers
 proxy_motion[ob.name]=travel
bpy.context.scene.frame_set(old_frame)
check={'proof_sha256':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),'source_geometry_matches':matches,
 'pose_basis_drift':0,'raw_native_phase_one_matches':True,'native_cloth_configuration_retained':True,
 'wind':0,'turbulence':0,'frozen_native_cloth_disabled':True,'team_faces':960,
 'native_fcurve_proxy_motion_phase_one_to_two_mm':proxy_motion,
 'coverage':'Fresh reopen at phase one; 12 pose geometry contacts are in attachment_checks.json','author_review':'pending','installed':False}
(OUT/'saved_proof_checks.json').write_text(json.dumps(check,indent=2));print('## reopened proof checks',check,flush=True)
