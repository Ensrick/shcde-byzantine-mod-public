import bpy,json,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent
p=H/'render.py';t=p.read_text();mark="probe='--probe' in sys.argv";ns={'__file__':str(p)};exec(compile(t[:t.index(mark)],str(p),'exec'),ns)
ob=ns['garments']['Cataphract_R7_Hind_Quarter_Armor'];out=[]
inputs=np.load(ns['W']/'physics_input.npz');source=np.load(ns['W']/'capture.npz');raw=np.load(ns['W']/'native_physics_raw.npz')
setup=json.loads((H/'physics_settings.json').read_text());group=ob.vertex_groups['R50_Upper_Sewn_Attachment'];pins=[v.index for v in ob.data.vertices if any(g.group==group.index and g.weight>.99 for g in v.groups)]
for phase in [5,6,9]:
 ns['update'](phase);ht=ns['leg_tree']();horse=ns['horse_mesh'];e=horse.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();hq=np.array([list(e.matrix_world@v.co) for v in me.vertices]);e.to_mesh_clear();print('## horse cache difference',phase,float(abs(hq-source['collider_Horse'][phase]).max()),flush=True)
 n='Cataphract_R7_Hind_Quarter_Armor';print('## pin errors',phase,float(abs(raw[n][phase,pins]-inputs[n][phase,pins]).max()),flush=True)
 for label,q in [('input',inputs[n][phase]),('raw',raw[n][phase]),('closed',ns['raw'][n][phase])]:
  for m in ob.modifiers:m.show_viewport=False
  ob.data.vertices.foreach_set('co',q.ravel());ob.data.update();bpy.context.view_layer.update();print('## surface',phase,label,len(ns['mesh_tree'](ob).overlap(ht)),flush=True)
