"""Retain temporal failures as red evidence; native safety gates stay hard."""
from pathlib import Path
import ast,json,hashlib
OWN=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=json.loads((OWN/'OBSERVER_V2_FREEZE.json').read_text())
source=OWN/'observe_contacts_v2.py';assert sha(source)==old['sha256'][str(source)]
text=source.read_text()
edits=[('OBSERVER_V2_FREEZE.json','OBSERVER_V3_FREEZE.json',3),
       ('    original_contact_source=original_source_metadata(gk)',
        "    original_contact_source=original_source_metadata(gk)\n    (OUT/'ORIGINAL_SOURCE_PRE_FIT.json').write_text(json.dumps(original_contact_source,indent=2),encoding='utf-8')",1),
       ('    keys_body={};keys_arms={};rows=[];previous=model.initial.copy();previous_quats={}',
        '    keys_body={};keys_arms={};rows=[];previous=model.initial.copy();previous_quats={};temporal_failures=[]',1),
       ("                    req(math.degrees(angle)<3.,('Abrupt complete pose before keying',ident,index,math.degrees(angle)))",
        "                    if math.degrees(angle)>=3.:\n                        failure=dict(rig=ident[0],bone=ident[1],frame=index,step_degrees=math.degrees(angle),gate_degrees=3.)\n                        temporal_failures.append(failure)\n                        print('RED temporal step failure retained',failure,flush=True)",1),
       ("    capture(OUT/'geometry',gk,dict(source=str(SOURCE)",
        "    (OUT/'TEMPORAL_FAILURES.json').write_text(json.dumps(temporal_failures,indent=2),encoding='utf-8')\n    capture(OUT/'geometry',gk,dict(temporal_failures=temporal_failures,source=str(SOURCE)",1)]
for a,b,count in edits:
    assert text.count(a)==count,(a,text.count(a));text=text.replace(a,b)
ast.parse(text)
with (OWN/'observe_contacts_v3.py').open('x',encoding='utf-8') as f:f.write(text)
deps=dict(old['sha256']);deps.pop(str(source));deps[str(OWN/'observe_contacts_v3.py')]=sha(OWN/'observe_contacts_v3.py')
with (OWN/'OBSERVER_V3_FREEZE.json').open('x',encoding='utf-8') as f:
    json.dump(dict(stage='Red diagnostic V3; unchanged V5 fitting, temporal gate failures retained, source metadata checkpointed',
                   derivation=dict(recipe=str(source),sha256=sha(source),edits=edits),sha256=deps),f,indent=2)
runner=(OWN/'run_observer_v3.py').read_text().replace('OBSERVER_V2_FREEZE.json','OBSERVER_V3_FREEZE.json').replace('observe_contacts_v2.py','observe_contacts_v3.py')
ast.parse(runner)
with (OWN/'run_observer_v4.py').open('x',encoding='utf-8') as f:f.write(runner)
print(OWN/'OBSERVER_V3_FREEZE.json')
