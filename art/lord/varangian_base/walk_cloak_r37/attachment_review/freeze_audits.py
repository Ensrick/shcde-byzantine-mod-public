"""Freeze prepared read-only R37 drivers only after actual native completion."""
import argparse
import ast
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
PRIOR = REPO / 'art/lord/varangian_base/walk_cloak_r36/attachment_review'
OLD = REPO / 'art/lord/varangian_base/walk_cloak_r35/audit_review'
sys.path[:0] = [str(OWN), str(PRIOR), str(OLD)]
import contact_gate_bilinear as cg
import fixed_triangle_connectivity as fixed
ALLOWED_CANDIDATES = tuple(Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r37') / branch / 'Lord_R37_Cloaked_Walk.blend'
                           for branch in ('damped_v1', 'air_drag_v1'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--candidate-sha', required=True)
    parser.add_argument('--build-sha', required=True)
    parser.add_argument('--setup-sha', required=True)
    parser.add_argument('--samples-sha', required=True)
    parser.add_argument('--native-root', type=Path, required=True)
    parser.add_argument('--input-root', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    assert not args.out.exists(), 'Never overwrite a previous freeze'
    candidate = args.candidate.resolve()
    assert candidate in tuple(p.resolve() for p in ALLOWED_CANDIDATES), 'Candidate is not an authorized R37 trial path'
    build_path, setup_path = candidate.parent / 'build.json', args.native_root / 'setup.json'
    samples_path, input_path = candidate.parent / 'native_samples.npz', args.input_root / 'input.npz'
    assert sha(candidate) == args.candidate_sha
    assert sha(build_path) == args.build_sha and sha(setup_path) == args.setup_sha
    assert sha(samples_path) == args.samples_sha
    build, setup = json.loads(build_path.read_text()), json.loads(setup_path.read_text())
    assert Path(build['candidate']).resolve() == candidate
    assert build['candidate_sha256'] == args.candidate_sha and build['native_samples_sha256'] == args.samples_sha
    assert build['setup_sha256'] == args.setup_sha
    assert build['replay_object'] == 'Lord_R37_Native_Cape_Replay'
    assert setup['source_sha256'] == build['source_sha256'] == cg.SOURCE_SHA
    assert setup['input_sha256'] == build['input_sha256'] == sha(input_path) == '07f65358650d365c91b73161e111fa4d855a00bcc0d4d1a43ee186e33682f864'
    assert setup['physical_grid'] == [60, 73] and setup['physical_upper_intervals'] == 36
    assert setup['pins'] == cg.R36_PINS.tolist()
    assert setup['wind'] == {'strength': 2, 'noise': 0, 'flow': 0, 'direction': [0, 1, 0]}
    assert set(setup['colliders']) == set(cg.EXPECTED_SURFACE_NAMES) and len(setup['colliders']) == 34
    scripts = {p.name: sha(p) for p in OWN.glob('*.py')}
    for p in OWN.glob('*.py'):
        ast.parse(p.read_text())
    deps = {str(PRIOR / 'contact_gate_bilinear.py'): '9a1b9e80d970affd33a489fcb38f0ce7c4e6ca7fefda16632ad39d6876ac219b',
            str(PRIOR / 'fixed_triangle_connectivity.py'): '77c0c89c413988d79b8a52bed7859137fdbf5ee425408a9ececfeacc122627eb',
            str(PRIOR / 'audit_saved.py'): 'b164aebc1daf05e233bf3e57d5ec840689b1a0914f0dde4cd704a6db8a8ff345',
            str(OLD / 'native_capture.py'): '9b2f6b3dd7e00760bec2ca02a254ec5d8b327247ad025a80dde31d5f21009319',
            str(OLD / 'guard.py'): '775ea0290a5926068923025d2f75ec543c39ffd1170000ff24c90c7646e6572c',
            str(OLD / 'replay_v2.py'): '86d6ffbd4b0cff45e066d5d35adb53775831d36a7baf37c286fdef5d763f618c'}
    assert all(sha(path) == expected for path, expected in deps.items())
    authorities = {
        'C:/CodexArtBackups/lord-varangian/boot_gold_r34/candidate/Lord_R34_Gold_Boot_Splints.blend': cg.SOURCE_SHA,
        'C:/CodexArtBackups/lord-varangian/walk_cloak_r36/native_v1/source_actor_phases.json': '6524b1074c9106693813469186f6a77a31f3384e791323400a704b8cea805161',
        'C:/CodexArtBackups/lord-varangian/walk_cloak_r36/attachment_review/saved_v2/source_state.json': '7aeca9acbe09dd5a90801b93e3ad3856f3023e00b738bc1e19fc8f5343ddd4a7',
        'C:/CodexArtBackups/lord-varangian/walk_cloak_r36/attachment_review/saved_v2/source_compact_controls.json': '1d8efea38c1bd4bffcab3a424fbab1a3956431bb933da80d34ac60d2a37ae391',
        'C:/CodexArtBackups/lord-varangian/walk_cloak_r36/native_v1/pin_binding.npz': '21faaca3d4e85ffc125669248efa8a2712b770e671b677fb5cff47a81c1cc725'}
    assert all(sha(path) == expected for path, expected in authorities.items())
    with np.load(input_path, allow_pickle=False) as data:
        tri = fixed.require_fixed_connectivity(data['triangles'], data['faces'], 'original fitted input')
        expected_native_sha = hashlib.sha256(fixed.canonical_oriented_triangles(data['triangles']).tobytes()).hexdigest()
    with np.load(samples_path, allow_pickle=False) as raw:
        assert raw['positions'].shape == (build['native_steps'], 4380, 3)
        assert np.isfinite(raw['positions']).all()
        assert np.array_equal(raw['frames'], np.arange(build['native_steps']))
        assert np.array_equal(raw['triangle_frames'], raw['frames'])
        assert np.all(raw['triangle_connectivity_sha256'] == expected_native_sha)
    for name in ('audit_focused_damped.py', 'audit_original_static.py'):
        spec = importlib.util.spec_from_file_location('prepared_' + Path(name).stem, OWN / name)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        assert Path(module.cap.__file__).resolve() == (OLD / 'native_capture.py').resolve()
        assert Path(module.guard.__file__).resolve() == (OLD / 'guard.py').resolve()
    report = {'status': 'FROZEN READ-ONLY DRIVERS; SAVED AUDITS NOT YET RUN',
              'candidate': str(candidate), 'candidate_sha256': args.candidate_sha,
              'build_sha256': args.build_sha, 'setup_sha256': args.setup_sha,
              'native_samples_sha256': args.samples_sha, 'source_sha256': cg.SOURCE_SHA,
              'native_root': str(args.native_root.resolve()), 'input_root': str(args.input_root.resolve()),
              'candidate_selection': 'Exact explicit root-selected path/hash; never latest/directory discovery',
              'input_sha256': sha(input_path), 'input_fixed_connectivity': tri,
              'native_connectivity_sha256': expected_native_sha,
              'files': scripts, 'immutable_dependencies': deps, 'original_authorities': authorities,
              'native_steps': build['native_steps'], 'native_review_frames': build['native_review_frames'],
              'unchanged_source_inputs': True, 'native_runs': 0, 'saves': 0, 'source_recaptures': 0,
              'planned_coverage': {'focused': 'Original121 integer actor phases; raw native121+linear half120 replay; all121 integer actual2mm shell/body equipped contacts; full fixed triangles/pins/UVs',
                                   'static': 'Frozen captured original static schemas after excluding only4 explicit new garment IDs'},
              'limits': 'No actual saved audit yet. No half/continuous body-contact, self-contact, perceived weight, naturalness, loop closure, other actions or author acceptance inferred.'}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('x', encoding='utf-8', newline='\n') as output:
        output.write(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'freeze_sha256': sha(args.out), 'files': scripts}, indent=2))


if __name__ == '__main__':
    main()
