from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
import cuff_semantics as semantic
rows={}
for style in ['scale','lamellar']:
    bank=read('design_r111/'+style+'_scene_receipt_FAILED_FIT_PROBE.json');assert sha(bank['scene'])==bank['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=bank['scene']);checked=[]
    for p in bank['presets'].values():
        activate(p)
        for f in range(1,p['end']+1,5):
            a.frame(f);c=semantic.contacts(cuff_scope(p));checked.append({'id':p['id'],'frame':f,'cuff':c})
    rows[style]={'observations':checked,'remaining_exposed':[{k:v for k,v in z.items()} for z in checked if z['cuff'][metal(bank['presets'][z['id']])]['exposed_hand_crossings']]}
    write('semantic_probe_progress.json',rows)
    print('## semantic cuff source',style,'samples',len(checked),'remaining exposed',len(rows[style]['remaining_exposed']),flush=True)
write('semantic_cuff_probe.json',rows)
