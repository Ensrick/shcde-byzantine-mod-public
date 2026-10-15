"""Exact renderer with the documented boundary-selected cache and fresh namespace."""
from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent;src=H/'render.py';code=src.read_text()
old="rec=json.loads((H/'capture_receipt.json').read_text());style=";assert code.count(old)==1
code=code.replace(old,"rec=json.loads((H/'capture_boundary_receipt.json').read_text());style=",1)
old="views={'quarter':";assert code.count(old)==1
code=code.replace(old,"O=O/'boundary_fix';O.mkdir(exist_ok=True)\nviews={'quarter':",1)
(H/'fixed_renderer_recipe.json').write_text(json.dumps({'source':str(src),'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'compiled_sha256':hashlib.sha256(code.encode()).hexdigest(),'operation':'Only selected capture receipt and distinct native/frame output namespace. Source body, shot, lighting/cameras/guard/pose checks unchanged.'},indent=2)+'\n')
exec(compile(code,str(H/'render_fixed.py'),'exec'),{'__file__':str(H/'render_fixed.py'),'__name__':'__main__'})
