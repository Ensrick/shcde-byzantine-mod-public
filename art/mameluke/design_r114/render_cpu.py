"""Same native review on two CPU threads, preserving GPU memory for the user."""
from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent;src=H/'render_bank.py';code=src.read_text()
for before,after in [("O/'frames'","O/'frames_cpu'"),("(case+'_readback.json')","(case+'_fast_readback.json')"),("(case+'_render.json')","(case+'_fast_render.json')")]:
    assert code.count(before)==1;code=code.replace(before,after,1)
start=code.index("prefs=bpy.context.preferences.addons['cycles'].preferences");end=code.index(';views=',start);code=code[:start]+"s.cycles.device='CPU'"+code[end:]
recipe={'source':str(src),'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'compiled_sha256':hashlib.sha256(code.encode()).hexdigest(),'scope':'Same actions, native checks, cameras, Cycles sampling, denoising and images on two CPU threads. No extra GPU scene allocation. Separate preserved media namespace.'};dest=H/'cpu_renderer_recipe.json';assert not dest.exists();dest.write_text(json.dumps(recipe,indent=2)+'\n');exec(compile(code,str(H/'render_cpu.py'),'exec'),{'__file__':str(H/'render_cpu.py'),'__name__':'__main__'})
