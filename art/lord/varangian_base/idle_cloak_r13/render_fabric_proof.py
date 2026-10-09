"""Matched full-cape close-up via frozen proof renderer; no candidate save."""
import hashlib
from pathlib import Path

recipe = Path(__file__).parent.parent / 'seam_repair_r11/render_proof.py'
code = recipe.read_text()
old = "('close_rear',1.0,Vector((0,0,1.30)),(0,6,1.30+6*math.tan(math.radians(cfg['camera']['elevation_deg']))),(480,480))"
new = "('close_rear',2.0,Vector((0,0,1.05)),(0,6,1.05+6*math.tan(math.radians(cfg['camera']['elevation_deg']))),(480,480))"
assert code.count(old) == 1
code = code.replace(old, new)
exec(compile(code, str(recipe), 'exec'), globals())
receipt = __import__('json').loads((out / 'receipt.json').read_text())
receipt.update(wrapper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               reference_recipe_sha256=hashlib.sha256(recipe.read_bytes()).hexdigest(),
               close_camera_target=[0, 0, 1.05], close_ortho_scale=2.,
               scope='Matched whole-cape material/camera proof for native softness comparison; original scene unchanged. Native trials have not yet had their final seam sewn.')
(out / 'receipt.json').write_text(__import__('json').dumps(receipt, indent=2))
