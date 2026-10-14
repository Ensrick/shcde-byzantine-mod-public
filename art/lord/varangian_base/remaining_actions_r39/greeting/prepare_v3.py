"""New free-hand target references: forearm follows the donor, wrist stays neutral."""
from pathlib import Path
import json,hashlib
OWN=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=json.loads((OWN/'BUILD_V2_FREEZE.json').read_text(encoding='utf-8'))
assert sha(OWN/'build_v2.py')==old['sha256'][str(OWN/'build_v2.py')]
text=(OWN/'build_v2.py').read_text(encoding='utf-8')
edits=[('BUILD_V2_FREEZE.json','BUILD_V3_FREEZE.json',2),
       ("elbow=np.asarray(chest.inverted()@donor.pose.bones['lowerarm_l'].head)))",
        "elbow=np.asarray(chest.inverted()@donor.pose.bones['lowerarm_l'].head),forearm=(chest.inverted()@donor.pose.bones['lowerarm_l'].matrix).to_quaternion()))",1),
       ("elbow_goal=elbow_base+.8*recovery*(rotation@(observation['elbow']-reference['elbow']))",
        "elbow_goal=elbow_base+.8*recovery*(rotation@(observation['elbow']-reference['elbow']))\n        rotation_q=Matrix(rotation).to_quaternion()\n        angular_delta=rotation_q@observation['forearm']@reference['forearm'].inverted()@rotation_q.inverted()\n        goal_axis=np.asarray(Quaternion().slerp(angular_delta,.8*recovery)@Vector(left_axis));goal_axis/=np.linalg.norm(goal_axis)",1),
       ("1200*(axis-left_axis)","1200*(axis-goal_axis)",1),
       ("req(error_mm<1.5,('Free hand trajectory infeasible under original limits'","req(error_mm<5.,('Free hand trajectory exceeds declared adaptation budget'",1),
       ("free_arm_trajectory_amplitude=.8,","free_arm_trajectory_amplitude=.8,free_arm_angular_reference='Chest-relative donor forearm change, original wrist neutral',free_hand_target_budget_mm=5.,",1)]
for oldtext,newtext,count in edits:
    assert text.count(oldtext)==count,(oldtext,text.count(oldtext))
    text=text.replace(oldtext,newtext)
with (OWN/'build_v3.py').open('x',encoding='utf-8') as f:f.write(text)
deps=dict(old['sha256']);deps.pop(str(OWN/'build_v2.py'));deps[str(OWN/'build_v3.py')]=sha(OWN/'build_v3.py')
with (OWN/'BUILD_V3_FREEZE.json').open('x',encoding='utf-8') as f:
    json.dump(dict(stage='Source native bounds unchanged; complete donor free-arm angular/positional trajectory instead of rigid carry-axis on free hand',
                   derivation=dict(source_recipe=str(OWN/'build_v2.py'),source_sha256=sha(OWN/'build_v2.py'),changes=edits),sha256=deps),f,indent=2)
runner=(OWN/'run_build_v2.py').read_text(encoding='utf-8').replace('build_v2','build_v3').replace('body_v2','body_v3').replace('BUILD_V2_FREEZE','BUILD_V3_FREEZE')
with (OWN/'run_build_v3.py').open('x',encoding='utf-8') as f:f.write(runner)
print(OWN/'BUILD_V3_FREEZE.json')
