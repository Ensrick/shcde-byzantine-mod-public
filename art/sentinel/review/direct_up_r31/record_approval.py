"""Record the author's approval of the displayed paired direct-aim clips."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
UNIT=ROOT/'art/sentinel'
words='Good, we can use this. Next'
tracker=UNIT/'CURRENT_REVIEW.json'
data=json.loads(tracker.read_text(encoding='utf-8'))
for direction in ('up','down'):
    entry=data['direct_aim'][direction]
    scene=UNIT/entry['candidate']
    assert hashlib.sha256(scene.read_bytes()).hexdigest()==entry['candidate_sha256']
    approval={ 'date':'2026-10-03', **entry, 'author_words':words,
      'scope':'Approval of the displayed complete R31 direct '+direction+' shot with current appearance. Other actions, carrier timing, sprite export, installation and live-game acceptance remain separate.',
      'status':'approved', 'equipment_recipe_sha256':'219d3514e87d54bf5b3fbd95db41cbc7a958303ab6b90dd33eb09e1186f14c8e'}
    (UNIT/entry['review']/'approval.json').write_text(json.dumps(approval,indent=2)+'\n',encoding='utf-8')
    entry['status']='approved';entry['author_words']=words
    key='approved_upward_shooting' if direction=='up' else 'approved_downward_shooting'
    if key in data and data[key].get('candidate')!=approval['candidate']:
        data.setdefault('prior_motion_feedback',[]).append(data[key])
    data[key]=approval
    for review in data['motion_reviews']:
        if review.get('review')==entry['review']:review['status']='approved'
    case=ROOT/'art/reference_workflow/cases'/('sentinel-direct-'+direction+'-r31')/'case.json'
    record=json.loads(case.read_text(encoding='utf-8'))
    record['author_review']={'status':'approved','candidate_sha256':entry['candidate_sha256'],'evidence':{'author_words':words,'date':'2026-10-03','scope':approval['scope']}}
    case.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
data['current_candidate_note']='Paired R31 direct up/down complete shooting clips approved by author. Standing idle is next; carrier/export acceptance remains pending.'
data['latest_motion_feedback']={'date':'2026-10-03','author_words':words,'status':'approved_direct_up_and_down','reviews':['review/direct_up_r31','review/direct_down_r31']}
data['next_review']={'action':'standing_idle','status':'in_progress','note':'Current R6 standing action is a static reset, not a completed loop.'}
tracker.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
with (ROOT/'DESIGN.md').open('a',encoding='utf-8') as f:
    f.write('\n\nSentinel R31 direct up/down shots: author approved both displayed complete clips (2026-10-03, "'+words+'"). Exact scene hashes and scoped approvals are recorded in each review folder and CURRENT_REVIEW.json. Historical R27 level and R29 recurve approvals retained. Next review is a complete standing idle with current equipment; carrier timing, sprites and live-game acceptance remain separate.\n')
print('Recorded paired R31 author approval.')
