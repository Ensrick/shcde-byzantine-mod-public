"""Isolated scoped copies of approved verification and native rendering recipes."""
from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent;A=H.parent/'design_r71';B=H.parent/'design_r72'
files={}
for n in ['verify.py','check_whole_arrow_floor.py']:
 p=A/n;files[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest();(H/n).write_bytes(p.read_bytes())
# All original lance-loadout pieces as well as the arrow are checked against
# the licensed render-only bow. The borrowed bow is never saved in this scene.
p=B/'check_render_bow.py';files[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest();t=p.read_text(encoding='utf-8')
old="prop_names=list(dict.fromkeys(['Mameluke_Seljuk_Eagle_Shield_R28','Mameluke_Original_Round_VikingShieldHandle_R16','Mameluke_Arabic_Lance_R42']+S['floor_fit']['objects']))"
assert t.count(old)==1
t=t.replace(old,"P=json.loads((H.parent/'design_r72/scene_receipt.json').read_text());prop_names=list(dict.fromkeys(['Mameluke_Seljuk_Eagle_Shield_R28','Mameluke_Original_Round_VikingShieldHandle_R16','Mameluke_Arabic_Lance_R42',S['arrow']]+P['floor_fit']['objects']))")
(H/'check_render_bow.py').write_text(t,encoding='utf-8')
p=B/'render.py';files[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest();t=p.read_text(encoding='utf-8').replace('Mameluke_R72_Lance_Death_Review','Mameluke_R73_Arrow_Lance_Death_Review')
old="checks=json.loads((H/'equipped_saved_checks.json').read_text());assert checks['scene_sha256']==S['sha256'] and not checks['failed_samples']"
assert t.count(old)==1;t=t.replace(old,"checks=json.loads((H/'saved_checks.json').read_text());assert checks['scene_sha256']==S['sha256'] and not checks['failed_samples']")
t=t.replace("cfg=json.loads", "floor=json.loads((H/'whole_arrow_floor_checks.json').read_text());assert floor['scene_sha256']==S['sha256'] and not floor['failures']\ncfg=json.loads",1)
(H/'render.py').write_text(t,encoding='utf-8')
p=B/'compose.py';files[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest();t=p.read_text(encoding='utf-8').replace('mameluke_ordinary_lance_death_r72.gif','mameluke_arrow_lance_death_r73.gif');(H/'compose.py').write_text(t,encoding='utf-8')
(H/'recipe_sources.json').write_text(json.dumps(files,indent=2),encoding='utf-8')
print('Scoped native arrow checks/render recipes prepared; prior scripts unchanged')
