"""Isolate the author's asymmetric shovel grip correction from rejected R7."""
from pathlib import Path
import json, hashlib

ROOT=Path(__file__).resolve().parents[3]
OLD=ROOT/'art/hoplite/actions/dig_underhand_r7'
NEW=OLD.parent/'dig_mixed_grip_r8'
NEW.mkdir(exist_ok=False)
for name in ('native_controls.py','kinematics.py','analytic.py','install_profile.py','numeric_fit.py','review.py','render_diagnostics.py','compose.py','check_saved.py','export_native_bank.py'):
    s=(OLD/name).read_text(encoding='utf-8')
    s=s.replace('dig_underhand_r7','dig_mixed_grip_r8').replace('dig_r7','dig_r8').replace('diagnostic_r7','diagnostic_r8').replace('Underhand_R7','Mixed_Grip_R8')
    s=s.replace('R7 opposite-grip candidate','R8 left-midshaft-underhand/right-top-overhand candidate')
    s=s.replace('neutral=90;','neutral=90 if setup[\'side\']==\'l\' else 0;')
    s=s.replace("setup['grip_profile']='underhand: underhand distal-chain neutral'", "setup['grip_profile']='left underhand' if setup['side']=='l' else 'right original overhand'")
    s=s.replace("{'l':.03,'r':.25}","{'l':.52,'r':.05}")
    s=s.replace("{'l':1,'r':-1}","{'l':1,'r':1}")
    s=s.replace("(1 if s=='l' else -1)*t[:3,2]", "t[:3,2]")
    s=s.replace("@t[:3,2]*(1 if s=='l' else -1)", "@t[:3,2]")
    s=s.replace('transform((0,math.pi/2,0))',"transform((0,math.pi/2 if s=='l' else 0,0))")
    s=s.replace('-math.pi/2);q=', "-(math.pi/2 if s=='l' else 0));q=")
    s=s.replace('baseq[[4,11]]+=math.pi/2', 'baseq[4]+=math.pi/2')
    s=s.replace('native_underhand_base.blend','native_mixed_base.blend')
    s=s.replace('hoplite_dig_underhand_r7.blend','hoplite_dig_mixed_grip_r8.blend')
    s=s.replace("Explicit author-requested reversal in both hands. Underhand forearm neutral offset +90 degrees; both channel signs reversed; original variable guards retained, not a wrist flip.", "Author-requested left hand underhand at midshaft (52cm from top), right hand overhand near top (5cm). Left fixed forearm neutral +90deg, right original neutral; variable guards unchanged.")
    (NEW/name).write_text(s,encoding='utf-8')
request='Left hand underhand around midshaft; right hand overhand near the top end.'
case={'status':'candidate in development; R7 rejected','request':request,'baseline_scene':str(ROOT/'art/hoplite/actions/dig_guard_r5/out/native_base.blend'),'baseline_sha256':hashlib.sha256((ROOT/'art/hoplite/actions/dig_guard_r5/out/native_base.blend').read_bytes()).hexdigest(),'checkpoint':str(OLD),'allowed_changes':['both arm controls','shovel placement/path','left action-specific forearm neutral'],'protected':['original fingers and rest geometry','core and legs','fixed back shield','approved gold motifs','unrelated actions'],'reference':'Installed CC0 UAL2 Farm_Harvest previously inspected for whole-body coordination only; no shovel. Exact asymmetric grip prescribed by author.'}
(NEW/'reference_case.json').write_text(json.dumps(case,indent=2)+'\n')
for path in (ROOT/'DESIGN.md',ROOT/'art/hoplite/APPROVALS.md'):
    with path.open('ab') as f:f.write(('\n\n2026-10-04: Dig R7 rejected. Author correction: "The grips are wrong still, the left arm needs to grip around the midsection of the shovel underhand. The right arm grips near the top end overhand". R8 asymmetric-grip candidate under development; preserve separate shield gold approval. No sprite/install.\n').encode('ascii'))
print(NEW)
