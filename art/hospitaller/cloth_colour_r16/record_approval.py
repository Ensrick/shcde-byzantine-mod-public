"""Pin the author's limited colour verdict; do not promote the full action bank."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--repo', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=False)
    folder = a.repo/'art/hospitaller/cloth_colour_r16'
    manifest = json.loads((folder/'manifest.json').read_text())
    candidate = manifest['material']
    assert sha(candidate['candidate']) == candidate['candidate_sha256']
    for media in manifest['media']:
        assert sha(media['path']) == media['sha256'] == sha(media['published'])
    commit = subprocess.check_output(['git', '-C', str(a.repo), 'rev-parse', '58e3e79d7c^{commit}']).decode().strip()
    verdict = dict(date='2026-10-10', state='3D-APPROVED; shown colour/material appearance only',
        author_words="Ok, that's good. What's next?", issue='X-ORDERS-03', issue_status='open',
        candidate_commit=commit, candidate=candidate['candidate'], candidate_sha256=candidate['candidate_sha256'],
        scope=['Shown R16 red dye and cloak/coat colour balance', 'Charcoal comparison presentation'],
        native_rgb_unchanged=True, black_policy_unchanged=True, red_linear_gain=1.40, outer_linear_gain=1.12,
        proposal_manifest_sha256=sha(folder/'manifest.json'), media=manifest['media'],
        not_approved=['New R14 quiet motion or all cloth contacts', 'Complete one-handed action bank',
            'Every alternate cosmetic/material combination', 'Export/runtime/game acceptance'],
        installation='NONE; documentation-only verdict record; no scene/media/runtime changes')
    (folder/'author_verdict_r16.json').write_text(json.dumps(verdict, indent=2)+'\n')
    board = json.loads(subprocess.check_output(['git', '-C', str(a.repo), 'show', 'HEAD:PROJECT_WORK_ITEMS.json']))
    item = next(x for parent in board['deliverables'] if parent['id'] == 'X-ORDERS'
        for x in parent['items'] if x['id'] == 'X-ORDERS-03')
    assert item['status'] == 'open'
    old = item['evidence']
    new = old+(' R16 shown colour/material appearance 3D-APPROVED2026-10-10: author "Ok, that\'s good. '
        'What\'s next?" Exact candidate commit58e3e79d7c, scene/media hashes pinned in '
        'art/hospitaller/cloth_colour_r16/author_verdict_r16.json. Approval is limited to shown red dye/'
        'cloak-coat colour balance and charcoal comparison; no quiet-motion/all cloth/full bank/alternate '
        'combinations/export/game approval inferred. X-ORDERS-03 remains OPEN. Documentation only.')
    log = ('| 2026-10-10 | Sol (Codex, Hospitaller chat) | ~~R16 colour verdict~~ | '
        'art/hospitaller/cloth_colour_r16/ approval record and own ledger rows | 3D-APPROVED shown '
        'R16 colour/material appearance; author "Ok, that\'s good. What\'s next?" Exact58e3e79d7c scene/'
        'media hashes verified/pinned. Existing proposals/scenes/GIFs unchanged. X-ORDERS-03/action/'
        'cloth/full-bank/game remain OPEN. Documentation only, no new animation or installation. |')
    approval = ('## R16 Colour Author Verdict, 2026-10-10\n\n'
        'Author: "Ok, that\'s good. What\'s next?" Shown R16 colour/material appearance at commit '
        '`'+commit+'` is 3D-APPROVED: small red lift and cloak/coat colour balance shown on charcoal. '
        'Exact scene and verified shown-media hashes: cloth_colour_r16/author_verdict_r16.json. '
        'Approval does not extend to new quiet motion, all cloth contacts, alternate combinations, '
        'the full one-handed action bank or game integration. X-ORDERS-03 OPEN; original proposal '
        'receipts retained. No source/media or installation changes.')
    design = ('## Hospitaller R16 Colour Approval (2026-10-10)\n'
        'Keep the shown R16 colour pass: author "Ok, that\'s good." Native red gain1.40 and '
        'outer balance1.12 are approved in the shown material appearance, with native RGB/deep-black '
        'policy retained. Exact scope/hashes: art/hospitaller/cloth_colour_r16/author_verdict_r16.json. '
        'Further action/cloth/export/game review remains separate.')
    rows = [dict(path='PROJECT_WORK_ITEMS.json', text='', replace=[[
            json.dumps(old, ensure_ascii=False)[1:-1], json.dumps(new, ensure_ascii=False)[1:-1]]]),
        dict(path='ISSUES.md', text='', replace=[[old, new]]),
        dict(path='WORK_LOG.md', after='# Work log: who is editing what right now', text=log),
        dict(path='DESIGN.md', after=None, text=design),
        dict(path='art/hospitaller/APPROVALS.md', after=None, text=approval)]
    whole = ['art/hospitaller/cloth_colour_r16/'+name for name in
        ('README.md', 'record_approval.py', 'author_verdict_r16.json')]
    (a.out/'spec.json').write_text(json.dumps(dict(whole=whole, rows=rows), indent=2)+'\n')
    (a.out/'message.txt').write_text('record(hospitaller): approve shown R16 cloth colours\n\n'
        'Author: "Ok, that\'s good. What\'s next?" Pin58e3e79d7c candidate and verified media hashes. '
        'Limited colour/material appearance approval; action/cloth/full bank/game stay open. '
        'Documentation only; preserve original scenes/proposals/media, no installation.\n\n'
        'Agent: Sol (ChatGPT Codex)\n')
    print('PINNED SCOPED AUTHOR COLOUR VERDICT', commit, candidate['candidate_sha256'])


if __name__ == '__main__':
    main()
