"""Bake the sword from the same finite-mass Bullet solve as the body."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Matrix
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r4';sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'));d=json.loads((OUT/'body_physics.json').read_text(encoding='utf-8'));assert d['coupled_sword']['release_frame']==2
body=OUT/'Varangian_Sword_Disease_R4_body.blend';assert sha(body)==json.loads((OUT/'body_source_receipt.json').read_text(encoding='utf-8'))['sha256']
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
ac.write_keys('Varangian Sword Disease R4 coupled physical sword',weapon,keys)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];anchor=dict(d['shield_strap'],angular_limit_deg=75,pivot_contract='Explicit bounded75deg local leather-play artist approximation; no native shield solver. Original R3 nominal45deg mechanical strap is superseded.')
from mathutils import Vector
anchor['forearm_anchor_settle_local']=list(Vector(anchor['forearm_anchor_local'])+Vector((0,.35*rig.pose.bones['lowerarm_l'].length,0)))
anchor['slide_contract']='Loosened strap slides .35 forearm length toward wrist, smooth2..20, maximum9cm; artist approximation, no calibrated strap material.'
sys.path.insert(0,str(Path(__file__).parent));import passive_shield
passive_shield.fit(sc,rig,shield,turn,anchor,ac,OUT)
if "test" in sys.argv:print("ARM_SHIELD_PROBE_PASS",flush=True);sys.exit(0)
for o in sc.objects:
    if o.type=='MESH' and o.name.startswith('Horizontal Drive R7 cloak | '):o.hide_viewport=False
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;out=OUT/'Varangian_Sword_Disease_R4_released.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=False)
record={'release_frame':2,'engine':'Blender4.4 Bullet, coupled finite-mass body/sword world','authoring_file':'Body_Bullet_Authoring.blend','authoring_sha256':d['authoring_sha256'],'body_input_sha256':sha(body),'rows':rows,'coupled_sword':d['coupled_sword'],'collision_surrogates':d['coverage'],'limits':d['limits']}
(OUT/'sword_physics.json').write_text(json.dumps(record,indent=2))
r.update(candidate=out.name,candidate_sha256=sha(out),body_candidate=out.name,body_candidate_sha256=sha(out),original_equipment_states={weapon.name:original,shield.name:shield_original},sword_release_frame=2,sword_physics_sha256=sha(OUT/'sword_physics.json'),shield_strap=anchor,shield_motion='One-way follower: shared forearm anchor and bounded75deg local strap play, gravity-oriented geometric fit. No shield proxy or constraint can feed forces into body. Estimated shield load distributed to left arm; approximate inertia.')
(OUT/'manifest.json').write_text(json.dumps(r,indent=2));print('COUPLED_SWORD_READY',r['candidate_sha256'],flush=True)
