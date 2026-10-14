"""Offline freeze only; does not launch Blender or alter actor sources."""
from pathlib import Path
import hashlib,json,ast
OWN=Path(__file__).resolve().parent
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death')
REPO=Path('${REPO_FWD}')
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
old=json.loads((OWN/'DEATH_BUILD_V1_FREEZE.json').read_text(encoding='utf-8'))
dependencies={p:h for p,h in old['dependencies'].items() if not any(s in p for s in ('build_death_v1.py','dispatch_death_v1.py'))}
paths=[
    OWN/'build_death_v2.py',OWN/'audit_death_v2.py',OWN/'dispatch_death_v2.py',OWN/'retime_body_v2.py',
    WORK/'current_floor_complete_v4/RESULT.json',WORK/'current_floor_probe_v3_run1/PHASES.jsonl',WORK/'current_floor_tail_v4_run1/PHASES.jsonl',
    WORK/'floor_global_v2/PLAN.npz',WORK/'floor_global_v2/RESULT.json',WORK/'floor_heights_v1/HEIGHTS.npz',WORK/'floor_heights_v1/RESULT.json',WORK/'cervical_floor_plan_v4/CERVICAL_PLAN.npz',WORK/'cervical_floor_plan_v4/RESULT.json',
    WORK/'FLOOR_GLOBAL_HALF_PHASES_V2.json',WORK/'hand_transport_v1/RESULT.json',WORK/'hand_transport_v1/HANDS.npz',
    Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/candidate_signature.json'),
]
for p in paths:dependencies[str(p)]=sha(p)
for p,h in dependencies.items():assert sha(p)==h,('Historical frozen dependency changed',p)
for p in paths[:4]:ast.parse(p.read_text(encoding='utf-8'))
out=OWN/'DEATH_BUILD_V2_FREEZE.json';assert not out.exists(),'Keep frozen versions immutable'
result=dict(status='FROZEN prepared only; exclusive root grant required',dependencies=dependencies,current_source_sha256='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04',source_clock=[0,162,30],native_clock=[0,324,60],duration_seconds=5.4,required_phases=649,unchanged_original_body_curves=793,changed_body_channels=['root.location[2]','neck_01.rotation_quaternion[0..3]','Head.rotation_quaternion[0..3]'],policy='Original current mesh/materials/UV/weights/rest/rig/bounds/fists/wrists and188canonicalactions retained; source full fall timedexactx2; only evidenced wholebodyRootZ/cervical/releasedarms/freeweaponfloor corrections; native649pre-key plus separate saved649replay and325/354/444corpse holds. No cape/render/install/source save.',resource_policy=dict(launch_floor_bytes=5*1024**3,startup_sustained_seconds=15,live_reserve_bytes=2*1024**3,monitor_interval_s=.5,cpu_threads=2,priority='BelowNormal',max_seconds=900,budget_basis='Current649 equipped native floor witness measuredabout0.7s/phase; complete build/replay add exact188action/model collector and actual basis/contact/hold checks. Explicit bounded complete jobs, no automatic retry.'),review='Independent source_probe_review found held-half authority and JSON tuple persistence issues; both fixed before freeze. Dispatcher closed-result receipt correction applied before freeze. Additional read-only scope review pending.',limitations='A native diagnostic actor, complete saved proof and fresh cape/multiview author review remain unproduced. Numerical floor/contact/source checks are not visual approval.')
out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(freeze=str(out),sha256=sha(out),dependency_count=len(dependencies))))
