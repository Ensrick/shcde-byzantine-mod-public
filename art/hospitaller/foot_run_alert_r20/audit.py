"""Saved action-specific body, grip, sole, loop and equipment checks."""
from pathlib import Path

source=Path(__file__).resolve().parent.parent/'foot_walk_r18/audit.py'
code=source.read_text()
changes={
    "            if 'Hand' in name or name in (P+'LeftForeArm',P+'RightForeArm'):":
        "            if 'Hand' in name or name in (P+'LeftForeArm',P+'RightForeArm'):",
    "assert values==build['source_pose'][name], ('Original grasp/elbow changed',f,name)":
        "expected=build.get('carry_pose',build['source_pose'])[name]\n                if name==P+'RightForeArm' and 'carry_pose' in build:\n                    qa,qb=[Quaternion(x['rotation']).normalized() for x in (values,expected)]\n                    qa.make_compatible(qb)\n                    assert max(abs(x-y) for x,y in zip(qa,qb))<1e-6 and values['location']==expected['location'] and values['scale']==expected['scale'], ('Authored carry elbow changed',f,name)\n                else:\n                    assert values==expected, ('Original grasp/elbow changed',f,name)",
    "if f in (121,161,201,241):":"if f in range(build['start'],build['end']+1,build['period']):",
    "phases=sorted(set(range(121,162,4))|{181,201,221,241})":
        "phases=sorted(set(range(build['start'],build['start']+build['period']+1,max(1,build['period']//10)))|{181,201,221,241})",
    "'R18 EQUIPPED PHASE'":"'R20 EQUIPPED PHASE'",
    "'R18 BODY/FLOOR'":"'R20 BODY/FLOOR'",
    "'15 equipped phases are sampled triangle tests, not exhaustive containment/strap clearance.'":
        "'Equipped phases are sampled triangle tests; actual count recorded, not exhaustive containment/strap clearance.'",
}
for before,after in changes.items():
    assert code.count(before)==1,before
    code=code.replace(before,after)
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
