from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r76');O.mkdir(parents=True,exist_ok=True)
C=json.loads((H.parent/'design_r75/case.json').read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(C['scene'])==C['scene_sha256'] and sha(C['gif'])==C['gif_sha256']
quote="He looks extremely stiff while the horse moves, is there a way we can have him use his sea legs of riding to keep from having his head rock back and forth with the horse's motion so much?"
case={'request':quote,'source_scene':C['scene'],'source_scene_sha256':C['scene_sha256'],'source_gif':C['gif'],'source_gif_sha256':C['gif_sha256'],'output':str(O),'source_verdict':'R75 FAILED native author review: stiff whole rider pitches rigidly with horse. Forward lance remains requested.','protected':'R74 approved relaxed idles; original horse/cloth/tack motion, appearance, original fists, limb lengths, joint constraints, saddle contact and rigid palm/lance mount. No sprites/runtime/desktop.','allowed':'Separate mounted gallop correction, coordinated lumbar/thoracic/neck counter-pitch to absorb saddle pitch; no per-finger motion or floating hips.','reference':{'url':'https://pmc.ncbi.nlm.nih.gov/articles/PMC5277006/','scope':'Published simulator gallop study supports pelvis/trunk/neck coordination and head stabilization; not a mounted lance clip or clinical angle prescription.'},'author_native_approval':False,'installed':False}
(H/'intake.json').write_text(json.dumps(case,indent=2),encoding='utf-8')
with (R/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n2026-10-09 Sol CLAIM R76 Mameluke: author rejects stiff R75 rider/head pitch. Preserve exact R75 native scene/GIF/receipts and R74 approval; private shcde-mameluke-design torso/neck counter-pitch correction only. No horse/appearance/fists/limb-guard edits, no game or desktop; owned X-MAMELUKE-01 evidence later.\n')
board=json.loads((R/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'))
def visit(x):
 if isinstance(x,dict):
  if str(x.get('id','')).startswith('X-MAMELUKE'): print(json.dumps(x,ensure_ascii=True))
  for v in x.values(): visit(v)
 elif isinstance(x,list):
  for v in x: visit(v)
visit(board)
print('R75 failed native review preserved; separate R76 intake frozen')
