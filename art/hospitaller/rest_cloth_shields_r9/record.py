"""Bind saved native checks and published review pixels; never infer approval."""
import argparse
import hashlib
import json
from pathlib import Path

SHAPES = {'templar_heater','medieval_heater','crusader_kite','triangular_kite'}


def sha(path):
    return hashlib.file_digest(path.open('rb'), 'sha256').hexdigest()


def gate(fitted, audit, render, publication, guard):
    assert fitted['candidate_sha256'] == audit['candidate_sha256'] == render['source_sha256']
    assert set(fitted['shapes']) == set(render['shapes']) == SHAPES
    assert not any(audit['changed_original_assets'].values())
    assert audit['protected_counts'] == {'meshes':102,'materials':30,'images':59}
    assert audit['protected_bones'] == 78 and audit['preserved_original_action_sets'] >= 105
    assert audit['unchanged_original_object_matrices'] and audit['invalid_choice_refused_without_mutation']
    assert len(audit['static_samples']) == 20
    assert {(r['frame'],r['choice']) for r in audit['static_samples']} == {
        (f,s) for f in (1,60.5,135,269.5,270) for s in SHAPES}
    for row in audit['static_samples']:
        assert row['pose_delta'] < 1e-6 and not any(row['contacts'].values())
    for side in ('Right','Left'):
        assert audit['source_RED'][side]['crossings'] > 0
        region = audit['candidate_mantle'][side]
        assert region['region']['vertices'] > 0 and region['region']['triangles'] > 0
        assert region['crossings'] == 0
    assert audit['candidate_mantle']['Foot R1 | body'] == audit['candidate_mantle']['Helmet'] == 0
    assert render['views'] == ['front','right','front_left','left','back'] and render['samples'] == 32
    assert len(publication['published']) == 6 and len(publication['panels']) == 28
    assert all(p['alpha_identical'] and p['margin'] >= 8 and p['nonblank_pixels'] > 1000 for p in publication['panels'])
    assert guard['candidate_sha256'] == fitted['candidate_sha256']
    assert guard['constraint_and_IK_configuration_preserved'] and guard['protected_pose_bones'] == 78
    assert len(guard['static_rest_checks']) == 5


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root',type=Path,required=True)
    args = parser.parse_args()
    load = lambda p:json.loads((args.root/p).read_text())
    fitted, audit, render, publication = [load(p) for p in
        ('shields_c/fit.json','audit_d/audit.json','views_c/render.json','publish_c/checks.json')]
    guard = load('guard_c.json')
    gate(fitted,audit,render,publication,guard)
    candidate = args.root/'shields_c/rest_cloth_shields_r9.blend'
    assert sha(candidate) == fitted['candidate_sha256']
    for panel in publication['panels']:
        folder = Path(panel['folder'])
        for stage in ('neutral','mask'):
            assert sha(folder/f"{stage}_{panel['view']}_270.png") == panel[stage+'_sha256']
    for row in publication['published']:
        assert sha(Path(row['path'])) == row['sha256']
    assert sha(Path(fitted['bank'])) == fitted['bank_sha256']
    result = dict(issue='X-ORDERS-03', status='PROPOSED static clothed rest and four shields; author pending',
        candidate=str(candidate), candidate_sha256=sha(candidate), source_r8_commit='5af721e97f',
        approved_source_scope='Author "Good" approves shown R8B wrist/sword/body rest, not its clipping garments or full action bank.',
        author_request='Good, let\'s see the clothed variant, with the other shields, and try to fix clipping with the mantle. The arms in the clothed variants are going through mantle.',
        fitted=fitted, audit=audit, guard=guard, render=render, publication=publication,
        failed_trials={p:load(p+'/fit.json') for p in ('mantle_a','mantle_b')},
        recipe_hashes={p.name:sha(p) for p in Path(__file__).parent.glob('*.py')},
        inspected_views='All four shapes, five fixed angles each; right/rear before-after garment proof.',
        limitations=['Static fitted copy, no new cloth bake or full-motion contact pass',
                    'Inherited cloak/body and garment-layer contact debt remains; no body faces hidden or removed',
                    'Alternate donor-back strap comfort and complete one-handed animations pending author review',
                    'New heater source rights unresolved: private review, not cleared for public export',
                    'No sprites, runtime, installation, game or desktop changes'])
    out = Path(__file__).with_name('manifest.json')
    assert not out.exists()
    out.write_text(json.dumps(result,indent=2)+'\n')
    print('PASS: native source preservation and 20 static shield samples; six published PNG hashes verified.')


if __name__ == '__main__':
    main()
