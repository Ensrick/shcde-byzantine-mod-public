"""Append only owned stage evidence; commit it with the shared row helper."""
from pathlib import Path
import json,subprocess,tempfile
H=Path(__file__).resolve().parent;P=H.parents[2];R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
py='C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=P,text=True).strip()
media=json.loads((H/'media_receipt.json').read_text());backup=json.loads((H/'backup_receipt.json').read_text());review=json.loads((H/'SELF_REVIEW.json').read_text());current=json.loads((H/'CURRENT_REVIEW.json').read_text())
artifact='docs/art/mameluke_r110_full_speed_review.json';dest=R/artifact
record={'private_commit':commit,'stage':'Native review ready; author verdict pending','R109_author_approval':json.loads((H.parent/'design_r109/AUTHOR_APPROVAL_2026-10-14.json').read_text()),'native_banks':current['native_banks'],'review':media['review'],'backup':backup,'self_review':review,'checks':'Four complete0.8-second actions;65 half-frame source and saved replay observations each;40 original finger controls, native rest/limits and original appearance protected.9 actual changed-cuff/whole equipped weapon samples per action.256 complete original-time loop images plus28 native multi-angle/grip proofs, actual decoded loop self-review. Current palette roles applied to original animated galloping body/armor/tack and saddle underlap.','limits':'Known covered forearm/lining overlaps and underarm opening remain separately OPEN. Sampled checks are not continuous/all-body clearance. Native approval is not atlas playback or in-game acceptance. Final coats, gallery, fast riding, combat/bow/death, export and game integration remain OPEN.','author_review':'pending','installed':False,'game_or_desktop_used':False}
record['local_fit_summary']={'scale_lance':'2.5-degree native End X roll reduction, original locked Y and forward-pitch Z retained. No mesh/fist change.','lamellar_lance':'Source wrist unchanged; separate copied bracer with2.5mm distal cuff relief in existing R103 region, original bracer/UV/skin/masks/materials/fingers retained. Native LBS error below0.3 micrometre.','fit_authority':'Private design_r110/INCIDENTS.md and lamellar_lance_cuff_geometry.json; failed stages/input snapshots retained in verified backup.'}
record['saved_visible_horse_checks']={'samples_per_action':9,'actual_source_surfaces':26,'scope':'Actual saved face geometry, cuff and held-weapon replay checks in each action framing receipt; does not certify continuous/all-body clearance.'}
record['open_observed_waist_fit']=json.loads((H/'OPEN_WAIST_FIT.json').read_text())
assert not dest.exists(),'Do not rerun after partial publication; inspect committed/shared state first.'
dest.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
# Preserve all existing evidence and all other work-item fields byte-for-byte.
p=R/'PROJECT_WORK_ITEMS.json';raw=p.read_bytes();text=raw.decode('utf-8-sig');data=json.loads(text);found=[]
def visit(x):
    if isinstance(x,dict):
        if x.get('id')=='X-MAMELUKE-01':found.append(x)
        for v in x.values():visit(v)
    elif isinstance(x,list):
        for v in x:visit(v)
visit(data);assert len(found)==1 and found[0]['status']=='open';old=found[0]['evidence']
add=' 2026-10-14 R110 private '+commit+': R109 four shown slow rides author approved; four complete current scale/lamellar saber/lance full-speed riding natives ready for author review. Preserve original corrected hands/outfits and R82/R83 timing through fitted R98 carrier; original galloping body/armor/tack/underlap with current palette slots.65 half-frame source/saved checks,9 cuff/equipped samples per action;256 complete loop renders and28 production angle/grip proofs self-reviewed, verified private backup. Known fit concerns, author motion verdict and wider unit/export/game gates OPEN. No sprites/runtime/install/game/desktop. Authority '+artifact+'.'
add+=' New R110-WAIST-FIT: small scale-mail waist-trim poke-through under the counter-lean is actually observed and remains OPEN; private design_r110/OPEN_WAIST_FIT.json. Native motion review is not complete outfit/export acceptance.'
token=json.dumps(old,ensure_ascii=False)
if text.count(token)!=1:token=json.dumps(old,ensure_ascii=True)
assert text.count(token)==1;found[0]['evidence']=old+add;updated=text.replace(token,json.dumps(old+add,ensure_ascii=False),1);assert json.loads(updated)==data;assert p.read_bytes()==raw
p.write_bytes((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'')+updated.encode('utf-8'))
claim='2026-10-14 Sol CLAIM Mameluke R110 full-speed riding: author approves four R109 slow-riding natives and requests full-speed on both armor styles with saber/lance. Own private art/mameluke/design_r110 plus exact R109 approval/checklist/handoff; shared additive X-MAMELUKE-01 evidence and WORK_LOG release only. Preserve approved R76/R84 coordinated gallop, current original hands/outfits, and explicit action-specific galloping horse armor/tack. Full native multi-angle review first; no sprites/runtime/install/game/desktop/Downloads changes.'
p=R/'WORK_LOG.md';raw=p.read_bytes();needle=claim.encode();assert raw.count(needle)==1
new=raw.replace(needle+b'\r\n',b'',1) if needle+b'\r\n' in raw else raw.replace(needle+b'\n',b'',1);assert p.read_bytes()==raw;p.write_bytes(new)
release='2026-10-14 Sol RELEASED Mameluke R110: four complete scale/lamellar saber/lance full-speed riding natives ready for author review, private '+commit+'. '+artifact+'. R109 slow-riding set approved and frozen. Original0.8s gait, current fitted hands/shield and source galloping body/armor/tack/underlap retained.65 half-frame source/saved observations and9 cuff/equipped samples per action; full native-time production loops and angle/grip proofs self-reviewed, native/media backup verified. Known local fit, final coats/gallery, fast riding/combat/bow/death, export/runtime/game gates OPEN. No game/desktop or Downloads changes.'
t=Path(tempfile.mkdtemp(prefix='mameluke-r110-'));spec=t/'rows.json';message=t/'message.txt'
spec.write_text(json.dumps({'whole':[artifact],'rows':[{'path':'WORK_LOG.md','after':None,'text':release}]}),encoding='utf-8')
message.write_text('record(mameluke): link four current full-speed riding previews\n\nNative review ready; keep author and game acceptance gates open. R109 slow-riding set approved separately.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
subprocess.run([py,str(R/'tools/git/rowcommit.py'),str(R),str(spec),str(message)],check=True)
for args in [['--render'],[]]:subprocess.run([py,str(R/'tools/project_work_items.py'),*args],cwd=R,check=True)
print('R110 stage evidence committed; original shared statuses preserved.')
