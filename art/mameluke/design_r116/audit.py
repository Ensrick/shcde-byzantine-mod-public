from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).parent))
import independent as f
c=f.c;np=f.np;H=Path(__file__).parent;O=Path(json.loads((H/'TASK.json').read_text())['output']);native=[]
for style in ['scale','lamellar']:
 x,base,source=f.r.load(style+'_riding');names=list(base['names']);root='spine_01';upper={root}|{b.name for b in x['rig'].pose.bones[root].children_recursive};fast=[];actual=[];saved={o.name:c.stamp(o) for o in x['copies']};pole=c.stamp(x['new_lance'])
 for aim in range(8):
  up,br,offset,support=f.r.action(x,base,aim);indices=list(up['indices']);shots=[0,25,55,62,70,90,119,120];gaits=[0,3,6,9,12,15,18,21]
  for si,phase in enumerate(shots):
   a=indices.index(phase)
   for g in gaits:
    k=indices.index(g);data,donor,mount,cache,carry=f.compose(x,up,base,br,support,a,k,offset);orth=float(np.abs(carry[:3,:3].T@carry[:3,:3]-np.eye(3)).max());assert orth<2e-5
    upper_error=max(float(np.abs(data['basis'][0,j]-up['basis'][a,j]).max()) for j,n in enumerate(names) if n in upper);lower_error=max(float(np.abs(data['basis'][0,j]-base['basis'][k,j]).max()) for j,n in enumerate(names) if n not in upper);assert max(upper_error,lower_error)<1e-12
    fast.append({'aim':aim,'shot':phase,'gait':g,'upper_local_error':upper_error,'lower_local_error':lower_error,'carry_rigidity_error':orth})
   g=gaits[(si+aim)%8];check=f.apply(x,up,base,br,support,a,indices.index(g),offset);actual.append({'aim':aim,**check})
  print('## independent audit',style,aim,flush=True)
 assert all(c.stamp(c.bpy.data.objects[name])==v for name,v in saved.items()) and c.stamp(x['new_lance'])==pole
 up,br,offset,support=f.r.action(x,base,6);f.apply(x,up,base,br,support,list(up['indices']).index(55),list(up['indices']).index(12),offset)
 receipt={'style':style,'source':source,'matrix_pairs':fast,'native_readbacks':actual,'protected_appearance':saved,'pole_geometry':pole,'scope':'Exact sampled independent clocks; full original upper subtree and lower gait retained. Original R115 shield/strap relative geometry transports rigidly. This is not a continuous baked bank or final independent 2D runtime routing.'}
 folder=O/'native';folder.mkdir(exist_ok=True);path=folder/f'Mameluke_R116_{style}_Independent_Clocks.blend';assert not path.exists();c.bpy.context.scene['Mameluke_R116_Setup']=json.dumps({'style':style,'source_review':str(f.r.H/'CURRENT_REVIEW.json'),'driver':str(H/'independent.py'),'shot_clock_seconds':4.0,'gait_clock_seconds':.8,'sampled':True});c.bpy.ops.wm.save_as_mainfile(filepath=str(path));receipt.update(scene=str(path),sha256=c.sha(path));(H/(style+'_audit.json')).write_text(json.dumps(receipt,indent=2)+'\n');native.append({'style':style,'scene':str(path),'sha256':receipt['sha256']})
(H/'native_banks.json').write_text(json.dumps(native,indent=2)+'\n');print('## independent1024 pair checks and128 complete native readbacks ready',flush=True)
