"""Pin an unapproved complete R37 review, preserving historical authority."""
import argparse
import hashlib
import json
from pathlib import Path

H = Path(__file__).resolve().parent
ROOT = H.parents[3]


def pin(value):
    path = (ROOT / value).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise ValueError('Missing or escaping evidence: ' + str(value))
    return {'path': path.relative_to(ROOT).as_posix(),
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'bytes': path.stat().st_size}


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
    for name in ('scene', 'recipe', 'mechanical', 'geometry', 'media', 'pixel-note', 'source-action'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--reconstruction-inputs', nargs='+', required=True)
    args = parser.parse_args()
    evidence = {name: pin(getattr(args, name.replace('-', '_')))
                for name in ('scene', 'recipe', 'mechanical', 'geometry', 'media', 'pixel-note')}
    mechanical, geometry, media = map(read, (args.mechanical, args.geometry, args.media))
    scene_sha = evidence['scene']['sha256']
    if any(check.get('candidate', {}).get('sha256') != scene_sha for check in (mechanical, geometry)):
        raise ValueError('Independent evidence belongs to another scene')
    for check in (mechanical, geometry):
        if not any(value.get('path') == evidence['recipe']['path']
                   and value.get('sha256') == evidence['recipe']['sha256'] for value in check['inputs']):
            raise ValueError('Independent evidence belongs to another recipe')
    if not mechanical.get('mechanical_passed') or not mechanical.get('complete_motion_coverage'):
        raise ValueError('Complete saved mechanics required')
    if (media.get('manifest_kind') != 'publication_selection' or media.get('status') != 'complete'
            or media.get('source_sha256') != scene_sha
            or media.get('cycle_sha256') != evidence['recipe']['sha256']):
        raise ValueError('Exact complete publication required')
    preview = pin((ROOT / args.media).parent.relative_to(ROOT) / 'dig_arm_thrust_r37_4view.gif')
    for path, value in media['outputs'].items():
        if pin(path)['sha256'] != value['sha256']:
            raise ValueError('Published output bytes changed: ' + path)
    if media['outputs'][preview['path']]['sha256'] != preview['sha256']:
        raise ValueError('Preview differs from publication')
    source = read(args.source_action)
    if source.get('status') != 'CANDIDATE_UNAPPROVED' or source.get('approved') or source.get('installed'):
        raise ValueError('Source stage must remain unapproved')
    if not any(value.get('sha256') == scene_sha for value in source['inputs']):
        raise ValueError('Source stage belongs to another scene')
    if not any(value.get('path') == evidence['recipe']['path']
               and value.get('sha256') == evidence['recipe']['sha256'] for value in source['inputs']):
        raise ValueError('Source stage belongs to another recipe')
    if pin(source['bank']['path'])['sha256'] != source['bank']['sha256']:
        raise ValueError('Source stage bytes changed')
    geometry_ok = bool(geometry.get('passed'))
    candidate = {'revision': 'R37 D arm-driven shove',
        'state': 'PROPOSED_AUTHOR_REVIEW_PENDING' if geometry_ok else 'COMPLETE_REVIEW_DRAFT_WITH_OPEN_CHECKS',
        'scene': evidence['scene'], 'recipe': evidence['recipe'],
        'mechanical_review': evidence['mechanical'], 'equipped_geometry_review': evidence['geometry'],
        'mechanical_passed': True, 'equipped_geometry_passed': geometry_ok,
        'media_manifest': evidence['media'], 'preview': preview, 'pixel_review': evidence['pixel-note'],
        'complete_native_loop': True, 'author_approved': False, 'installed': False,
        'scope': 'Fixed-chest arm-driven ground entry followed by complete lever, lift, short dump and empty recovery. Original full grasps and physical policy retained. Equipment contacts and author verdict remain open.',
        'reconstruction_inputs': [pin(value) for value in args.reconstruction_inputs]}
    authority_path = ROOT / 'art/hoplite/actions/DIG_CURRENT.json'
    authority = json.loads(authority_path.read_bytes())
    previous = authority.get('current_dig_candidate')
    if previous and previous['scene']['sha256'] != scene_sha:
        authority['previous_r36_ao_author_rejected_arm_thrust'] = previous
        authority['previous_r36_body_source'] = authority.get('unapproved_reusable_body_source')
    authority['latest_request'] = '2026-10-08: "He needs to thrust the shovel in with his arms more. Use the arms." Complete digging motion review remains authorized; original entire grasps stay fixed.'
    authority['current_dig_candidate'] = authority['current_motion'] = candidate
    authority['preview'], authority['manifest'] = preview, evidence['media']
    authority['verification'] = evidence['mechanical']
    authority['current_review_notes'] = evidence['pixel-note']['path']
    authority['current_direction_review'] = evidence['media']
    authority['author_approved'] = authority['installed'] = False
    authority['current_shared_dig_candidate'] = None
    for name, file in (('current_native_guard', 'guard_both_bind_hinge.py'),
                       ('current_native_motion_solver', 'native_both_motion_solver.py'),
                       ('current_native_motion_selection', 'native_both_motion_interior_solver.py')):
        authority[name] = pin(H.relative_to(ROOT) / 'reference' / file)
    authority['dig_motion_status'] = ('R37 D complete loop rendered from four directions: fixed chest/shoulders during actual soil penetration, right elbow extends and moves forward/down. All775 full/half saved mechanical samples pass; equipped surface checks remain open. Author motion acceptance, fill and game delivery pending.')
    authority['next_work'] = 'Review the exact R37 D full loop; resolve recorded equipment contacts and author motion feedback before shared acceptance or game export.'
    authority['active_full_motion_development'] = H.relative_to(ROOT).as_posix()
    authority['author_feedback']['active_chunk'] = 'R37 D arm-driven ground entry in a complete fixed-grip dig review'
    authority['author_feedback']['scope'] = 'Author requested more arm contribution in the full dig. Both entire source grasps, fingers, assets and physical caps remain protected; exact R37 D motion and equipment review remain pending.'
    authority['current_grip_study']['superseded_by'] = 'Protected p14 source grasps remain immutable. Current R37 D has a complete connected native loop and an arm-driven fixed-chest penetration interval; current_static_initial_pose remains the separate R36 both-bind seed. No new author motion acceptance is recorded.'
    authority['unapproved_reusable_body_source'] = pin(args.source_action)
    authority['unapproved_reusable_body_source_motion_verdict'] = 'AUTHOR_REVIEW_PENDING_R37_D'
    authority['limitations'] = [
        'Original fingers, rests, weights, meshes, materials, feet, joint caps and both complete hand-to-shovel matrices are protected.',
        'Native mechanics pass does not clear actual arm/coat/shield intersections. Full timeline surfaces and sampled pixels are separate evidence.',
        'The 6.45s clip is native review timing. Short dump, recovery timing, equipped human appearance and current action remain subject to author review.',
        'The dense skeletal source is CANDIDATE_UNAPPROVED, not accepted or retarget certified. Fill, game phase adaptation, sprites and installation remain open.'
    ]
    item_path = ROOT / 'PROJECT_WORK_ITEMS.json'
    items = json.loads(item_path.read_bytes())
    parent = next(row for row in rows(items) if row.get('id') == 'U-HOP')
    parent['current_parts'] = 'Installed appearance/movement/combat and historical p14 approvals retained. R37 D complete arm-driven fixed-grip dig review is pinned in DIG_CURRENT, with four-direction media and open equipment contacts. Author dig/fill acceptance remains open.'
    child = next(row for row in rows(items) if row.get('id') == 'U-HOP-02')
    child['status'] = 'open'
    child['evidence'] = (f'Author rejected R36 AO arm contribution: "Use the arms." R37 D full native {evidence["scene"]["path"]} SHA {scene_sha}; four-view loop {preview["path"]}. '
        f'All775 full/half mechanical samples pass; equipped geometry pass={geometry_ok}. Actual pressure keeps chest/shoulders steady, right elbow moves forward/down; both entire grasps and original assets/caps protected. '
        'Current receipts and unapproved reusable source in art/hoplite/actions/DIG_CURRENT.json. Equipment and author review, reverse fill, accepted shared bank and game delivery remain open; installed B4 unchanged.')
    authority_path.write_text(json.dumps(authority, indent=2) + '\n', encoding='utf-8')
    item_path.write_text(json.dumps(items, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'candidate': scene_sha, 'mechanical_passed': True,
        'equipped_geometry_passed': geometry_ok, 'author_approved': False, 'installed': False}))


if __name__ == '__main__':
    main()
