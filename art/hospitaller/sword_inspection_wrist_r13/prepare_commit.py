"""Commit only this correction and its owned delivery-board/notes rows."""
import argparse
import json
import subprocess
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--repo', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=False)
    folder = a.repo/'art/hospitaller/sword_inspection_wrist_r13'
    m = json.loads((folder/'manifest.json').read_text())
    assert m['issue'] == 'X-ORDERS-03' and m['status'].startswith('PROPOSED')
    board = json.loads(subprocess.check_output(['git', '-C', str(a.repo), 'show', 'HEAD:PROJECT_WORK_ITEMS.json']))
    parent = next(d for d in board['deliverables'] if d['id'] == 'X-ORDERS')
    item = next(d for d in parent['items'] if d['id'] == 'X-ORDERS-03')
    assert item['status'] == 'open'
    old = item['evidence']
    f = m['physical']
    extra = (' R13 PROPOSED2026-10-09: author asks inward wrist to see blade flat, not full R12 approval. '
        f'Native right-hand turn with corresponding gaze; R12 body-path error{f["source_body_path_error_degrees"]:.6f}deg, '
        f'held blade-face error{f["face_candidate_max_degrees"]:.2f}deg versus baseline{f["face_baseline_degrees"]:.2f}. '
        'Original fists/kit/joint limits/assets retained;481 fractional joints/mounts,97 held-face and25 surface phases. '
        'Fresh301-frame native cloth frozen; matched six-angle15fps ON/OFF full action in Downloads, '
        'decoded pixels/timing/helmet and actual chronology reviewed;9 receipt refusal/acceptance tests. '
        'Cloth contact/loop debt and author/full bank/other shields/rights/game remain OPEN. '
        'No sprites/runtime/install/game/desktop. art/hospitaller/sword_inspection_wrist_r13/manifest.json.')
    new = old+extra
    log = ('| 2026-10-09 | Sol (Codex, Hospitaller chat) | ~~Inspection wrist R13~~ | '
        'art/hospitaller/sword_inspection_wrist_r13/, own X-ORDERS-03 evidence | '
        f'PROPOSED inward blade-face turn: {f["face_baseline_degrees"]:.2f} to{f["face_candidate_max_degrees"]:.2f}deg; '
        'R12 body/fingers/kit and native limits preserved, exact rest return. '
        '481 joint/mount,97 held-face and25 surface phases; two real native rollback negatives/9 receipt checks. '
        'Fresh native301-frame cloth frozen, full six-view15fps ON-OFF GIFs and matched comparison in Downloads; '
        'decoded chronology/helmet/timing inspected. Cloth debt/author/full bank/game OPEN; no installation or desktop. |')
    design = ('## Hospitaller Inspection Wrist R13 (2026-10-09)\n'
        'During the one-handed inspection idle, turn the native right hand inward so the eyes '
        'can see the blade flat. This supersedes constant wrist orientation during the inspection '
        'only; approved sword-down rest and the complete R12 body path remain protected. '
        'Keep original fingers and physical hand-relative weapon mount. Continue matching '
        'cloak/mantle ON-OFF complete previews. Candidate and measured limits: '
        'art/hospitaller/sword_inspection_wrist_r13/manifest.json; author verdict pending.')
    approval = ('## Sword Inspection Wrist R13, 2026-10-09\n\n'
        'State: PROPOSED; complete idle approval pending.\n'
        'Author on R12: "Not bad, but he needs to turn his wrist inward, so he can see the flat of the blade".\n'
        'Not bad is partial feedback, not full action/cloth acceptance. R11 shown static appearance '
        'approval remains unchanged. New native hand/gaze correction, paired full-action '
        'publications and open cloth debt: sword_inspection_wrist_r13/manifest.json. No export or installation.')
    rows = [dict(path='PROJECT_WORK_ITEMS.json', text='', replace=[[json.dumps(old, ensure_ascii=False)[1:-1], json.dumps(new, ensure_ascii=False)[1:-1]]]),
            dict(path='ISSUES.md', text='', replace=[[old, new]]),
            dict(path='DESIGN.md', after=None, text=design),
            dict(path='art/hospitaller/APPROVALS.md', after=None, text=approval),
            dict(path='WORK_LOG.md', after='# Work log: who is editing what right now', text=log)]
    whole = sorted(path.relative_to(a.repo).as_posix() for path in folder.iterdir()
                   if path.suffix in ('.py', '.json', '.md'))
    (a.out/'spec.json').write_text(json.dumps(dict(whole=whole, rows=rows), indent=2)+'\n')
    (a.out/'message.txt').write_text('art(hospitaller): turn inspection wrist toward blade flat\n\n'
        'R13 from R12 aced34a282. Preserve native grasp, source fingers and R12 body path; '
        'smooth inward hand turn and gaze, exact rest return. Fresh native frozen cloth '
        'and paired six-angle previews. Author approval and cloth debt remain open; no install.\n\n'
        'Agent: Sol (ChatGPT Codex)\n')
    print('Prepared', len(whole), 'owned files and', len(rows), 'owned ledger rows')


if __name__ == '__main__':
    main()
