"""Only replace mace world track in a new copy of the exact approved fall."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
import bpy,numpy as np,importlib.util
from mathutils import Matrix
spec=importlib.util.spec_from_file_location('preserve',R/'art/cataphract/candidates/rear_trim_r7/common.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
assert sha(SOURCE)==CASE['source_sha256']
sim=json.loads((H/'simulation.json').read_text(encoding='utf-8'));assert sha(W/'native_drop.npz')==sim['cache_sha256']
raw=np.load(W/'native_drop.npz')['world'];attached=np.load(W/'attached_mace.npz')['world']
# A hold is allowed only after the original dynamics actually settle, verified
# against at least one further second of raw native simulation.
fit=json.loads((H/'contact_fit.json').read_text(encoding='utf-8'));assert sha(W/'fitted_drop.npz')==fit['fitted_cache_sha256']
used=np.load(W/'fitted_drop.npz')['world'][:193].copy();hold=next((f for f in range(153,194) if np.max(np.abs(raw[f-1:f+80]-raw[f-1]))<2e-5),None)
assert hold is not None,'Do not freeze a still-moving drop within approved193-frame action'
drift=float(np.max(np.abs(raw[hold-1:hold+80]-raw[hold-1])));used[hold-1:]=raw[hold-1]
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));frame(1)
meshes={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'}
materials={m.name:c.material_hash(m) for m in bpy.data.materials}
for m in bpy.data.materials:m.use_fake_user=True
for image in bpy.data.images:image.use_fake_user=True
mace=bpy.data.objects['Cataphract_Mace'];assert mace.parent.name=='Cataphract_Right_Palm_Socket_R1'
held=[]
for i in range(27):
 frame(1+i/2);held.append((1+i/2,np.array(mace.matrix_world)))
mace.parent=None;mace.matrix_parent_inverse=Matrix.Identity(4);mace.animation_data_clear();mace.rotation_mode='QUATERNION';assert not mace.constraints
prev=None
for f,m in held+[(f,used[f-1]) for f in range(15,194)]:
 loc,q,scale=Matrix(m).decompose()
 if prev:q.make_compatible(prev)
 mace.location=loc;mace.rotation_quaternion=q;mace.scale=scale;prev=q.copy()
 for prop in ['location','rotation_quaternion','scale']:mace.keyframe_insert(prop,frame=f)
for fc in mace.animation_data.action.fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
mace.animation_data.action.name='R76 Original Mace Attached Through14 Then Centered Native Drop'
mace.hide_render=False;mace.hide_set(False);bpy.data.objects['Cataphract_Lance'].hide_render=True;bpy.data.objects['Cataphract_Lance'].hide_set(True)
select('almond_kite/chevrons_white');frame(1)
bpy.ops.wm.save_as_mainfile(filepath=str(DEST),compress=True)
(H/'scene_receipt.json').write_text(json.dumps({'scene':str(DEST.relative_to(R)).replace('\\','/'),'scene_sha256':sha(DEST),'source_sha256':CASE['source_sha256'],'original_meshes':meshes,'original_materials':materials,'physics_sha256':sim['cache_sha256'],'frames':[1,193],'fps':40,'release_frame':15,'attached_through':14,'hold_from':hold,'raw_native_settled_plus80_frames_max_matrix_drift':drift,'contact_fit':fit,'variants':SRC['variants'],'round_ground_contact':SRC['round_ground_contact']['object'],'allowed_changes':CASE['allowed_changes'],'status':'PROPOSED, reopened preservation/contact/render review pending; no export/install'},indent=2)+'\n',encoding='utf-8')
print('## separate mace death candidate saved',sha(DEST),flush=True)
