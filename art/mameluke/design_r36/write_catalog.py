"""List all ten completed static finish/trim designs; no game variant logic."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent
labels={('design_r33','warm'):'Warm metal / Gold',('design_r33','blue_grey'):'Blue-grey / Gold',('design_r34','warm'):'Warm metal / Silver',('design_r34','blue_grey'):'Blue-grey / Silver',('design_r35','ruddy_gold'):'Deep ruddy red / Gold',('design_r35','ruddy_silver'):'Deep ruddy red / Silver',('design_r36','brass_gold'):'Muted brass / Gold',('design_r36','brass_silver'):'Muted brass / Silver',('design_r36','charcoal_gold'):'Charcoal black / Gold',('design_r36','charcoal_silver'):'Charcoal black / Silver'}
lines=['# Mameluke static finish catalogue — 2026-10-04','','Ten independent art designs: five base finishes, each gold or silver trim.','Current models share geometry, pose, cloth/team-color setup and equipment.','Helmet alternates matching base metal with its trim; shield motifs follow','trim. Gold/yellow cloth embroidery is independent of metal ornament.','','These are preserved offline art checkpoints, not installed game variants.','Appearance awaits author selection; recruitment/spawn pools and animation','exports are separate work. Every referenced candidate has a verified source','preservation receipt and packed-scene backup.','','| Finish / trim | Scene | SHA256 |','|---|---|---|']
for folder in ('design_r33','design_r34','design_r35','design_r36'):
 m=json.loads((H.parent/folder/'manifest.json').read_text())
 for v in m['variants']:
  p=Path(v['candidate']);assert hashlib.sha256(p.read_bytes()).hexdigest()==v['candidate_sha256']
  lines.append(f'| {labels[(folder,v["finish"])]} | [{p.name}]({p.as_posix()}) | `{v["candidate_sha256"]}` |')
lines+=['','R35/R36 author previews: `D:/CodexArt/shcde-mameluke-design/design_r36/review/`,','separate mounted/detail boards for ruddy, brass and charcoal. Each board','places gold trim on the left and silver on the right. All models and source','recipes are retained; no desktop control or game launch was performed.','','Reproduction: follow the README and manifest in each design directory.','R36 extends the finish process with semantic plate-region guards so brass','cannot be mistaken for gold by the older silver recoloring branch.']
(H.parent/'VARIANT_CATALOG.md').write_text('\n'.join(lines)+'\n');print('Verified and catalogued all ten static finish designs')
