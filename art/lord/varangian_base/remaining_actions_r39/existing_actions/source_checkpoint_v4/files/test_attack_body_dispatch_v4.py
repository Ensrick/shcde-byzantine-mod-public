"""Narrow schedule/command/actual G41 polygon regression; no Blender or child."""
import hashlib
import json
import sys
from pathlib import Path
import numpy as np

OWN=Path(__file__).resolve().parent
sys.path[:0]=[str(OWN),str(OWN.parent/'mapping_review')]
import dispatch_attack_body_review_v4 as dispatch
from native_polygon_tessellation import polygon_triangles


def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def row(position):
    return dict(zip(('stage','index','frame','source_phase'),position))


checks=[]
for count in (177,181):
    schedule=list(dispatch.capture_schedule(count))
    assert len(schedule)==2*count+4
    for actual,expected in zip(map(row,schedule),schedule):dispatch.check_capture_position(actual,expected)
    bad=[]
    for field,value in (('stage','hold'),('index',999),('frame',999),('source_phase',99.)):
        actual=row(schedule[1]);actual[field]=value
        try:dispatch.check_capture_position(actual,schedule[1])
        except AssertionError:bad.append(field)
    assert len(bad)==4
    try:dispatch.check_capture_position(row(schedule[2]),schedule[1])
    except AssertionError:checks.append(dict(count=count,reordered_refused=True))
    else:raise AssertionError('Wrong native chronology accepted')
    assert schedule[-1]==('hold',240+count+119,240+count+119,(count-1)/2)
    try:dispatch.check_capture_position(row(schedule[-1]),None)
    except AssertionError:pass
    else:raise AssertionError('Extra capture accepted')

command=dispatch.native_command('sweep',Path('D:/owned/body.frozen.py'),Path('D:/owned/body_sweep'))
assert command==[str(dispatch.BLENDER),'--background','--factory-startup','-t','2','--python-exit-code','1',str(dispatch.SOURCE),'--python','D:\\owned\\body.frozen.py','--','sweep','D:\\owned\\body_sweep']
assert 'body_review_v4_sweep-v4-first' in str(dispatch.attempt_paths('sweep','sweep-v4-first')[0])
assert dispatch.BODY_FREEZE_SHA=='b76180b04e5adbd37dec9f4f87ecd583288a10c9439b7c68c0ef7403ce9594cc'
assert sha(OWN/'ATTACK_BODY_REVIEW_V4_FREEZE.json')==dispatch.BODY_FREEZE_SHA
assert sha(OWN/'build_attack_body_review_v4.py')=='aac6d7376b6051ee093c8773c70435c7cb276f232f33216490ba8600a61c07cd'
source=(OWN/'dispatch_attack_body_review_v4.py').read_text()
assert "result['actual_capture_index_sha256']==sha(capture_index)" in source
assert "result['actual_capture_count']==2*count+4" in source
assert 'bound_seconds=1200' in source and 'time.monotonic()-started > 1200' in source
assert 'read_text().splitlines()' not in source

witness=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/mapping_review/native_overhead_v12_popen_r1/output/POLYGON_WITNESS_015_Varangian_Armour_Throat.json')
w=json.loads(witness.read_text());data=np.load(w['arrays'])
assert w['source_phase']==7.5 and w['errors']==[]
assert w['raw_polygons']==w['original_polygons']==w['evaluated_polygons']
assert w['raw_material_ids']==w['evaluated_material_ids']
assert np.array_equal(data['raw_points'],data['original_raw_points'])
assert np.array_equal(data['source_vertex_ids'],np.arange(len(data['raw_points'])))
assert polygon_triangles(w['raw_polygons'],data['triangles'],data['triangle_polygon_ids'])
assert polygon_triangles(w['raw_polygons'],data['evaluated_triangles'],data['triangle_polygon_ids'])

result=dict(status='PASS narrow V4 schedule/command/sealed-art/actual G41 polygon proof; no native actor acceptance',
            schedule_checks=checks,wrong_stage_index_frame_phase_refused=True,extra_capture_refused=True,streamed_index=True,
            command=command,child_bound_seconds=1200,v4_art_freeze_sha256=dispatch.BODY_FREEZE_SHA,
            actual_g41_witness=str(witness),actual_g41_witness_sha256=sha(witness),actual_g41_npz_sha256=sha(w['arrays']),
            actual_g41_polygon_source_material_identity=True,actual_g41_noncoplanar_contact_quality='NOT TESTED',
            dispatcher_sha256=sha(OWN/'dispatch_attack_body_review_v4.py'),test_sha256=sha(__file__),native_launches=0)
destination=OWN/'ATTACK_BODY_DISPATCH_V4_TESTS.json'
assert not destination.exists()
destination.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(status=result['status'],receipt=str(destination),sha256=sha(destination),native_launches=0)),flush=True)
