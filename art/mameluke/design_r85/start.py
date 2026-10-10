"""Freeze approved native sources for a separate scale-mail design review."""
from pathlib import Path
import hashlib,json,subprocess
H=Path(__file__).resolve().parent;P=H.parent;R=H.parents[2];shared=R.parent/'shcde-byzantine-mod'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
S=json.loads((P/'design_r84/scene_receipt.json').read_text());M=json.loads((P/'design_r84/media_receipt.json').read_text())
assert sha(S['scene'])==S['scene_sha256']
approval=P/'design_r84/AUTHOR_APPROVAL_2026-10-10.json';assert not approval.exists()
approval.write_text(json.dumps(dict(quote='Good, next',source_commit=head,scene=S['scene'],scene_sha256=S['scene_sha256'],shown_media=M['outputs'],scope='Shown representative native saber gallop only; no other finishes, sprite banks or in-game acceptance.',author_native_approved=True,installed=False),indent=2))
source=json.loads((P/'design_r74/case.json').read_text())['loadouts']['saber']
assert sha(source['scene'])==source['scene_sha256']
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r85');assert not O.exists();O.mkdir()
I=dict(request='Before game integration, we have to make a Scale Mail variant',source_commit=head,source_scene=source['scene'],source_sha256=source['scene_sha256'],output=str(O),allowed='New scale-mail material on verified original rider chest/back armor UV fields only. Preserve every mesh, weight, rig, pose, animation, finger, cloth/team region, gold trim, shield, horse and attachment. Existing scale shoulders/limbs remain. Separate native candidate, no sprite edits.',remaining='Scale visual approval, propagation to appearance/loadout candidates, full eight-facing variant/team/horse/loadout gallery and mounted bow independent aim/gait/layer audit before integration.',installed=False)
(H/'intake.json').write_text(json.dumps(I,indent=2))
line='2026-10-10 Sol R84 shown saber gallop AUTHOR NATIVE APPROVED, exact hashes in design_r84/AUTHOR_APPROVAL_2026-10-10.json. R85 CLAIM separate Mameluke scale-mail rider chest/back variant before gallery/integration, preserve existing body/animations/cloth/trim/horse. No game/desktop/sprite changes; all variants and bow bank audit remain open.'
for name in ['TRACKER.md','DESIGN.md','CODEX_HANDOFF_2026-10-07.md']:
 with (P/name).open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
with (shared/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
print('R85 scale-mail sources frozen, R84 approval recorded')
