"""Record this reviewed candidate and preserve historical approvals."""
import hashlib,json,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1];REPO=UNIT.parents[1]
ROOT=Path('D:/CodexArtReviews/sentinel_axe_varangian_r69')
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n',encoding='utf-8')
fit=read(ROOT/'fitted.json');fit['source']='art/varangian/review/sword_backswing_r4/Varangian_Sword_Backswing_R4.blend'
write(HERE/'fitted.json',fit);write(HERE/'audit.json',read(ROOT/'audit.json'))
receipt=read(ROOT/'review_receipt.json')
assert receipt['agent_pixel_review']!='pending','Finish pixel inspection before recording evidence'
write(HERE/'review_receipt.json',receipt)
inputs={}
for name,record in read(UNIT/'game_ready_r68/review_inputs.json')['inputs'].items():
    if name.startswith('art/sentinel/game_ready_r68/') or name.startswith('runtime/') or name.startswith('tools/'):continue
    p=Path(name);p=p if p.is_absolute() else REPO/p
    assert sha(p)==record['sha256'],('protected input changed',name)
    inputs[name]=record
for p in [REPO/fit['source'],Path(fit['candidate']),*HERE.glob('*.py'),HERE/'run.ps1',HERE/'README.md',HERE/'fitted.json',HERE/'audit.json',HERE/'review_receipt.json']:
    name=p.relative_to(REPO).as_posix() if p.is_relative_to(REPO) else p.as_posix()
    inputs[name]={'sha256':sha(p)}
write(HERE/'review_inputs.json',{'state':'candidate_pending_author_review','inputs':inputs,'installed':False})
replacement={'state':'candidate_pending_author_review','installed':False,'recipe':'review/axe_varangian_r69/README.md',
    'source_action':fit['source_action'],'source_sha256':fit['source_sha256'],
    'candidate_action':fit['candidate_action'],'candidate_sha256':fit['candidate_sha256'],
    'preview':receipt['preview'],'frames':64,'duration_s':1.6,'pose_hz':40,
    'author_direction':'The swing attack was updated on the Varangian for the vertical attack, use that animation instead.',
    'horizontal':'R53 retained','remaining':receipt['release_remaining']}
