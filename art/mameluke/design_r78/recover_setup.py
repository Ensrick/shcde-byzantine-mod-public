"""Recover recipe-only initialization failure without touching sources/candidate."""
from pathlib import Path
import json,hashlib,shutil
H=Path(__file__).resolve().parent;P=H.parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
O=Path(json.loads((H/'intake.json').read_text(encoding='utf-8'))['output'])
shutil.copy2(H/'setup.py',O/'failed_setup_2026-10-10.py')
# RED: path substring replacement also edits the media receipt path, so a
# subsequent redundant marker replacement fails. Reproduce before correcting.
t=(P/'design_r77/compose.py').read_text(encoding='utf-8')
red=t.replace('design_r74/lance','design_r74/saber');assert 'lance_media_receipt.json' not in red
assert 'saber_media_receipt.json' in red
replacements=[('design_r74/lance','design_r74/saber'),('Alert lance','Alert saber'),('mameluke_alert_lance_r77','mameluke_alert_saber_r78'),('mameluke_relaxed_vs_alert_r77','mameluke_relaxed_vs_alert_r78'),('Full horse/lance clipped','Full horse/saber clipped')]
for old,new in replacements:assert old in t;t=t.replace(old,new)
assert 'design_r74/saber' in t and 'saber_media_receipt.json' in t and 'lance_media_receipt.json' not in t
assert not (H/'compose.py').exists();(H/'compose.py').write_text(t,encoding='utf-8')
t=(P/'design_r77/inventory.py').read_text(encoding='utf-8');old="'Mameluke_Arabic_Lance_R42']";assert t.count(old)==1;t=t.replace(old,"'Mameluke_Arabic_Lance_R42','Mameluke_Sabre_Roll_Corrected_R10']");assert not (H/'inventory.py').exists();(H/'inventory.py').write_text(t,encoding='utf-8')
with (R/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n2026-10-10 Sol CLAIM Mameluke R78: private saber native idle only. Setup recipe generation failed on a redundant substring marker after writing motion/bake/render recipes. Failed setup preserved in local output; RED reproduces path replacement collision, GREEN uses one exact path change. Native probe had already started using correct intact motion script before failure gating; no native scene was saved, no shared inputs or game bytes changed. Finish missing initialization without rerunning setup. Subsequent dependent jobs must run only after inspected success. Preserve all prior approved sources, fists, horse/legs/appearance/constraints; shared scope only owned board evidence/log.\n')
(H/'INCIDENT.md').write_text('''# R78 recipe initialization failure — 2026-10-10

Expected: initialize all private recipes and claim before a native probe.
Observed: setup failed on a redundant compose-path marker; motion.py existed
and the caller incorrectly launched its probe despite setup failure. No native
scene save, shared recipe edit, deployment or game/desktop interaction occurred.

Cause (reproduced): replacing `design_r74/lance` also changed the receipt path
`design_r74/lance_media_receipt.json`. The second marker no longer existed.
The original setup recipe is retained in the output directory. recover_setup.py
reproduces RED, performs a single replacement and verifies both paths GREEN.
It only finishes missing compose/inventory files and logs ownership. Native
pose/equipment checks are unchanged. Do not rerun append-once initialization.
Run each dependent phase separately and inspect its result before the next call.

Both mandatory failure policies read before recovery. This is authoring-agent
self-audit, not an independent review. Native visual acceptance remains pending.
''',encoding='utf-8')
(H/'setup_regression.json').write_text(json.dumps({'red':'Redundant old marker absent after first production replacement','green':'Single replacement yields correct source folder and receipt path','native_or_game_bytes_changed_by_recovery':False},indent=2),encoding='utf-8')
print('Recipe initialization recovered with RED/GREEN evidence; source motion untouched.')
