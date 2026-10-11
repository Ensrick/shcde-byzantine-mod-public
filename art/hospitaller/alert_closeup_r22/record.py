"""Record inspection only; never promote the unchanged R21 animation as fixed."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from compose import sha

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / 'foot_walk_r18'))
from prepare_record import read, write

CLAIM = '2026-10-11 Sol CLAIM Hospitaller R22 alert close-up investigation: own art/hospitaller/alert_closeup_r22 and exact X-ORDERS-03/checklist evidence rows. Author reports R21 alert flicker and sprint head tilted too far down; preserve all R21 scenes/media. Render higher-resolution native-material complete alert close-ups and inspect sprint head without changing motion, gear, cloth, lighting or appearance. Distinguish source motion from transport/sampling; no claimed correction or runtime/install/game/desktop.'

p = argparse.ArgumentParser()
p.add_argument('--root', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
a.out.mkdir(parents=True, exist_ok=False)
old = read(HERE.parent / 'foot_carry_mantle_r21/manifest.json')
for action in old['actions'].values():
    assert sha(REPO / action['candidate']['path']) == action['candidate']['sha256']
    assert all(sha(REPO / x['published']) == x['sha256'] for x in action['previews'])
root = a.root
media = root / 'alert_media_c'
render = read(root / 'alert_render_c/render.json')
composition = read(media / 'composition.json')
verified = read(media / 'published.json')
h = old['actions']['alert']['candidate']['sha256']
assert render['candidate_sha256'] == composition['candidate_sha256'] == verified['candidate_sha256'] == h
assert len(render['frames']) == len(verified['samples']) == 97
assert render['views'] == ['front', 'right'] and render['states'] == ['clothed']
assert render['samples'] == 64 and not render['live_physics'] and render['cloth_baked']
assert len(verified['published']) == 3
assert all(sha(x['path']) == x['sha256'] for x in verified['published'])
sheets = sorted(media.glob('decoded_chronology_*.jpg'))
assert len(sheets) == 9
notes = dict(
    candidate_sha256=h, reviewer='Codex self-review, not independent review',
    opened_evidence=[dict(path=str(x), sha256=sha(x), opened=True,
                         views=['front', 'right'], indices=[i*12, min(i*12+11, 96)]) for i, x in enumerate(sheets)],
    opened_stills=[dict(path=str(media / x), sha256=sha(media / x)) for x in
                   ('Crusader_Alert_Closeup_R22_048.png', 'decoded/frame_084.png')],
    observations=[
        'All97 decoded phases opened as nine chronology pages, both fixed upper-body views; same source-speed idle and sword-side carry.',
        'Cloth flap visibly crosses the shield front from roughly2.75seconds and is prominent at3.50seconds; present in native RGB and decoded MP4.',
        'Late-loop right-shoulder chainmail patches become visible through the mantle; actual source garment overlap, not evidence of a corrected cloth fit.',
        'Sprint original GIF first-phase side/game views show the reported downward head tilt; full sprint correction/review not performed.',
        'Camera trials: first portrait framing cropped held gear; wider landscape trial underused frame; selected landscape upper-body framing keeps blade/held gear visible while cropping lower body.'
    ],
    unresolved=[
        'Exact garment/collider/solver cause of overlap and any other author-observed flicker not yet isolated. No clipping/flicker fix claimed.',
        'Native cloth contacts and loop seams remain the R21 unresolved debt.',
        'Sprint head motion remains unchanged and correction pending.',
        'Source/decoded chronology review is not continuous playback or author acceptance; lower-body/game/alternate combinations not newly certified.'
    ])
write(HERE / 'review_notes.json', notes)
receipts = [root / 'alert_render_c/render.json', media / 'composition.json', media / 'video.json', media / 'published.json']
write(HERE / 'manifest.json', dict(
    date='2026-10-11', issue='X-ORDERS-03', state='INSPECTION ONLY; reported defects unresolved',
    author_report=read(HERE / 'review_request.json'), source=old['actions']['alert']['candidate'],
    sprint_source=old['actions']['sprint']['candidate'],
    allowed_changes=['Read-only camera framing/resolution/samples and RGB MP4 transport.'],
    unchanged=['Source scenes/media', 'Body/gear motion and grasps', 'Frozen native cloth and clock', 'Materials/team tint and sprite lighting'],
    source_hashes_verified=True, motion_changed=False, simulation_run=False,
    camera=dict(ortho_scale=5.2, target=[0, -.25, 3.2], size=render['dimensions'], views=render['views'], intentional_crop='Lower body/hem.'),
    rendering=dict(engine=render['engine'], samples=render['samples'], preview_fps=24, phases=97, native_start=121, native_end=241),
    receipts=[dict(path=str(x), sha256=sha(x)) for x in receipts],
    previews=verified['published'], decoded_transport=dict(maximum_mean_rgb_error=verified['maximum_mean_rgb_error'], limitation=verified['limitation']),
    visual_review=notes, source_code={x.name:sha(x) for x in HERE.glob('*.py')},
    limitations=notes['unresolved'], no_runtime_install_game_desktop=True))
board = json.loads(subprocess.check_output(['git', '-C', str(REPO), 'show', 'HEAD:PROJECT_WORK_ITEMS.json']))
item = next(i for parent in board['deliverables'] if parent['id']=='X-ORDERS' for i in parent['items'] if i['id']=='X-ORDERS-03')
assert item['status'] == 'open'
old_evidence = item['evidence']
extra = (' Author R21 visual review2026-10-11 reports alert flicker and excessively downward sprint head. '
         'R22 INSPECTION ONLY: exact unchanged frozen R21 alert, complete front/right upper-body Cycles64 close-up at24fps in Downloads, '
         'native tint retained;97 encoded/decoded frames and RGB transport checked, all decoded chronology opened. '
         'Visible late-loop cloth flap across shield and right-shoulder chainmail through mantle persist; exact solver cause not isolated. '
         'Sprint head unchanged/correction pending. art/hospitaller/alert_closeup_r22/manifest.json. '
         'No motion/cloth correction, source approval, export/runtime/install/game/desktop claim; all original R21/R19/R16 records preserved.')
rows = [
    dict(path='PROJECT_WORK_ITEMS.json', text='', replace=[[json.dumps(old_evidence, ensure_ascii=False)[1:-1], json.dumps(old_evidence+extra, ensure_ascii=False)[1:-1]]]),
    dict(path='ISSUES.md', text='', replace=[[old_evidence, old_evidence+extra]]),
    dict(path='WORK_LOG.md', text='', replace=[[CLAIM, '~~'+CLAIM+'~~']]),
    dict(path='WORK_LOG.md', after=None, text='2026-10-11 Sol R22 RESULT: complete unchanged-R21 alert close-up INSPECTION in Downloads, front/right native Cycles64 at24fps;97 video frames fully decoded/readback checked and chronology self-reviewed. Visible cloth/shield and mantle/shoulder overlaps persist, exact cause open. Sprint head correction pending. Source/media hashes retained; no animation/cloth fix or runtime/install/game/desktop. art/hospitaller/alert_closeup_r22/manifest.json; claim released.'),
    dict(path='art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md', text='', replace=[
        ['| Combat-ready idle | R20 carry REJECTED; R21 corrected sword-side up/out carry and secured native mantle, complete paired six-angle review PROPOSED; foot_carry_mantle_r21/manifest.json; R17 historical entry/cut preserved | Author verdict; cloth contacts/periodic seam; entry/exit and attack joins |',
         '| Combat-ready idle | R20 carry REJECTED; R21 carry/fastening preserved but author reports flicker; R22 unchanged-motion front/right close-up INSPECTION, alert_closeup_r22/manifest.json; R17 historical entry/cut preserved | Visible mantle/shield and shoulder overlaps; exact flicker cause; cloth contacts/periodic seam; entry/exit and attack joins; author verdict |'],
        ['| Run/sprint | R20 carry/fastening REJECTED; R21 retained genuine Sprint_Loop with corrected sword-side carry and paired mantle fastening, complete ON/OFF review PROPOSED; foot_carry_mantle_r21/manifest.json | Author verdict; cloth contacts/periodic seam; runtime travel and joins |',
         '| Run/sprint | R20 carry/fastening REJECTED; R21 retained Sprint_Loop, sword-side carry and paired mantle fastening; author reports head tilted too far down, R22 inspection record preserves unchanged source | Head-angle correction and author verdict; cloth contacts/periodic seam; runtime travel and joins |']])
]
whole = [str(x.relative_to(REPO)).replace('\\', '/') for x in HERE.iterdir() if x.suffix in ('.py', '.md', '.json')]
write(a.out / 'spec.json', dict(whole=whole, rows=rows))
(a.out / 'message.txt').write_text('art(hospitaller): inspect alert idle in native close-up\n\nUnchanged R21 motion; reported flicker and sprint head remain open.\n\nAgent: Sol (ChatGPT Codex)\n')
print('R22 INSPECTION RECORD PREPARED', len(whole))