p=UNIT/'CURRENT_REVIEW.json';d=read(p)
d['current_candidate_note']='R48 remains the protected appearance checkpoint. R67 / 0.1.48 remains installed with rejected sparse melee playback. R69 replaces the pending vertical source with approved Varangian R4 motion; Sentinel transfer/native playback author review pending. R53 horizontal and dense 40 Hz playback remain selected.'
d['request']=replacement['author_direction'];d['vertical_replacement_r69']=replacement
d['staged_export_r68']['state']='superseded_vertical_source_change'
d['staged_export_r68']['remaining']='R69 vertical replacement is pending review; regenerate guard joins and freeze new inputs before release. Existing R68 horizontal and clock are retained; historical frozen R68 package is unchanged.'
write(p,d)
p=UNIT/'ANIMATION_CHECKLIST.json';d=read(p);row=next(r for r in d['rows'] if r['id']=='melee_swing')
row['vertical_replacement']=replacement
row['status']='vertical_replacement_pending_author_review_horizontal_approved_3d'
row['selected_primary_action']=fit['candidate_action']
row['original_primary_approval_status']='author_approved_3d_historical'
row['note']='Original R51 overhead and R53 horizontal 3D approvals are retained as historical evidence. Current author direction selects Varangian R4 overhead transferred in R69; this Sentinel transfer is pending review. R53 horizontal is unchanged.'
row['sprite_stage']='R67 installed playback rejected; R69 vertical replacement review pending, 64 frames/1.6 seconds. R53 horizontal retains R68 dense 88-frame candidate.'
d['work_state']['status']='R67 / 0.1.48 remains installed with rejected melee playback. R69 transfers approved Varangian R4 overhead to Sentinel, pending author review at 40 Hz. R53 horizontal retained; refresh source freeze and guard joins before release. Shared dig deferred.'
d['work_state']['vertical_replacement']='review/axe_varangian_r69/README.md';write(p,d)
p=UNIT/'ANIMATION_CHECKLIST.md';data=p.read_bytes()
addition=b'\nCurrent vertical replacement (2026-10-07): the author selected the updated Varangian R4 overhead. R69 transfers that complete 1.6-second action to Sentinel with 64 native frames at 40 Hz. Sentinel transfer/playback approval is pending. Original R51 approval remains historical; R53 horizontal is retained. R68 source freeze and both guard transitions must be refreshed before release. No new installation. See review/axe_varangian_r69/README.md.\n'
if addition.strip() not in data:p.write_bytes(data+addition)
p=UNIT/'CODEX_HANDOFF_2026-10-07.md';data=p.read_bytes()
addition=b'\n## Current vertical source replacement R69 (2026-10-07)\n\nThe author requested the updated Varangian vertical attack. R69 uses approved Varangian_R4_Deep_Overhead_Backswing, active frames 25-73 (1.6 seconds), on the protected Sentinel/current kit. Original fists and all mesh vertices are preserved; axe bit roll and round shield seat are fitted. Four native facings, deep red Chi-Rho, 85% size, full 64-frame/40 Hz preview: D:/CodexArtReviews/sentinel_axe_varangian_r69/sentinel_varangian_overhead_40fps.gif. See review/axe_varangian_r69/README.md and receipts. Pending author review; no installation. R53 horizontal retained. The frozen R68 package is historical: regenerate guard joins and freeze the new source before full export/release. Explicit Blender action-slot binding and saved-action-versus-export comparison prevent the static imported-action failure caught during pixel review.\n'
if addition.strip() not in data:p.write_bytes(data+addition)
addenda={
 'DESIGN.md':'\n## Sentinel vertical source selection (2026-10-07)\n\nAuthor: "The swing attack was updated on the Varangian for the vertical attack, use that animation instead." Select approved Varangian R4 one-handed overhead for Sentinel, retaining its kit/fingers, current 85% size/palette, R53 horizontal, Crossbowman walking/stats/axe kill cues. R69 transfer/native preview is pending author review; original R51 approval remains historical. Refresh dense playback source freeze and guard joins before release.\n',
 'art/ART_PROCESS.md':'\n## Imported action slot and exported pose verification (Sentinel R69, 2026-10-07)\n\nBlender 4.4 can leave an appended legacy action with no selected action slot. Assigning animation_data.action alone then silently retains the checkpoint pose. R69 pixel phase sheets caught this despite the separate saved-action audit passing. R69 now explicitly binds the imported action slot for every native evaluation, asserts a changing attack arm and compares every exported pose against separately evaluated saved-action controls. All complete equipped phases must still be inspected; a render-versus-cache equality check alone can consistently validate the wrong pose. Historical R68 helpers and frozen evidence were preserved.\n',
 'WORK_LOG.md':'\n| 2026-10-07 | Sol (ChatGPT Codex, Sentinel chat) | Varangian R4 vertical transfer R69 | art/sentinel/review/axe_varangian_r69/, own CURRENT_REVIEW/checklist/handoff rows and own DESIGN/ART_PROCESS/WORK_LOG addenda | REVIEW READY; full approved Varangian R4 active overhead/recovery transferred to protected Sentinel with original fingers/current gear. 64 native phases at 40 Hz, four facings/Chi-Rho/deep red/85% size. Explicit action-slot binding and saved-action/export comparison fix static imported-action failure caught in pixel inspection. Sampled intersections recorded with limitations; no claim of clean anatomy. R53 horizontal retained. New transfer approval, guard regeneration/source freeze and full release remain pending. No installation, runtime/stats/audio edits or game launch. |\n'}
for name,addition in addenda.items():
    p=REPO/name;data=p.read_bytes();encoded=addition.encode('utf-8')
    if encoded.strip() not in data:p.write_bytes(data+encoded)
write(ROOT/'own_addenda.json',addenda)
print('Recorded R69; historical approvals preserved, new transfer remains pending.')
