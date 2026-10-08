"""Append only the owned R136 evidence; no issue is closed by source previews."""
import json,re
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
bank=json.loads((O/'bank_attachment_audit.json').read_text());assert len(bank['actions'])==30
assert len(json.loads((O/'native_idle_audit.json').read_text())['results'])==2
assert len(json.loads((O/'saved_cloth_audit.json').read_text())['results'])==2
assert json.loads((O/'media_receipt.json').read_text())['complete_mp4_decode_pass']
IDS=['U-BOR-01','U-BOR-02','U-BOR-03','U-BOR-06']
marker=' R136 equipment and spear-idle review (2026-10-08):'
evidence=marker+' PROPOSED preview copies propagate the approved R135 saddle case to30 current action sources, including16 standing/moving bow aims and both released/grounded death endings. Reopened whole/half attachment regression and exact original model/curve preservation pass. New relaxed and attentive spear-ready native idles retain original fists/limb lengths; both fresh six-cycle native cape bakes and final641-phase equipment audits pass. Complete three-camera loops and multi-action sheets: art/border_rider/review/equipment_idle_r136/README.md and review_manifest.json. Source author verdict, full coat/shield/facing export, assignment and live acceptance remain pending. No install.'
board=R/'PROJECT_WORK_ITEMS.json';b=board.read_bytes()
for k in IDS:
 at=b.index(('"id": "'+k+'"').encode());end=b.index(b'"acceptance"',at);piece=b[at:end]
 m=re.search(rb'("evidence"\s*:\s*)("(?:[^"\\]|\\.)*")',piece);s=json.loads(m.group(2))
 if marker in s:continue
 piece=piece[:m.start(2)]+json.dumps(s+evidence,ensure_ascii=False).encode()+piece[m.end(2):];b=b[:at]+piece+b[end:]
board.write_bytes(b)
p=R/'ISSUES.md';lines=p.read_bytes().splitlines(keepends=True)
for k in IDS:
 ix=[i for i,x in enumerate(lines) if ('| '+k+' - ').encode() in x];assert len(ix)==1
 if marker.encode() in lines[ix[0]]:continue
 f=lines[ix[0]].decode().rstrip('\r\n').split('|');f[3]=f[3].rstrip()+evidence+' ';lines[ix[0]]='|'.join(f).encode()+b'\n'
p.write_bytes(b''.join(lines))
p=R/'WORK_LOG.md';lines=p.read_bytes().splitlines(keepends=True);ix=[i for i,x in enumerate(lines) if b'| Equipment and spear idles R136 |' in x];assert len(ix)==1
lines[ix[0]]=b'| 2026-10-08 | Sol (Border Rider art) | Equipment and spear idles R136 | art/border_rider/review/equipment_idle_r136/; owned U-BOR-01/02/03/06 | COMPLETE proposed 3D preview: thirty equipped action copies, relaxed/attentive spear idles, fresh native capes, saved whole/half attachment/model/grip audits, complete multi-angle videos and sheets. Author review pending; sources preserved. No desktop/game/export/install. |\n'
p.write_bytes(b''.join(lines))
p=R/'DESIGN.md';b=p.read_bytes();line=b'- Border Rider direction (2026-10-08, R136): propagate the approved saddle-mounted case across current actions, empty during drawn-bow states; retain released death endings. Prepare stationary relaxed and attentive spear-ready idles with bow stowed, source fists and native cloth preserved. Source previews require author review before sprite export/install.\n'
if b'Border Rider direction (2026-10-08, R136)' not in b:p.write_bytes(b+b'\n'+line)
p=R/'art/border_rider/ANIMATION_CHECKLIST.md';b=p.read_bytes();section=b'## R136 complete saddle fitting and spear idles\n\nThirty current source copies now use the R135 approved case fit, with an empty case for all16 relative bow aims. Original model/motion/masks remain protected. Both deaths retain their full native drop and original grounded case surface; whole/half endpoint checks include the release boundary. Two new spear-ready stationary idles reuse the complete seated source clip and approved lance arm, with original fists, fixed limb lengths and fresh six-cycle capes. Saved native and equipped audits each cover641 phases per idle; complete three-camera media and action sheets are in review/equipment_idle_r136/README.md. Internal failures and corrected regressions are retained in INCIDENTS.md. All related issues remain open for author verdict, coat/shield/facing export, runtime assignment and live acceptance. No game launch or install.\n'
if b'## R136 complete saddle fitting and spear idles' not in b:p.write_bytes(b+b'\n\n'+section)
current=R/'art/border_rider/CURRENT_ART.json';b=current.read_bytes()
if b'"equipment_idle_r136"' not in b:
 entry=dict(review='art/border_rider/review/equipment_idle_r136/README.md',state='PROPOSED complete equipment and spear-idle previews; author review pending',active=True,manifest='art/border_rider/review/equipment_idle_r136/review_manifest.json',bank_sources=30,relaxed_preview='art/border_rider/review/equipment_idle_r136/spear_relaxed_r136.mp4',attentive_preview='art/border_rider/review/equipment_idle_r136/spear_attentive_r136.mp4',scope='Approved R135 case propagated, full death drop/end retained, original motion/data/fists protected, two whole seated spear idles with fresh capes. One coat/shield preview; full variant/facing export and game assignment pending.',installed=False)
 at=b.rfind(b'}');assert at>=0
 current.write_bytes(b[:at].rstrip()+b',\n  "equipment_idle_r136": '+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n  ').encode()+b'\n}\n')
print('Owned R136 tracking updated; no issues closed')
