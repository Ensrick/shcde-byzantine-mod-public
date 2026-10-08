"""Pin one fully rendered, independently reopened R36 review draft.

This updates only Hoplite authority and its two owned work-item fields. It never
records author approval, installs sprites, closes dig/fill, or promotes a bank.
"""
import argparse
import hashlib
import json
from pathlib import Path

H = Path(__file__).resolve().parent
ROOT = H.parents[3]


def receipt(value):
    p = (ROOT / value).resolve()
    if not p.is_relative_to(ROOT) or not p.is_file():
        raise ValueError('Missing or escaping review evidence: ' + str(value))
    return {'path': p.relative_to(ROOT).as_posix(),
            'sha256': hashlib.sha256(p.read_bytes()).hexdigest(),
            'bytes': p.stat().st_size}


def read(value):
    return json.loads((ROOT / value).read_bytes())


def rows(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from rows(child)
    elif isinstance(value, list):
        for child in value:
            yield from rows(child)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('scene', 'recipe', 'mechanical', 'geometry', 'media', 'pixel-note'):
        parser.add_argument('--' + field, required=True)
    parser.add_argument('--source-action')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--reconstruction-inputs', nargs='*', default=[])
    args = parser.parse_args()
    evidence = {n: receipt(getattr(args, n.replace('-', '_')))
                for n in ('scene', 'recipe', 'mechanical', 'geometry', 'media', 'pixel-note')}
    mechanical, geometry, media = read(args.mechanical), read(args.geometry), read(args.media)
    scene_sha = evidence['scene']['sha256']
    for value in (mechanical, geometry):
        if value.get('candidate', {}).get('sha256') != scene_sha:
            raise ValueError('Independent review belongs to another native scene')
    if not mechanical.get('complete_motion_coverage'):
        raise ValueError('No complete independently reopened motion coverage')
    if (media.get('status') != 'complete' or media.get('source_sha256') != scene_sha
            or media.get('cycle_sha256') != evidence['recipe']['sha256']):
        raise ValueError('Media source/recipe is incomplete or mismatched')
    media_path = ROOT / args.media
    preview = media_path.parent / 'dig_complete_r36_motion_4view.gif'
    preview_receipt = receipt(preview.relative_to(ROOT))
    seed = receipt(H.relative_to(ROOT) / 'out/initial_both_bind_seed.blend')
    seed_note = receipt(H.relative_to(ROOT) / 'out/initial_both_bind_seed.json')
    seed_mechanical = receipt(H.relative_to(ROOT) / 'out/independent_both_seed_mechanical.json')
    seed_geometry = receipt(H.relative_to(ROOT) / 'out/independent_both_seed_geometry.json')
    mechanics_ok = bool(mechanical.get('mechanical_passed'))
    geometry_ok = bool(geometry.get('passed'))
    candidate = {
        'state': 'PROPOSED_AUTHOR_REVIEW_PENDING' if mechanics_ok and geometry_ok
                 else 'COMPLETE_REVIEW_DRAFT_WITH_OPEN_CHECKS',
        'scene': evidence['scene'], 'recipe': evidence['recipe'],
        'mechanical_review': evidence['mechanical'],
        'equipped_geometry_review': evidence['geometry'],
        'mechanical_passed': mechanics_ok, 'equipped_geometry_passed': geometry_ok,
        'media_manifest': evidence['media'], 'preview': preview_receipt,
        'pixel_review': evidence['pixel-note'], 'complete_native_loop': True,
        'author_approved': False, 'installed': False,
        'scope': 'Complete shovel entry, lever, lift, soil release and empty recovery review; fixed entire grasps. Dig/fill author acceptance and production export remain open.'}
    candidate['reconstruction_inputs'] = [receipt(value) for value in args.reconstruction_inputs]
    authority_path = ROOT / 'art/hoplite/actions/DIG_CURRENT.json'
    authority = json.loads(authority_path.read_bytes())
    item_path = ROOT / 'PROJECT_WORK_ITEMS.json'
    items = json.loads(item_path.read_bytes())
    previous = authority.get('current_static_initial_pose_r36')
    if previous and previous.get('scene', {}).get('sha256') != seed['sha256']:
        authority['previous_static_initial_pose_r36_left_only'] = previous
    initial = {'scene': seed, 'candidate': seed, 'recipe': seed_note,
               'verification': seed_mechanical, 'equipped_geometry_review': seed_geometry,
               'revision': 'R36 BOTH original-bind hinge seed',
               'state': 'STATIC_PHYSICAL_PASS_KNOWN_CLOTHING_REFUSAL',
               'action': None, 'author_approved': False, 'installed': False,
               'scope': 'Source-correct RH native basis preserves shoulder/elbow/full hand and the existing outward LH stance; no source rest, fingers or geometry changes.'}
    authority['current_static_initial_pose'] = initial
    authority['current_static_initial_pose_r36'] = initial
    authority['current_dig_candidate'] = candidate
    authority['current_motion'] = candidate
    authority['preview'] = preview_receipt
    authority['manifest'] = evidence['media']
    authority['verification'] = evidence['mechanical']
    authority['current_review_notes'] = evidence['pixel-note']['path']
    authority['current_direction_review'] = evidence['media']
    authority['author_approved'] = authority['installed'] = False
    authority['current_shared_dig_candidate'] = None
    authority['current_anatomical_source'] = receipt('art/hoplite/actions/dig_r20/out/key/p14.blend')
    authority['current_native_guard'] = receipt(H.relative_to(ROOT) / 'reference/guard_both_bind_hinge.py')
    authority['current_native_motion_solver'] = receipt(H.relative_to(ROOT) / 'reference/native_both_motion_solver.py')
    authority['current_native_motion_selection'] = receipt(H.relative_to(ROOT) / 'reference/native_both_motion_interior_solver.py')
    authority['original_bind_calibration_proof'] = receipt(H.relative_to(ROOT) / 'out/independent_both_source_proof.json')
    authority['dig_motion_status'] = (
        'R36 complete native fixed-grip loop rendered from four directions. '
        f'Independent full/half mechanical pass={mechanics_ok}; equipped geometry pass={geometry_ok}. '
        'Author motion verdict, remaining clothing/equipment review, fill and game delivery stay open.')
    authority['next_work'] = 'Review this exact four-direction full motion and resolve every recorded refusal before accepting a shared dig/fill or exporting game sprites.'
    if args.source_action:
        if not mechanics_ok:
            raise ValueError('An unapproved body source still requires mechanical pass')
        source_stage = read(args.source_action)
        if (source_stage.get('status') != 'CANDIDATE_UNAPPROVED'
                or not any(row.get('sha256') == scene_sha for row in source_stage.get('inputs', []))):
            raise ValueError('Body source receipt must bind this exact candidate and remain unapproved')
        bank = source_stage['bank']
        if receipt(bank['path'])['sha256'] != bank['sha256']:
            raise ValueError('Body source bytes differ from its stage receipt')
        authority['unapproved_reusable_body_source'] = receipt(args.source_action)
    if 'historical_static_limitations_r34_r36' not in authority:
        authority['historical_static_limitations_r34_r36'] = authority.get('limitations', [])
    authority['limitations'] = [
        'Original-source physical limits, original rests/fingers/assets and both complete hand-to-shovel transforms are protected. Saved full and half-frame coverage is recorded separately from sampled production pixels.',
        'Current actual equipment/arm surfaces and conservative coat enclosure must be assessed from the pinned geometry receipt. A mechanical pass does not clear clothing overlap.',
        'Review timing is the native scene timing. Game phase adaptation, reverse fill, retargeted unit equipment, author acceptance and installation are separate work.'
    ]
    parent = next(row for row in rows(items) if row.get('id') == 'U-HOP')
    parent['current_parts'] = ('Installed melee and historical appearance/p14 approvals retained. '
        'R36 complete fixed-grip dig loop is reviewable from four directions; source-correct BOTH hinges. '
        'Current mechanical and equipment findings are pinned in DIG_CURRENT; author dig/fill acceptance remains open.')
    item = next(row for row in rows(items) if row.get('id') == 'U-HOP-02')
    item['status'] = 'open'
    item['evidence'] = (f"R36 complete native review: {evidence['scene']['path']} "
        f"SHA {scene_sha}; four-direction loop {preview_receipt['path']}. "
        f"Independent full/half mechanical pass={mechanics_ok}; equipped geometry pass={geometry_ok}. "
        'Both entire grasps, source fingers/rests/weights/meshes and physical caps protected; '
        'original-bind proof and exact current receipts in art/hoplite/actions/DIG_CURRENT.json. '
        'Author full-motion acceptance, reverse fill, accepted shared bank and export/install remain open; B4 unchanged.')
    if not args.dry_run:
        authority_path.write_text(json.dumps(authority, indent=2) + '\n', encoding='utf-8')
        item_path.write_text(json.dumps(items, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'scene': scene_sha, 'mechanical_passed': mechanics_ok,
                      'equipped_geometry_passed': geometry_ok,
                      'author_approved': False, 'installed': False, 'dry_run': args.dry_run}))


if __name__ == '__main__':
    main()
