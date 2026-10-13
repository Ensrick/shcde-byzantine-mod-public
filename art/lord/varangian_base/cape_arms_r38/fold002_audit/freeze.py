"""Freeze only an explicitly selected completed fold002 native candidate; no Blender job."""
import argparse
import ast
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent
NATIVE = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/pattern_fold002_v1')
BASE = OWN.parent / 'pattern_audit/contact_probe_v3'
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate-sha', required=True)
    parser.add_argument('--build-sha', required=True)
    parser.add_argument('--raw-sha', required=True)
    parser.add_argument('--setup-sha', required=True)
    parser.add_argument('--actor-sha', required=True)
    args = parser.parse_args()
    assert not (OWN / 'FREEZE.json').exists()
    for path in OWN.glob('*.py'):
        ast.parse(path.read_text())
    previous = json.loads((BASE / 'FREEZE.json').read_text())
    assert all(sha(path) == expected for path, expected in previous['files_sha256'].items())
    inputs = {
        str(NATIVE / 'Lord_R38_Tailored_Cape_Walk.blend'): args.candidate_sha,
        str(NATIVE / 'build.json'): args.build_sha,
        str(NATIVE / 'native_samples.npz'): args.raw_sha,
        str(NATIVE / 'setup.json'): args.setup_sha,
        str(NATIVE / 'source_actor_phases.json'): args.actor_sha,
        'C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend': '33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04',
        'D:/CodexArtWork/Lord_Cape_Arms_R38/cape_pattern/candidate_v5/input.npz': 'cdcbd78336e8f0e87d7cc486662082b0c7fb98996703b318633e0db4450b605a'}
    assert all(sha(path) == expected for path, expected in inputs.items())
    build = json.loads((NATIVE / 'build.json').read_text())
    assert build['candidate_sha256'] == args.candidate_sha and build['native_samples_sha256'] == args.raw_sha
    assert build['source_sha256'] == inputs['C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend']
    assert Path(build['candidate']).resolve() == (NATIVE / 'Lord_R38_Tailored_Cape_Walk.blend').resolve()
    files = dict(previous['files_sha256'])
    files.update({str(path): sha(path) for path in OWN.glob('*.py')})
    result = {'status': 'COMPLETED FOLD002 CANDIDATE/INPUTS AND FIVE-PHASE PROBE FROZEN; AUDIT NOT RUN',
              'files_sha256': files, 'inputs_sha256': inputs, 'frames': [240, 270, 300, 330, 360],
              'native_saves': 0, 'native_solves': 0, 'source_recaptures': 0,
              'extra_observations': ['Scene.use_gravity', 'render.frame_map_old', 'render.frame_map_new'],
              'control_observation_limit': 'Final reopened saved source controls only; no inference about temporary native-solve controls unless its separate setup records them.',
              'scope': 'Five actual2mm shell phases,34strictnonempty native targets plusallnonempty visible extras;empty donorIDs explicitlyNOTCHECKED;5nonadjacent selfsamples',
              'no_full121_or_fulltyped_dispatch_authorized': True}
    with (OWN / 'FREEZE.json').open('x', encoding='utf-8', newline='\n') as output:
        output.write(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'status': result['status'], 'freeze_sha256': sha(OWN / 'FREEZE.json')}, indent=2))


if __name__ == '__main__':
    main()
