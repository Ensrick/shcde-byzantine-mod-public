"""Private asymmetric wrist-axis audition; original idle limits unchanged.

The installed controller derives X from the index-to-pinky row and Y along the
forearm. Positive Z deviation is toward the little-finger side. Test +30 rather
than the old symmetric +/-15, preserving negative-Z 15, actual total bend 40,
positive native elbows, fixed segments and actual forearm/armor rejection.
This is an artist rig-axis experiment, not clinical certification.
"""
from pathlib import Path
p=Path(__file__).with_name('analytic_goal_search.py');code=p.read_text()
code=code.replace('injection=[]',"""injection=[]
 for old,new in [("controls.configure(module,rig,setup,apply=True,attack_wrist=True)","controls.configure(module,rig,setup,apply=True,attack_wrist='asymmetric_probe')"),("high=-low;lam=.02","high=np.radians([90,40,30]);lam=.02")]:
  injection.append(f'assert code.count({old!r})==1')
  injection.append(f'code=code.replace({old!r},{new!r})')
""")
REGION_TRIALS=[(160,-.26,.30),(160,-.30,.30),(170,-.26,.30)]
REGION_RESULT='ulnar_axis_probe_report.json'
exec(compile(code,str(p),'exec'))
