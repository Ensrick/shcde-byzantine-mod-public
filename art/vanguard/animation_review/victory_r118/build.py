"""Direct original-rest full-body celebration; no guarded-arm fitting shortcut."""
import bpy,hashlib,json,sys
from pathlib import Path
from mathutils import Quaternion,Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=read(HERE.parent/'walk_r90/manifest.json');donor=read(HERE/'source_capture.json')
assert sha(source['scene'])==source['sha256']
bpy.ops.wm.open_mainfile(filepath=source['scene']);rig=bpy.data.objects[source['rig']];scene=bpy.context.scene
ac.play(rig,bpy.data.actions[source['action']]);scene.frame_set(1);bpy.context.view_layer.update()
baseline={n:{'q':list(p.rotation_quaternion),'loc':list(p.location),'scale':list(p.scale)} for n,p in rig.pose.bones.items()}
assert all(p.rotation_mode=='QUATERNION' and not p.constraints for p in rig.pose.bones)
resterr=max(abs(a-b) for n,m in donor['rest'].items() for ra,rb in zip(rig.data.bones[n].matrix_local,m) for a,b in zip(ra,rb));assert resterr<3e-6,resterr
sequence=donor['native_tables'][0]+donor['native_tables'][1]+[1]
keys={};last={};rows=[];rig.animation_data.action=None
for i,phase in enumerate(sequence):
 f=1+i*3
 for n,p in rig.pose.bones.items():
  v=donor['poses'][str(phase)].get(n,baseline[n]);q=Quaternion(v['q'])
  if n in last:q.make_compatible(last[n])
  last[n]=q.copy();p.rotation_quaternion=q;p.location=v['loc'];p.scale=v['scale']
  for field,vals in [('rotation_quaternion',q),('location',p.location),('scale',p.scale)]:
   for j,val in enumerate(vals):keys.setdefault((f'pose.bones["{n}"].{field}',j),[]).extend((f,float(val)))
 bpy.context.view_layer.update()
 err=max(abs(a-b) for n,v in donor['poses'][str(phase)].items() for ra,rb in zip(rig.pose.bones[n].matrix,v['matrix']) for a,b in zip(ra,rb));assert err<4e-5,(f,phase,err)
 rows.append({'frame':f,'source_phase':phase,'body_matrix_max_error':err})
action=ac.write_keys('Vanguard_R118_Actual_Hoplite_Celebration',rig,keys);ac.play(rig,action)
for fc in ac.channelbag(action).fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
scene.frame_start=1;scene.frame_end=85;scene.render.fps=24;scene.frame_set(1);bpy.context.view_layer.update()
root=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-victory-r118');root.mkdir(parents=True,exist_ok=True)
dest=root/'vanguard_victory_r118.blend';assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m={'scene':str(dest),'sha256':sha(dest),'source_scene':source['scene'],'source_sha256':source['sha256'],'rig':rig.name,'action':action.name,
 'frames':[1,85],'source_fps':24,'preview_fps':12,'raw_render_root':str(root),'donor':donor['source'],'donor_model_sha256':donor['model_sha256'],
 'source_capture_sha256':sha(HERE/'source_capture.json'),'finger_pose':{n:baseline[n] for n in donor['finger_bones']},'body_key_rows':rows,
 'rest_error':resterr,'sequence':sequence,'status':'PROPOSED; complete equipped saved/visual checks pending','author_review':'pending',
 'scope':'Full B3 celebration body poses exact at original 125ms entries; linear quaternion interpolation between entries is a proposed smoothing, and final125ms returns to source phase1. Original Vanguard fists, mounts, mesh/materials and guarded rig preserved. Display rig66; native70 migration, transition to relaxed idle and game cadence remain pending.',
 'installed_in_game':False,'native_export_migration_done':False}
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n',encoding='utf-8')
assert sha(source['scene'])==source['sha256'];print('R118 saved; full body keys exact;',m['sha256'],flush=True)
