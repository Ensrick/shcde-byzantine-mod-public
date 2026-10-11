"""Read-only source/candidate material inventory after preservation refusal."""
from pathlib import Path
import bpy,json,sys
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';sys.path.insert(0,str(H))
from audit import c,shader
case=json.loads((H/'case.json').read_text(encoding='utf8'));rows=[]
for p in [R/case['source'],W/'Cataphract_Helmet_Steel_R108.blend']:
    bpy.ops.wm.open_mainfile(filepath=str(p))
    rows.append({'path':p.relative_to(R).as_posix(),'sha256':c.sha(p),
     'materials':{m.name:{'hash':shader(m),'users':m.users,'fake_user':m.use_fake_user} for m in bpy.data.materials if not m.name.startswith('R108_')}})
a,b=rows;missing=sorted(set(a['materials'])-set(b['materials']))
changed=[n for n in a['materials'].keys() & b['materials'].keys() if a['materials'][n]['hash']!=b['materials'][n]['hash']]
out={'rows':rows,'missing_original_materials':missing,'changed_remaining_original_materials':changed}
(H/'save_diagnostic.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
print('## R108 saved material diagnostic',json.dumps({'missing':missing,'changed_remaining':changed}),flush=True)
