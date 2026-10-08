"""Claim and inspect exact protected scenes; no candidate mutation."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3]
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/arrow_death_r70')
S=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/lance_drop_r69/Cataphract_Ordinary_Death_R69_Preview.blend')
D=R/'art/border_rider/review/arrow_size_spear_settle_r56/_work/Border_Rider_Arrow_Death_Settled_Spear_R56_DRAFT.blend'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if __name__=='__main__':
 W.mkdir(parents=True,exist_ok=True)
 assert sha(S)=='d0dfa8ef738ebc46c66719fb95874aca81cdb3eaa1bbb6a24dd48f7615cac7be'
 assert sha(D)=='60427f7da571d6e2d586ec862003280301719cbed582bb3a3a64e8ffbcf6a99b'
 row='| 2026-10-08 | Sol (ChatGPT Codex, Cataphract chat) | Arrow death R70 | art/cataphract/review/arrow_death_r70/, own CURRENT/APPROVALS/U-CAT evidence | ACTIVE: approved R69 fall and corrected pole protected; add donor horse arrow and verify rider blood through last frames. Native review only; no export/install/game |'
 p=R/'WORK_LOG.md';t=p.read_text(encoding='utf-8')
 if 'Arrow death R70' not in t:p.write_text(t+'\n'+row+'\n',encoding='utf-8')
 approval={'status':'3D-APPROVED','date':'2026-10-08','author_quote':'Excellent! For the arrow death the same animation, and have the horse be pierced by an arrow like the Border Rider','scope':'Shown ordinary death, steel/darkerBlack/smallroundwhitefloral/lance assembly only','scene':str(S),'sha256':sha(S),'commit':'13d1e7d6b7f3548238d25ed3e612cb19d2315ead','media':json.loads((H.parent/'lance_drop_r69/media_receipt.json').read_text(encoding='utf-8')),'not_accepted':['unshown loadouts','sprites','installation','game behavior']}
 approval['shown_to_author']=['right','opposite'];approval['other_rendered_view']='game: local self-review only'
 (H.parent/'lance_drop_r69/author_approval.json').write_text(json.dumps(approval,indent=2),encoding='utf-8')
 (H/'intake.json').write_text(json.dumps({'source':str(S),'source_sha256':sha(S),'donor':D.relative_to(R).as_posix(),'donor_sha256':sha(D),'request':['same approved death','horse embedded arrow like Border Rider','Blood pools where the rider falls for the last frames'],'allowed_changes':['new horse arrow attachment only','verify preserved native rider blood pool'],'status':'PROPOSED'},indent=2),encoding='utf-8')
