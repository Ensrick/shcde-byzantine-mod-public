from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3];W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/shield_collision_r71')
S=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/arrow_death_r70/Cataphract_Arrow_Death_R70_Preview.blend')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if __name__=='__main__':
 W.mkdir(parents=True,exist_ok=True);assert sha(S)=='4b152ff9a2b898924c62b4d8a8af2c7147feafd51c371774734280f3b374ea86'
 row='| 2026-10-08 | Sol (ChatGPT Codex, Cataphract chat) | Shield death collisions R71 | art/cataphract/review/shield_collision_r71/, own CURRENT/APPROVALS/U-CAT evidence | ACTIVE: author requests realistic shield/body collision across shapes. Preserve R69/R70 exact scenes/media and all unrelated motion. Audit actual attachment, test native constrained physics; no export/install/game |'
 p=R/'WORK_LOG.md';t=p.read_text(encoding='utf-8')
 if 'Shield death collisions R71' not in t:p.write_text(t+'\n'+row+'\n',encoding='utf-8')
 rec={'source':str(S),'source_sha256':sha(S),'author_quote':"The shield I now realize complicates things. He can have many different shields, It can't clip with his body as he falls. It needs some realistic collision and physics",'status':'REVISE shield behavior; prior fall/spear approval remains historical','scope':['shield collision/physical attachment during whole death','current round and teardrop, audit older long-kite status before inclusion'],'protected':['whole horse/rider fall except necessary local shield-arm correction','original fists','materials','lance drop','blood','arrow','garment appearance/cache'],'installation':False}
 (H/'intake.json').write_text(json.dumps(rec,indent=2),encoding='utf-8')
