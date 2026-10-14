"""Root E18 resource grant only: preserve V2 observer and runner unchanged."""
from pathlib import Path
import ast
OWN=Path(__file__).resolve().parent
text=(OWN/'run_observer_v2.py').read_text()
text=text.replace('4 GiB launch and 2 GiB live reserve','6 GiB sustained 15 s launch and 2 GiB live reserve')
old="    free=available();assert free>=4*1024**3,('Lightweight 4 GiB launch gate',free)"
new="""    args.work.mkdir(parents=True,exist_ok=False)
    gate=dict(status='RUNNING sustained resource gate',resource_grant=args.resource_grant,
              launch_floor_bytes=6*1024**3,sustain_seconds=15,monitor_seconds=.5,
              runner_sha256=sha(__file__),samples=[],child_launched=False)
    started_gate=time.monotonic()
    while True:
        free=available();gate['samples'].append(dict(seconds=time.monotonic()-started_gate,available=free))
        if free<6*1024**3:
            gate['status']='REFUSED before child launch: 6 GiB sustained gate'
            (args.work/'GATE.json').write_text(json.dumps(gate,indent=2),encoding='utf-8')
            raise RuntimeError((gate['status'],free))
        if time.monotonic()-started_gate>=15:break
        time.sleep(.5)
    gate['status']='PASS sustained 6 GiB 15 s'
    (args.work/'GATE.json').write_text(json.dumps(gate,indent=2),encoding='utf-8')"""
assert text.count(old)==1
text=text.replace(old,new)
assert text.count('    args.work.mkdir(parents=True,exist_ok=False)')==2
marker="    assert all(sha(p)==h for p,h in freeze['sha256'].items()),'Frozen observer inputs changed'\n    args.work.mkdir(parents=True,exist_ok=False)"
assert text.count(marker)==1
text=text.replace(marker,"    assert all(sha(p)==h for p,h in freeze['sha256'].items()),'Frozen observer inputs changed'")
text=text.replace('launch_floor_bytes=4*1024**3','launch_floor_bytes=6*1024**3,sustain_seconds=15')
ast.parse(text)
with (OWN/'run_observer_v3.py').open('x',encoding='utf-8') as f:f.write(text)
print(OWN/'run_observer_v3.py')
