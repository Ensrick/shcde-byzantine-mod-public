"""Record actual deployment only; never infer the author's live verdict."""
import argparse,hashlib,json,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;REPO=HERE.parents[2]
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);args=ap.parse_args();root=args.root
    event=read(root/'install_receipt.json');plan=read(root/'committed_build.json');assert event['version']=='0.1.50' and not event['gameStarted']
    scope=Path(event.pop('compiledScopeReport'));event['compiled_scope_sha256']=sha(scope)
    event['backup']=Path(event['backup']).relative_to(REPO).as_posix()
    event['baseline_version']='0.1.49';event['baseline_dll_sha256']=plan['baselineSha256'];event['author_live_acceptance']='pending'
    event['release_gate_sha256']=sha(root/'release_gate.json');event['pack_audit_sha256']=sha(root/'pack_audit.json')
    write(HERE/'install_receipt.json',event)
    for source,name in [(scope,'compiled_scope.json'),(root/'pack_audit.json','pack_audit.json'),(root/'release_gate.json','release_gate.json'),(root/'review_inputs.json','review_inputs.json'),(root/'variants_review.json','variants_review.json')]:shutil.copy2(source,HERE/name)
    current=read(UNIT/'CURRENT_REVIEW.json');row=current['staged_export_r70'];row.update(state='installed_for_author_requested_in_game_review',installed=True,version='0.1.50',source_commit=event['sourceCommit'],receipt='game_ready_r70/install_receipt.json',live_acceptance='pending author test')
    current['current_candidate_note']='R70 / 0.1.50 is installed for explicit author-requested review. Approved R69 Varangian body motion with all original Sentinel fingers and R53 horizontal have complete 40 Hz seven-shield/eight-facing banks. Size/walking/stats/axe kill cues preserved. R67 sparse playback is historical/rejected; current paired/live acceptance remains pending. Shared dig/fill placeholder retained.'
    write(UNIT/'CURRENT_REVIEW.json',current)
    checklist=read(UNIT/'ANIMATION_CHECKLIST.json');row=next(r for r in checklist['rows'] if r['id']=='melee_swing')
    row.update(status='sources_approved_r70_installed_live_acceptance_pending',sprite_stage='R70 / 0.1.50 complete dense 40 Hz playback installed for requested author game review; no corrected live verdict yet.',installed_receipt='game_ready_r70/install_receipt.json',exported_primary_action=read(HERE/'fitted.json')['candidate_action'])
    checklist['work_state']['status']='R70 / 0.1.50 installed: full dense vertical/horizontal/guards across seven shields/eight facings. R69 shown vertical approved; actual paired/live verdict pending. Crossbowman walking/85% scale/stats/native axe kill cues preserved. Shared dig/fill stays the authorized visible stationary placeholder.'
    write(UNIT/'ANIMATION_CHECKLIST.json',checklist)
    project=read(REPO/'PROJECT_WORK_ITEMS.json');parent=next(r for r in project['deliverables'] if r['id']=='U-SEN')
    parent['current_parts']='Existing source/look approvals retained; shown R69 vertical approved. R70 / 0.1.50 complete dense axe playback installed across seven shields/eight facings with original Sentinel grips and protected gameplay/audio.'
    parent['remaining']='Author review of corrected installed melee/pace/role, actual shared dig/fill transfer, and other required child acceptance; installation does not close the unit.'
    row=next(r for r in parent['items'] if r['id']=='U-SEN-02');row.update(status='QA',evidence='R70 / 0.1.50 installed from '+event['sourceCommit'][:8]+' for explicit requested in-game review; dense complete R69/R53 pair and guards, complete equipped pixel review and release checks passed. Corrected author live verdict pending.')
    row=next(r for r in parent['items'] if r['id']=='U-SEN-05');row.update(status='QA',evidence='R70 preserves all 15,064 legacy entries and appends 10,304 dense melee frames; complete seven-shield/eight-facing masks/pivots/85% PPU and pre/post production checks pass. Shared dig remains placeholder and live acceptance remains pending.')
    write(REPO/'PROJECT_WORK_ITEMS.json',project)
    addition=f'\nR70 / 0.1.50 installed from {event["sourceCommit"][:8]} for requested in-game review. Complete dense axe pair, seven shields/eight facings; retained walking/85% scale/stats/axe kill cues. Live acceptance pending; actual shared dig transfer remains open. See game_ready_r70/install_receipt.json and INCIDENT.md.\n'.encode()
    for name in ('ANIMATION_CHECKLIST.md','CODEX_HANDOFF_2026-10-07.md'):
        p=UNIT/name;data=p.read_bytes()
        if addition.strip() not in data:p.write_bytes(data+addition)
    p=HERE/'INCIDENT.md';addition=f'\n## Corrected installation, live QA pending\n\nR70 / 0.1.50 installed from {event["sourceCommit"]} with {event["offlineChecks"]} staged and {event["installedChecks"]} installed production checks passed. Protected owned files: {event["unrelatedOwnedFilesPreserved"]}; external plugin/config files hashed: {event["externalFilesHashVerified"]}. Receipt records DLL/atlas/trace/release hashes and rollback. Committed assembly comparison preserves 801 unrelated methods/168 types. No game was launched. Incident remains OPEN until the author verifies the corrected installed version and every in-scope acceptance condition.\n'.encode();p.write_bytes(p.read_bytes()+addition)
    log=f'\n| 2026-10-07 | Sol (ChatGPT Codex, Sentinel chat) | R70 installed for requested author game review | own Sentinel receipt/checklist/work items and incident | INSTALLED 0.1.50 from {event["sourceCommit"][:8]}; 10,304 dense frames, seven shields/eight facings, 64/88 action phases and 16 guards each way. {event["offlineChecks"]} staged/{event["installedChecks"]} installed checks; 801 unrelated methods preserved, {event["unrelatedOwnedFilesPreserved"]} owned and {event["externalFilesHashVerified"]} external files protected by hashes. Existing walking/85% size/stats/axe cues and Siphoner withdrawal preserved. Dig placeholder retained; incident/whole unit remain OPEN for actual author live acceptance. No game launch. |\n'
    p=REPO/'WORK_LOG.md';p.write_bytes(p.read_bytes()+log.encode());write(root/'own_addenda.json',{'WORK_LOG.md':log})
    print('Actual installation recorded; author live acceptance remains pending.')
if __name__=='__main__':main()
