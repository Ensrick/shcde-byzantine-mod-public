"""Record a stopped, unapproved prototype without building/rendering more motion."""
import hashlib,json,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];UNIT=HERE.parents[1]
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,v):p.write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8',newline='\r\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    path=UNIT/'CURRENT_REVIEW.json';t=read(path)
    committed=json.loads(subprocess.check_output(['git','show','ecae6c78:art/sentinel/CURRENT_REVIEW.json']))
    protected=['approved_walk','approved_sprint','approved_level_shooting','approved_upward_shooting','approved_downward_shooting','approved_alert_idle','approved_relaxed_idle','approved_bow_deformation']
    assert all(t[k]==committed[k] for k in protected)
    native=Path('D:/CodexArtReviews/sentinel_axe_swing_r50/Sentinel_Axe_Swing_R50.blend');assert not native.exists()
    trial=read(HERE/'recipe_contacts.json');grid=read(HERE/'grid.json')
    failed=[{'phase':r['phase'],'body_hits':r['body_hits'],'axe':r['axe'],'shield':r['shield']} for r in trial['rows'] if r['body_hits'] or r['axe'] or r['shield']]
    assert failed and len(trial['rows'])==17
    state={'date':'2026-10-05','status':'stopped_at_author_request_unfinished_failed_fit',
           'author_words':"Prepare a hand-off claude doc, we're done for now",
           'handoff':'art/sentinel/HANDOFF_TO_CLAUDE_2026-10-05.md',
           'source':t['approved_walk']['candidate'],'source_sha256':t['approved_walk']['candidate_sha256'],
           'native_candidate':None,'planned_action':'Sentinel_Axe_Swing_R50',
           'author_review':'not_presented_not_approved','fitted_recipe_samples':17,'failed_samples':failed,
           'grid_hypotheses':[{'degrees':r['right_upperarm_outward_deg'],'hits':r['hits']} for r in grid['rows']],
           'not_run':['native build/preservation','fresh native reopen','129 saved key/midpoint contacts','complete six-view candidate playback','sprite export','runtime deployment','game test'],
           'approved_records_unchanged':protected,
           'file_sha256':{p.relative_to(ROOT).as_posix():sha(p) for p in [HERE/'r50.py',HERE/'grid.py',HERE/'queue.py',HERE/'save_handoff.py',HERE/'fitted.json',HERE/'raw_transfer.json',HERE/'recipe_contacts.json',HERE/'grid.json',HERE/'README.md',UNIT/'HANDOFF_TO_CLAUDE_2026-10-05.md']}}
    write(HERE/'handoff_state.json',state)
    t.update(status='stopped_for_now_unfinished_axe_swing_r50',active_review='review/axe_swing_r50',
             current_candidate_note='Exact approved R48 baseline retained. R50 has failed fitted-key trials only; no native candidate or complete animation preview. Stopped at author request; Claude handoff saved.',
             active_candidate_preview=None,author_work_state=state)
    t['next_review'].update(status='unfinished_failed_fit_not_ready_for_author_review',action='Sentinel_Axe_Swing_R50',native_candidate=None,handoff='HANDOFF_TO_CLAUDE_2026-10-05.md')
    t['motion_reviews']=[r for r in t['motion_reviews'] if r.get('action')!='Sentinel_Axe_Swing_R50']
    t['motion_reviews'].append({'action':'Sentinel_Axe_Swing_R50','review':'review/axe_swing_r50','status':'unfinished_failed_fit_not_presented','native_candidate':None,'source_sha256':state['source_sha256'],'handoff':'HANDOFF_TO_CLAUDE_2026-10-05.md','coverage':'17 fitted-key equipped trials and six-pose hypotheses; no saved candidate, native audits, complete playback or author verdict.'})
    write(path,t)
    case_path=ROOT/'art/reference_workflow/cases/sentinel-axe-swing-r50/case.json';case=read(case_path)
    case['work_state']={'status':state['status'],'author_words':state['author_words'],'handoff':state['handoff'],'failure_report':'art/sentinel/review/axe_swing_r50/recipe_contacts.json'}
    case['allowed_changes']=['One complete equipped axe swing, body/support and arm adaptation in a separate candidate only. No approved action edits.']
    case['protected_details']=['Exact approved R48 baseline and all192 existing actions/native assets','Current accepted armor/helmet/shield/quiver and original fist geometry','No stab, hit, ladder fall or separate backward death; fire shared','No sprite render, runtime or deployment']
    case['visual_review']['status']='prototype_failed_fit_incomplete_candidate_review'
    case['visual_review']['remaining_defects']=['Right arm/head/helmet contacts during downstroke','Left arm/body and held shield/forearm fit failures','No complete saved candidate or candidate playback']
    case['author_review']['status']='not_presented'
    write(case_path,case)
    q=read(UNIT/'ANIMATION_CHECKLIST.json');q['work_state']={'status':state['status'],'handoff':'HANDOFF_TO_CLAUDE_2026-10-05.md'}
    for row in q['rows']:
        if row['id']=='melee_swing':row.update(status='unfinished_failed_fit_not_ready_for_review',review='review/axe_swing_r50',planned_action='Sentinel_Axe_Swing_R50',native_candidate=None)
    write(UNIT/'ANIMATION_CHECKLIST.json',q)
    print('Handoff saved. All8 protected approval records unchanged; no R50 native candidate;17 trial keys record failures. Work stopped.')
if __name__=='__main__':main()
