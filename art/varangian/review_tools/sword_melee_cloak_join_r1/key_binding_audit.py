"""Compare actual frozen cloth display against native solved arrays, not filenames."""
import bpy,sys,json,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
rows=[]
for rev in ('r7','r8'):
 folder=BASE/rev;r=json.loads((folder/'manifest.json').read_text());assert sha(folder/r['candidate'])==r['candidate_sha256'];samples=np.load(folder/'joined_samples.npz')['positions'];bpy.ops.wm.open_mainfile(filepath=str(folder/r['candidate']),load_ui=False)
 sc=bpy.context.scene;bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;o=bpy.data.objects[r['garment']];solid=next(m for m in o.modifiers if m.type=='SOLIDIFY');solid.show_viewport=False
 anim=o.data.shape_keys.animation_data;slot=anim.action_slot
 for f in (0,24,54):
  sc.frame_set(f);bpy.context.view_layer.update();e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();actual=np.array([e.matrix_world@v.co for v in m.vertices]);e.to_mesh_clear();assert actual.shape==samples[f].shape
  rows.append({'revision':rev,'frame':f,'candidate_sha256':r['candidate_sha256'],'bound_slot':slot.identifier if slot else None,'available_slots':[{'identifier':s.identifier,'handle':s.handle,'target_id_type':getattr(s,'target_id_type',None)} for s in anim.action.slots],'active_shape_keys':[(k.name,k.value) for k in o.data.shape_keys.key_blocks if k.value>.001],'maximum_native_replay_error_m':float(np.linalg.norm(actual-samples[f],axis=1).max())})
record('key_binding_audit.json',{'rows':rows,'scope':'Actual three-frame frozen display against same-hash native physics arrays; independent of body/cloth contact count'})
print(json.dumps(rows),flush=True)
