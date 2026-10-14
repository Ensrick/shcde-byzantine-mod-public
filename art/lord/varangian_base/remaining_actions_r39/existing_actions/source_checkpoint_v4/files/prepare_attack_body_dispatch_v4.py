"""Fresh V4 BODY REVIEW wrapper from reviewed V3; no native launch."""
import ast
import hashlib
import json
from pathlib import Path

OWN=Path(__file__).resolve().parent


def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


parent=OWN/'dispatch_attack_diagnostic_v3.py'
assert sha(parent)=='02d56a6eee7a38fdc354c36284ff5b40fa102964da975dcc9c731c59dd56d09a'
art_path=OWN/'ATTACK_BODY_REVIEW_V4_FREEZE.json'
art=json.loads(art_path.read_text(encoding='utf-8-sig'))
assert all(sha(path)==expected for path,expected in art['sha256'].items())
text=parent.read_text()


def replace(old,new):
    global text
    assert text.count(old)==1,('Ambiguous narrow BODY dispatcher derivative',old)
    text=text.replace(old,new)


replace("V2_FREEZE_SHA = '009e85975f5f7141443c8c514b8c1c5e794aa3025988045110de4774eb95c301'",
        "V2_FREEZE_SHA = '009e85975f5f7141443c8c514b8c1c5e794aa3025988045110de4774eb95c301'\nBODY_FREEZE_SHA = '"+sha(art_path)+"'")
replace("name = 'native_' + action + '_diagnostic_v3_' + attempt", "name = 'native_' + action + '_body_review_v4_' + attempt")
replace("    wrapper_freeze = OWN / 'ATTACK_DISPATCH_V3_FREEZE.json'",
'''    body_path=OWN/'ATTACK_BODY_REVIEW_V4_FREEZE.json'
    assert sha(body_path)==BODY_FREEZE_SHA,'Reviewed BODY writer contract changed'
    body=json.loads(body_path.read_text(encoding='utf-8-sig'))
    inputs.update(body['sha256']);inputs[str(body_path)]=BODY_FREEZE_SHA
    wrapper_freeze = OWN / 'ATTACK_BODY_DISPATCH_V4_FREEZE.json' ''')
replace("    assert wrapper['v2_freeze_sha256'] == V2_FREEZE_SHA", "    assert wrapper['v2_freeze_sha256'] == V2_FREEZE_SHA and wrapper['body_freeze_sha256']==BODY_FREEZE_SHA")
text=text.replace("OWN / 'build_attack_diagnostic_v2.py'", "OWN / 'build_attack_body_review_v4.py'")
text=text.replace('bound_seconds=600','bound_seconds=1200').replace('> 600:', '> 1200:').replace('Owned600s child bound','Owned1200s child bound')
replace('\ndef verified_startup(','''\ndef capture_schedule(count):
    yield ('source',0,240,None)
    for stage in ('prekey','keyed'):
        for index in range(count):
            yield (stage,index,240+index,index/2)
    for frame in (240+count,240+count+29,240+count+119):
        yield ('hold',frame,frame,(count-1)/2)


def check_capture_position(capture, expected):
    actual=(capture['stage'],capture['index'],capture['frame'],capture['source_phase'])
    assert expected is not None and actual==expected, ('Incomplete/wrong actual native capture schedule',actual,expected)


def verified_startup(''')
replace('    final_metrics(state,trace)\n    try:', '    final_metrics(state,trace)\n    write(receipt,state)\n    try:')
replace("                 v2_freeze_sha256=V2_FREEZE_SHA, scope='Exact frozen V2 writer and45dependencies; no motion/model/guard change. Decorative contacts RED; preview actor never grants production/cloth/export/promotion.')",
"                 v2_freeze_sha256=V2_FREEZE_SHA,body_freeze_sha256=BODY_FREEZE_SHA,scope='Exact frozen V4 BODY REVIEW derivative; original body/model/anatomy/fist/wrist/grip/critical weapon gates. Arm-armor contacts RED with durable actual pose capture; no production/cloth/export/promotion.')")
replace("            assert len((out/'PHASE_OBSERVATIONS.jsonl').read_text().splitlines())==2*count",
'''            with (out/'PHASE_OBSERVATIONS.jsonl').open(encoding='utf-8') as phase_stream:
                assert sum(1 for line in phase_stream if line.strip())==2*count
            capture_index=out/'CAPTURE_INDEX.jsonl'
            assert Path(result['actual_capture_index']).resolve()==capture_index.resolve()
            assert result['actual_capture_index_sha256']==sha(capture_index) and result['actual_capture_count']==2*count+4
            capture_counts={'source':0,'prekey':0,'keyed':0,'hold':0};seen=set();schedule=iter(capture_schedule(count))
            with capture_index.open(encoding='utf-8') as capture_stream:
                for line in capture_stream:
                    capture=json.loads(line);expected=next(schedule,None);check_capture_position(capture,expected);identity=(capture['stage'],capture['index'])
                    assert identity not in seen;seen.add(identity);capture_counts[capture['stage']]+=1
                    assert Path(capture['geometry']).resolve().parent==(out/'actual_pose_capture').resolve()
                    assert Path(capture['joints']).resolve().parent==(out/'actual_pose_capture').resolve()
                    assert sha(capture['geometry'])==capture['geometry_sha256'] and sha(capture['joints'])==capture['joints_sha256']
            assert next(schedule,None) is None,'Missing actual native capture tail'
            assert capture_counts==dict(source=1,prekey=count,keyed=count,hold=3)
            state['actual_capture_counts']=capture_counts''')
text=text.replace('Unique attempts for the frozen V2 writer; bounded sustained startup only.', 'Unique actual V4 BODY REVIEW attempts; unchanged protected V2 inputs.')
text=text.replace('COMPLETE UNACCEPTED preview-only V2 actor','COMPLETE UNACCEPTED BODY REVIEW V4 actor')
ast.parse(text)
destination=OWN/'dispatch_attack_body_review_v4.py'
assert not destination.exists()
destination.write_text(text,encoding='utf-8')
receipt=OWN/'ATTACK_BODY_DISPATCH_V4_DERIVATION.json'
assert not receipt.exists()
receipt.write_text(json.dumps(dict(status='PREPARED narrow BODY REVIEW wrapper; no native launch',parent_sha256=sha(parent),dispatcher_sha256=sha(destination),body_freeze_sha256=sha(art_path),recipe_sha256=sha(__file__),child_bound_seconds=1200,bound_basis='G39 setup about50s and2.4s/pose, two177posepasses≈850s pluskeys/holds/save;1200s conservative complete bound; streaming runtime not yet measured.',changes='Only frozen BODY writer/contract/output names, measured conservative child bound and streaming complete actual-capture validation. Existing5GiB/15s/300s startup/live2GiB/exact original child handle remains.',limits='Independent review/freeze/native execution/pixels pending; no contact acceptance/cloth/export/install.'),indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(dispatch=str(destination),sha256=sha(destination),native_launched=False)),flush=True)
