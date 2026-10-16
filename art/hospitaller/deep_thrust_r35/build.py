"""Reuse native guarded bake, substituting the explicitly revised chamber controller."""
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import deep_controls

source=HERE.parent/'body_thrust_r34/build.py'
code=source.read_text()
edits={
    'import controls as ctrl':'import deep_controls as ctrl',
    "low_pole=Vector((.18,-.25,-.6))":"low_pole=Vector((.15,-.60,-.5))",
    "source=phase))":"source=ctrl.donor_clock(phase),control_phase=phase))",
    'R34 |':'R35 |',
    'r34_controller':'r35_controller',
    'R34 SAVED':'R35 SAVED',
    'source=phase,anatomy=':'source=ctrl.donor_clock(phase),control_phase=phase,anatomy=',
    '    frame(phase)\n    body=ctrl.body_pose':'    body=ctrl.body_pose',
    '        frame(float(f))\n        body=ctrl.body_pose':'        body=ctrl.body_pose',
    "if row['outward']>.30 or row['elbow_z']>shoulder.z-.2:":"if not ctrl.elbow_min_outward(f)<=row['outward']<=.30 or row['elbow_z']>shoulder.z-ctrl.elbow_min_drop(f):",
    'local=initial_pole.lerp(low_pole,smooth((phase-121)/20))':'local=ctrl.elbow_guide(phase,initial_pole,low_pole)',
    'local=initial_pole.lerp(low_pole,smooth((f-121)/20))':'local=ctrl.elbow_guide(f,initial_pole,low_pole)',
    '            if abs(phi)>math.radians(80):\n                continue\n':'',
    'maximum_local_pole_deviation=80,':'guide_policy="Directional optimization preference; original native anatomy, low elbow and continuous native path remain hard gates", maximum_local_pole_deviation=max(abs(row["pole_deviation_degrees"]) for row in selected),',
    "'Pole stays in one guide hemisphere; complete native path checked before keying.'":"'Guide is a directional preference; original native bounds and complete path checked before keying.'",
}
for before,after in edits.items():
    assert code.count(before)>0,before
    code=code.replace(before,after)
start,end=code.index('def source_clock(f):'),code.index('\ndef body_axes(rig):')
code=code[:start]+'''def source_clock(f):
    if f<=157:
        return 121+max(0.,f-121)*32/36
    return max(121,153-(f-157)*32/36)

'''+code[end:]
before="author_status='PROPOSED"
assert code.count(before)==1
code=code.replace(before,"chamber_frame=143.5,contact_frame=157,author_status='PROPOSED")
import hashlib
import json
out=Path(sys.argv[sys.argv.index('--out')+1])
recipe=out.parent/(out.name+'_recipe.json')
assert not recipe.exists()
recipe.write_text(json.dumps(dict(argv=sys.argv,generated_builder=code,
    controller=(HERE/'deep_controls.py').read_text(),
    template_sha256=hashlib.sha256(source.read_bytes()).hexdigest()),indent=2)+'\n')
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
