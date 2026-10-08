"""Transfer the existing exact fitted prop mounts to the new body action."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Matrix
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r4';sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
r=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'));r7=json.loads((ROOT/'art/varangian/review/sword_body_drive_r7/manifest.json').read_text(encoding='utf-8'));p=OUT/r['candidate'];p=p if p.exists() else OUT/'Failed_Untransferred_Prop_Actions.blend';assert hashlib.sha256(p.read_bytes()).hexdigest()==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
props={n:('hand_r' if n.endswith('Weapon') else ('lowerarm_l' if n.endswith('Shield') else 'spine_03')) for n in r7['mounts']};keys={n:{} for n in props};prev={}
for n in props:bpy.data.objects[n].animation_data_clear()
for i in range(325):
    t=i/2;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
    for n,bone in props.items():
        o=bpy.data.objects[n];o.matrix_world=rig.matrix_world@rig.pose.bones[bone].matrix@Matrix(r7['mounts'][n]);o.rotation_mode='QUATERNION';q=o.rotation_quaternion.copy();q.make_compatible(prev.get(n,q));prev[n]=q.copy()
        for path,val in [('location',o.location),('rotation_quaternion',q),('scale',o.scale)]:
            for j,v in enumerate(val):keys[n].setdefault((path,j),[]).extend([t,float(v)])
for n in props:ac.write_keys('Varangian Sword Disease R4 fitted '+n,bpy.data.objects[n],keys[n])
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;out=OUT/'Varangian_Sword_Disease_R4_body.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=False)
r.update(candidate=out.name,candidate_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),body_candidate=out.name,body_candidate_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),mounts=r7['mounts']);(OUT/'manifest.json').write_text(json.dumps(r,indent=2));print('NATIVE_PROP_FIT_READY',r['candidate_sha256'],flush=True)
(OUT/'body_source_receipt.json').write_text(json.dumps({'file':out.name,'sha256':r['candidate_sha256']},indent=2))
