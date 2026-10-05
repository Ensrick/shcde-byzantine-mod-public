"""Disposable rest-aware whole-body UAL1 Sprint transfer; no source saves."""
import bpy,json,sys,gc
from pathlib import Path
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/tools')]
import common as h,anim_cookbook as ac
m=json.loads((HERE.parent/'walk_r90/manifest.json').read_text());assert h.sha(bpy.data.filepath)==m['sha256']
rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[m['action']]);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
carry={n:dict(q=list(p.rotation_quaternion),loc=list(p.location),scale=list(p.scale)) for n,p in rig.pose.bones.items()}
# A full review-rig copy is disposable: original deformation and protected native rig remain untouched.
proxy=rig.copy();proxy.data=rig.data.copy();proxy.name='R91 disposable whole-body transfer';bpy.context.collection.objects.link(proxy);proxy.parent=None;proxy.matrix_world=Matrix.Identity(4);proxy.animation_data_clear()
for p in proxy.pose.bones:
 for c in list(p.constraints):p.constraints.remove(c)
 p.matrix_basis=Matrix.Identity(4)
known=set(bpy.data.objects);path=REPO/'art/shared_humanoid/assets/UAL1_Standard.glb';assert h.sha(path)=='69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997'
bpy.context.scene.render.fps=30;bpy.ops.import_scene.gltf(filepath=str(path));src=next(o for o in bpy.data.objects if o not in known and o.type=='ARMATURE');action=bpy.data.actions['Sprint_Loop'];ac.play(src,action)
matching=set(src.pose.bones.keys())&set(proxy.pose.bones.keys());hierarchy=[]
for n in matching:
 a=src.data.bones[n];b=proxy.data.bones[n];ap=a.parent.name if a.parent else None;bp=b.parent.name if b.parent else None
 if ap!=bp:hierarchy.append(dict(bone=n,source_parent=ap,target_parent=bp))
assert not hierarchy,hierarchy
frames=[i*20/128 for i in range(129)];transfer=ac.retarget_action(src,proxy,list(range(21)),'R91 disposable Sprint transfer');ac.play(proxy,transfer);rows=[];raw_loc={n:[] for n in matching}
for i,f in enumerate(frames):
 bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 for n in matching:raw_loc[n].append(list(src.pose.bones[n].location))
 rows.append(dict(frame=1+2*f,source_frame=f,pose={n:dict(q=list(p.rotation_quaternion),loc=list(p.location),scale=list(p.scale),matrix=[list(r) for r in p.matrix]) for n,p in proxy.pose.bones.items()}))
translation_variation={n:max(max(r[j] for r in rs)-min(r[j] for r in rs) for j in range(3)) for n,rs in raw_loc.items()}
audit=dict(source_bones=len(src.pose.bones),target_bones=len(proxy.pose.bones),matched_bones=len(matching),target_only=sorted(set(proxy.pose.bones.keys())-matching),parent_mismatches=hierarchy,animated_translations={n:v for n,v in translation_variation.items() if v>1e-5})
assert not any(v>1e-5 for n,v in translation_variation.items() if n not in ('root','pelvis'))
d=dict(source=str(path),sha256=h.sha(path),action='Sprint_Loop',source_frames=[0,20],source_fps=30,target_frames=[1,41],target_fps=60,carry_scene=m['scene'],carry_sha256=m['sha256'],carry=carry,rig_audit=audit,rows=rows)
(HERE/'donor_capture.json').write_text(json.dumps(d,indent=2)+'\n');print('## Full sprint captured',audit,flush=True)
