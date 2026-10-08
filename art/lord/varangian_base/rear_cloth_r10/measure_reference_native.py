"""Inspect actual reference-based native fabric/rest, no art mutations."""
import bpy,sys,json,numpy as np
from pathlib import Path
folder=Path(bpy.data.filepath).parent;report=json.loads((folder/'report.json').read_text())
cape=bpy.data.objects['Lord_R10_Native_Free_Cloak'];cl=next(m for m in cape.modifiers if m.type=='CLOTH');cl.show_viewport=False
rest=np.array([v.co[:] for v in cl.settings.rest_shape_key.data]);raw=np.load(folder/'raw_cloth.npz')['positions'];start,end=report['review_frames'];assert raw.shape==(end,1089,3)
edges=np.array([e.vertices[:] for e in cape.data.edges]);lengths=np.linalg.norm(rest[edges[:,1]]-rest[edges[:,0]],axis=1);selection=lengths>.005
e=edges[selection];strain=np.linalg.norm(raw[start-1:,e[:,1]]-raw[start-1:,e[:,0]],axis=2)/lengths[selection]
index=np.unravel_index(np.argmax(strain),strain.shape);vel=np.diff(raw[start-1:],axis=0);speed=np.linalg.norm(vel,axis=2);cos=(vel[1:]*vel[:-1]).sum(2)/np.maximum(speed[1:]*speed[:-1],1e-14)
result=dict(maximum_edge_stretch=float(strain[index]),worst_frame=int(index[0]+start),worst_edge=e[index[1]].tolist(),maximum_native_step_m=float(speed.max()),large_single_frame_reversals=int(((speed[1:]>.04)&(speed[:-1]>.04)&(cos<-.5)).sum()),
 first_last_maximum_vertex_difference_m=float(np.linalg.norm(raw[start-1]-raw[end-1],axis=1).max()),rest_key=cl.settings.rest_shape_key.name,
 cloth_settings={k:getattr(cl.settings,k) for k in ['quality','mass','air_damping','tension_stiffness','compression_stiffness','shear_stiffness','bending_stiffness','tension_damping','shear_damping','compression_damping','bending_damping','use_dynamic_mesh']},
 scope='Exact native samples against actual flat material rest edges over5mm; world-space temporal diagnostics include approved body motion. First-last delta is not a loop approval. No smoothing or force attribution.')
(folder/'native_fabric_audit.json').write_text(json.dumps(result,indent=2));print('## Reference fabric',json.dumps(result),flush=True)
