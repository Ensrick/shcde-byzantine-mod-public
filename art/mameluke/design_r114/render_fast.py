"""Fresh media namespace; cache identical-pose camera/loadout comparisons.

Original partial images, readback receipts, logs and snapshots stay preserved.
No source action, image sampling, fit, camera or render quality changes.
"""
from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent;src=H/'render_bank.py';code=src.read_text()
for before,after in [("O/'frames'","O/'frames_optimized'"),("(case+'_readback.json')","(case+'_fast_readback.json')"),("(case+'_render.json')","(case+'_fast_render.json')")]:
    assert code.count(before)==1;code=code.replace(before,after,1)
recipe={'source':str(src),'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'compiled_sha256':hashlib.sha256(code.encode()).hexdigest(),'scope':'Fresh output/receipt namespace. Current common.apply skips only duplicate same-data/index/mount calls between camera/loadout comparisons; source pose readbacks still happen for every distinct sample. No image sampling, quality, camera, action or fitting changes.'};(H/'optimized_renderer_recipe.json').write_text(json.dumps(recipe,indent=2)+'\n');exec(compile(code,str(H/'render_fast.py'),'exec'),{'__file__':str(H/'render_fast.py'),'__name__':'__main__'})
