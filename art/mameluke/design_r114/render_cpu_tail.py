"""Independent two-thread CPU batch for the last three lamellar riding aims."""
from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent;src=H/'render_bank.py';code=src.read_text()
for before,after in [("O/'frames'","O/'frames_cpu_tail'"),("(case+'_readback.json')","(case+'_tail_readback.json')"),("(case+'_render.json')","(case+'_tail_render.json')"),('for aim in range(1,8):','for aim in range(5,8):'),("print('## all seven rendered',case,flush=True)","print('## tail aims5..7 rendered',case,flush=True)")]:
    assert code.count(before)==1;code=code.replace(before,after,1)
start=code.index("prefs=bpy.context.preferences.addons['cycles'].preferences");end=code.index(';views=',start);code=code[:start]+"s.cycles.device='CPU'"+code[end:]
recipe={'source':str(src),'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'compiled_sha256':hashlib.sha256(code.encode()).hexdigest(),'scope':'Same native review and complete checks on two CPU threads; independent aims5..7 output/receipt namespace, no extra GPU scene allocation.'};dest=H/'cpu_tail_renderer_recipe.json';assert not dest.exists();dest.write_text(json.dumps(recipe,indent=2)+'\n');exec(compile(code,str(H/'render_cpu_tail.py'),'exec'),{'__file__':str(H/'render_cpu_tail.py'),'__name__':'__main__'})
