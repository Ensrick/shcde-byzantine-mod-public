"""Compare the compiled runtime particle plan against every offline review tick."""
import csv, json, math, subprocess
from pathlib import Path
from preview import HERE, ROOT, PROFILE, particles

receipt=json.loads((HERE/'preview_receipt.json').read_text(encoding='utf-8'))
plans=receipt['proof_plans'];axes=HERE/'review/axes.tsv';output=HERE/'review/runtime_particles.tsv'
axes.write_text(''.join(f"{i}\t{r['axis_screen'][0]:.17g}\t{r['axis_screen'][1]:.17g}\n" for i,r in enumerate(plans)),encoding='utf-8')
exe=ROOT/'runtime/fire-siphoner-flame/checks/bin/Release/net481/FlameChecks.exe'
subprocess.run([str(exe),str(axes),str(output)],check=True)
expected={}
for i,r in enumerate(plans):
    for tick in range(0,84,2):
        for p in particles(tick,r['axis_screen']):expected[(i,tick,p['birth'])]=p
maximum=0;count=0
for row in csv.reader(output.open(encoding='utf-8'),delimiter='\t'):
    i,tick,birth,age,sprite=map(int,row[:5]);p=expected.pop((i,tick,birth))
    assert (age,sprite)==(p['age'],p['sprite'])
    for field,value in zip(('x','y','width','length','alpha'),map(float,row[5:])):
        delta=abs(p[field]-value);maximum=max(maximum,delta);assert delta<1e-11,(field,delta)
    count+=1
assert not expected,len(expected)
doc={'runtime_planner_parity':True,'particle_records_compared':count,'maximum_absolute_delta':maximum,
    'review_tick_samples':42,'directions_and_aim_bands':10,
    'compiled_drawer':'Build succeeded against installed Unity assemblies; not instantiated or deployed.',
    'live_game_checked':False}
(HERE/'runtime_checks.json').write_text(json.dumps(doc,indent=2)+'\n',encoding='utf-8')
print(json.dumps(doc))
