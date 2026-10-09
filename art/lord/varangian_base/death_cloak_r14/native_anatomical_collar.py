"""Support the real neck opening on its audited anatomical neck trajectory."""
from pathlib import Path
import json,hashlib
lord_collar_builder=Path(__file__).with_name('native_thin_guard.py')
assert hashlib.sha256(lord_collar_builder.read_bytes()).hexdigest()=='3df45d1d2c723d2fa6b48a7a8b2e372370d3a594b57f51c6f9cd875d733528ce'
lord_collar_receipt=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14/unified_guard_v1/anatomical_collar_preflight_v2.json')
assert hashlib.sha256(lord_collar_receipt.read_bytes()).hexdigest()=='a9475f115c1b8fe68a3302d72bf14f0facc0e27f0e26a8355c105066adf8eafa'
lord_collar=json.loads(lord_collar_receipt.read_text());assert lord_collar['samples']==649
COLLAR_SAFE=lord_collar['safe_indices']['neck_01'];assert len(COLLAR_SAFE)==77
assert all(lord_collar['bone_scores']['neck_01'][str(i)]['distance']>=.005 and lord_collar['bone_scores']['neck_01'][str(i)]['floor_z']>=.005 for i in COLLAR_SAFE)
ANATOMICAL_EDITS=[
 ('references={o.name:[] for o in protected};chest=[]','references={o.name:[] for o in protected};chest=[];neck_matrices=[]'),
 ("chest.append((rig.matrix_world@rig.pose.bones['spine_03'].matrix).copy())","chest.append((rig.matrix_world@rig.pose.bones['spine_03'].matrix).copy());neck_matrices.append((rig.matrix_world@rig.pose.bones['neck_01'].matrix).copy())"),
 ('pins=sorted(list(range(1491,1491+33))+FRONT_PINS);assert len(pins)==33+len(FRONT_PINS)',
  'pins=sorted(list(range(1491,1491+33))+FRONT_PINS);assert len(pins)==33+len(FRONT_PINS)\nassert all(np.linalg.norm(v[i]-np.array(lord_collar["source_positions"][str(i)]))<1e-6 for i in COLLAR_SAFE)\npins=sorted(set(pins)|set(COLLAR_SAFE));assert len(pins)==116'),
 ('local={i:chest[0].inverted()@Vector(v[i]) for i in pins}','local={i:(neck_matrices[0] if i in COLLAR_SAFE else chest[0]).inverted()@Vector(v[i]) for i in pins}'),
 ('for i,p in local.items():key.data[i].co=T@p','for i,p in local.items():key.data[i].co=(neck_matrices[max(f-lo,0)] if i in COLLAR_SAFE else T)@p')]
lord_collar_code=lord_collar_builder.read_text()
lord_collar_marker='lord_injection=f"for old,new in'
assert lord_collar_code.count(lord_collar_marker)==1
lord_collar_code=lord_collar_code.replace(lord_collar_marker,'lord_edits.extend(ANATOMICAL_EDITS)\n'+lord_collar_marker)
exec(compile(lord_collar_code,str(lord_collar_builder),'exec'),globals())
report.update(anatomical_neckline=dict(bone='neck_01',indices=COLLAR_SAFE,source_points_unchanged=True,preflight_sha256=sha(lord_collar_receipt),samples=649,required_gap_m=.005),
 scope=report['scope']+'77 original actual inner-neckline points follow the audited neck_01 bone;33 rear sockets and6 clasp supports retain their original chest trajectories. All other fabric remains native physics.')
(out/'report.json').write_text(json.dumps(report,indent=2))
