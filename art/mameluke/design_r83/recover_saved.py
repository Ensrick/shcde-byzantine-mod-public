"""Fresh independent saved-file verification after stale-RNA reporter failure.

Does not rebuild or resave the action. Freeze the original reporter/log first.
"""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent
text=(H/'build.py').read_text()
prefix=text[:text.index('r.animation_data.action=None;w.animation_data.action=None;l.hide_render=True')]
exec(compile(prefix,str(H/'build.py'),'exec'),globals())
out=O/'Mameluke_R83_Slow_Walk_Saber_Review.blend';assert out.is_file();digest=sha(out)
bpy.ops.wm.open_mainfile(filepath=str(out));s=bpy.context.scene;r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];h=bpy.data.objects['AnimalArmature'];w=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10'];l=bpy.data.objects['Mameluke_Arabic_Lance_R42']
saved=[]
for z in source:
 setframe(s,z['frame']);now=capture(s,r,h)
 expected={n:(z['bases'][n]@lb['bases'][n].inverted()@m) if n in a.CHAIN else m for n,m in sb['bases'].items()}
 row=dict(frame=z['frame'],bases=max(err(r.pose.bones[n].matrix_basis,m) for n,m in expected.items()),rig_world=err(r.matrix_world,z['world']),horse_world=err(now['horse_world'],z['horse_world']),horse_bases=max(err(now['horse_bases'][n],m) for n,m in z['horse_bases'].items()),garments=max(err(now['garments'][n],z['garments'][n]) for n in z['garments']),palm=err((r.matrix_world@r.pose.bones['hand_r'].matrix).inverted()@w.matrix_world,sb['palm']))
 row['equipped']=equipped(s,r,h,w,l,guard,expected,z['frame']);row['failed']=bool(row['equipped']['failed'] or max(v for k,v in row.items() if k not in ['frame','equipped','failed'])>2e-5);saved.append(row)
 if row['failed']:(H/'failed_saved_recovery.json').write_text(json.dumps(saved,indent=2));raise AssertionError(row)
 if z['frame']%4==1:print('## independent saved saber verification',z['frame'],flush=True)
assert a.baseline.signature(r)==anatomy
for n,d in meshhash.items():assert old.c.mesh_hash(bpy.data.objects[n])==d,('mesh',n)
for n,d in mathash.items():assert old.c.material_hash(bpy.data.materials[n])==d,('material',n)
for n,d in actions.items():assert action_hash(bpy.data.actions[n])==d,('original action',n)
changed=[]
for n,state in states.items():
 ob=bpy.data.objects[n];now=dict(parent=ob.parent.name if ob.parent else None,bone=ob.parent_bone,hide=ob.hide_render,modifiers=[(m.name,m.type,m.show_viewport,m.show_render) for m in ob.modifiers])
 if now!=state:
  assert n in [w.name,l.name],('unrelated appearance changed',n);changed.append(dict(object=n,before=state,after=now))
assert sha(out)==digest and sha(I['source_scene'])==I['source_sha256'] and sha(I['saber_pose'])==I['saber_pose_sha256']
(H/'scene_receipt.json').write_text(json.dumps(dict(scene=str(out),scene_sha256=digest,source_sha256=I['source_sha256'],saber_pose_sha256=I['saber_pose_sha256'],frames=[1,33],fps=40,period_seconds=.8,new_display_objects=I['new_display_objects'],protected_meshes=meshhash,protected_materials=mathash,protected_actions_sha256=actions,protected_fingers=len(finger),posture_differences_vs_lance=posture_differences,allowed_loadout_changes=changed,reopened_checks=saved,procedural_capture='65 equipped phases passed assertions in original build log; receipt reporter failed on stale RNA after save. No numeric capture report survives. This fresh run independently compares all65 saved poses against original source and exact adaptation formula; no candidate resave.',scope='Complete original registered Horse_Walk and approved R82 fitted walking cloth exactly preserved at65 whole/half poses. Approved R74 saber full seated limb/fist basis plus existing bounded R82 trunk counter-pitch. Fixed intact original saber palm mount. No new cloth simulation or arm/wrist/finger fitting.',author_review='pending',installed=False),indent=2))
print('## independent saved source/pose/palm/garment verification passed',digest,flush=True)
