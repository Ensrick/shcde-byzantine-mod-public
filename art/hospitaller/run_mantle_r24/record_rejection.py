"""Preserve the exact run rejection and append only its owned ledger rows."""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OLD_ROW = '| Run/sprint | R23 Head-only small raise PROPOSED; R21 Sprint_Loop, other bone channels, gear and both frozen garments unchanged; complete six-angle ON/OFF; alert_mantle_run_head_r23/manifest.json | Author verdict; cloth contacts/periodic seam; runtime travel and joins |'
NEW_ROW = '| Run/sprint | R23 RUN garments REJECTED2026-10-12 for mantle/shield and both-shoulder clipping; original raised-head gait/equipment retained. R24 actual-surface RED reproduction and separate native mantle investigation; run_mantle_r24/author_verdict_r23_run.json. R23 alert not yet reviewed | Correct run mantle contacts; complete equipped visual review and author verdict; periodic seam; runtime travel and joins |'


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def portable(value):
    if isinstance(value, str) and Path(value).is_absolute():
        try:
            return os.path.relpath(value, REPO).replace('\\', '/')
        except ValueError:
            return Path(value).as_posix()
    if isinstance(value, dict):
        return {k: portable(v) for k, v in value.items()}
    if isinstance(value, list):
        return [portable(v) for v in value]
    return value


def write(path, value):
    Path(path).write_text(json.dumps(portable(value), indent=2)+'\n', encoding='utf-8')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=False)
    r23 = json.loads((HERE.parent/'alert_mantle_run_head_r23/manifest.json').read_text())
    failed = r23['actions']['sprint']
    scene = REPO/failed['candidate']['path']
    video = next(x for x in failed['previews'] if x['path'].endswith('.mp4'))
    assert sha(scene) == failed['candidate']['sha256']
    assert sha(REPO/video['path']) == video['sha256']
    baseline = json.loads((a.root/'baseline.json').read_text())
    job = json.loads((a.root/'baseline_job/completed.json').read_text())
    assert job['state'] == 'SUCCEEDED' and job['exit_code'] == 0
    assert baseline['source_sha256'] == sha(scene) and not baseline['upper_arm_and_shield_clear']
    receipts = [a.root/'baseline.json', a.root/'baseline_job/completed.json', a.root/'baseline_job/producer.log']
    write(HERE/'author_verdict_r23_run.json', dict(date='2026-10-12', issue='X-ORDERS-03', state='REJECTED RUN GARMENTS',
        author_report="The mantle is clipping with the shield and the model's shoulder's clip through the mantle.",
        author_clarification="the run preview, I didn't look at the alert",
        source_commit='495a655791', failed_scene=failed['candidate'], failed_video=video,
        scope='Run mantle/shoulder/shield failure only; R23 alert remains unreviewed, no approval or rejection inferred.',
        protected='Exact raised-head R23 run motion, equipment, native colour, wind and old media; no deployment.',
        red_result=dict(samples=len(baseline['rows']), collision_mask=baseline['collision_mask'],
            maximum_left_pairs=max(x['upper_arm_shoulders']['Left']['pairs'] for x in baseline['rows']),
            maximum_right_pairs=max(x['upper_arm_shoulders']['Right']['pairs'] for x in baseline['rows']),
            maximum_shield_pairs=max(sum(v['pairs'] for v in x['shield'].values()) for x in baseline['rows'])),
        evidence=[dict(path=str(x), sha256=sha(x)) for x in receipts],
        installation='Not applicable; source-preview correction only. No game/install/log changes.',
        candidate_status='Fresh native run mantle is an unverified trial; do not promote from the alert result.'))
    board = json.loads(subprocess.check_output(['git', '-C', str(REPO), 'show', 'HEAD:PROJECT_WORK_ITEMS.json']))
    item = next(x for parent in board['deliverables'] if parent['id'] == 'X-ORDERS' for x in parent['items'] if x['id'] == 'X-ORDERS-03')
    assert item['status'] == 'open'
    old = item['evidence']
    extra = (' R23 RUN garments REJECTED2026-10-12: author reports mantle/shield and shoulder breakthrough, clarifies run only; alert not viewed. '
        'Exact R23 head-only scene/media preserved. R24 actual equipped RED reproduces both weighted upper-arm/shoulder and shield contacts; inherited456-point exclusion omits most affected mantle faces. '
        'Separate native run mantle correction pending, preserve current body/head/gait/gear/colour/wind/cloak. art/hospitaller/run_mantle_r24/author_verdict_r23_run.json. No export/runtime/install/game/desktop.')
    rows = [dict(path='PROJECT_WORK_ITEMS.json', text='', replace=[[json.dumps(old)[1:-1], json.dumps(old+extra)[1:-1]]]),
        dict(path='ISSUES.md', text='', replace=[[old, old+extra]]),
        dict(path='art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md', text='', replace=[[OLD_ROW, NEW_ROW]])]
    write(a.out/'spec.json', dict(whole=[str(x.relative_to(REPO)).replace('\\','/') for x in HERE.iterdir() if x.suffix in ('.py','.md','.json')], rows=rows))
    (a.out/'message.txt').write_text('record(hospitaller): record rejected run mantle surfaces\n\nR23 run retains the old cloth and is rejected for clipping.\nAlert not reviewed; preserve all prior source and media.\nActual two-sided shoulder and shield RED reproduction retained.\n\nAgent: Sol (ChatGPT Codex)\n')
    print('R24 RUN REJECTION PREPARED', flush=True)


if __name__ == '__main__':
    main()
