"""Record the displayed R45 sprint approval; keep the corrected walk pending."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];UNIT=ROOT/'art/sentinel'
WORDS='Good, I like it. Next animatoin!'
DATE='2026-10-04'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,v):p.write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    path=UNIT/'CURRENT_REVIEW.json';tracker=read(path);action='Sentinel_Sprint_R45'
    entry=next(x for x in tracker['motion_reviews'] if x.get('action')==action)
    scene=Path(entry['candidate']);digest=sha(scene);assert digest==entry['candidate_sha256']
    media=read(HERE/'media_audit.json');display=media['actions']['run']['display'];assert media['candidate_sha256']==digest and sha(Path(display['path']))==display['sha256']
    approval={'date':DATE,'action':action,'review':'review/sprint_smooth_swing_r45','candidate':scene.as_posix(),'candidate_sha256':digest,'source_review_commit':'cb246a62','preview':display,'author_words':WORDS,'status':'author_approved','scope':'Approval of the displayed complete R45 sprint with current appearance. Walking and other actions retain their own review status; carrier speed/root calibration, sprites, installation and live-game acceptance remain separate.'}
    write(HERE/'approval.json',approval);entry['status']='author_approved';entry['author_verdict']=approval
    tracker['approved_sprint']=approval;tracker['sprint_motion_correction']['author_review']='approved'
    if approval not in tracker.setdefault('author_verdict_history',[]):tracker['author_verdict_history'].append(approval)
    tracker['latest_motion_feedback']=approval
    walk=next(x for x in tracker['motion_reviews'] if x.get('action')=='Sentinel_Walk_R41');assert walk['status']=='pending_author_visual_review'
    walk_scene=Path(walk['candidate']);walk_media=read(UNIT/'review/locomotion_r41/media_audit.json');walk_display=walk_media['actions']['walk']['display'];assert sha(walk_scene)==walk['candidate_sha256']==walk_media['candidate_sha256'] and sha(Path(walk_display['path']))==walk_display['sha256']
    tracker['status']='pending_author_walk_visual_review';tracker['active_review']='review/locomotion_r41';tracker['request']=WORDS
    tracker['current_candidate_note']='R45 complete sprint approved by author; exact R41 corrected walk is next for final visual approval. Approved current appearance retained. Carrier/export/live-game acceptance remains separate.'
    tracker['next_review']={'actions':['walk'],'action':'Sentinel_Walk_R41','status':'ready_for_author_visual_review','review':'review/locomotion_r41','candidate':walk_scene.as_posix(),'candidate_sha256':walk['candidate_sha256'],'preview':walk_display['path'],'preview_sha256':walk_display['sha256'],'note':'R40 walking was accepted except back/gaze; R41 correction has not received a final author verdict. No new motion edit.'}
    tracker['movement_policy']['timing_note']='Default Crossbowman walk1.2s unchanged. Separate author-approved R45 sprint2/3s native, GIF660ms quantized; future high-speed stat-editor selector/root binding still pending.'
    write(path,tracker)
    path=ROOT/'art/reference_workflow/cases/sentinel-sprint-smooth-swing-r45/case.json';case=read(path);assert case['candidate']['sha256']==digest
    case['author_review']={'status':'approved','candidate_sha256':digest,'evidence':{'date':DATE,'author_words':WORDS,'scope':approval['scope'],'receipt':{'path':(HERE/'approval.json').relative_to(ROOT).as_posix(),'sha256':sha(HERE/'approval.json')}}};write(path,case)
    journal='Sentinel R45 complete sprint: author approved the displayed clip on2026-10-04 ("Good, I like it. Next animatoin!"). Approval is bound to scene SHA256 c3d9703eb8eb62bb54697a8b281b444a3339647b98c535e8cf1c2fefe63817c3 and review commit cb246a62 in art/sentinel/review/sprint_smooth_swing_r45/approval.json. The unchanged R41 corrected walk remains pending its final visual verdict and is the next preview. No other action or live-game approval inferred.'
    path=ROOT/'DESIGN.md'
    if journal.encode('ascii') not in path.read_bytes():
        with path.open('ab') as f:f.write(b'\r\n\r\n'+journal.encode('ascii')+b'\r\n')
    print('R45 sprint approval recorded; corrected R41 walk remains pending.')
if __name__=='__main__':main()
