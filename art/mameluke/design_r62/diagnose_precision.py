"""Replay the actual recipe without motion renders; retain failed guard evidence."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent
# Use the exact production adapter, stopping before execution.
source=H/'review_failed_matrix_guard.py'
wrapper=source.read_text().split("env={'__file__'")[0]
scope={'__file__':str(source)}
exec(compile(wrapper,str(source),'exec'),scope)
code=scope['code']
marker="for mode in ('stationary','riding'):\n    for aim in range(8):"
assert code.count(marker)==1
code=code.split(marker)[0]
needle="    assert max(err,sh)<2e-6,'Carry is drifting'"
assert code.count(needle)==1
code=code.replace(needle,"""
    expected=S@rel
    actual=lance.matrix_world.copy()
    landmark_error=max((actual@Vector(p)-expected@Vector(p)).length for p in ((0,0,0),(0,0,1.6),(0,0,3.2),(.05,0,1.6),(0,.05,1.6)))
    # Assigning a world matrix decomposes it into Blender's float32 object TRS.
    loc,quat,scale=expected.decompose()
    roundtrip=Matrix.LocRotScale(loc,quat,scale)
    roundtrip_error=max(abs(roundtrip[r][c]-actual[r][c]) for r in range(4) for c in range(4))
    precision_rows.append(dict(mode=mode,aim=aim,index=i,old_guard_pass=max(err,sh)<2e-6,mount_error=err,shield_mount_error=sh,world_landmark_error_m=landmark_error,expected_trs_roundtrip_error=roundtrip_error,expected=list(map(list,expected)),actual=list(map(list,actual))))
""")
env={'__file__':str(H/'review.py'),'__name__':'r62_precision_diagnostic','diagonal_mount':scope['diagonal_mount'],'precision_rows':[]}
exec(compile(code,str(H/'review.py'),'exec'),env)
check=env['check']
for mode in ('stationary','riding'):
    for aim in range(8):
        for i in (0,18,36,54,63,81,99,117):check(mode,aim,i)
    for i in range(0,120,3):check(mode,0,i)
rows=env['precision_rows']
receipt=dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),production_compiled_sha256=hashlib.sha256(scope['code'].encode()).hexdigest(),diagnostic_compiled_sha256=hashlib.sha256(code.encode()).hexdigest(),rows=rows)
(H/'precision_diagnostic.json').write_text(json.dumps(receipt,indent=2))
print('## R62 precision diagnostic',len(rows),'samples; old failures',sum(not r['old_guard_pass'] for r in rows),'max mount',max(r['mount_error'] for r in rows),'max landmark m',max(r['world_landmark_error_m'] for r in rows),'max decomposition',max(r['expected_trs_roundtrip_error'] for r in rows),flush=True)
