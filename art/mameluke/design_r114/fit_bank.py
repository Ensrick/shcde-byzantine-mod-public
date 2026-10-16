"""Native equipped-surface fit at all46 action samples; four reusable banks."""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
case=sys.argv[sys.argv.index('--')+1];style,mode=case.split('_');assert style in ['scale','lamellar'] and mode in ['stationary','riding'];x,base=load(style,mode);records=[];boxes=[]
baseoffset=np.array([-.05,.15,0] if mode=='stationary' else [-.0625,.1625,0])
for aim in range(1,8):
    deadline=time.monotonic()+600
    while not any(r['id']==mode+'_'+str(aim) for r in json.loads((H/'motion_receipt.json').read_text())):
        assert time.monotonic()<deadline,'Original action capture did not finish';time.sleep(2)
    data,br,src=action(base,mode,aim);states=[];raw=[]
    # All bounded alternatives are tested against actual equipped surfaces.
    offsets=[baseoffset]+[baseoffset+np.array([dx,dy,0]) for dx in np.arange(-.10,.101,.025) for dy in np.arange(-.10,.151,.025) if abs(dx)+abs(dy)>1e-8];offsets=sorted(offsets,key=lambda a:np.linalg.norm(a-baseoffset));active=list(range(len(offsets)));first_fail={};checks=[]
    for i,phase in enumerate(data['indices']):
        checks.append(apply(x,data,br,i,'lance',np.zeros(3)));q,tr=surface(x['new_lance']);union=np.array([q.min(0)+np.min(offsets,axis=0),q.max(0)+np.max(offsets,axis=0)]);trees=[]
        for ob in guarded(x):
            if not overlap(bbox(ob),union):continue
            p,t=surface(ob)
            if not len(t):continue
            vs=p[t];selected=t[np.all(vs.max(1)>=union[0],axis=1)&np.all(vs.min(1)<=union[1],axis=1)]
            if not len(selected):continue
            ids,inv=np.unique(selected,return_inverse=True);trees.append((ob.name,BVHTree.FromPolygons(p[ids],inv.reshape(-1,3),all_triangles=True)))
        for candidate in active[:]:
            tree=BVHTree.FromPolygons(q+offsets[candidate],tr,all_triangles=True);hits=[]
            for name,guard in trees:
                pairs=tree.overlap(guard)
                if pairs:hits.append({'object':name,'triangle_pairs':len(pairs)})
            if hits:first_fail[candidate]={'index':int(phase),'hits':hits};active.remove(candidate)
        assert active,('No bounded carry path clears equipped surfaces',case,aim,int(phase))
        if i%15==0:print('## fitted native sample',case,aim,int(phase),'clear candidates',len(active),flush=True)
    selected=active[0];offset=offsets[selected];delta=displacement(br,offset);bbs=[]
    for i in range(len(data['indices'])):
        apply(x,data,br,i,'lance',offset,delta);bbs.append(bounds())
    assert all(stamp(bpy.data.objects[n])==h for n,h in x['protected'].items());bb=np.array([np.array(bbs)[:,0].min(0),np.array(bbs)[:,1].max(0)])
    records.append({'style':style,'mode':mode,'aim':aim,'source':src,'offset_world_m':offset.tolist(),'selection':'Closest bounded constant offset to approved forward mounting; complete donor axis trajectory retained. No body/finger/weapon geometry edits.','samples':checks,'shaft_crossing_samples':0,'checked_indices':data['indices'].tolist(),'clear_candidates':len(active),'candidate_offsets':[a.tolist() for a in offsets],'first_failed_sample_by_candidate':first_fail,'bounds':bb.tolist()});(H/(case+'_fit.json')).write_text(json.dumps(records,indent=2)+'\n');print('## all46 shaft samples clear',case,aim,offset.tolist(),flush=True)
    boxes.append(bb)
data,br,_=action(base,mode,1);offset=np.array(records[0]['offset_world_m']);apply(x,data,br,0,'lance',offset)
s=bpy.context.scene;s['Mameluke_R114_Setup']=json.dumps({'style':style,'mode':mode,'source':x['source'],'fits':str(H/(case+'_fit.json')),'recipe':str(H/'replay.py'),'initial_aim':1,'initial_index':0,'scope':'Packed equipped native plus exact46-sample replay bank. Not baked continuous actions, final sprite bank or game integration.'});bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0;(O/'native').mkdir(exist_ok=True);dest=O/'native'/('Mameluke_R114_'+case+'_Shooting_Bank.blend');assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
rec={'style':style,'mode':mode,'scene':str(dest),'sha256':sha(dest),'fits':str(H/(case+'_fit.json')),'source':x['source'],'appearance_fingerprints':x['protected'],'bounds':np.array([np.array(boxes)[:,0].min(0),np.array(boxes)[:,1].max(0)]).tolist(),'installed':False};(H/(case+'_native.json')).write_text(json.dumps(rec,indent=2)+'\n');print('## reusable packed bank saved',case,flush=True)
