"""Bounded actual421 and production-helper regressions; no Blender/native."""
from pathlib import Path
from fractions import Fraction
import argparse
import hashlib
import importlib.util
import json
import numpy as np

import contact_separation as separation

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[5]
FAILED = Path('D:/CodexArtWork/Lord_Greeting_R41/actor_chunks_r46_r1/chunk_07/output')


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def stats():
    return dict(calls=0, single_point_exact_attempts=0, proved_positive_rescues=0,
                unproved_preserved=0, exact_seconds=0., maximum_exact_seconds=0.)


def rational(value):
    return Fraction(int(value['numerator_hex'], 16), int(value['denominator_hex'], 16))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    assert not args.out.exists()
    args.out.mkdir(parents=True)
    checks = []

    def case(name, call, refused=False):
        try:
            value = call()
        except (AssertionError, ValueError, TypeError):
            assert refused, name
            checks.append(dict(name=name, expected_refusal=True))
            return None
        assert not refused, name
        checks.append(dict(name=name, expected_refusal=False))
        return value

    def require_unproved(a, b):
        value = stats()
        assert separation.prove_disjoint(a, b, value) is None
        assert value['unproved_separation'] == 1 and value['proved_disjoint'] == 0

    meta_path = FAILED/'source_provenance/SOURCE_PROVENANCE.json'
    meta = json.loads(meta_path.read_text())
    mace_path = FAILED/'geometry/durable_surface_rows/Lord_Mace.npy'
    hand_path = FAILED/'geometry/durable_surface_rows/Lord_R30_Original_Closed_Hands.npy'
    phase_path = FAILED/'critical_checks/phase_421.json'
    authorities = {str(path): sha(path) for path in (meta_path, Path(meta['npz']), mace_path, hand_path, phase_path)}
    rows = {r['name']: r for r in meta['objects']}
    with np.load(meta['npz'], allow_pickle=False) as archive:
        mt = archive[rows['Lord_Mace']['prefix']+'_evaluated_triangles'].copy()
        ht = archive[rows['Lord_R30_Original_Closed_Hands']['prefix']+'_evaluated_triangles'].copy()
    mv = np.load(mace_path, mmap_mode='r', allow_pickle=False)
    hv = np.load(hand_path, mmap_mode='r', allow_pickle=False)
    actual = [(mv[22][mt[f]].copy(), hv[22][ht[3434]].copy()) for f in (2840, 10354)]
    mv._mmap.close(); hv._mmap.close()
    phase = json.loads(phase_path.read_text())
    witness = {(v['mace_face'], v['hand_face']): v for v in phase['holding_contact_witnesses']}
    source = OWN.parent/'actor/contact_points_v3.py'
    spec = importlib.util.spec_from_file_location('unchanged_v3_for_separation_test', source)
    old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
    point_helper = REPO/'art/lord/varangian_base/cape_arms_r38/fold002_audit/full121/audit.py'
    old_points = old.corrected_points(point_helper)
    wrapped = separation.bind_shared_budget(old_points)
    assert wrapped.diagnostics is old_points.diagnostics
    proofs = []
    for face, (a, b) in zip((2840, 10354), actual):
        w = witness[(face, 3434)]
        assert w['original_shaft_face'] and w['genuine_hand_face'] and not w['allowed']
        assert w['locus']['intersection_count'] == 0 and len(wrapped(a, b)) == 0
        proof = case('actual421 originalRED to strictdisjoint '+str(face),
                     lambda a=a, b=b: separation.prove_disjoint(a, b, wrapped.diagnostics))
        assert proof['relation'] == 'STRICT_NONCOPLANAR_DISJOINT'
        assert proof['input_sha256'] == separation.input_sha256(a, b)
        comparison = proof['interval_comparison']
        gap = rational(comparison['strict_positive_gap'])
        assert gap > 0 and rational(comparison['right_lower']) - rational(comparison['left_upper']) == gap
        assert json.loads(json.dumps(proof, allow_nan=False)) == proof
        assert not any('second' in key or 'time' in key for key in proof)
        repeat = separation.prove_disjoint(a, b, stats())
        assert repeat == proof, 'Geometric proof must be deterministic across contexts'
        proofs.append(dict(mace_face=face, hand_face=3434, proof=proof))
        a32, b32 = a.astype(np.float32).astype(np.float64), b.astype(np.float32).astype(np.float64)
        assert old.exact_positive_segment(a32, b32) is not None
        case('same421 float32rounded positive NOT disjoint '+str(face),
             lambda a=a32, b=b32: require_unproved(a, b))
        changed = a.copy(); changed[0, 0] = np.nextafter(changed[0, 0], np.inf)
        assert separation.input_sha256(changed, b) != proof['input_sha256']
    assert wrapped.diagnostics['separation_exact_attempts'] == 2
    assert wrapped.diagnostics['proved_disjoint'] == 2
    assert wrapped.diagnostics['single_point_exact_attempts'] == 0

    a = np.array([[0.,0.,0.], [2.,0.,0.], [0.,2.,0.]])
    positive = np.array([[.5,-1.,-1.], [.5,2.,1.], [.5,2.,-1.]])
    tangent = np.array([[0.,2.,0.], [0.,3.,1.], [0.,3.,-1.]])
    for name, b in [('positive segment', positive), ('tangent endpointtouch', tangent),
                    ('coplanar', a+np.array([3.,0.,0.])), ('parallel planes', a+np.array([0.,0.,1.])),
                    ('degenerate', np.zeros((3,3)))]:
        case(name+' remains unproved', lambda b=b: require_unproved(a, b))
    # A remaining singleton from the original extractor is not enough to
    # discard a true positive/touch relation; the same negative proof returns None.
    for name, b in [('positive singleton', positive), ('touch singleton', tangent)]:
        s = stats()
        def singleton(x, y, s=s):
            s['calls'] += 1
            return [[0., 2., 0.]]
        singleton.diagnostics = s
        held = separation.bind_shared_budget(singleton)(a, b)
        assert len(held) == 1
        case(name+' cannot become disjoint', lambda b=b, s=s: require_unproved(a, b))

    for name, bad in [('short shape', np.zeros((2,3))), ('NaN', np.full((3,3), np.nan)),
                      ('infinity', np.full((3,3), np.inf)), ('strings', np.full((3,3), '1.0'))]:
        case('malformed '+name, lambda bad=bad: separation.prove_disjoint(bad, actual[0][1], stats()), True)

    # Detect mutation between immutable input capture and proof publication.
    mutated = actual[0][0].copy(); calls = []
    def mutate_clock():
        if not calls: mutated[0,0] += 1e-9
        calls.append(1)
        return 0.
    case('input mutation refused', lambda: separation.prove_disjoint(mutated, actual[0][1], stats(), clock=mutate_clock), True)

    # The conservative wrapper prevents even entering the original function
    # once combined attempts hit10000; V3 itself remains byte-for-byte unchanged.
    s = stats(); s['single_point_exact_attempts'] = 9999; entered = []
    sentinel = [[1.,2.,3.], [2.,3.,4.]]
    def original(x, y):
        entered.append(1); s['calls'] += 1; s['single_point_exact_attempts'] += 1
        return sentinel
    original.diagnostics = s
    bound = separation.bind_shared_budget(original)
    assert bound.diagnostics is s and bound(a, positive) is sentinel
    case('10001st oldsingle work refused before entry', lambda: bound(a, positive), True)
    assert len(entered) == 1
    s = stats(); s['single_point_exact_attempts'] = 9999
    assert separation.prove_disjoint(*actual[0], s) is not None
    assert s['separation_exact_attempts'] == 1
    called = []
    case('10001st separation work refused before clock',
         lambda: separation.prove_disjoint(*actual[0], s, clock=lambda: called.append(1) or 0.), True)
    assert called == [] and s['separation_exact_attempts'] == 1
    s = stats(); s['separation_exact_attempts'] = 10000
    original.diagnostics = s
    case('combined zero budget blocks evennormal oldquery', lambda: separation.bind_shared_budget(original)(a, positive), True)
    assert len(entered) == 1
    s = stats(); s['exact_seconds'] = 29.75; times = iter((0., .25))
    case('shared cumulative30seconds refused', lambda: separation.prove_disjoint(*actual[0], s, clock=lambda: next(times)), True)
    s = stats(); times = iter((0., .5))
    case('halfsecond single attempt refused', lambda: separation.prove_disjoint(*actual[0], s, clock=lambda: next(times)), True)
    s = stats(); s['exact_seconds'] = 30.; called = []
    case('already exhausted time refused before work', lambda: separation.prove_disjoint(*actual[0], s, clock=lambda: called.append(1) or 0.), True)
    assert called == []
    assert authorities == {path: sha(path) for path in authorities}
    report = dict(schema='lord_r47_exact_separation_regression/1', status='PASS_OFFLINE_ONLY',
                  checks=checks, actual421=proofs,
                  shared_stats_identity_preserved=True, unchanged_positive_v3_sha256=sha(source),
                  sources={name:sha(OWN/name) for name in ('contact_separation.py','test_contact_separation.py')},
                  authorities=authorities,
                  limitations='Two actual persisted421 binary64 triangle pairs plus bounded production-helper fixtures. No Blender/BVH native run, model/source change, contact-class expansion, new native completion, full action acceptance or art approval.')
    path = args.out/'REGRESSION.json'
    path.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    print(json.dumps(dict(path=str(path), sha256=sha(path), checks=len(checks), helper_sha256=sha(OWN/'contact_separation.py'))))


if __name__ == '__main__':
    main()
