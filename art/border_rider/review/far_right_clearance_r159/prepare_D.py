"""Separate D after complete pre-key guard; no edits to rejected/approved scenes."""
import ast,json
from pathlib import Path
O=Path(__file__).resolve().parent
choice=json.loads((O/'selection_D.json').read_bytes());assert choice['amount']==.34 and choice['lateral']==.38
for name in ('build','audit','render','compose','finalize'):
    text=(O/(name+'_C.py')).read_text()
    for a,b in [('build_C','build_D'),('saved_audit_C','saved_audit_D'),('native_render_C','native_render_D'),('back_support_recipe_C','back_support_recipe_D'),('captured_gear_C','captured_gear_D'),('approved_sling_reference_C','approved_sling_reference_D'),('R159C.blend','R159D.blend'),('render_C','render_D'),('selection_C','selection_D'),('probe_C','probe_D')]:text=text.replace(a,b)
    if name=='compose':text=text.replace("else 'C'","else 'D'")
    if name=='finalize':
        text=text.replace("'_C.gif'","'_D.gif'").replace("'_decoded_C.jpg'","'_decoded_D.jpg'").replace('close_phases_C.jpg','close_phases_D.jpg')
        text=text.replace("'round':'R159C'","'round':'R159D'").replace("review['variant']=='C'","review['variant']=='D'").replace('with0.30m lateral','with0.38m lateral')
        old="z.write(O/'build_A.json','build_A.json')";assert text.count(old)==1
        text=text.replace(old,old+"\n    z.write(O/'build_C.json','build_C.json')")
        text=text.replace("'raw_local_only':['build_A.json','build_D.json']","'raw_local_only':['build_A.json','build_C.json','build_D.json']")
    ast.parse(text);dest=O/(name+'_D.py');assert not dest.exists();dest.write_text(text)
print('Prepared D:0.34m rearward/0.38m lateral; complete pre-key pass, saved-source guard still required.')
