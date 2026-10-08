"""Record the completed, visually inspected R75 source candidate only."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1];REPO=HERE.parents[3]
ROOT=Path('D:/CodexArtReviews/sentinel_hip_foot_recovery_r75')
read=lambda p:json.loads(p.read_text())
write=lambda p,d:p.write_text(json.dumps(d,indent=2)+'\n')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert (ROOT/'visual_inspection_complete.json').exists(),'Inspect decoded pixels first'
    for name in ('preview_receipt.json','regression.json'):
        write(HERE/name,read(ROOT/name))
    write(HERE/'installed_preserved.json',read(ROOT/'installed_preserved/receipt.json'))
    a=read(ROOT/'audit/release_level_contact.json')
    write(HERE/'equipped_audit.json',{'samples':len(a['records']),'source_sha256':a['source_sha256'],'source_unchanged':a['source_unchanged'],'max_arm_pairs':max(r['arm_surface_pairs'] for r in a['records']),'max_contained_arm_points':max(r['contained_arm_points'] for r in a['records']),'report_sha256':sha(ROOT/'audit/release_level_contact.json'),'continuous_collision':False})
    write(HERE/'visual_review.json',read(ROOT/'visual_inspection_complete.json'))
    inputs=[]
    for root,blocks in ((ROOT,('release_level',)),(Path('D:/CodexArtReviews/sentinel_shooting_recovery_r73'),('draw_level',)),(Path('D:/CodexArtReviews/sentinel_planted_recovery_r74'),('relaxed',))):
        for block in blocks:
            folder=root/'final/pattern_1/finished'/block;man=read(folder/'frames.json')
            for p in [folder/'frames.json']+[folder/r[k] for r in man['frames'] for k in ('image','mask')]:inputs.append({'path':p.as_posix(),'sha256':sha(p)})
    inputs.extend({'path':p.relative_to(REPO).as_posix(),'sha256':sha(p)} for p in HERE.glob('*.py'))
    write(HERE/'frozen_preview_inputs.json',{'inputs':inputs,'complete_sprite_export':False,'new_release':276,'unchanged_draw':'R73','unchanged_idle':'R74 eight-second current source'})
    cur=read(UNIT/'CURRENT_REVIEW.json')
    cur['hip_foot_recovery_r75'].update(state='complete_source_preview_pending_author',preview=(ROOT/'shot_complete_40fps.gif').as_posix(),foot_preview=(ROOT/'return_feet_40fps.gif').as_posix(),checks='review/hip_foot_recovery_r75/regression.json')
    cur['active_candidate_preview']=cur['hip_foot_recovery_r75']['preview'];cur['next_review']='R75 complete level shot: left foot lift/placement/rotation follows pelvic turn after rear landing. Author verdict pending; R74 recovery rejected. Calm idle still pending its own verdict.'
    write(UNIT/'CURRENT_REVIEW.json',cur)
    checklist=read(UNIT/'ANIMATION_CHECKLIST.json')
    for row in checklist['rows']:
        if row['id'] in ('shoot_level','shoot_up','shoot_down'):
            row['current_integration_correction']='review/hip_foot_recovery_r75/README.md'
            row['sprite_stage']='Original source approvals retained; failed live integration and rejected R73/R74 recoveries remain open. R75 complete level hip/left-foot recovery preview pending author, uninstalled. Other heights/alert entry remain.'
    write(UNIT/'ANIMATION_CHECKLIST.json',checklist)
    board=read(REPO/'PROJECT_WORK_ITEMS.json');row=next(r for r in board['deliverables'] if r['id']=='U-SEN')
    row['current_parts']='R74 recovery rejected: delayed left foot against turning hips. R75 coupled left foot/hip recovery complete level preview ready, pending author and uninstalled. Historical approvals preserved; R70 installed atlas, R72 staged melee and R74 calm idle remain separate.'
    child=next(r for r in row['items'] if r['id']=='U-SEN-10')
    child['evidence']='R75 current-look complete level shot/return in four views ready for author. Preserved R74 RED rotation mismatch 88.8%; R75 sampled hip/left-foot rotation and placement curves coincide. All69 equipped release contacts and24 actual boot support checks pass. Source verdict, other heights/alert entry, cosmetic idle clock/export and corrected installed-version acceptance remain open.'
    write(REPO/'PROJECT_WORK_ITEMS.json',board)
    notes={'WORK_LOG.md':'\n2026-10-07 Sol: R75 complete current-look level shooting preview ready after R74 rejection. Rear foot lands before left lift; pelvic turn shares left-foot placement/rotation curve. Preserved R74 RED measured88.8% normalized rotation mismatch, R75 below0.001% at all24 post-release poses. All69 equipped arm/body samples clear and24 boot soles supported above ground. All newly decoded complete-shot/foot-return pixels inspected. Author source verdict pending; no runtime install or game interaction.\n',
    'art/ART_PROCESS.md':'\nSentinel R75 recovery lesson (2026-10-07): lift/support order can pass while a planted foot is left behind by pelvic rotation. Measure actual world hip and supporting-foot rotation/placement progress through the return, including the support transfer. R74 pelvis completed88.8% of its turn before left-foot rotation began. R75 couples front-foot lift/placement/turn and pelvic turn after rear landing; its sampled action guard preserves R74 as RED. Numerical coordination still requires complete multi-angle author motion review.\n',
    'art/sentinel/ANIMATION_CHECKLIST.md':'\n2026-10-07 R75: R74 recovery rejected because the left foot lagged the turning hips. R75 complete level shot couples left-foot lift/placement/turn with pelvis after rear landing, pending author and uninstalled. R74 calm eight-second directional idle remains separate; historical source approvals retained.\n'}
    addenda=read(ROOT/'own_addenda.json')
    for name,value in notes.items():
        p=REPO/name;data=p.read_bytes()
        if value.strip().encode() not in data:p.write_bytes(data+value.encode())
        addenda[name]=addenda.get(name,'')+value
    write(ROOT/'own_addenda.json',addenda)
    print('R75 source preview recorded; author review pending, uninstalled.')
if __name__=='__main__':main()
