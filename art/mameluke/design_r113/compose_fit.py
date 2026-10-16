"""Publish only the fitted review; direct-copy failure stays separate."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;src=H/'compose.py';code=src.read_text()
for style in ['scale','lamellar']:
    standing=json.loads((H/(style+'_fitted_render_receipt.json')).read_text());moving=json.loads((H/(style+'_moving_render_receipt.json')).read_text())
    assert len(standing['images'])==86 and len(moving['images'])==86
    native=standing['native']+moving['native'];assert len(native)==2 and all(not r['lance_actual_surface_contacts'] for r in native)
    (H/(style+'_selected_render_receipt.json')).write_text(json.dumps({'images':standing['images']+moving['images'],'native':native},indent=2)+'\n')
for old,new in [
 ("V=O/'review'","O=O/'fitted';V=O/'review'"),
 ("(style+'_render_receipt.json')","(style+'_selected_render_receipt.json')"),
 ("(H/'media_receipt.json')","(H/'fitted_media_receipt.json')"),
 ('follows that unit’s saddle-supported back-carry path, with its sling and cuffs','follows that unit’s changing back-carry direction, fitted around the Mameluke’s back equipment, with sling and cuffs'),
 ('../../design_r112/review/index.html','../../../design_r112/review/index.html'),
]:
    assert code.count(old)==1,(old,code.count(old));code=code.replace(old,new,1)
exec(compile(code,str(H/'compose_fit.py'),'exec'),{'__file__':str(H/'compose_fit.py'),'__name__':'__main__'})
