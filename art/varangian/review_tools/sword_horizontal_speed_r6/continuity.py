"""Bounded saved-pose diagnostic for the reported follow-through/recovery hitch."""
import hashlib, json
from pathlib import Path

def scan(rows, start, end):
    active=[x for x in rows if start<=x['frame']<=end]
    windows=[];first=None
    for i,x in enumerate(active):
        if x['tip_speed_m_s']<.5:
            if first is None:first=i
        elif first is not None:
            lo=active[first]['frame'];hi=active[i-1]['frame']
            if hi-lo>=3 and any(y['tip_speed_m_s']>2.5 for y in active[i:] if y['frame']<end-2):
                windows.append({'near_stop_frames':[lo,hi],'later_peak_tip_speed_m_s':max(y['tip_speed_m_s'] for y in active[i:] if y['frame']<end-2)})
            first=None
    delta=[abs(b['tip_speed_m_s']-a['tip_speed_m_s']) for a,b in zip(active,active[1:])]
    return {'followthrough_recovery_frames':[start,end],
            'near_stop_threshold_m_s':.5,'minimum_pause_native_frames':3,
            'restart_threshold_m_s':2.5,'stop_then_restart_windows':windows,
            'largest_quarter_frame_speed_change_m_s':max(delta,default=0),
            'limits':'Catches sustained tip near-stops followed by fast recovery; does not prove smooth full-body motion. Inspect full rendered action and bone motion separately.'}

if __name__=='__main__':
    root=Path(__file__).absolute().parents[4]
    source=root/'art/varangian/review/sword_horizontal_power_r3'
    manifest=json.loads((source/'manifest.json').read_text())
    assert hashlib.sha256((source/manifest['candidate']).read_bytes()).hexdigest()==manifest['candidate_sha256']
    report=json.loads((source/'motion_checks.json').read_text())
    assert report['candidate_sha256']==manifest['candidate_sha256']
    result=scan(report['rows'],77,125)
    assert result['stop_then_restart_windows'], 'Regression no longer reproduces rejected R3'
    result.update(candidate_sha256=manifest['candidate_sha256'],state='RED: rejected saved R3 reproduces stop then restart',source_commit='e51f6cfd')
    out=root/'art/varangian/review/sword_horizontal_speed_r6'
    (out/'baseline_continuity.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
