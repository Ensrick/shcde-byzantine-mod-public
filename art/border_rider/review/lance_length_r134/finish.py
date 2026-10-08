"""Freeze this review and reconcile owned delivery evidence without changing states."""
import json,re,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
inputs=json.loads((O/'inputs.json').read_text());receipts={}
for a in inputs:
 p=O/(a['id']+'_receipt.json');d=json.loads(p.read_text());assert sha(R/d['source'])==d['source_sha256'] and sha(R/d['candidate'])==d['candidate_sha256']
 assert not d['added_cloth_contact_frames'];receipts[a['id']]={k:d[k] for k in ('source','source_sha256','candidate','candidate_sha256','frame_range','fps','original_length_m','new_length_m')}
todo=(R/'art/border_rider/review/lance_riding_r133/TODO.md').read_text()
todo=todo.replace('R133 complete source preview PROPOSED. Author verdict pending; no export/install.','R133 shown motion 3D-APPROVED (2026-10-08); R134 longer-lance geometry PROPOSED. No export/install.')
todo=todo.replace('single locomotion/equipment source task','scoped locomotion/equipment source tasks')
todo+='\nR134 adds the same +36cm tipward shaft extension to fifteen current source copies.\nThe author must review the new length; all final native facings/layers/variants\nremain part of the final export gate. Original motion and source files are frozen.\n'
(O/'TODO.md').write_text(todo)
manifest={'status':'PROPOSED','installed':False,'exported':False,'author_review':'Lance length pending; R133 shown riding motion 3D-APPROVED separately.','geometry':{'old_length_m':2.4,'new_length_m':2.76,'increase_percent':15,'tipward_extension_m':.36,'grip_local_z_m':1,'wood_vertices':12,'metal_head_vertices':32,'metal_butt_vertices':12,'head_and_butt_shape_preserved':True},'actions':receipts,'coverage':{'source_scenes':len(receipts),'complete_whole_frames':sum(len(json.loads((O/(a['id']+'_receipt.json')).read_text())['checks']) for a in inputs),'other_motion_and_visible_surfaces_preserved':True,'new_sampled_cape_contact_frames':0,'not_certified':'Continuous contacts, all relative aims and horse facings/variants, final native event pairing, exported/installed/current game acceptance.'},'reviewed_media':['lance_before_after_r134.jpg','lance_angles_r134.jpg','longer_lance_riding_r134_full_cycle.jpg','longer_lance_attack_r134_full_cycle.jpg','other_action_length_checks_r134.jpg'],'files':{p.name:sha(p) for p in O.iterdir() if p.is_file() and p.name!='review_manifest.json'}}
for p in manifest['reviewed_media']:assert (O/p).exists(),p
(O/'review_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
marker=' R134 lance-length review (2026-10-08):'
evidence=marker+' R133 riding motion 3D-APPROVED: The animation looks good; exact source/media bound in art/border_rider/review/lance_riding_r133/approval.json. Separate PROPOSED +15-percent lance (2.40 to2.76m), 36cm tipward, original head/butt/grip retained in fifteen current source copies. Complete saved motion/other surfaces preserved and sampled new cape contacts zero; native material comparison and full riding/medium-attack clips reviewed. art/border_rider/review/lance_length_r134/README.md and review_manifest.json. Length verdict, full directional/variant export and game acceptance pending. No install.'
p=R/'PROJECT_WORK_ITEMS.json';b=p.read_bytes()
for item in ('U-BOR-02','U-BOR-03','U-BOR-06'):
 at=b.index(('"id": "'+item+'"').encode());end=b.index(b'"acceptance"',at);part=b[at:end];m=re.search(rb'("evidence"\s*:\s*)("(?:[^"\\]|\\.)*")',part);s=json.loads(m.group(2))
 if marker not in s:
  part=part[:m.start(2)]+json.dumps(s+evidence,ensure_ascii=False).encode()+part[m.end(2):];b=b[:at]+part+b[end:]
p.write_bytes(b)
p=R/'art/border_rider/ANIMATION_CHECKLIST.md';b=p.read_bytes()
heading=b'## R134 lance length and R133 motion approval'
section=b'\n\n'+heading+b'\n\nAuthor approves the shown R133 riding motion: "The animation looks good."\nExact approval: review/lance_riding_r133/approval.json.\n\nR134 proposes a 15-percent longer lance across fifteen current scene copies,\nwith unchanged original motion, grip and metal-head shape. Full action and\nequipment review: review/lance_length_r134/README.md and review_manifest.json.\nNew length verdict, all final facings/layers/variants, source-to-native event\npairing, export and installation remain open. No game launch or install.\n'
if heading not in b:p.write_bytes(b+section)
p=R/'DESIGN.md';b=p.read_bytes();line=b'\n\nBorder Rider direction (2026-10-08, R134): author approves shown spear/shield riding motion; lengthen the lance modestly across actions, preserving its grip and existing motion. New length is a separate 3D review; see art/border_rider/review/lance_length_r134/README.md.\n'
if b'Border Rider direction (2026-10-08, R134)' not in b:p.write_bytes(b+line)
p=R/'WORK_LOG.md';b=p.read_bytes();lines=b.splitlines(keepends=True)
for i,line in enumerate(lines):
 if b'| Lance length R134 and R133 approval |' in line:
  lines[i]=b'| 2026-10-08 | ~~Sol (Border Rider art)~~ | Lance length R134 and R133 approval | art/border_rider/review/lance_length_r134/; R133 approval; owned U-BOR-02/03/06 evidence | PROPOSED +15-percent shaft in fifteen source copies; original grip/head/motion/surfaces preserved and complete sampled cape crossings unchanged. Fixed-camera native comparison and full riding/attack review ready. R133 motion credited 3D-APPROVED. New length/export/install/game QA pending; no game/desktop. |\n'
p.write_bytes(b''.join(lines))
print('Review frozen:',len(receipts),'scenes,',manifest['coverage']['complete_whole_frames'],'whole source frames; owned evidence updated')
