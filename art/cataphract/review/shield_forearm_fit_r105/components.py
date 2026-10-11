from pathlib import Path
import bpy,sys,json,importlib.util,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
rec=json.loads((H.parent/'scale_actions_r94/downward_scene_receipt.json').read_text());src=R/rec['scene'];assert c.sha(src)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.scene.frame_set(0)
spec=importlib.util.spec_from_file_location('r105_components_loader',H.parent/'shield_packages_r100/load.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
carrier=bpy.data.objects['Cataphract_Shield'];pack=m.append_variant('almond_kite/chevrons_white',carrier);inv=np.array(carrier.matrix_world.inverted());out=[]
for o in pack['parts']:
 v,t=gk.world_mesh(o);local=(np.c_[v,np.ones(len(v))]@inv.T)[:,:3];links=[set() for _ in v]
 for tri in t:
  for i in tri:links[i].update(int(j) for j in tri if j!=i)
 seen=set();parts=[]
 for start in range(len(v)):
  if start in seen:continue
  ids=[];stack=[start];seen.add(start)
  while stack:
   i=stack.pop();ids.append(i)
   for j in links[i]:
    if j not in seen:seen.add(j);stack.append(j)
  if len(ids)<5:continue
  vv=local[ids];parts.append({'count':len(ids),'mean':vv.mean(0).tolist(),'bounds':[vv.min(0).tolist(),vv.max(0).tolist()]})
 out.append({'name':o.name,'source':pack['entry']['mesh_checks'][o.name]['source_part'],'materials':[x.name for x in o.data.materials],'matrix_basis':c.matrix(o.matrix_basis),'bounds':[local.min(0).tolist(),local.max(0).tolist()],'components':parts})
(H/'components.json').write_text(json.dumps(out,indent=2)+'\n');print('## R105 shield rear features inventoried',flush=True)
