"""Source-fidelity misses are red evidence; actual native safety stays hard."""
from pathlib import Path
import ast,json,hashlib
OWN=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=json.loads((OWN/'OBSERVER_V4_FREEZE.json').read_text())
source=OWN/'observe_contacts_v4.py';assert sha(source)==old['sha256'][str(source)]
text=source.read_text()
edits=[('OBSERVER_V4_FREEZE.json','OBSERVER_V5_FREEZE.json',3),
       ('temporal_failures=[];diagnostic_poses=[]','temporal_failures=[];diagnostic_poses=[];source_fidelity_failures=[]',1),
       ("        req(error_mm<5.,('Free hand trajectory exceeds declared adaptation budget',index,error_mm))",
        "        if error_mm>=5.:\n            failure=dict(frame=index,left_trajectory_error_mm=error_mm,candidate_budget_mm=5.)\n            source_fidelity_failures.append(failure)\n            print('RED source fidelity failure retained',failure,flush=True)",1),
       ("    (OUT/'TEMPORAL_FAILURES.json').write_text(json.dumps(temporal_failures,indent=2),encoding='utf-8')",
        "    (OUT/'TEMPORAL_FAILURES.json').write_text(json.dumps(temporal_failures,indent=2),encoding='utf-8')\n    (OUT/'SOURCE_FIDELITY_FAILURES.json').write_text(json.dumps(source_fidelity_failures,indent=2),encoding='utf-8')",1),
       ('dict(temporal_failures=temporal_failures,source=str(SOURCE)',
        'dict(source_fidelity_failures=source_fidelity_failures,temporal_failures=temporal_failures,source=str(SOURCE)',1)]
for a,b,count in edits:
    assert text.count(a)==count,(a,text.count(a));text=text.replace(a,b)
ast.parse(text)
with (OWN/'observe_contacts_v5.py').open('x',encoding='utf-8') as f:f.write(text)
deps=dict(old['sha256']);deps.pop(str(source));deps[str(OWN/'observe_contacts_v5.py')]=sha(OWN/'observe_contacts_v5.py')
with (OWN/'OBSERVER_V5_FREEZE.json').open('x',encoding='utf-8') as f:
    json.dump(dict(stage='RED diagnostic only; unchanged rejected fit, all source/temporal quality failures observed; original native safety hard',derivation=dict(recipe=str(source),sha256=sha(source),edits=edits),sha256=deps),f,indent=2)
runner=(OWN/'run_observer_v5.py').read_text().replace('OBSERVER_V4_FREEZE.json','OBSERVER_V5_FREEZE.json').replace('observe_contacts_v4.py','observe_contacts_v5.py')
ast.parse(runner)
with (OWN/'run_observer_v6.py').open('x',encoding='utf-8') as f:f.write(runner)
print(OWN/'OBSERVER_V5_FREEZE.json')
