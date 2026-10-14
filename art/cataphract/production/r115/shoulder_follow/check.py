"""Fresh reopen, unchanged-region proof and actual full-motion RED/GREEN skin check."""
from pathlib import Path
import bpy,sys,json
import numpy as np
H=Path(__file__).resolve().parent;R=H.parents[4];W=H/'_work'
sys.path.insert(0,str(R/'art/cataphract/review/relaxed_idle_r109'))
import native as n
rec=n.read(H/'candidate_receipt.json');basepath=R/rec['source'];dest=R/rec['scene'];assert n.sha(basepath)==rec['source_sha256'] and n.sha(dest)==rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(basepath));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();base=n.protected();ob=bpy.data.objects[rec['object']]
def data(o):
 return {'co':np.array([v.co[:] for v in o.data.vertices],np.float32),'weights':[{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in o.data.vertices],
  'fixed':n.c.digest({'edges':[e.vertices[:] for e in o.data.edges],'polys':[p.vertices[:] for p in o.data.polygons],'uv':{l.name:[x.uv[:] for x in l.data] for l in o.data.uv_layers},'materials':[p.material_index for p in o.data.polygons],'groups':[g.name for g in o.vertex_groups]})}
old=data(ob);states={o.name:n.c.state(o) for o in s.objects};baseline=np.load(W/'baseline_torso.npz');assert baseline['q'].shape[0]==201
ids=np.array([p['id'] for p in rec['patches']]);keep=np.ones(len(old['co']),bool);keep[ids]=False
edges=baseline['edges'];affected=np.any(np.isin(edges,ids),axis=1);ei=np.flatnonzero(affected);ee=edges[ei];q0=baseline['q'][0];l0=np.linalg.norm(q0[ee[:,1]]-q0[ee[:,0]],axis=1);valid=l0>.0001;ei=ei[valid];ee=ee[valid];l0=l0[valid]
oldstrain=np.linalg.norm(baseline['q'][:,ee[:,1]]-baseline['q'][:,ee[:,0]],axis=2)/l0[None,:]
regions=n.read(H/'region_probe.json');assert regions['source_sha256']==rec['source_sha256']
oldbad=sorted(set(i for region in regions['faulty_upper_skin_regions'] for i in region['ids']));assert set(oldbad)==set(ids);assert all(old['weights'][i].get('pelvis',0)>.999 and q0[i,2]>1.99 for i in oldbad)
assert oldstrain.max()>20,'Known visibly defective baseline must fail'
bpy.ops.wm.open_mainfile(filepath=str(dest));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();after=n.protected();ob=bpy.data.objects[rec['object']];new=data(ob)
assert new['fixed']==old['fixed'];assert np.array_equal(old['co'][keep],new['co'][keep]);assert all(old['weights'][i]==new['weights'][i] for i in np.flatnonzero(keep))
for key,values in base.items():assert all(after[key].get(name)==val for name,val in values.items() if key!='meshes' or name!=ob.name),key
assert states=={o.name:n.c.state(o) for o in s.objects},'Object attachments/actions/modifiers must remain original'
assert all(new['weights'][int(i)].get('pelvis',0)==0 for i in ids)
for p in rec['patches']:
 i=p['id'];assert np.array_equal(new['co'][i],np.array(p['final_co'],np.float32));assert set(new['weights'][i])==set(p['final_weights']);assert max(abs(new['weights'][i][k]-v) for k,v in p['final_weights'].items())<1e-6
frames=[];outside_error=0.
for fi in range(201):
 f=fi*.5;s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();q,_=n.gk.world_mesh(ob);outside_error=max(outside_error,float(np.max(np.abs(q[keep]-baseline['q'][fi,keep]))));frames.append(q)
frames=np.array(frames);assert outside_error<1e-6;assert np.max(np.abs(frames[0]-baseline['q'][0]))<1e-6;assert np.max(np.abs(frames[-1]-frames[0]))<1e-6
newstrain=np.linalg.norm(frames[:,ee[:,1]]-frames[:,ee[:,0]],axis=2)/l0[None,:]
out={'status':'MEASURED; final gates below','source_sha256':rec['source_sha256'],'scene_sha256':rec['scene_sha256'],'changed_upper_collar_vertices':len(ids),'sample_count':201,'affected_edges_checked':len(ei),
 'baseline_RED':{'hip_only_upper_collar':len(oldbad),'maximum_edge_length_ratio':float(oldstrain.max()),'worst_edge':int(ei[np.unravel_index(oldstrain.argmax(),oldstrain.shape)[1]])},
 'candidate':{'hip_only_upper_collar':0,'maximum_edge_length_ratio':float(newstrain.max()),'minimum_edge_length_ratio':float(newstrain.min()),'unchanged_region_max_error_m':outside_error,'entry_pose_max_error_m':float(np.max(np.abs(frames[0]-baseline['q'][0]))),'loop_endpoint_max_error_m':float(np.max(np.abs(frames[-1]-frames[0])))},
 'preserved':'All non-selected coordinates/weights exact; every topology/UV/material index, original hand/cuff/action/rig/material/image hash and every object attachment/state exact',
 'limitations':'201 discrete half-frame native samples. Edge strain is a scoped deformation diagnostic; no continuous collision proof, full unit/other actions, author approval or game installation.'}
(H/'checks.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');np.savez_compressed(W/'candidate_torso.npz',q=frames)
assert newstrain.max()<2.0,('Excessive corrected collar strain',newstrain.max())
out['status']='PASS saved scoped skin correction, baseline RED/candidate GREEN; visual/author review pending';(H/'checks.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
assert n.sha(basepath)==rec['source_sha256'] and n.sha(dest)==rec['scene_sha256'];print('## Shoulder saved RED GREEN',json.dumps(out['baseline_RED']),json.dumps(out['candidate']),flush=True)
