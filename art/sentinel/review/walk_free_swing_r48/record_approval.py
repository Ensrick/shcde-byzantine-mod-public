"""Record the author's complete R48 walking approval without altering its frozen evidence."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];UNIT=ROOT/'art/sentinel'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def write(p,v):p.write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8',newline='\r\n')
def main():
 t=read(UNIT/'CURRENT_REVIEW.json');e=next(r for r in t['motion_reviews'] if r.get('action')=='Sentinel_Walk_R48');scene=Path(e['candidate']);h=sha(scene);assert h==e['candidate_sha256']=='279b0708601ddc10169d312066ceac857ecc4a3bfa7eaa5f51bb9c12dd06a429'
 media=read(HERE/'media_audit.json');display=media['actions']['walk']['display'];assert media['candidate_sha256']==h and sha(Path(display['path']))==display['sha256']
 receipt={'date':'2026-10-04','action':'Sentinel_Walk_R48','review':'review/walk_free_swing_r48','candidate':scene.as_posix(),'candidate_sha256':h,'source_review_commit':'d4f37870','preview':display,'author_words':"That's good enough, next",'status':'author_approved','scope':'Approval of the displayed complete R48 walking loop with current appearance. Sprint retains its separate R45 approval. Other actions, sprites, carrier timing/root calibration, deployment and live-game acceptance remain separate.'}
 write(HERE/'approval.json',receipt);e.update(status='author_approved',author_verdict=receipt);t['approved_walk']=receipt;t['walking_free_swing_correction']['author_review']='approved';t['latest_motion_feedback']=receipt;t['last_author_verdict']=receipt
 if receipt not in t.setdefault('author_verdict_history',[]):t['author_verdict_history'].append(receipt)
 checklist=read(UNIT/'ANIMATION_CHECKLIST.json');next_action=next(r for r in checklist['rows'] if r['id']==checklist['next_required_review']);assert next_action['status']!='author_approved_3d'
 t['status']='walking_approved_next_action_review';t['request']=receipt['author_words'];t['current_candidate_note']='Complete R48 walk approved; R45 sprint separately approved. Next action is selected from the measured carrier checklist.';t['next_review']={'actions':[next_action['id']],'status':'current_look_review_required_not_yet_prepared','authority':'ANIMATION_CHECKLIST.json','note':next_action['label']}
 write(UNIT/'CURRENT_REVIEW.json',t)
 p=ROOT/'art/reference_workflow/cases/sentinel-walk-free-swing-r48/case.json';case=read(p);assert case['candidate']['sha256']==h;case['author_review']={'status':'approved','candidate_sha256':h,'evidence':{'date':receipt['date'],'author_words':receipt['author_words'],'scope':receipt['scope'],'receipt':{'path':(HERE/'approval.json').relative_to(ROOT).as_posix(),'sha256':sha(HERE/'approval.json')}}};write(p,case)
 journal='Sentinel R48 walk approved2026-10-04: author says "That\'s good enough, next". Exact displayed native SHA256279b0708601ddc10169d312066ceac857ecc4a3bfa7eaa5f51bb9c12dd06a429 and preview are bound in review/walk_free_swing_r48/approval.json. R45 sprint remains separately approved. Next required action follows art/sentinel/ANIMATION_CHECKLIST.json; no other action or live-game approval inferred.'
 p=ROOT/'DESIGN.md'
 if journal.encode('ascii') not in p.read_bytes():
  with p.open('ab') as f:f.write(b'\r\n\r\n'+journal.encode('ascii')+b'\r\n')
 p=UNIT/'APPROVALS.md';row='| Complete current-look walking loop | 3D-APPROVED 2026-10-04 | Sentinel_Walk_R48 / d4f37870 | review/walk_free_swing_r48/approval.json; author: "That\'s good enough, next" | sprites, timing/root calibration, installation and live acceptance |'
 if row not in p.read_text():
  with p.open('a',encoding='utf-8') as f:f.write('\n'+row+'\n')
 print('R48 complete walk approval recorded; next required review:',next_action['label'])
if __name__=='__main__':main()
