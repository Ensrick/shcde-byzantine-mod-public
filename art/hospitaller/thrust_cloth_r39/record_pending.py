"""Record a refused preflight honestly; there is no cloth candidate to approve."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
WORK = REPO / '_work/hospitaller-thrust-cloth-r39'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def main():
    inventory = WORK / 'source_inventory.json'
    preflight = WORK / 'seed_preflight/completed.json'
    source, gate = read(inventory), read(preflight)
    assert source['sha256'] == '8cdaa32ca45b73bde9d4396b5f4c804690b83897118c0c78cf6bdb504db3de54'
    assert gate['state'] == 'BLOCKED' and gate['child_launched'] is False
    checkpoint = dict(
        date='2026-12-08', issue='X-ORDERS-03', status='PENDING fresh garment bake; memory preflight refused',
        source=source['source'], source_sha256=source['sha256'],
        authority='art/hospitaller/deep_thrust_r35/author_verdict_20261016.json',
        inventory=dict(path=str(inventory), sha256=sha(inventory)),
        preflight=dict(path=str(preflight), sha256=sha(preflight), record=gate),
        actual_checks=['Read-only Blender5.2 source inventory; no save/simulation',
                       'Four production reserve-predicate unit tests; no native/pressure proof'],
        candidate=None, new_media=[], cloth_bake_started=False, renderer_started=False,
        source_only_proposals=['seed.py pattern extraction; not executed because preflight refused',
                               'CPU launcher; memory predicate tested, successful full job not qualified'],
        protected=['R35 body/grip/gear/materials/native limits/source and prior approvals',
                   'No game/runtime/install/UI/Downloads changes'],
        unresolved=['Fresh garment pattern/attachment validation, native simulation and contact QA',
                    'Frozen sample readback, six-view ON/OFF rendering and author verdict',
                    'Inherited donor-foot precision, other fits, joins/full bank/export/game'],
        review_storage='No new review directory/media created; render/storage Check not reached. No original assets removed.')
    write(HERE / 'pending_checkpoint.json', checkpoint)
    text = ('R39 thrust garments PENDING2026-12-08. Author requests preview; exact approved R35 source8cdaa32c '
            'found and read-only Blender5.2 garment/gear inventory completed. Proposed pattern-extraction child '
            'not launched: desktop memory guard requires18GiB physical/22GiB commit at launch; '
            f'measured {gate["initial_free_physical"] / 1024**3:.3f}GiB physical/'
            f'{gate["initial_free_commit"] / 1024**3:.3f}GiB commit. '
            'These are conservative job-specific limits, not author-specified RAM policy or a widened Cataphract hold. '
            'Four reserve-predicate tests pass; no fresh cloth bake, frozen candidate, render or GIF exists. '
            'Original body/grip/gear/materials/approvals preserved; inherited foot precision and all cloth/full-bank/game gates OPEN. '
            'No runtime/install/game/UI/Downloads changes. art/hospitaller/thrust_cloth_r39/pending_checkpoint.json.')
    board = REPO / 'PROJECT_WORK_ITEMS.json'
    item = next(i for parent in read(board)['deliverables'] for i in parent['items'] if i['id'] == 'X-ORDERS-03')
    assert item['status'] == 'open' and text not in item['evidence']
    old = '          "evidence": ' + json.dumps(item['evidence'], ensure_ascii=False) + ','
    new = '          "evidence": ' + json.dumps(item['evidence'] + ' ' + text, ensure_ascii=False) + ','
    assert board.read_text(encoding='utf-8').count(old) == 1
    acceptance = ' | Approve equipment/ready pose and complete one-handed sword/shield motions with baked garments, then verify all required native action coverage. |'
    checklist = 'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    old_row = next(line for line in (REPO / checklist).read_text(encoding='utf-8').splitlines() if line.startswith('| Thrust |'))
    new_row = old_row.replace('Fresh garments, inherited donor-foot precision gate,',
                             'R39 fresh garments PENDING2026-12-08: memory preflight refused before bake; thrust_cloth_r39/pending_checkpoint.json. Inherited donor-foot precision gate,')
    assert new_row != old_row
    whole = [str(path.relative_to(REPO)).replace('\\', '/') for path in sorted(HERE.iterdir())
             if (path.suffix in ('.py', '.md', '.json') or path.name == '.gitignore')
             and not path.name.startswith('commit_')]
    write(HERE / 'commit_pending_spec.json', dict(whole=whole, rows=[
        dict(path='PROJECT_WORK_ITEMS.json', text='', replace=[[old, new]]),
        dict(path='ISSUES.md', text='', replace=[[acceptance, ' ' + text + acceptance]]),
        dict(path=checklist, text='', replace=[[old_row, new_row]]),
        dict(path='WORK_LOG.md', text='2026-12-08 Sol X-ORDERS-03 ' + text)]))
    (HERE / 'commit_pending_message.txt').write_text('art: preserve R39 thrust source and refused cloth preflight\n', encoding='utf-8')
    print('PENDING checkpoint prepared; no cloth/render completion claimed')


if __name__ == '__main__':
    main()
