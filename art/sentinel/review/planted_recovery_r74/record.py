"""Record reviewed source evidence, preserving historical approvals and rows."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1];REPO=HERE.parents[3]
ROOT=Path('D:/CodexArtReviews/sentinel_planted_recovery_r74')
read=lambda p:json.loads(p.read_text());write=lambda p,d:p.write_text(json.dumps(d,indent=2)+'\n')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 assert read(ROOT/'preview_receipt.json')['state']=='complete_source_preview_pending_author'
 for name in ('preview_receipt.json','regression.json'):
  write(HERE/name,read(ROOT/name))
 audit=read(ROOT/'audit/release_level_contact.json')
 write(HERE/'equipped_audit.json',{'samples':len(audit['records']),'source_sha256':audit['source_sha256'],'source_unchanged':audit['source_unchanged'],'max_arm_pairs':max(r['arm_surface_pairs'] for r in audit['records']),'max_contained_arm_points':max(r['contained_arm_points'] for r in audit['records']),'raw_report_sha256':sha(ROOT/'audit/release_level_contact.json'),'continuous_collision':False,'author_review':'pending'})
 write(HERE/'installed_preserved.json',read(ROOT/'installed_preserved/receipt.json'))
 source=REPO/'art/reference_workflow/output/sentinel_r74_walk_reference/receipt.json'
 donor=read(source)
 write(HERE/'reference.json',{'source_sha256':donor['source_sha256'],'action':'Walk_Loop','creator':'Quaternius','license':'CC0-1.0','decoded_frames_inspected':21,'view_scope':'Full original loop, five diagnostic views. Lift/support reference only; no bow donor or automatic retarget.','raw_receipt_sha256':sha(source)})
 preview=read(ROOT/'preview_receipt.json')
 inputs=[]
 for block in ('release_level','relaxed','alert'):
  folder=ROOT/'final/pattern_1/finished'/block;man=read(folder/'frames.json')
  for p in [folder/'frames.json']+[folder/r[k] for r in man['frames'] for k in ('image','mask')]:inputs.append({'path':p.as_posix(),'sha256':sha(p)})
 inputs.extend({'path':p.relative_to(REPO).as_posix(),'sha256':sha(p)} for p in HERE.glob('*.py'))
 write(HERE/'frozen_preview_inputs.json',{'inputs':inputs,'full_release_export':False,'unchanged_draw':'Preserved R73 final/pattern_1 draw bank'})
 write(HERE/'visual_review.json',{'agent_review':'All decoded complete level-shot and 64-phase/eight-direction idle sheets inspected. Foot return close-up inspected.','author_review':'pending','installed':False,'scope':'Current equipped Chi Rho in red; complete relaxed-entry level shot and alert/relaxed idle. Other heights/alert entry remain unreviewed.'})
 current=read(UNIT/'CURRENT_REVIEW.json');current['planted_recovery_r74'].update(state='complete_source_preview_pending_author',preview='D:/CodexArtReviews/sentinel_planted_recovery_r74/shot_complete_40fps.gif',idle_preview='D:/CodexArtReviews/sentinel_planted_recovery_r74/relaxed_eight_directions_8seconds.gif',checks='review/planted_recovery_r74/regression.json')
 current['active_candidate_preview']=current['planted_recovery_r74']['preview'];current['next_review']='R74 original-paced idle and lifting/planted shooting return; previous R73 rejected. Author verdict pending.';write(UNIT/'CURRENT_REVIEW.json',current)
 checklist=read(UNIT/'ANIMATION_CHECKLIST.json')
 for row in checklist['rows']:
  if row['id'] in ('shoot_level','shoot_up','shoot_down','alert_idle','relaxed_idle','standing_rest'):
   row['current_integration_correction']='review/planted_recovery_r74/README.md'
   row['sprite_stage']='Original source approvals retained; failed live integration and rejected R73 idle speed/foot sweep remain open. R74 complete level/original-paced directional idle preview pending author, uninstalled; other heights/alert entry remain.'
 write(UNIT/'ANIMATION_CHECKLIST.json',checklist)
 board=read(REPO/'PROJECT_WORK_ITEMS.json');parent=next(p for p in board['deliverables'] if p['id']=='U-SEN')
 parent['current_parts']='R73 idle-speed/foot-sweep preview rejected. R74 complete level and original-paced eight-facing idle preview ready for author verdict, uninstalled. Historical source approvals preserved; installed R70 atlas and staged R72 melee remain separate.'
 next(x for x in parent['items'] if x['id']=='U-SEN-10')['evidence']='R74 eight-second/64-phase directional idle and native-timed complete level shot ready. R73 RED cadence/foot-support guards fail; R74 sampled contacts/boot/support and protected-joint checks pass. Source verdict, other heights/alert entry, runtime idle clock/full export and exact-version live acceptance pending.'
 write(REPO/'PROJECT_WORK_ITEMS.json',board)
 additions={'WORK_LOG.md':'\n2026-10-07 Sol: R74 complete source preview ready after R73 rejection. Original eight-second idle now sampled at64 phases in eight directions; recovery holds left support until the lifted right foot lands. All69 release equipped arm/body poses clear; all24 actual boot poses remain above ground with at least one planted foot. R73 red cadence/foot-order guard retained. Complete decoded material pixels inspected; source author verdict pending. No new runtime build/installation; cosmetic idle clock and full other-height/current-look review still required.\n',
 'art/ART_PROCESS.md':'\nSentinel R74 preview lesson (2026-10-07): an eight-direction bank displayed sequentially at arbitrary phase duration can speed up the source despite correct direction coverage. Compare encoded duration against the approved source, not merely the requested phase count. Endpoint/arm-contact checks also missed a return that interpolated both ground contacts at once. Record support order and actual weighted boot soles through the complete return, with visible knee lift/landing; those checks remain separate from author naturalness approval.\n',
 'art/sentinel/ANIMATION_CHECKLIST.md':'\n2026-10-07 R74: R73 preview rejected for idle speed and sweeping return. R74 complete relaxed-entry level shot and eight-direction idle at original eight-second source pace pending author verdict. Historical R27/R31/R38/R39 approvals retained; no corrected integration installed.\n'}
 for name,value in additions.items():
  p=REPO/name;data=p.read_bytes()
  if value.strip().encode() not in data:p.write_bytes(data+value.encode())
 additions['WORK_LOG.md']='\n2026-10-07 Sol: claim Sentinel R74 correction after author rejected R73 idle playback/foot sweep. Freeze R73 source/media; preserve installed 0.1.54/R70 and source approvals. Scope source cadence and grounded recovery; no runtime deployment.\n'+additions['WORK_LOG.md']
 additions['DESIGN.md']='\nSentinel author correction 2026-10-07: idle should not hyperventilate; step back into idle naturally without sweeping the legs. R73 preview rejected, prior approvals remain separate.\n'
 write(ROOT/'own_addenda.json',additions)
 print('Recorded R74 complete source preview, pending author and uninstalled.')
if __name__=='__main__':main()
