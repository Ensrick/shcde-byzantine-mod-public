from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import fit_join as edit
from fixed_contact import contact
f=edit.f;f.open_source();names=[f.CUFF,edit.COAT];original={n:np.array([v.co[:] for v in bpy.data.objects[n].data.vertices],np.float32) for n in names};delta=edit.apply();final={n:np.array([v.co[:] for v in bpy.data.objects[n].data.vertices],np.float32) for n in names}
scope={n:{p.index for p in bpy.data.objects[n].data.polygons if any(i in set(delta['parts'][n]['changed_vertex_ids']) for i in p.vertices)} for n in names}
after=contact(scope)
for n in names:bpy.data.objects[n].data.vertices.foreach_set('co',original[n].reshape(-1));bpy.data.objects[n].data.update()
bpy.context.view_layer.update();before=contact(scope)
(H/'lining_3mm_probe.json').write_text(json.dumps({'source_sha256':f.S['scene_sha256'],'before':before,'after':after,'delta':delta},indent=2),encoding='utf-8');print('## stable full-hand lining fit',before,after,flush=True)
