from pathlib import Path
import json,copy,tempfile,subprocess
H=Path(__file__).resolve().parent;P=H.parents[2];R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
py='C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
banks=json.loads((H/'banks_receipt.json').read_text());m=json.loads((H/'media_receipt.json').read_text());b=json.loads((H/'backup_receipt.json').read_text());q=json.loads((H/'SELF_REVIEW.json').read_text())
assert len(banks)==2 and sum(len(x['presets']) for x in banks.values())==7
assert b['all_member_CRC_and_SHA_verified'] and q['all_complete_loops_and_static_proofs_inspected']
commit=subprocess.check_output(['git','-C',str(P),'rev-parse','HEAD'],text=True).strip()
artifact='docs/art/mameluke_r108_idle_banks_review.json';dest=R/artifact;assert not dest.exists()
record={'issue':'X-MAMELUKE-01','status':'open','stage':'Seven complete current-outfit idles PROPOSED for author native review','private_commit':commit,'private_authority':'../shcde-mameluke-design/art/mameluke/design_r108/CURRENT_REVIEW.json','native_banks':{k:{'scene':v['scene'],'sha256':v['scene_sha256'],'presets':list(v['presets']),'protected_original_assets':v['protected']} for k,v in banks.items()},'review':m['review'],'backup':b['archive'],'backup_sha256':b['archive_sha256'],'backup_verified':True,'checks':{'current_native_actions':7,'candidate_and_reopened_phases_per_action':73,'fixed_cuff_samples_per_pass':37,'whole_equipped_weapon_samples_per_pass':19,'exposed_original_right_hand_triangles':1692,'all_original_finger_controls':40,'complete_source_body_action_curves_preserved_except_four_approved_lance_carry_controls':True,'native_palm_and_hip_bone_mounts_verified':True,'production_materials_and_all_original_geometry_retained_except_accepted_hidden_pole_sleeve_migration':True},'self_review':q,'limits':'Original lining/covered-forearm overlaps and underarm concerns stay OPEN; sampled geometry and native request limits do not certify continuous/all-body clearance. Source native40fps; preview10fps. Native approval is not atlas/native game playback or install acceptance.','author_review':'pending','installed':False,'game_or_desktop_used':False}
dest.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
p=R/'PROJECT_WORK_ITEMS.json';raw=p.read_bytes();text=raw.decode('utf-8-sig');data=json.loads(text);found=[]
def visit(x):
    if isinstance(x,dict):
        if x.get('id')=='X-MAMELUKE-01':found.append(x)
        for v in x.values():visit(v)
    elif isinstance(x,list):
        for v in x:visit(v)
visit(data);assert len(found)==1 and found[0]['status']=='open';old=found[0]['evidence']
add=' 2026-10-14 R108 private '+commit+': current scale saber relaxed/attentive/look-around and both scale/lamellar lance relaxed/attentive prepared for author review. Preserve exact R101/R103 appearances and R104/R105/R107 source motion; old R74/R77 right lance carry only, current left shield retained. Measured native palm/hip parents; original fists/rig/limits/materials retained.73 candidate/reopened poses per clip,37 fixed cuff and19 equipped samples per pass; full decoded production loops and multi-angle/grip proofs self-reviewed. Verified native/review backup. Self-link Blender crash preserved and avoided by copying actual same-file actions. Covered forearm/lining/underarm and author verdict/riding/rest of unit/export/game remain OPEN. No sprites/runtime/install/game/desktop. Authority '+artifact+'.'
token=json.dumps(old,ensure_ascii=False)
if text.count(token)!=1:token=json.dumps(old,ensure_ascii=True)
assert text.count(token)==1;found[0]['evidence']=old+add;updated=text.replace(token,json.dumps(old+add,ensure_ascii=False),1);assert json.loads(updated)==data
assert p.read_bytes()==raw;p.write_bytes((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'')+updated.encode('utf-8'))
claim='2026-10-14 Sol CLAIM Mameluke R108 idle adoption: author requests approved relaxed and attentive idles on remaining scale-mail and lance versions, with previews before riding. Own private design_r108 recipes/candidates/review and scoped Mameluke approval/checklist/evidence rows only. Preserve R101/R103 fitted appearance, R104/R105/R107 approved actions and original fists/materials/rig/guards; headless Blender only. No sprites/runtime/install/game/desktop changes.'
p=R/'WORK_LOG.md';raw=p.read_bytes();needle=claim.encode();assert raw.count(needle)==1
new=raw.replace(needle+b'\r\n',b'',1) if needle+b'\r\n' in raw else raw.replace(needle+b'\n',b'',1);assert p.read_bytes()==raw;p.write_bytes(new)
release='2026-10-14 Sol RELEASED Mameluke R108: seven complete current-outfit idles ready for author native review, private '+commit+'. '+artifact+'. Scale saber relaxed/attentive/look-around; scale and lamellar lance relaxed/attentive with current corrected shield arm and original upright carry. Exact source body curves,40 original finger controls, native limits and original appearance protected; measured native palm/hip mounts.73 candidate/reopened poses,37 cuff/19 equipped samples per pass and complete decoded multi-angle production media self-reviewed; native/review archive CRC/all SHA verified. Same-file Blender self-link crash preserved and corrected via actual Action copies. Known covered forearm/lining/underarm and author/wider unit/export/game gates OPEN. No sprite/runtime/install/game/desktop changes.'
t=Path(tempfile.mkdtemp(prefix='mameluke-r108-'));spec=t/'rows.json';message=t/'message.txt'
spec.write_text(json.dumps({'whole':[artifact],'rows':[{'path':'WORK_LOG.md','after':None,'text':release}]}),encoding='utf-8');message.write_text('record(mameluke): link current outfit idle review banks\n\nSeven complete native clips ready for author review; keep game and wider unit gates open.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
subprocess.run([py,str(R/'tools/git/rowcommit.py'),str(R),str(spec),str(message)],check=True)
for args in [['--render'],[]]:subprocess.run([py,str(R/'tools/project_work_items.py'),*args],cwd=R,check=True)
print('R108 evidence linked; author review pending; whole unit remains open.')
