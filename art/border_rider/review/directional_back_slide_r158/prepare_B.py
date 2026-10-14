"""Keep A untouched; unwrap torso yaw and keep contact on its back hemisphere."""
import hashlib
import json
import shutil
from pathlib import Path
O = Path(__file__).resolve().parent
def once(s, old, new):
    assert s.count(old) == 1, (old, s.count(old))
    return s.replace(old, new)
for ident in ('standing_aim_3', 'standing_aim_4'):
    s = (O / ('build_' + ident + '.py')).read_text()
    s = s.replace("direction=json.loads((O/'case.json').read_bytes());direction=next(a for a in direction['sources']", "direction_row=json.loads((O/'case.json').read_bytes());direction_row=next(a for a in direction_row['sources']")
    s = s.replace("direction['candidate']", "direction_row['candidate']").replace("direction['candidate_sha256']", "direction_row['candidate_sha256']")
    s = once(s, "side_ref=np.array(r155['shaft_saddle_side_bearing'])", "side_ref=np.array(r155['shaft_saddle_side_bearing']);previous_yaw=None")
    old = "yaw=math.degrees(math.atan2(delta[1,0],delta[0,0]));local0=port_local"
    new = "yaw=math.degrees(math.atan2(delta[1,0],delta[0,0]));\n if previous_yaw is not None:yaw=previous_yaw+(yaw-previous_yaw+180)%360-180\n previous_yaw=yaw;local0=port_local"
    s = once(s, old, new)
    old = "theta=theta0+settings['offset_deg']+settings['slide_gain']*yaw"
    s = once(s, old, old + ";theta=-180+75*math.tanh((theta+180)/75)")
    s = s.replace(ident + '_A', ident + '_B').replace('R158A.blend', 'R158B.blend')
    s = s.replace('Geometric fitted contact, not free native physics.', 'Continuous unwrapped torso yaw with smooth back-hemisphere saturation; geometric fitted contact, not free native physics.')
    target = O / ('build_' + ident + '_B.py')
    if target.exists():
        failed = O / '_work/failed_setup_B'
        failed.mkdir(exist_ok=True)
        assert not (failed / target.name).exists()
        shutil.copy2(target, failed / target.name)
    assert 'static_fitting_A.json' in s and 'static_fitting_B.json' not in s
    target.write_text(s, encoding='utf-8')
    for role in ('audit', 'render'):
        s = (O / (role + '_' + ident + '.py')).read_text().replace(ident + '_A', ident + '_B')
        (O / (role + '_' + ident + '_B.py')).write_text(s, encoding='utf-8')
    for role in ('build', 'audit', 'render'):
        p = O / (role + '_' + ident + '_B.py')
        compile(p.read_text(), str(p), 'exec')
failure = {'round': 'R158A', 'status': 'SELF-REJECTED before author preview',
           'observed': 'Direct recipe copy wraps torso yaw at +/-180 degrees in the far-right source, so its back-contact angle jumps across the front hemisphere. Also the input-row variable named direction was reused by the geometric direction vector, so metadata saving failed after the two A scenes were saved. Premature audit submissions refused absent receipts.',
           'preserved': ['_work/Border_Rider_standing_aim_3_Back_Slide_R158A.blend', '_work/Border_Rider_standing_aim_4_Back_Slide_R158A.blend', '_work/captured_gear_standing_aim_3_A.npz', '_work/captured_gear_standing_aim_4_A.npz'],
           'correction': 'B uses a distinct input-row variable, continuous unwrapped torso yaw, and one smooth back-only contact rule. Saved scenes/audits must complete successfully before rendering.'}
(O / 'FITTING_FAILURE_A.json').write_text(json.dumps(failure, indent=2) + '\n', encoding='utf-8')
print('Prepared B sources with continuous yaw, smooth back-only contact and noncolliding input metadata variable.')
