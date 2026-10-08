"""Bake the sword from the same finite-mass Bullet solve as the body."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Matrix
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r3';sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((OUT/'manifest.json').read_text());d=json.loads((OUT/'body_physics.json').read_text());assert d['coupled_sword']['release_frame']==2
body=OUT/'Varangian_Sword_Disease_R3_body.blend';assert sha(body)==json.loads((OUT/'body_source_receipt.json').read_text())['sha256']
bpy.ops.wm.open_mainfile(filepath=str(body),load_ui=False);sc=bpy.context.scene;weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];turn=bpy.data.objects['Shared_Humanoid_Height']
sc.frame_set(0);bpy.context.view_layer.update();original={'parent':weapon.parent.name,'parent_type':weapon.parent_type,'parent_bone':weapon.parent_bone,'matrix_parent_inverse':[list(v) for v in weapon.matrix_parent_inverse],'matrix_basis':[list(v) for v in weapon.matrix_basis]}
shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];shield_original={'parent':shield.parent.name,'parent_type':shield.parent_type,'parent_bone':shield.parent_bone,'matrix_parent_inverse':[list(v) for v in shield.matrix_parent_inverse],'matrix_basis':[list(v) for v in shield.matrix_basis]}
held=[]
for i in range(5):
    t=i/4;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();held.append({'frame':t,'matrix':[list(v) for v in weapon.matrix_world]})
rows=[{'frame':f,'matrix':d['rows'][min(f,132)]['matrices']['sword']} for f in range(163)]
weapon.parent=turn;weapon.parent_type='OBJECT';weapon.parent_bone='';weapon.matrix_parent_inverse=Matrix.Identity(4);weapon.rotation_mode='QUATERNION';keys={};prev=None
for row in held+[x for x in rows if x['frame']>=2]:
    m=turn.matrix_world.inverted()@Matrix(row['matrix']);l,q,s=m.decompose();q.make_compatible(prev or q);prev=q.copy()
    for path,vals in [('location',l),('rotation_quaternion',q),('scale',s)]:
        for i,v in enumerate(vals):keys.setdefault((path,i),[]).extend([float(row['frame']),float(v)])
ac.write_keys('Varangian Sword Disease R3 coupled physical sword',weapon,keys)
from mathutils import Vector
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];anchor=d['shield_strap'];shield.animation_data_clear();shield.parent=turn;shield.parent_type='OBJECT';shield.parent_bone='';shield.matrix_parent_inverse=Matrix.Identity(4);shield.rotation_mode='QUATERNION';shieldkeys={};prev=None;fitting=[]
for i in range(325):
    t=i/2;f=min(t,132);a=Matrix(d['rows'][int(f)]['matrices']['shield']);b=Matrix(d['rows'][min(132,int(f)+1)]['matrices']['shield']);la,qa,sa=a.decompose();lb,qb,sb=b.decompose();mat=Matrix.LocRotScale(la.lerp(lb,f%1),qa.slerp(qb,f%1),sa.lerp(sb,f%1))
    sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();actual_arm=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix
    aa=Matrix(d['rows'][int(f)]['matrices']['lowerarm_l']);ab=Matrix(d['rows'][min(132,int(f)+1)]['matrices']['lowerarm_l']);ra=aa.to_quaternion().slerp(ab.to_quaternion(),f%1)
    frame_fit=actual_arm.to_quaternion()@ra.inverted();rawq=mat.to_quaternion();loc,_,scale=mat.decompose();mat=Matrix.LocRotScale(loc,frame_fit@rawq,scale)
    target=actual_arm@Vector(anchor['forearm_anchor_local']);correction=target-mat@Vector(anchor['shield_anchor_local']);mat.translation+=correction
    if t<=1:mat=actual_arm@Matrix(json.loads((ROOT/'art/varangian/review/sword_body_drive_r7/manifest.json').read_text())['mounts'][shield.name])
    local=turn.matrix_world.inverted()@mat;l,q,s=local.decompose();q.make_compatible(prev or q);prev=q.copy()
    for path,vals in [('location',l),('rotation_quaternion',q),('scale',s)]:
        for j,v in enumerate(vals):shieldkeys.setdefault((path,j),[]).extend([float(t),float(v)])
    fitting.append({'frame':t,'native_length_anchor_fit_m':correction.length,'native_forearm_frame_fit_angle_deg':__import__('math').degrees(frame_fit.angle)})
ac.write_keys('Varangian Sword Disease R3 passive strapped shield',shield,shieldkeys)
(OUT/'shield_anchor_fit.json').write_text(json.dumps(fitting,indent=2))
for o in sc.objects:
    if o.type=='MESH' and o.name.startswith('Horizontal Drive R7 cloak | '):o.hide_viewport=False
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;out=OUT/'Varangian_Sword_Disease_R3_released.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=False)
record={'release_frame':2,'engine':'Blender4.4 Bullet, coupled finite-mass body/sword world','authoring_file':'Body_Bullet_Authoring.blend','authoring_sha256':d['authoring_sha256'],'body_input_sha256':sha(body),'rows':rows,'coupled_sword':d['coupled_sword'],'collision_surrogates':d['coverage'],'limits':d['limits']}
(OUT/'sword_physics.json').write_text(json.dumps(record,indent=2))
r.update(candidate=out.name,candidate_sha256=sha(out),body_candidate=out.name,body_candidate_sha256=sha(out),original_equipment_states={weapon.name:original,shield.name:shield_original},sword_release_frame=2,sword_physics_sha256=sha(OUT/'sword_physics.json'),shield_strap=anchor,shield_motion='Same finite-mass native Bullet solve, shared forearm anchor with45deg bounded passive pivot; explicit native forearm-frame and anchor fit.')
(OUT/'manifest.json').write_text(json.dumps(r,indent=2));print('COUPLED_SWORD_READY',r['candidate_sha256'],flush=True)
