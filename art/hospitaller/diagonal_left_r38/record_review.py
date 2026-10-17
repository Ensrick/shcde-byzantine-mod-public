"""Freeze exact body-review evidence and prepare only owned ledger edits."""
import hashlib
import json
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PROJECT = Path('D:/CodexArtProjects/hospitaller-diagonal-left-r38')
BODY = PROJECT / 'body_d'
REVIEW = Path('C:/CodexArtReviews/hospitaller-diagonal-left-r38')


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def main():
    build = read(BODY / 'build.json')
    recipe = read(BODY / 'recipe.json')
    for name, source in recipe['scripts'].items():
        assert source == (HERE / name).read_text(encoding='utf-8'), name
    for field in ('candidate', 'source'):
        assert sha(Path(build[field])) == build[field + '_sha256']
    names = ('audit_motion', 'audit_protection', 'audit_dense', 'regression', 'review_readback')
    records = {name: read(BODY / (name + '.json')) for name in names}
    for name, record in records.items():
        assert record['candidate_sha256'] == build['candidate_sha256'], name
        assert record['status'].startswith('PASS'), name
    motion, protection, regression = [records[name] for name in names[:2] + ('regression',)]
    assert motion['diagonal']['passed'] and not motion['failures']
    assert motion['samples'] == 305 and records['audit_dense']['samples'] == 609
    assert not protection['allowed_translation_changes'] and protection['foot_support_passed']
    assert all(row['rejected'] for row in protection['negative_native_fixtures'])
    assert regression['candidate']['passed'] and not regression['overhead_control']['passed']
    assert regression['failed_contact_frames'] == 13 and regression['current_contact_frames'] == 0
    assert len(regression['fixtures']) == 4 and all(row['rejected'] for row in regression['fixtures'])
    gif = REVIEW / 'diagonal_left_bare.gif'
    assert sha(gif) == records['review_readback']['gif_sha256']
    with Image.open(gif) as image:
        assert image.n_frames == 39
    for row in records['review_readback']['sheets']:
        assert sha(Path(row['path'])) == row['sha256']
    for path in ('render', 'proof', 'donor/frames', 'donor/labelled'):
        assert not (REVIEW / path).exists(), path
    evidence_names = ('recipe',) + names + ('render_review', 'media_review', 'sheets_review')
    evidence = {name: dict(path=str(BODY / (name + '.json')),
                          sha256=sha(BODY / (name + '.json'))) for name in evidence_names}
    checkpoint = dict(
        date='2026-10-16', issue='X-ORDERS-03',
        status='PROPOSED opposite diagonal body review; author verdict pending',
        candidate=build['candidate'], candidate_sha256=build['candidate_sha256'],
        source=build['source'], source_sha256=build['source_sha256'],
        source_approval='art/hospitaller/whole_arm_overhead_r37/author_verdict_20261016.json',
        reference='KayKit CC0 Knight60428e3a, original 1H_Melee_Attack_Slice_Diagonal; five-angle overview and all13 front/right samples inspected; adult adaptation, not donor fidelity.',
        evidence=evidence, diagonal=regression['candidate'],
        equipped_samples=305, equipped_contact_failures=0, dense_joint_samples=609,
        native_negative_fixtures=3, classifier_only_negative_fixtures=4,
        actual_failed_contact_control=dict(candidate_sha256=regression['failed_contact_candidate_sha256'],
                                         failed_contact_phases=13, current_failed_phases=0),
        approved_overhead_direction_negative_control=regression['overhead_control'],
        maximum_half_frame_degrees=motion['maximum_half_frame_degrees'],
        maximum_mount_error=motion['maximum_mount_matrix_error'],
        source_foot_error=protection['maximum_source_foot_position_error'],
        protected_raw_error=protection['maximum_protected_raw_control_difference'],
        ready_world_return_error=motion['recovery_world_error'],
        media=[dict(path=str(gif), sha256=sha(gif))],
        inspected='All six39-frame native game-RGB chronological sheets and raised145/mid155/finish161 equipment frames; single-agent self-review, not full-speed playback. GIF decoding/timing/framing checked separately.',
        open=['Author body/elbow/effort/timing verdict', 'Fresh baked cloak/mantle',
              'Other shield/cosmetic fits', 'Action joins/full bank/export/game'],
        no_changes=['Original grip/fingers/equipment/materials/rest skeleton/native bounds',
                    'Approved R37 action/source and feet', 'Runtime/install/Steam/desktop/Downloads'],
        storage='Retention and0.5GiB Check passed; verified full-frame render/composite/reference intermediates removed using checked literal paths; editable scene/recipes/audits outside disposable roots.')
    write(HERE / 'checkpoint.json', checkpoint)
    write(REVIEW / 'delivery.json', dict(candidate_sha256=build['candidate_sha256'],
          media=checkpoint['media'], raw_intermediates_removed=True,
          readback=str(BODY / 'review_readback.json'), sheets=records['review_readback']['sheets']))
    text = ('R38 fda32e65 PROPOSED opposite diagonal body review2026-10-16. '
            'Left-shoulder-to-low-right whole-arm cut, bounded spine/head coordination and exact ready return; '
            'original grasp/fingers/assets/native bounds and approved R37 source/feet preserved. '
            '305 equipped quarter samples/contact0,609 eighth-frame native joints PASS; '
            'upper-arm120.816358deg, hand descent2.104120/lateral1.409477; '
            'speed14.004947deg/half-frame, mount3.8147e-6, source feet/protected raw/ready return0. '
            'Actual B13 helmet-contact phases RED/current0 GREEN; three native negatives, four classifier-only negatives and approved-overhead direction control checked. '
            'All39 phases/six native RGB chronological views and GIF readback inspected; raw intermediates removed. '
            'Author verdict, fresh garments/other fits/joins/full bank/export/game OPEN; nothing installed. '
            'art/hospitaller/diagonal_left_r38/checkpoint.json.')
    board = REPO / 'PROJECT_WORK_ITEMS.json'
    item = next(i for parent in read(board)['deliverables'] for i in parent['items'] if i['id'] == 'X-ORDERS-03')
    assert item['status'] == 'open' and text not in item['evidence']
    old = '          "evidence": ' + json.dumps(item['evidence'], ensure_ascii=False) + ','
    new = '          "evidence": ' + json.dumps(item['evidence'] + ' ' + text, ensure_ascii=False) + ','
    assert board.read_text(encoding='utf-8').count(old) == 1
    acceptance = ' | Approve equipment/ready pose and complete one-handed sword/shield motions with baked garments, then verify all required native action coverage. |'
    checklist = 'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    old_check = next(line for line in (REPO / checklist).read_text(encoding='utf-8').splitlines()
                     if line.startswith('| Opposite diagonal cut |'))
    new_check = ('| Opposite diagonal cut | R38 fda32e65 PROPOSED2026-10-16: left shoulder to low right, '
                 'whole arm/spine turn, original grasp and ready return;305 equipped samples/contact0,609 dense native joints, '
                 'six-angle39-phase RGB; diagonal_left_r38/checkpoint.json | '
                 'Author body/timing verdict; fresh garments, other fits, joins/full bank/export/game OPEN |')
    whole = [str(path.relative_to(REPO)).replace('\\', '/') for path in sorted(HERE.iterdir())
             if (path.suffix in ('.py', '.md', '.json') or path.name == '.gitignore')
             and not path.name.startswith('commit_')]
    spec = dict(whole=whole, rows=[
        dict(path='PROJECT_WORK_ITEMS.json', text='', replace=[[old, new]]),
        dict(path='ISSUES.md', text='', replace=[[acceptance, ' ' + text + acceptance]]),
        dict(path=checklist, text='', replace=[[old_check, new_check]]),
        dict(path='WORK_LOG.md', text='2026-10-16 Sol X-ORDERS-03 ' + text)])
    write(HERE / 'commit_spec.json', spec)
    (HERE / 'commit_message.txt').write_text('art: review opposite diagonal sword and shield body R38\n', encoding='utf-8')
    print('Verified R38 body evidence and exact owned ledger edits; author verdict OPEN')


if __name__ == '__main__':
    main()
