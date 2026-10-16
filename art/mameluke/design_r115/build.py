"""Fit only the sling and its shaft cuffs on all eight retained bow actions."""
from pathlib import Path
import json,sys,hashlib
sys.path.insert(0,str(Path(__file__).parent))
import belt
c=belt.c;np=c.np;H=Path(__file__).parent;O=Path(json.loads((H/'TASK.json').read_text())['output'])
def source_action(x,base,mode,aim):
 if aim:
  data,br,src=c.action(base,mode,aim);fit=next(z for z in json.loads((c.H/(x['style']+'_'+mode+'_fit.json')).read_text()) if z['aim']==aim);offset=np.array(fit['offset_world_m'])
 else:
  setup=json.loads(c.bpy.context.scene['Mameluke_R113_Setup']);data=base;br=c.cache(setup['border_rider_source'],'donor');offset=np.array(x['source']['fitted_offset_world_m']);src={'forward_source':x['source'],'donor':setup['border_rider_source']}
 return data,br,offset,src
def structure(ob):
 me=ob.data;h=hashlib.sha256();a=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',a);h.update(a.tobytes());a=np.empty(len(me.polygons),np.int32);me.polygons.foreach_get('material_index',a);h.update(a.tobytes())
 for uv in me.uv_layers:
  a=np.empty(len(uv.data)*2,np.float32);uv.data.foreach_get('uv',a);h.update(a.tobytes())
 h.update(str([s.material.name if s.material else None for s in ob.material_slots]).encode());return h.hexdigest()
def main():
 cases=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['scale_stationary','lamellar_stationary','scale_riding','lamellar_riding']
 for case in cases:
  style,mode=case.split('_');n=json.loads((c.H/(case+'_native.json')).read_text());assert c.sha(n['scene'])==n['sha256'];x,base=c.load(style,mode,n['scene']);protected={o.name:c.stamp(o) for o in x['copies']};support_structure=[structure(o) for o in x['support']];shield=next(o for o in x['copies'] if 'Seljuk_Eagle_Shield' in o.name);records=[]
  for aim in range(8):
   data,br,offset,src=source_action(x,base,mode,aim);slings=[];cuffs=[];samples=[]
   for i,phase in enumerate(data['indices']):
    check,points,report=belt.apply(x,data,br,i,'lance',offset)
    assert report['candidate_exposed_vertices']==0 and report['endpoint_relative_error_m']<1e-6,(case,aim,int(phase),report)
    # Native triangles, not a screenshot/depth-order trick.
    q,t=c.surface(shield);sp,st=c.surface(x['support'][0]);pairs=c.BVHTree.FromPolygons(q,t,all_triangles=True).overlap(c.BVHTree.FromPolygons(sp,st,all_triangles=True));assert not pairs,(case,aim,int(phase),'shield intersection',len(pairs));report['native_shield_triangle_pairs']=len(pairs)
    original=br['sling'][i]+c.displacement(br,offset)[i];r0=original.reshape(150,6,3);r1=sp.reshape(150,6,3);cross_error=float(np.abs((r0-r0.mean(1)[:,None,:])-(r1-r1.mean(1)[:,None,:])).max());assert cross_error<1e-6;report['cross_section_error_m']=cross_error
    cp,_=c.surface(x['support'][1]);slings.append(sp);cuffs.append(cp);samples.append({'index':int(phase),'pose':check,**report})
   assert [structure(o) for o in x['support']]==support_structure
   assert all(c.stamp(c.bpy.data.objects[name])==v for name,v in protected.items())
   folder=O/'cache';folder.mkdir(exist_ok=True);path=folder/f'{case}_{aim}_supports.npz';assert not path.exists();np.savez_compressed(path,indices=data['indices'],sling=np.array(slings),cuffs=np.array(cuffs));row={'case':case,'aim':aim,'source':src,'offset_world_m':offset.tolist(),'cache':str(path),'sha256':c.sha(path),'samples':samples};records.append(row)
   (H/(case+'_actions.json')).write_text(json.dumps(records,indent=2)+'\n');print('## validated',case,aim,len(samples),'samples',flush=True)
  data,br,offset,_=source_action(x,base,mode,0);belt.apply(x,data,br,0,'lance',offset)
  c.bpy.context.scene['Mameluke_R115_Setup']=json.dumps({'source_native':n,'actions':str(H/(case+'_actions.json')),'scope':'Only sling route and cuff positions along unchanged lance. Exact sampled replay, not a continuous baked bank.'})
  folder=O/'native';folder.mkdir(exist_ok=True);path=folder/f'Mameluke_R115_{case}_Belt_Under_Shield.blend';assert not path.exists();c.bpy.ops.wm.save_as_mainfile(filepath=str(path));record={'case':case,'scene':str(path),'sha256':c.sha(path),'source_native':n,'appearance_fingerprints':protected,'support_structure':support_structure,'actions':str(H/(case+'_actions.json')),'actions_sha256':c.sha(H/(case+'_actions.json')),'samples':8*len(base['indices']),'installed':False}
  (H/(case+'_native.json')).write_text(json.dumps(record,indent=2)+'\n');print('## saved',case,flush=True)
if __name__=='__main__':main()
