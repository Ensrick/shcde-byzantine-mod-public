"""Record only owned Sentinel chaining evidence after complete pixel review."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1];REPO=HERE.parents[3]
ROOT=Path('D:/CodexArtReviews/sentinel_chained_shots_r76')
read=lambda p:json.loads(p.read_text())
write=lambda p,d:p.write_text(json.dumps(d,indent=2)+'\n')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert (ROOT/'visual_inspection_complete.json').exists(),'Review the complete decoded shots first'
    for name in ('preview_receipt.json','regression.json'):write(HERE/name,read(ROOT/name))
    write(HERE/'installed_preserved.json',read(ROOT/'installed_preserved/receipt.json'))
    write(HERE/'visual_review.json',read(ROOT/'visual_inspection_complete.json'))
    audits=[];inputs=[]
    for stage,block in (('draw','draw_level'),('release','release_level')):
        a=read(ROOT/('audit_'+stage)/(block+'_contact.json'))
        audits.append({'block':block,'samples':len(a['records']),'source_sha256':a['source_sha256'],'source_unchanged':a['source_unchanged'],'max_arm_pairs':max(r['arm_surface_pairs'] for r in a['records']),'max_contained_arm_points':max(r['contained_arm_points'] for r in a['records']),'raw_sha256':sha(ROOT/('audit_'+stage)/(block+'_contact.json'))})
        folder=ROOT/'final/pattern_1/finished'/block;man=read(folder/'frames.json')
        for p in [folder/'frames.json']+[folder/r[k] for r in man['frames'] for k in ('image','mask')]:inputs.append({'path':p.as_posix(),'sha256':sha(p)})
    write(HERE/'equipped_audit.json',{'blocks':audits,'self_audit':'Sol','continuous_collision':False,'author_review':'pending'})
    inputs.extend({'path':p.relative_to(REPO).as_posix(),'sha256':sha(p)} for p in HERE.glob('*.py'))
    write(HERE/'frozen_preview_inputs.json',{'inputs':inputs,'full_sprite_export':False,'new_draw_release_frames':504,'patterns':1,'facings':4})
    cur=read(UNIT/'CURRENT_REVIEW.json');cur['chained_shots_r76'].update(state='complete_source_preview_pending_author',preview=(ROOT/'two_chained_shots_40fps.gif').as_posix(),join_preview=(ROOT/'shot_join_40fps.gif').as_posix(),checks='review/chained_shots_r76/regression.json')
    cur['active_candidate_preview']=cur['chained_shots_r76']['preview'];cur['next_review']='R76 two successive shots from existing archery stance, with no per-shot step-out/relaxed reset. Author verdict pending, uninstalled. R75 approach superseded; other heights/native lifecycle still need integration.';write(UNIT/'CURRENT_REVIEW.json',cur)
    checklist=read(UNIT/'ANIMATION_CHECKLIST.json')
    for row in checklist['rows']:
        if row['id'] in ('shoot_level','shoot_up','shoot_down'):
            row['current_integration_correction']='review/chained_shots_r76/README.md'
            row['sprite_stage']='Historical source approvals retained. Author superseded per-shot relaxed recovery: R76 complete level two-shot chain source preview pending, uninstalled; other heights and native combat-ready lifecycle remain open.'
    write(UNIT/'ANIMATION_CHECKLIST.json',checklist)
    board=read(REPO/'PROJECT_WORK_ITEMS.json');row=next(r for r in board['deliverables'] if r['id']=='U-SEN')
    row['current_parts']='R76 complete current-look two-shot chain ready for author: reuse existing stance, no per-shot stepping/relaxed reset. Pending source verdict and uninstalled. Historical approvals, R70 installed atlas, R72 staged melee and R74 calm idle remain separate.'
    child=next(r for r in row['items'] if r['id']=='U-SEN-10');child['evidence']='2026-10-08 author replaces step-in/out with chaining from existing archery pose. R76 complete two-shot/current-equipment/four-view preview ready; all126 sampled boots/arm-body/arrow/bow checks pass, feet drift0, shot-to-next-reload seam within native tolerance. Author source verdict, other heights, initial/final combat transitions, native lifecycle/export and exact-version live acceptance pending.'
    if 'art/sentinel/review/chained_shots_r76/README.md' not in row['sources']:row['sources'].append('art/sentinel/review/chained_shots_r76/README.md')
    write(REPO/'PROJECT_WORK_ITEMS.json',board)
    notes={'WORK_LOG.md':'\n2026-10-08 Sol: R76 complete two-shot level chain ready in current outfit/red Chi Rho, four views. Existing R27 stance stays planted; ready endpoint matches next retrieval. All126 native pose boot/arm-body/loaded-arrow/string checks pass; no runtime installation. Full decoded shot/join pixels and original31-frame Quaternius support reference inspected. Author source verdict pending; other heights, combat entry/exit/native state lifecycle and exact installed-version acceptance remain open.\n',
    'art/ART_PROCESS.md':'\nSentinel R76 chaining contract (2026-10-08): author superseded the per-shot step-back-to-relaxed approach. Keep the existing combat stance during successive shots; test recovery against the next retrieval pose, including all bone and bow/nock seams, planted actual soles, arrow release and a complete two-shot rendered sequence. A seamless source preview does not test native inter-shot waits or exit-to-movement/melee/death lifecycle. Historical source approvals and superseded proposals remain separately recorded.\n',
    'art/sentinel/ANIMATION_CHECKLIST.md':'\n2026-10-08 R76: author requests successive shots from existing archery pose, superseding per-shot relaxed recovery. Complete level two-shot chain in four views pending author, uninstalled. Historical R27/R31 approvals retained; native combat-ready lifecycle/other heights and corrected in-game acceptance remain open.\n'}
    addenda=read(ROOT/'own_addenda.json')
    for name,value in notes.items():
        p=REPO/name;data=p.read_bytes()
        if value.strip().encode() not in data:p.write_bytes(data+value.encode())
        addenda[name]=addenda.get(name,'')+value
    write(ROOT/'own_addenda.json',addenda)
    print('R76 source chain recorded, author verdict pending, uninstalled.')
if __name__=='__main__':main()
