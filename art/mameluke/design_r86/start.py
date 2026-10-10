from pathlib import Path
import json,hashlib,subprocess
H=Path(__file__).resolve().parent;R=H.parents[2];S=R.parent/'shcde-byzantine-mod'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=json.loads((H.parent/'design_r85/corrected_scene_receipt.json').read_text())
assert sha(old['scene'])==old['scene_sha256']
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r86');O.mkdir(exist_ok=True)
I=dict(request='No, replace the entirety of the body armor with scale mail outfit. The entire body minus the head.',source_scene=old['scene'],source_sha256=old['scene_sha256'],source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),output=str(O),scope='Complete rider scale outfit below the head: replace lamellar cuirass and its lower/arm coverage with the human-authored Fantasy scaled armor outfit. Preserve head, helmet, original fingers, proportions, rig, animations, weapons, shield and horse. Sash retained as waist accessory unless outfit fit requires adjustment.',author_review='pending',installed=False)
(H/'intake.json').write_text(json.dumps(I,indent=2))
(H/'INCIDENT.md').write_text('''# R85 scope rejection / R86 full outfit\n\nAuthor: “No, replace the entirety of the body armor with scale mail outfit. The entire body minus the head.”\n\nThe R85b native and review are preserved at the hashes in intake.json. It was never installed. Its checks protected its chosen torso-only scope but did not check the full outfit requirement. The incomplete visual result is rejected, not approved. R86 must identify and replace the complete below-head armor ensemble using the downloaded human-authored scale outfit; retain head/helmet, original body proportions, grip, equipment and motion.\n\nBaseline RED: the current visible body inventory still contains the original lamellar armor and patterned body garment outside chest/back; actual R85 images and native preserved. Candidate coverage, fitted-surface checks, original-pose preservation and all-facing native visual review required. These do not replace author approval or certify all other action banks.\n''')
line='2026-10-10 Sol R86 CLAIM: author rejects torso-only R85b scale variant; requests complete scale-mail outfit for entire rider below head. R85b source/native/media/ZIP preserved, uninstalled. Fit human-authored Nordwar outfit on separate native; preserve head/helmet/rig/fingers/equipment/horse. Complete native appearance review before gallery or integration.'
for f in [S/'WORK_LOG.md',H.parent/'TRACKER.md']:
 with f.open('a',encoding='utf-8') as out:out.write('\n'+line+'\n')
print('R86 full-outfit correction claimed')
