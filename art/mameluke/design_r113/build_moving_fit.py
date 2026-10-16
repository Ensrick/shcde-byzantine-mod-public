"""Moving-only fresh output after the rear-armor loop-boundary fit failure."""
from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent;src=H/'build_fit.py';code=src.read_text()
needle='recipe={'
assert code.count(needle)==1
extra='''
for before,after in [
 ("for mode in ['stationary','riding']:","O=O/'moving_clearance';O.mkdir(exist_ok=True)\\nfor mode in ['riding']:"),
 ("(style+'_fitted_native_receipt.json')","(style+'_moving_native_receipt.json')"),
 ("(style+'_fitted_render_receipt.json')","(style+'_moving_render_receipt.json')"),
]:
    assert code.count(before)==1,(before,code.count(before));code=code.replace(before,after,1)
'''
code=code.replace(needle,extra+'\n'+needle,1).replace("H/'fitted_renderer_recipe.json'","H/'moving_renderer_recipe.json'")
(H/'moving_wrapper_recipe.json').write_text(json.dumps({'source':str(src),'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'compiled_sha256':hashlib.sha256(code.encode()).hexdigest(),'scope':'Same strict full actual-equipped gate; moving-only fresh output/receipt namespace with measured moving attachment.'},indent=2)+'\n')
exec(compile(code,str(H/'build_moving_fit.py'),'exec'),{'__file__':str(H/'build_moving_fit.py'),'__name__':'__main__'})
