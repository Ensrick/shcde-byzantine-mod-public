"""Derive isolated R71 review recipes without editing the approved R70 files."""
from pathlib import Path
H=Path(__file__).resolve().parent;B=H.parent/'design_r70'
render=(B/'render.py').read_text(encoding='utf-8')
render=render.replace('Mameluke_R70_Ordinary_Death_Review','Mameluke_R71_Arrow_Death_Review')
render=render.replace("checks=json.loads((H/'equipped_saved_checks.json').read_text());assert checks['scene_sha256']==S['sha256'] and not checks['failed_samples']", "checks=json.loads((H/'saved_checks.json').read_text());assert checks['scene_sha256']==S['sha256'] and not checks['failed_samples']")
render=render.replace('Original current Mameluke bindings and Cycles sprite-path lights; no image generation/painted fixes','Exact approved R70 appearance/complete action plus native-sized donor horse arrow; original Cycles sprite-path lights')
(H/'render.py').write_text(render,encoding='utf-8')
compose=(B/'compose.py').read_text(encoding='utf-8').replace('mameluke_ordinary_death_r70.gif','mameluke_arrow_death_r71.gif')
compose=compose.replace("{view} — ","{view} | ").replace('optimize=False','optimize=True')
(H/'compose.py').write_text(compose,encoding='utf-8')
check=(B/'check_render_bow.py').read_text(encoding='utf-8')
check=check.replace("'Mameluke_Sabre_Roll_Corrected_R10']", "'Mameluke_Sabre_Roll_Corrected_R10',S['arrow']]")
check=check.replace('Actual licensed render-only bow versus released props/floor','Actual licensed render-only bow versus released props/new arrow/floor')
(H/'check_render_bow.py').write_text(check,encoding='utf-8')
print('Derived isolated R71 native render/media/bow-check scripts')
