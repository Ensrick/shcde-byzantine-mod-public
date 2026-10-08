"""Preserve the rejected R3 and initialize a separately owned R4."""
import hashlib,json
from pathlib import Path
R=Path(__file__).absolute().parents[4];H=Path(__file__).parent;O=R/'art/varangian/review/sword_disease_r4'
old=R/'art/varangian/review/sword_disease_r3';src=R/'art/varangian/review_tools/sword_disease_r3'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inventory={str(p.relative_to(R)):sha(p) for base in (old,src) for p in base.iterdir() if p.is_file() and p.suffix in ('.blend','.mp4','.json','.log','.py','.md')}
case={'state':'IN_PROGRESS','date':'2026-10-08','rejected_baseline_commit':'92b5b6e30d','rejected_baseline_sha256':'515067a736463926b46cffb0b0fff8191759a4887f13cb30ac6d959e6c04860d','author_report':'The shield flung the body around; realistic weights and a semi-realistic controlled fall requested.','diagnosis':'R3 already had 80kg body and 5kg shield. Head rises from .3966m at30 to .7065m at110; visible shield-supported body rocking is rejected regardless of contact/statistical passes.','allowed_changes':'Fresh disease death only, native original65-bone lengths and40 finger poses, equipment follow and cloth. Body-first solve, no shield solver feedback; guided/damped approximation allowed. Preserve other approved actions and appearance.','reference':'UAL1 original human Death01, CC0, SHA69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997; backward fall benchmark, not a mechanically equipped actor.','limits':'Source preview only. No game, desktop, installation, sprite export or author approval.'}
(H/'rejected_r3_inventory.json').write_text(json.dumps(inventory,indent=2),encoding='utf-8')
(H/'case.json').write_text(json.dumps(case,indent=2),encoding='utf-8')
for n in ('physics_body.py','build.py','bake_only.py','fit_props.py','coupled_sword.py','check.py','cloth.py','arms_floor.py','asset_checks.py','fit_camera.py','render.py','package.py','encode_video.py','check_video.py','run_worker.py','preserve_trial.py'):
    s=(src/n).read_text(encoding='utf-8').replace('sword_disease_r3','sword_disease_r4').replace('Disease_R3','Disease_R4').replace('Disease R3','Disease R4').replace('disease_r3.mp4','disease_r4.mp4').replace('_r3.mp4','_r4.mp4')
    (H/n).write_text(s,encoding='utf-8')
p=H/'physics_body.py';s=p.read_text(encoding='utf-8')
s=s.replace("for n,m in gear.items():r,b=spec[n];spec[n]=(r,b+m)","carried={'upperarm_l':1.5,'lowerarm_l':3.5}\nfor n,m in {n:gear.get(n,0)+carried.get(n,0) for n in set(gear)|set(carried)}.items():r,b=spec[n];spec[n]=(r,b+m)")
s=s.replace("'shield_kg':5,", "'shield_kg':5,'shield_load_distribution_kg':carried,'shield_feedback':'None: equivalent carried load in arm proxies; no shield rigid body or constraint in body world',")
s=s.replace('r.linear_damping=.12;r.angular_damping=.45','r.linear_damping=.25;r.angular_damping=.8')
s=s.replace('Linear/angular damping .12/.45','Linear/angular damping .25/.8')
a=s.index("shield=bpy.data.objects['Varangian_Core_sword_shield_Shield']")
b=s.index('# Simulate the released weapon',a)
s=s[:a]+"shield=bpy.data.objects['Varangian_Core_sword_shield_Shield']\nstrap_anchor=rig.matrix_world@rig.pose.bones['lowerarm_l'].head.lerp(rig.pose.bones['lowerarm_l'].tail,.55)\nstrap={'angular_limit_deg':45,'forearm_anchor_local':list((rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix).inverted()@strap_anchor),'shield_anchor_local':list(shield.matrix_world.inverted()@strap_anchor),'joint_frame_world_quaternion':list(shield.matrix_world.to_quaternion()),'original_forearm_matrix':[list(v) for v in rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix],'original_shield_matrix':[list(v) for v in shield.matrix_world],'method':'Passive follower only, shared forearm anchor, no shield proxy/contact/constraint in body solve. Equivalent estimated5kg carried load distributed1.5kg upperarm3.5kg forearm; approximate inertia.'}\n"+s[b:]
s=s.replace('finite-mass body, strapped shield and ground','finite-mass body and ground; shield represented by distributed carried arm load without shield collision feedback')
p.write_text(s,encoding='utf-8')
# Read JSON explicitly: Windows legacy encodings must not corrupt prose receipts.
for p in H.glob('*.py'):
    s=p.read_text(encoding='utf-8').replace('.read_text(encoding='utf-8')',".read_text(encoding='utf-8')")
    p.write_text(s,encoding='utf-8')
(H/'README.md').write_text('# Varangian sword disease R4\n\nR3 was rejected by the author: the shield levered the body into an implausible secondary rocking/roll. Preserved original bytes and receipts are inventoried in rejected_r3_inventory.json.\n\nR4 is in progress. Body and sword are solved first with declared human segment masses and estimated equipment loads. The shield is a passive follower with no solver feedback into the body. This is an artist approximation, not an engineering simulation. Approval and game integration remain pending.\n',encoding='utf-8')
print('R4 initialized',len(inventory),'preserved R3 hashes')
