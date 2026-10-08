"""Credit verified installation separately from the author's live acceptance."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;REPO=HERE.parents[2]
ROOT=Path('D:/CodexArtReviews/sentinel_game_ready_r77')
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
def main():
    event=read(ROOT/'install_receipt.json');installed=read(REPO/'runtime/units/installed.json');version=event['version']
    assert installed['version']==version and installed['sourceCommit']==event['sourceCommit']
    dll=Path(installed['game'])/'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'
    assert hashlib.sha256(dll.read_bytes()).hexdigest().upper()==event['assemblySha256']
    cur=read(UNIT/'CURRENT_REVIEW.json');cur['date']='2026-10-08';cur['r77_installation']={'state':'installed_for_author_review','version':version,'receipt':'game_ready_r77/install_receipt.json','source_commit':event['sourceCommit'],'author_game_acceptance':'pending','game_started':False}
    cur['next_review']=f'Author in-game review of exact {version}/R77: chained level/up/down shots, ready hold/exit, facing and calm idle; both faster axe swings. Dig/fill placeholder remains separately pending.'
    cur['current_candidate_note']=f'R76 level chain approved; R77 installed in {version} with all heights/seven shields/eight directions and eight-second idle, plus approved R72 faster axe swing. Exact-version live acceptance pending.';write(UNIT/'CURRENT_REVIEW.json',cur)
    check=read(UNIT/'ANIMATION_CHECKLIST.json')
    for row in check['rows']:
        if row['id'] in ('shoot_level','shoot_up','shoot_down','alert','relaxed','rest','chop','sweep','melee_chop','melee_sweep'):
            row['sprite_stage']=f'R77 installed for author review in {version}, seven patterns/eight facings. Historical source approvals retained; exact-version in-game acceptance pending.'
            row['current_integration_correction']='game_ready_r77/README.md'
    write(UNIT/'ANIMATION_CHECKLIST.json',check)
    board=read(REPO/'PROJECT_WORK_ITEMS.json');row=next(r for r in board['deliverables'] if r['id']=='U-SEN')
    row['current_parts']=f'R76 approved level chain exported/integrated in R77/{version}: all three heights, seven shields/eight facings, calm directional idle and approved R72 accelerated melee installed for author review. Exact-version acceptance pending.'
    row['remaining']='Author review of installed chaining/idle/melee correction and remaining required child work, including approved shared dig/fill transfer; whole-unit acceptance remains open.'
    changes={
        'U-SEN-02':f'Approved R72 accelerated horizontal and unchanged approved Varangian R4 overhead installed in {version}/R77; both 64 poses/1.6 seconds, full guards retained. Exact-version author melee acceptance pending.',
        'U-SEN-05':f'{version}/R77 installed from committed scoped delta over actual {event["version"]} predecessor snapshot, all 62,832 Sentinel entries verified. 28,504 chained-shot/idle entries plus staged R72 melee; every R70 legacy row/page preserved, production staged/installed checks pass. Actual predecessor is recorded in build plan. Dig/fill remains authorized placeholder; live acceptance pending.',
        'U-SEN-10':f'Author approved R76 level chain on 2026-10-08: "Ok good, let\'s get it in-game". R77/{version} installed with all shot heights/seven patterns/eight facings, native target-gated ready retention and original eight-second directional idle. All378 shot poses and130,200 compiled selector calls pass; {event["installedChecks"]} full installed production checks. These are sampled/offline checks, not Unity execution or author acceptance. Exact-version live review pending.'}
    plan=read(ROOT/'build_plan.json');changes['U-SEN-05']=changes['U-SEN-05'].replace(f'actual {version} predecessor',f'actual {plan["baseline_version"]} predecessor')
    calls=plan['compiled_checks']['selector_calls'];changes['U-SEN-10']=changes['U-SEN-10'].replace('130,200',f'{calls:,}')
    for child in row['items']:
        if child['id'] in changes:child['status']='QA';child['evidence']=changes[child['id']]
    for name in ('art/sentinel/game_ready_r77/install_receipt.json','art/sentinel/game_ready_r77/source_regression.json'):
        if name not in row['sources']:row['sources'].append(name)
    write(REPO/'PROJECT_WORK_ITEMS.json',board)
    notes={'WORK_LOG.md':f'2026-10-08 Sol: Sentinel R77 installed for author game review in {version}; committed delta over actual {plan["baseline_version"]} source, preserved unrelated compiled/runtime/plugin/config bytes and exact rollback. All heights/seven shields/eight directions chain from R76 ready, calm original-paced directional idle, approved R72 faster horizontal. 378 source poses,130200 compiled route calls and {event["installedChecks"]} installed production checks pass. No game launch/control; issue/whole-unit live acceptance remain OPEN, dig/fill placeholder retained.\n','art/sentinel/ANIMATION_CHECKLIST.md':f'\n2026-10-08 R77 installed for review in {version}: all three shooting heights/seven shield banks/eight directions, ready inter-shot hold and original eight-second directional idle, plus approved R72 accelerated melee. Exact-version author acceptance pending; shared dig/fill remains placeholder.\n'}
    addenda=read(ROOT/'own_addenda.json')
    notes={name:note.replace('130200',str(calls)) for name,note in notes.items()}
    for name,note in notes.items():
        p=REPO/name;data=p.read_bytes()
        if note.strip().encode() not in data:p.write_bytes(data+b'\n'+note.encode())
        addenda[name]=addenda.get(name,'')+note
    write(ROOT/'own_addenda.json',addenda)
    print('Recorded verified installation, author acceptance pending:',version)
if __name__=='__main__':main()
