"""Publish the pinned R31 proposal after the separately recorded native visual review.

This verifies existing receipts/media and backs up the selected native. It does
not perform visual judgment, approve the model, or change any Blender scene.
"""
from pathlib import Path
import hashlib
import json
import shutil
import zipfile

OWN = Path(__file__).resolve().parent
ROOT = Path('C:/CodexArtBackups/lord-varangian/waist_connection_r31')
MEDIA = Path('C:/Users/danjo/Downloads/Lord_Waist_R31')
SOURCE_SHA = '160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08'
MODEL_SHA = '6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112'
PLAN_SHA = '15bd9353f02de1a81e0f1b8a9b1d564ea1404df695febbfca44e86ddbc94ac15'
PLAN_DIGEST = 'a950b48205d74029ea5d8243a7fab7ebb7ac5662ecae6ac0ec3748b621e232c7'
SIGNATURE_SHA = '77522f60a0e16bd13177940577f478554e48b28e5cd6da025b32a4566b0dfa53'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def write(path, data):
    Path(path).write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


def main():
    fit = ROOT / 'fit_v2'
    model = fit / 'Lord_R31_Flexible_Waist.blend'
    audit_path = ROOT / 'audit_saved_v2/audit.json'
    audit = json.loads(audit_path.read_text(encoding='utf-8'))
    candidate = json.loads((fit / 'candidate.json').read_text(encoding='utf-8'))
    media = json.loads((MEDIA / 'MEDIA.json').read_text(encoding='utf-8'))
    assert sha(model) == MODEL_SHA
    assert sha(audit['source']) == SOURCE_SHA
    assert sha(fit / 'PLAN.json') == PLAN_SHA
    assert sha(ROOT / 'baseline_v1/signature.json') == SIGNATURE_SHA
    for record in (audit, candidate):
        assert record['candidate_sha256'] == MODEL_SHA
        assert record['source_sha256'] == SOURCE_SHA
        assert record['plan_sha256'] == PLAN_SHA
        assert record['plan_digest'] == PLAN_DIGEST
    assert audit['status'].startswith('PASS')
    assert audit['native_phases'] == audit['source_arm_guard_phases'] == 241
    assert audit['supplemental_shape_and_image_metadata'] == 'EXACT'
    assert audit['grip'] == {'palms_max_abs': 0.0, 'mace_max_abs': 0.0}
    assert set(audit['signature_delta']['meshes']) == {
        'Lord_R14_Belt', 'Lord_R14_Waist_Cushion',
        'Lord_R14_Lamellar_Torso', 'Lord_R12_Articulated_Lamellar_Skirt'}
    assert all(v == ['weights'] for v in audit['signature_delta']['meshes'].values())
    assert not any(v for k, v in audit['signature_delta'].items() if k != 'meshes')
    assert media['sha256'] == MODEL_SHA
    assert media['playback_frames'] == 60 and media['duration_ms'] == 2000
    for name, expected in media['files'].items():
        assert sha(MEDIA / name) == expected, name

    receipts = OWN / 'receipts'
    receipts.mkdir(exist_ok=True)
    inputs = {'saved_audit.json': audit_path,
              'media.json': MEDIA / 'MEDIA.json',
              'clone_diagnosis.json': ROOT / 'clone_diagnosis_v1/diagnosis.json'}
    renders = {}
    for view in ('quarter', 'left_side', 'rear'):
        p = ROOT / f'review_v2_{view}/render.json'
        r = json.loads(p.read_text(encoding='utf-8'))
        assert r['source_sha256'] == MODEL_SHA and len(r['frames']) == 60
        assert r['view'] == view
        inputs[f'render_{view}.json'] = p
        renders[view] = {'receipt': str(p), 'sha256': sha(p)}
    copied = {}
    for name, p in inputs.items():
        shutil.copyfile(p, receipts / name)
        assert sha(receipts / name) == sha(p)
        copied[name] = sha(p)

    # This is the root agent's explicit visual record, not an automatic test.
    visual = {
        'status': 'SELF-REVIEW COMPLETE; AUTHOR FIT VERDICT PENDING',
        'model_sha256': MODEL_SHA,
        'reviewer': 'Sol (Codex root); direct image-tool inspection',
        'coverage': {'native_stills': 3, 'native_walk_frames': 180,
                     'views': ['quarter', 'left_side', 'rear'],
                     'frames_per_view': 60, 'native_range': [240, 358],
                     'native_stride': 2, 'contact_pages': 9},
        'reviewed_media_hashes': media['files'],
        'observations': [
            'Waist/padding motion is less rigid; upper skirt attachment stays closer to the waist.',
            'Front panel kick-out is reduced while the surviving original skirt dimensions and leg cadence remain.',
            'No knee bite like the rejected front35 probe is visible in the selected full-cycle review.',
            'Original tucked carry, palms, mace orientation and donor-arm appearance remain stable.',
            'Rear retains irregular trimmed plate/metal slivers and the narrow rear shoulder torso strip seen in the R30 control; these are inherited, not repaired in this round.'
        ],
        'limits': [
            'Image inspection is of all 180 rendered phases plus three full-size stills; contact sheets may be resized by the image viewer.',
            'Half-frame native preservation checks are broader than the 30fps render sampling, but do not replace visibility review.',
            'Clearance probe is a local front-surface test, not a closed-volume or all-action collision certification.',
            'Old cape replay is held hidden during fitting; a fresh equipped cape bake requires accepted fit.',
            'No claim of author approval, sprite export, deployment or approval of other actions.'
        ]}
    write(OWN / 'VISUAL_REVIEW.json', visual)
    authority = {
        'status': 'ROOT SELECTED R31 FIT_V2 FOR AUTHOR REVIEW',
        'selection_stage': 'Publication pin after completed native audit and visual review; not a retrospectively claimed pre-preview freeze.',
        'source': audit['source'], 'source_sha256': SOURCE_SHA,
        'candidate': str(model), 'candidate_sha256': MODEL_SHA,
        'plan': str(fit / 'PLAN.json'), 'plan_sha256': PLAN_SHA,
        'plan_digest': PLAN_DIGEST, 'signature_sha256': SIGNATURE_SHA,
        'candidate_receipt_sha256': sha(fit / 'candidate.json'),
        'saved_audit_sha256': sha(audit_path), 'render_receipts': renders,
        'published_receipts': copied, 'visual_receipt_sha256': sha(OWN / 'VISUAL_REVIEW.json')}
    write(OWN / 'FIT_AUTHORITY.json', authority)
    proposal = {
        'status': 'PROPOSED: SAVED NATIVE AND THREE COMPLETE WALK REVIEWS READY',
        'author_feedback': 'Because the belted area around the midsection is stiff, it is still causing the leg armor to jut out when he takes a step. That is the only real issue I see though.',
        'authority': 'FIT_AUTHORITY.json', 'candidate': str(model),
        'candidate_sha256': MODEL_SHA, 'downloads': str(MEDIA),
        'scope': 'Weight-only spatial waist attachment and localized 15% front support on four existing meshes.',
        'preserved': 'Raw geometry, dimensions, UVs, materials/images, shape keys, all rigs/actions, improved donor arms, original closed hands, palms and mace grip.',
        'checks': {'saved_native': audit['status'], 'paired_phases_per_scene': 241,
                   'grip_errors': audit['grip'], 'protected_waist_vertices': 1479,
                   'changed_weight_rows': 3068, 'lower_front_exceptions': 632,
                   'rear_lateral_lower_rows_exact': 560,
                   'guard_negative_probes_rejected': 11},
        'independent_replay': {
            'front_plate_excursion_mm': {'R30': 223.657, 'R31': 190.345},
            'front_trim_excursion_mm': {'R30': 245.469, 'R31': 208.891},
            'pad_mount_driver_mismatch_rms_mm': {'R30': 22.056, 'R31': 2.018},
            'connector_edge_rms_change_mm': {'R30': 30.843, 'R31': 14.400},
            'method': 'Independent replay of preview expected dictionaries, verified against the saved candidate prescribed plan; see audit_waist/receipts and pristine_belt/plan_scope_review.md.'},
        'self_review': 'VISUAL_REVIEW.json', 'author_review': 'PENDING',
        'next': 'Author reviews the complete walk; after accepted fit, bake a fresh equipped cape and audit relevant remaining actions before sprites.',
        'limits': visual['limits']}
    write(OWN / 'PROPOSED_REVIEW.json', proposal)
    for name in ('FIT_AUTHORITY.json', 'PROPOSED_REVIEW.json', 'VISUAL_REVIEW.json', 'README.md'):
        shutil.copyfile(OWN / name, MEDIA / name)

    archive = MEDIA.parent / 'Lord_Waist_R31_Native.zip'
    if archive.exists():
        raise FileExistsError(f'Preserve existing backup: {archive}')
    sources = [(model, model.name), (fit / 'PLAN.json', 'PLAN.json'),
               (fit / 'candidate.json', 'candidate.json')]
    for name in ('FIT_AUTHORITY.json', 'PROPOSED_REVIEW.json', 'VISUAL_REVIEW.json', 'README.md'):
        sources.append((OWN / name, name))
    with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_STORED) as z:
        for p, name in sources:
            z.write(p, name)
    checked = {}
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for p, name in sources:
            h = hashlib.sha256()
            with z.open(name) as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b''):
                    h.update(chunk)
            assert h.hexdigest() == sha(p), name
            checked[name] = h.hexdigest()
    write(OWN / 'BACKUP.json', {'archive': str(archive), 'sha256': sha(archive),
                             'status': 'ZIP CRC AND ALL MEMBER SHA256 READBACK PASS',
                             'members': checked})
    shutil.copyfile(OWN / 'BACKUP.json', MEDIA / 'BACKUP.json')
    print(json.dumps({'status': 'PINNED PROPOSAL AND VERIFIED BACKUP READY',
                      'model_sha256': MODEL_SHA, 'archive': str(archive),
                      'downloads': str(MEDIA)}))


if __name__ == '__main__':
    main()
