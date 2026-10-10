"""Scoped next-action intake and exact previous native approval."""
from pathlib import Path
import json,hashlib,subprocess
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r75');O.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
approved={}
for loadout in ['saber','lance']:
 s=json.loads((H.parent/'design_r74'/f'{loadout}_scene_receipt.json').read_text());m=json.loads((H.parent/'design_r74'/f'{loadout}_media_receipt.json').read_text())
 assert sha(s['scene'])==s['scene_sha256'] and sha(m['gif'])==m['gif_sha256']
 approved[loadout]={k:s[k] for k in ['scene','scene_sha256']};approved[loadout].update(gif=m['gif'],gif_sha256=m['gif_sha256'])
a=H.parent/'design_r74/AUTHOR_APPROVAL_2026-10-09.json'
record={'author_quote':'Great I like it. When riding at full speed I want the lance point out','date':'2026-10-09','scope':'Shown two relaxed mounted native loops, current representative appearance only. Separate full-speed forward lance carry requested; no sprite/runtime/game acceptance.','approved':approved,'installed':False}
if a.exists():assert json.loads(a.read_text())==record
else:a.write_text(json.dumps(record,indent=2),encoding='utf-8')
sources={'approved_idle':{'scene':approved['lance']['scene'],'sha256':approved['lance']['scene_sha256']},'native_gallop_templates':{'scene':'D:/CodexArt/shcde-mameluke-design/design_r51/Captured_Gallop_R51_Templates.blend'},'original_gallop_assembly':{'scene':'D:/CodexArt/shcde-mameluke-design/design_r56/Original_R52_Frozen_Assembly.blend'},'native_lance_thrust_reference':{'scene':'D:/CodexArt/shcde-mameluke-design/design_r67/medium/Mameluke_R67_medium_Lance_Thrust_Playable.blend'}}
for row in sources.values():row['sha256']=sha(row['scene'])
i={'request':'When riding at full speed I want the lance point out','interpretation':'Lance tip forward along horse travel, mounted full-speed carriage rather than thrust; approved relaxed idle unchanged.','output':str(O),'sources':sources,'allowed_changes':'Separate complete gallop candidate; retain existing native horse stride and approved barding treatment. Guarded whole right-arm fitting and rigid lance mount, original fists/materials/rest/bone lengths/constraints. Native preview only.','author_native_approval':False,'installed':False}
(H/'intake.json').write_text(json.dumps(i,indent=2),encoding='utf-8')
with (R/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n2026-10-09 Sol CLAIM Mameluke R75: private shcde-mameluke-design only, full-speed forward lance carry on approved mounted appearance/horse gait. R74 relaxed two-loadout native approval recorded by exact hashes. No shared art builders/runtime/install/desktop changes; later only owned X-MAMELUKE-01 evidence.\n')
print('R74 exact approval recorded; R75 native source paths frozen')
