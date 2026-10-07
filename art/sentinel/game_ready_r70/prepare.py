"""Record the actual approval and requested in-game review, not a live verdict."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;REPO=UNIT.parents[1]
ROOT=Path('D:/CodexArtReviews/sentinel_game_ready_r70');ROOT.mkdir(parents=True,exist_ok=True)
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
prior=UNIT/'review/axe_varangian_r69';fit=read(prior/'fitted.json');receipt=read(prior/'review_receipt.json')
assert sha(Path(fit['candidate']))==fit['candidate_sha256']
assert sha(Path(receipt['preview']))==receipt['preview_sha256']
approval={'state':'author_approved_3d_and_shown_native_vertical_playback','date':'2026-10-07',
 'author_words':'Much better, next?','candidate':fit['candidate'],'candidate_sha256':fit['candidate_sha256'],
 'action':fit['candidate_action'],'preview':receipt['preview'],'preview_sha256':receipt['preview_sha256'],
 'coverage':'Complete 64-frame vertical attack/recovery in four facings; does not approve unshown paired guards or live gameplay.'}
write(prior/'approval.json',approval)
fit=read(HERE/'fitted.json')
assert sha(Path(fit['candidate']))==fit['candidate_sha256']
contract={'schema':'animation_playback_contract/1','unit':'sentinel','tick_hz':40,'bank_first':14336,'bank_stride':2048,
 'patterns':7,'order':['chop','chop_to_sweep','sweep','sweep_to_chop'],'actions':{}}
for name,count,first in [('chop',64,14336),('chop_to_sweep',16,15552),('sweep',88,14848),('sweep_to_chop',16,15680)]:
    spec={'duration_s':count/40,'phases':count,'first':first,'minimum_pose_hz':40,
        'source_sha256':fit['candidate_sha256'] if name!='sweep' else '83daa247fbe7da72f152dc6ded2a06ac35389d060db31fe220e74d0090e62421'}
    if '_to_' in name:spec.update(source_u_start=1/17,source_u_end=16/17)
    else:spec['source_approval']='art/sentinel/review/'+('axe_varangian_r69' if name=='chop' else 'axe_sweep_r53')+'/approval.json'
    contract['actions'][name]=spec
write(HERE/'playback_contract.json',contract)
write(ROOT/'in_game_review_authorization.json',{'status':'author_requested_in_game_review',
 'author_words':"I want to see in-game I think if that's all",'date':'2026-10-07',
 'vertical_approval':approval,'horizontal_source_approval':'art/sentinel/review/axe_sweep_r53/approval.json',
 'meaning':'Author requests installation to judge full paired playback in game. Paired guards and live appearance remain unapproved until the author tests the corrected installed version.'})
p=UNIT/'CURRENT_REVIEW.json';d=read(p);r=d['vertical_replacement_r69'];r['state']='author_approved_vertical_playback';r['author_words']=approval['author_words'];r['approval']='review/axe_varangian_r69/approval.json';r['remaining']='Full R70 export, scoped release/install; author explicitly requests in-game review.'
d['current_candidate_note']='R69 vertical shown playback approved (Much better, next?). Author requests the complete R69/R53 dense pair in-game. R70 full export/release in progress; R67 remains installed with rejected sparse melee. No live acceptance yet.'
d['staged_export_r70']={'state':'exporting_for_author_requested_in_game_review','installed':False,'recipe':'game_ready_r70','pose_hz':40,'chop_phases':64,'sweep_phases':88,'guards_each':16,'author_words':"I want to see in-game I think if that's all"};write(p,d)
p=UNIT/'ANIMATION_CHECKLIST.json';d=read(p);r=next(r for r in d['rows'] if r['id']=='melee_swing');r['vertical_replacement']=dict(read(UNIT/'CURRENT_REVIEW.json')['vertical_replacement_r69']);r['status']='selected_sources_author_approved_3d_vertical_shown_playback_approved_full_game_review_pending';r['sprite_stage']='R70 exporting complete dense melee for requested in-game review; R67 rejected playback remains installed.';d['work_state']['status']='R69 vertical approved; preparing full R70 R69/R53 paired playback for author-requested installation. Live acceptance pending; dig placeholder retained.';write(p,d)
for name,addition in {'ANIMATION_CHECKLIST.md':'\n2026-10-07: author approved R69 vertical ("Much better, next?") and requested in-game review. R70 full eight-facing/seven-pattern dense melee export is in progress; live/paired acceptance remains pending.\n','APPROVALS.md':'\n| R69 Varangian R4 overhead on Sentinel | Shown vertical playback APPROVED 2026-10-07 | R69 / 966b71a7 | review/axe_varangian_r69/approval.json; author: "Much better, next?" | R70 full paired export/installation for requested in-game review; live acceptance pending |\n'}.items():
    p=UNIT/name;data=p.read_bytes();encoded=addition.encode('utf-8')
    if encoded.strip() not in data:p.write_bytes(data+encoded)
print('R69 approval recorded; R70 installation requested, live acceptance remains pending.')
