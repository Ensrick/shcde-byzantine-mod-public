"""Attentive empty-ammo sword kit from approved whole-body idle/carry sources."""
import bpy,json,sys,hashlib,gc
from pathlib import Path
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
carry=read(AR/'walk_r90/manifest.json');idle=read(AR/'javelin_attentive_r108/manifest.json')
assert sha(carry['scene'])==carry['sha256'] and sha(idle['scene'])==idle['sha256']
bpy.ops.wm.open_mainfile(filepath=carry['scene']);rig=bpy.data.objects[carry['rig']];ac.play(rig,bpy.data.actions[carry['action']]);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
names=['clavicle_r','upperarm_r','lowerarm_r','hand_r','VANGUARD_R55_ARM_R_Twist']
poses={n:rig.pose.bones[n].matrix_basis.copy() for n in names};fingers={n:list(p.rotation_quaternion) for n,p in rig.pose.bones.items() if any(s in n.lower() for s in ('thumb','index','middle','ring','pinky'))}
assert len(fingers)==40
sword=bpy.data.objects['Vanguard_Sword'];sword_mount={'parent_bone':sword.parent_bone,'basis':[list(r) for r in sword.matrix_basis],'parent_inverse':[list(r) for r in sword.matrix_parent_inverse]}
visibility={o.name:o.hide_render for o in bpy.data.objects if o.type=='MESH'}
bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();bpy.ops.wm.open_mainfile(filepath=idle['scene']);rig=bpy.data.objects[idle['rig']];scene=bpy.context.scene;ac.play(rig,bpy.data.actions[idle['action']]);scene.frame_set(1);bpy.context.view_layer.update()
for n,q in fingers.items():assert max(abs(a-b) for a,b in zip(rig.pose.bones[n].rotation_quaternion,q))<1e-6,('Original finger mismatch',n)
action=bpy.data.actions[idle['action']].copy();action.name='Vanguard_R121_Sword_Shield_Attentive_Idle';action.use_fake_user=True;ac.play(rig,action);bag=ac.channelbag(action)
allowed={f'pose.bones["{n}"].{field}' for n in names for field in ('location','rotation_quaternion','scale')}
for c in list(bag.fcurves):
 if c.data_path in allowed:bag.fcurves.remove(c)
for n,pose in poses.items():
 p=rig.pose.bones[n];assert p.rotation_mode=='QUATERNION';p.matrix_basis=pose
 for f in (1,157):
  for field in ('location','rotation_quaternion','scale'):p.keyframe_insert(field,frame=f)
changes=[]
# Show exactly the existing approved sword kit; extra javelin-only meshes absent
# from R90 are hidden. No material/mesh or unrelated object changes.
for o in scene.objects:
 if o.type!='MESH' or o.name=='Ground':continue
 desired=visibility.get(o.name,True)
 if o.hide_render!=desired:changes.append({'object':o.name,'before':o.hide_render,'after':desired});o.hide_render=desired
sword=bpy.data.objects['Vanguard_Sword'];sword.animation_data_clear();assert not sword.constraints
sword.parent=rig;sword.parent_type='BONE';sword.parent_bone=sword_mount['parent_bone'];sword.matrix_parent_inverse=Matrix(sword_mount['parent_inverse']);sword.matrix_basis=Matrix(sword_mount['basis']);sword.hide_set(False)
scene.frame_start=1;scene.frame_end=157;scene.render.fps=24;scene.frame_set(1);bpy.context.view_layer.update()
root=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-sword-attentive-r121');root.mkdir(parents=True,exist_ok=True)
dest=root/'vanguard_sword_attentive_r121.blend';assert not dest.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m={'scene':str(dest),'sha256':sha(dest),'rig':rig.name,'action':action.name,'frames':[1,157],'source_fps':24,'preview_fps':12,'raw_render_root':str(root),'source_scene':idle['scene'],'source_sha256':idle['sha256'],'source_action':idle['action'],'carry_source':carry['scene'],'carry_source_sha256':carry['sha256'],'carry_action':carry['action'],'carry_frame':1,'allowed_pose_bones':names,'allowed_changed_paths':sorted(allowed),'carry_local_bases':{n:[list(r) for r in v] for n,v in poses.items()},'fingers':fingers,'sword_mount':sword_mount,'visibility_changes':changes,'status':'PROPOSED complete sword/shield attentive idle; preservation/contact/visual checks pending','author_review':'pending','installed_in_game':False,'native_export_migration_done':False,'scope':'R108 slow complete full-body idle and shield arm preserved. R90 frame1 approved full right carry chain and sword mount; sword-kit visibility replaces javelins. No original fingers, anatomy, mesh/weights, materials, cloth or left-arm changes. Current no-javelin selected/attentive role; not combat guard.'}
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n',encoding='utf-8');print('R121 saved',m['sha256'],changes,flush=True)
