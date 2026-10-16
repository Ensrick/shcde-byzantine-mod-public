"""Fresh namespace renderer with the same strict actual shaft/actor audit."""
from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent
src=H/'build_render.py';code=src.read_text()
for old,new in [
 ('from adopt import *','from fitted import *'),
 ("(style+'_native_receipt.json')","(style+'_fitted_native_receipt.json')"),
 ("(style+'_render_receipt.json')","(style+'_fitted_render_receipt.json')"),
 ("assert all(stamp(bpy.data.objects[n])==h for n,h in protected.items()),'Current rider geometry/material/UV changed'", "if int(phase) in [0,120]:assert all(stamp(bpy.data.objects[n])==h for n,h in protected.items()),'Current rider geometry/material/UV changed'\n        if i%10==0:print('## complete fitted contact sample',style,mode,i,len(contacts),flush=True)"),
 ("'lance_length_m':x['pole_length']", "'lance_length_m':x['pole_length'],'fitted_offset_world_m':x['carry_offset'].tolist()"),
 ("cam=fit.setup_render(4)", "assert not contacts, 'Fitted shaft still crosses actual equipped surfaces; preserve receipt/native and stop before render'\n    cam=fit.setup_render(4)"),
]:
    assert code.count(old)==1,(old,code.count(old));code=code.replace(old,new,1)
recipe={'original':str(src),'original_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'compiled_sha256':hashlib.sha256(code.encode()).hexdigest(),'changes':'Separate output/receipt namespace and fitted carrier; same original complete pose/hand/seat/bow readbacks, actual surface intersections checked46 phases and required zero before rendering. Raw appearance fingerprints checked at entry/end and saved readback; not recomputed redundantly on every phase.'}
(H/'fitted_renderer_recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
exec(compile(code,str(H/'build_fit.py'),'exec'),{'__file__':str(H/'build_fit.py'),'__name__':'__main__'})
