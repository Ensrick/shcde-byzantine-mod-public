"""Read the pinned axes at observed endpoint branches; no limit changes."""
from pathlib import Path
p=Path(__file__).with_name('analytic_free_grip_probe.py');code=p.read_text()
code=code.replace('bodyDelta@Vector((.02,-.35,.30))','bodyDelta@Vector((.02,-.26,.30))')
injection=[]
for a,b in [('for gripturn in range(0,360,15):',"for gripturn in ([210] if s=='l' else [60,75,90]):"),('degrees in range(0,360,15)',"degrees in ([195] if s=='l' else [120,135,150,315,330,345])"),('analytic_free_grip_report.json','wrist_bound_diagnostic.json')]:injection.append(f'code=code.replace({a!r},{b!r})')
code=code.replace("exec(compile(code,str(p),'exec'))",'\n'.join(injection)+"\nexec(compile(code,str(p),'exec'))")
exec(compile(code,str(p),'exec'))
