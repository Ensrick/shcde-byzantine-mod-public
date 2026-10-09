"""Exercise the real exporter clock and preserve the unrelated attack/cheer."""
import copy
import hashlib
import json
import math
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'runtime/preview/tools'))
os.environ['ICON_BEARER_ATTACK'] = 'cut'
import icon_bearer_cut_timing as timing
import unit_icon_bearer_attacks as selected
import unit_icon_bearer_victory as victory

profile = timing.load_profile()
digest = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert digest(selected.BLEND) == profile['scene_sha256']
assert digest(ROOT / profile['approval']['review_media']) == profile['approval']['review_media_sha256']
sys.path.insert(0, str(ROOT / 'art/icon_bearer/review/varangian_cut_settle_r7'))
from clock import map_frame

poses = selected.Posing.__new__(selected.Posing)
samples = []
for phase in range(64):
    source = timing.source_frame(phase, profile)
    native = poses.time('cut', phase, False)
    assert math.isclose(native, map_frame(source, {'knots': profile['native_clock_knots']}), abs_tol=1e-9)
    seconds = timing.runtime_seconds(phase, profile)
    assert f'runtime {seconds:.6f}s' in poses.describe('cut', phase, False)
    samples.append({'phase': phase, 'source_frame': source, 'native_frame': native, 'seconds': seconds})
assert samples[0]['native_frame'] == 325 and samples[-1]['native_frame'] == 919
assert samples[-1]['seconds'] == 1.53125
assert all(b['seconds'] > a['seconds'] and b['native_frame'] > a['native_frame']
           for a, b in zip(samples, samples[1:]))
assert not math.isclose(samples[32]['native_frame'], 325+32*(919-325)/63)
frames = selected.frames('cut')
assert len(frames) == 512 and len({f[3] for f in frames}) == 512
assert {f[3] for f in frames} == set(range(512, 1024))
assert all(sum(f[0] == phase for f in frames) == 8 for phase in range(64))
assert selected.SCENES['thrust'] == ('icon_bearer_thrust_r94',
    '8cfbf0e32351778d72e4ae1a85a76e1b3f7ec502fbba7d2f924d071d66bda560',85,157)
cheer = victory.Posing.__new__(victory.Posing)
assert [cheer.time('victory', p, False) for p in range(136)] == list(range(85, 221))
assert victory.SHA == 'f0713e4e77c94c485644f65ebf6ce98bcd6c45297eaaaa86796813246970c067'
rejected = []
for key, value in [('state','PROPOSED_SPEED_OPTION'), ('rate',.9), ('active_seconds',1.225),
                   ('native_clock_knots',[[85,325],[121.75,300]])]:
    bad = copy.deepcopy(profile); bad[key] = value
    with patch.object(timing.json, 'loads', side_effect=lambda text: bad):
        try:
            timing.load_profile()
        except ValueError:
            rejected.append(key)
        else:
            raise AssertionError(('Incorrect clock accepted', key))
for invalid in (-1,64,1.5):
    try:
        timing.native_frame(invalid, profile)
    except ValueError:
        rejected.append('phase '+str(invalid))
    else:
        raise AssertionError(('Out-of-bank phase accepted', invalid))
baseline_code = subprocess.check_output(['git','show',
    '5dcc4ac002f63d366943dd0c269281dad6f137a8:runtime/preview/tools/unit_icon_bearer_attacks.py'],cwd=ROOT).decode()
baseline = {'__file__': str(ROOT/'runtime/preview/tools/unit_icon_bearer_attacks.py'), '__name__': 'baseline_exporter'}
exec(compile(baseline_code, baseline['__file__'], 'exec'), baseline)
assert baseline['STEM'] == 'icon_bearer_cape_r85w'
assert baseline['SHA'] != selected.SHA
result = {'state':'PASS_SELECTED_SOURCE_CLOCK', 'author_words': profile['approval']['author_words'],
          'baseline': {'commit':'5dcc4ac002f63d366943dd0c269281dad6f137a8',
                       'scene':baseline['STEM'], 'matches_R19_selection':False},
          'candidate_scene_sha256':digest(selected.BLEND), 'profile_sha256':digest(timing.PROFILE_PATH),
          'review_gif_sha256':digest(ROOT/profile['approval']['review_media']),
          'actual_exporter_samples':samples, 'private_slots': [512,1023], 'frame_tuples':len(frames),
          'thrust_source_unchanged':True, 'victory_136_times_unchanged':True,
          'invalid_clock_or_phase_rejections':rejected, 'exported':False, 'installed':False,
          'limits':'Actual Python exporter selection/clock/slot/provenance checks. No Blender render, fresh native contact/velocity audit, native controller cadence or live-game verification claimed. Original cloak-return guard stays RED/open.'}
(HERE/'selection_checks.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print('PASS: actual selected exporter,64 complete clock samples,512 slot tuples; thrust/136 cheer times unchanged;7 invalid clocks/phases rejected. No game writes.')
