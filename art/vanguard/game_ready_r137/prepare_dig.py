"""Freeze approved receiving dig for native15-pose/eight-facing Skirmisher slots.

No game writes. The equipped R136 scene already has R132/R134 materials;
do not rerun appearance installation or darken it twice.
"""
import argparse, hashlib, json
from pathlib import Path

H = Path(__file__).resolve().parent
R = H.parents[2]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base-plan', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    plan = json.loads(a.base_plan.read_text(encoding='utf-8'))
    receipt = json.loads((R/'art/vanguard/dig_shared_r136/AUTHOR_APPROVAL_2026-10-10.json').read_text())
    fit = json.loads((R/'art/vanguard/dig_shared_r136/out/fit2.json').read_text())
    scene = R/fit['candidate']['path']
    assert fit['candidate'] in receipt['approved']
    assert sha(scene) == fit['candidate']['sha256']
    assert fit['body_tool_matrix_error'] < 2e-5
    output = a.out.resolve()
    output.mkdir(parents=True, exist_ok=False)
    (output/'logs').mkdir()
    plan['retained_r135_output'] = plan['output']
    plan['output'] = str(output)
    plan['groups'] = [{
        'name': 'dig', 'scene': str(scene), 'sha256': sha(scene),
        'rig': 'Vanguard_R73_Original_Motion_Review_Rig',
        'action_lookup': 'active_native', 'first': 768,
        'samples': [1 + i*384/14 for i in range(15)],
        'kind': 'dig', 'appearance_prepared': True,
        'authority': 'art/vanguard/dig_shared_r136/AUTHOR_APPROVAL_2026-10-10.json',
        'native_phase_count': 15, 'source_fps': 120,
        'duration_seconds': 3.2,
        'fill': 'Native carrier reverses the same15 poses; no new state/timing patch.'
    }]
    providers = [
        'art/vanguard/game_ready_r135/render.py',
        'art/vanguard/game_ready_r135/finish.py',
        'art/vanguard/game_ready_r135/resources.py',
        'art/vanguard/game_ready_r137/render_dig.py',
        'art/vanguard/game_ready_r137/facing.py',
        'art/vanguard/game_ready_r137/check_native_facing.py',
        'art/vanguard/dig_shared_r136/AUTHOR_APPROVAL_2026-10-10.json'
    ]
    plan['script_hashes'].update({p: sha(R/p) for p in providers})
    plan['scope'] = 'Approved R136 receiving dig only,9 retained3D paintings,15 native phases/eight facings. No body/key/timing/runtime/game edits.'
    (output/'plan.json').write_text(json.dumps(plan, indent=2)+'\n')
    print('Prepared reviewed dig export plan; no game writes:', output)

if __name__ == '__main__':
    main()
