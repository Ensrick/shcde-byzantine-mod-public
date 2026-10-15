from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r111')
assert not O.exists();O.mkdir(parents=True)
case={'request':'Do it, get the saber cuts and lance thrusts ready for both armor types and show me previews.','date':'2026-10-15','appearance':'Approved R108 original fitted scale/lamellar idle banks. Later R109/R110 riding banks remain separate frozen authorities.','sources':'R69 author-approved full saber down/up cuts; R67 preserved medium/downward lance candidates, not retrospectively approved. R74 relaxed neutral used for whole-body source deltas.','allowed':'Eight complete native attacks/recoveries in two dedicated current-outfit banks. Preserve source clocks, horse cycle, source shoulder/torso drive. Right controls keep original native rest/limits, hands/fingers and palm mounts. Fitted left shield arm preserved. Any cuff clearance requires separate documented bounded derivative, no original edits.','protected':'All original meshes/topology/UV/weights/materials/images/rest/constraints/actions, original forty finger controls, arm lengths/translations/scales, equipment design/palette. No sprites/runtime/game/desktop.','review':'Complete native production-material multi-angle timelines and grip proofs; original timing labelled; no author or game acceptance until verdict.','author_review':'pending','installed':False}
(H/'case.json').write_text(json.dumps(case,indent=2)+'\n',encoding='utf-8')
print('R111 namespace and bounded adoption case created.')
