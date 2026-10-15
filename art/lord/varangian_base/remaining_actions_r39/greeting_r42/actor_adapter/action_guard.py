"""New action-specific R26 guard; old fixed-fist archive guard remains unchanged."""
from pathlib import Path
import ast
import hashlib

OLD=Path(__file__).resolve().parents[3]/'arm_reset_r26/guard.py'
OLD_SHA='6b1262ed82fb7a9f1abc9bdc43942d910885e048bb1af4030798ee750f4d1924'
_GUARD=None


def adapted_guard_source():
    assert hashlib.sha256(OLD.read_bytes()).hexdigest()==OLD_SHA
    text=OLD.read_text(encoding='utf-8')
    changes={
        'def source_guard(rig,arm,reset):':'def source_guard(rig,arm,reset,profile,frame):',
        " bind=reset['bind'];raw=bind['source_arm_raw'];names={g.index:g.name for g in arm.vertex_groups}":
        " bind=reset['bind'];raw=bind['source_arm_raw'];names={g.index:g.name for g in arm.vertex_groups}\n from source_hands import profile_pose,check_hand_profile\n require(profile['names']==sorted(bind['fingers']),'Only the40 original digit channels may have a new action profile')\n require(all(max(abs(a-b) for a,b in zip(profile['fists'][n],v))<1e-7 for n,v in bind['fingers'].items()),'Action fist entry differs from original source')\n expected=profile_pose(profile,frame)",
        " for n,a in bind['fingers'].items():\n  p=rig.pose.bones[n];require(p.rotation_mode=='XYZ' and max(abs(x-y) for x,y in zip(p.rotation_euler,a))<1e-7,'Protected source fist changed '+n)":
        " for n,a in bind['fingers'].items():\n  p=rig.pose.bones[n];require(p.rotation_mode=='XYZ' and max(abs(x-y) for x,y in zip(p.rotation_euler,expected[n]))<1e-7,'Source-derived action hand changed '+n)",
        " for n,a in bind['fingers'].items():bounds[n]=([math.degrees(v) for v in a],[math.degrees(v) for v in a])":
        " for n,a in bind['fingers'].items():bounds[n]=([math.degrees(v) for v in profile['bounds'][n]['lo']],[math.degrees(v) for v in profile['bounds'][n]['hi']])",
        " bpy.context.view_layer.update();wrists={}":
        " check_hand_profile(rig,profile,frame)\n bpy.context.view_layer.update();wrists={}",
        "status='PASS R26 source arm/rig/fist guard'":"status='PASS R42 original source arms with40 source-derived action hand channels'",
        'bind matrices, fingers, native hierarchy/constraints/raw bounds/no stretching, neutral wrist.':
        'bind matrices,40 sealed action finger curves, unchanged limb hierarchy/constraints/raw bounds/no stretching, neutral wrist.'}
    for old,new in changes.items():
        assert text.count(old)==1,('Original guard adaptation anchor changed',old)
        text=text.replace(old,new)
    ast.parse(text)
    return text


def guard_source_arm_with_hands(rig,arm,reset,profile,frame):
    global _GUARD
    if _GUARD is None:
        namespace={}
        exec(compile(adapted_guard_source(),str(OLD),'exec'),namespace)
        _GUARD=namespace['source_guard']
    return _GUARD(rig,arm,reset,profile,frame)
