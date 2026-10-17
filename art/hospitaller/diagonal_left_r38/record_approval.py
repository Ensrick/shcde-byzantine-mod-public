"""Preserve the exact shown review and record scoped author approval."""
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PROJECT = Path('D:/CodexArtProjects/hospitaller-diagonal-left-r38')
REVIEW = Path('C:/CodexArtReviews/hospitaller-diagonal-left-r38')


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def main():
    checkpoint = json.loads((HERE / 'checkpoint.json').read_text(encoding='utf-8'))
    scene = Path(checkpoint['candidate'])
    assert sha(scene) == checkpoint['candidate_sha256']
    shown = Path(checkpoint['media'][0]['path'])
    expected = checkpoint['media'][0]['sha256']
    assert shown == REVIEW / 'diagonal_left_bare.gif' and sha(shown) == expected
    preserved = PROJECT / 'approved_review_20261017'
    preserved.mkdir(exist_ok=True)
    target = preserved / shown.name
    if target.exists():
        assert sha(target) == expected
    else:
        shutil.copy2(shown, target)
    assert sha(target) == expected
    receipt = dict(
        date='2026-10-17', issue='X-ORDERS-03', status='3D BODY PREVIEW APPROVED',
        author_quote='Good, next?', candidate=str(scene),
        candidate_sha256=checkpoint['candidate_sha256'], source_commit='f98712ae3e',
        shown_media=[dict(path=str(target), sha256=expected)],
        scope='Shown Heater1 body/equipment left-to-right descending diagonal and return to ready, original grasp. Not garments, other combinations, whole bank, export or game acceptance.',
        remaining=['Fresh baked cloak/mantle', 'Other shield/cosmetic fits',
                   'Action joins and game cadence', 'Full bank/export/in-game QA'],
        recommended_next='Fresh cloak/mantle pass on approved attacks, one at a time, starting with thrust; deaths and victory remain afterwards. No new animation authored by this metadata update.')
    write(HERE / 'author_verdict_20261017.json', receipt)
    evidence = ('R38 opposite diagonal fda32e65 3D BODY PREVIEW APPROVED2026-10-17; '
                'author: Good, next? Exact shown GIF7a905f6e preserved and scene hash verified; '
                'diagonal_left_r38/author_verdict_20261017.json. Approval covers shown Heater1 body/equipment '
                'left-to-right cut and ready return only. Fresh cloak/mantle, other fits, joins/full bank/export/game OPEN. '
                'Recommended next is fresh garments on approved attacks, starting with thrust; no new motion or installation in this approval record.')
    board = REPO / 'PROJECT_WORK_ITEMS.json'
    data = json.loads(board.read_text(encoding='utf-8'))
    item = next(i for parent in data['deliverables'] for i in parent['items'] if i['id'] == 'X-ORDERS-03')
    assert item['status'] == 'open' and evidence not in item['evidence']
    old = '          "evidence": ' + json.dumps(item['evidence'], ensure_ascii=False) + ','
    new = '          "evidence": ' + json.dumps(item['evidence'] + ' ' + evidence, ensure_ascii=False) + ','
    assert board.read_text(encoding='utf-8').count(old) == 1
    acceptance = ' | Approve equipment/ready pose and complete one-handed sword/shield motions with baked garments, then verify all required native action coverage. |'
    checklist = 'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    old_row = next(line for line in (REPO / checklist).read_text(encoding='utf-8').splitlines()
                   if line.startswith('| Opposite diagonal cut |'))
    new_row = ('| Opposite diagonal cut | R38 fda32e65 3D BODY PREVIEW APPROVED2026-10-17: '
               'author_verdict_20261017.json; shown Heater1 left-to-right body/equipment cut and ready recovery, '
               'exact scene/GIF preserved | Fresh cloak/mantle, other fits, joins/full bank/export/game OPEN |')
    spec = dict(whole=[str((HERE / name).relative_to(REPO)).replace('\\', '/') for name in
                       ('record_approval.py', 'author_verdict_20261017.json', 'README.md')],
                rows=[dict(path='PROJECT_WORK_ITEMS.json', text='', replace=[[old, new]]),
                      dict(path='ISSUES.md', text='', replace=[[acceptance, ' ' + evidence + acceptance]]),
                      dict(path=checklist, text='', replace=[[old_row, new_row]]),
                      dict(path='WORK_LOG.md', text='2026-10-17 Sol X-ORDERS-03 R38 approval metadata only. ' + evidence)])
    write(HERE / 'commit_approval_spec.json', spec)
    (HERE / 'commit_approval_message.txt').write_text('art: record scoped R38 diagonal body approval\n', encoding='utf-8')
    print('Verified exact scene/shown GIF and preserved approval evidence; whole bank remains OPEN')


if __name__ == '__main__':
    main()
