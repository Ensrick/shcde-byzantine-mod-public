"""Record rejection/candidate status without erasing approved source actions."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def write(path,data):path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')

review=read(UNIT/'CURRENT_REVIEW.json')
review['current_candidate_note']='R48 remains the protected appearance checkpoint and R51/R53 remain source-motion approved. R67 / 0.1.48 is installed, but its sparse/reversed native melee playback was rejected on 2026-10-07. Dense R68 playback is a review candidate; no new deployment.'
review['staged_export_r67']['native_review']='author_rejected_choppy_sparse_reversed_melee_playback_2026-10-07'
review['staged_export_r67']['author_words']=[
    "That is supper choppy. Why does he shop like 3x vertically? Where's' the horizontal chop? Why so few frames of attack?",
    'I see the horizontal wne too. These are super choppy and very low framerate',
    'Make sure we harden our process against this failure']
review['staged_export_r68']={
    'state':'candidate_pending_author_playback_review','installed':False,
    'recipe':'game_ready_r68/README.md','chop':{'phases':64,'duration_s':1.6},
    'sweep':{'phases':88,'duration_s':2.2},'pose_hz':40,
    'sources':'unchanged approved R51/R53 actions',
    'previews':'D:/CodexArtReviews/sentinel_game_ready_r68',
    'review_facings':[3,1,2,7],'review_patterns':1,
    'release_gate':'game_ready_r68/release_preflight.ps1',
    'remaining':'Author playback review, full eight-facing/seven-pattern export, frozen scoped release/preservation checks, installation and author game test.'}
write(UNIT/'CURRENT_REVIEW.json',review)
check=read(UNIT/'ANIMATION_CHECKLIST.json')
check['work_state']['status']='R67 / 0.1.48 remains installed, but author rejected its sparse/reversed melee playback. Dense R68 candidate preserves approved R51/R53 source motion; 64/88 frames at 40 Hz, author playback review pending. Shared dig deferred.'
check['work_state']['runtime_correction']='game_ready_r68/README.md'
check['work_state']['rejected_playback']='game_ready_r67/README.md'
write(UNIT/'ANIMATION_CHECKLIST.json',check)
prefix='''**2026-10-07 playback correction:** the author rejected R67 melee as choppy,
sparse and apparently repeating vertical chops. R67 / 0.1.48 remains installed;
its earlier source-motion approvals do not approve that native playback.
[R68](game_ready_r68/README.md) is a dense 64-frame overhead / 88-frame horizontal
candidate at 40 fps, with complete recovery and a compiled-selector review trace.
Playback review is pending; no replacement installation has occurred. New
release checks reject reversed/sparse/accelerated actions and require explicit
playback approval plus full eight-facing/seven-pattern coverage.

'''
for name in ('ANIMATION_CHECKLIST.md','CODEX_HANDOFF_2026-10-07.md'):
    path=UNIT/name;text=path.read_text(encoding='utf-8');heading,body=text.split('\n',1)
    if prefix.strip() not in text:path.write_text(heading+'\n\n'+prefix+body.lstrip('\n'),encoding='utf-8')
