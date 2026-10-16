"""Rigid shield-space geometry checks with actual complete native readbacks."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).parent))
from build import source_action,structure
import belt
c=belt.c;np=c.np;H=Path(__file__).parent;O=Path(json.loads((H/'TASK.json').read_text())['output'])
def transform(q,m):return q@m[:3,:3].T+m[:3,3]
for case in ['scale_stationary','lamellar_stationary','scale_riding','lamellar_riding']:
 style,mode=case.split('_');n=json.loads((c.H/(case+'_native.json')).read_text());assert c.sha(n['scene'])==n['sha256'];x,base=c.load(style,mode,n['scene']);protected={o.name:c.stamp(o) for o in x['copies']};support_structure=[structure(o) for o in x['support']];shield=next(o for o in x['copies'] if 'Seljuk_Eagle_Shield' in o.name);assert not len(shield.modifiers)
 raw=np.empty(len(shield.data.vertices)*3,np.float32);shield.data.vertices.foreach_get('co',raw);raw=raw.reshape(-1,3);shield.data.calc_loop_triangles();tri=np.empty(len(shield.data.loop_triangles)*3,np.int32);shield.data.loop_triangles.foreach_get('vertices',tri);tri=tri.reshape(-1,3);tree=c.BVHTree.FromPolygons(raw,tri,all_triangles=True)
 rig_world=np.array(x['rig'].matrix_world);spine0=rig_world@np.array(x['rig'].pose.bones['spine_03'].matrix);mount=np.linalg.inv(spine0)@np.array(shield.matrix_world);records=[]
 for aim in range(8):
  data,br,offset,src=source_action(x,base,mode,aim);j=list(data['names']).index('spine_03');slings=[];cuffs=[];samples=[];delta=c.displacement(br,offset)
  for i,phase in enumerate(data['indices']):
   spine=rig_world@data['posed'][i,j];matrix=spine@mount;world=transform(raw,matrix);original=br['sling'][i]+delta[i]
   points,cp,report=belt.fit_arrays(world,spine[:3,3],original,br['cuffs'][i]+offset,br['guide'][i],br['cuffs_triangles'])
   assert report['candidate_exposed_vertices']==0 and report['endpoint_relative_error_m']<1e-6,(case,aim,int(phase),report)
   local=transform(points,np.linalg.inv(matrix));pairs=tree.overlap(c.BVHTree.FromPolygons(local,br['sling_triangles'],all_triangles=True));assert not pairs,(case,aim,int(phase),len(pairs));report['native_shield_triangle_pairs']=len(pairs)
   r0=original.reshape(150,6,3);r1=points.reshape(150,6,3);err=float(np.abs((r0-r0.mean(1)[:,None,:])-(r1-r1.mean(1)[:,None,:])).max());assert err<1e-6;report['cross_section_error_m']=err
   if int(phase) in [0,55,119,120]:
    check,actual,_=belt.apply(x,data,br,i,'lance',offset);matrix_error=float(np.abs(np.array(shield.matrix_world)-matrix).max());assert matrix_error<2e-5,(case,aim,int(phase),matrix_error);error=float(np.abs(actual-points).max());assert error<2e-5,(case,aim,int(phase),error)
    report['actual_native_readback']={'pose':check,'shield_matrix_error':matrix_error,'fitted_support_difference_m':error}
   slings.append(points);cuffs.append(cp);samples.append({'index':int(phase),**report})
  assert [structure(o) for o in x['support']]==support_structure;assert all(c.stamp(c.bpy.data.objects[name])==v for name,v in protected.items())
  folder=O/'cacheB';folder.mkdir(exist_ok=True);path=folder/f'{case}_{aim}_supports.npz';assert not path.exists();np.savez_compressed(path,indices=data['indices'],sling=np.array(slings),cuffs=np.array(cuffs));records.append({'case':case,'aim':aim,'source':src,'offset_world_m':offset.tolist(),'cache':str(path),'sha256':c.sha(path),'samples':samples})
  (H/(case+'_fast_actions.json')).write_text(json.dumps(records,indent=2)+'\n');print('## validated',case,aim,len(samples),'shield-space samples,4 full native readbacks',flush=True)
 data,br,offset,_=source_action(x,base,mode,0);belt.apply(x,data,br,0,'lance',offset);actions=H/(case+'_fast_actions.json');c.bpy.context.scene['Mameluke_R115_Setup']=json.dumps({'source_native':n,'actions':str(actions),'scope':'Native sling route and sliding shaft cuffs; exact sampled replay, not a continuous baked bank.'})
 folder=O/'nativeB';folder.mkdir(exist_ok=True);path=folder/f'Mameluke_R115_{case}_Belt_Under_Shield.blend';assert not path.exists();c.bpy.ops.wm.save_as_mainfile(filepath=str(path));record={'case':case,'scene':str(path),'sha256':c.sha(path),'source_native':n,'appearance_fingerprints':protected,'support_structure':support_structure,'actions':str(actions),'actions_sha256':c.sha(actions),'shield_space_samples':8*len(base['indices']),'full_native_readbacks':8*4,'installed':False}
 (H/(case+'_fast_native.json')).write_text(json.dumps(record,indent=2)+'\n');print('## saved',case,flush=True)
