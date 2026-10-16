"""Saved-native readback and full chronological previews, never game output."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
case=sys.argv[sys.argv.index('--')+1];style,mode=case.split('_');native=json.loads((H/(case+'_native.json')).read_text());assert sha(native['scene'])==native['sha256'];x,base=load(style,mode,native['scene']);assert x['protected']==native['appearance_fingerprints'];fits=json.loads((H/(case+'_fit.json')).read_text());renderer=module('r114_current_review_lighting',H.parent/'design_r93/fit.py');cam=renderer.setup_render(4);s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True;s.render.use_persistent_data=True
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for dev in prefs.devices:dev.use=dev.type=='OPTIX'
s.cycles.device='GPU';views={'quarter':[.72,.7,-.24],'back':[0,-1,-.16],'side':[1,0,-.16],'front':[0,1,-.16],'left':[-1,0,-.16],'game':[-.7,1,-.7047458170621991]};images=[];readbacks=[]
for aim in range(1,8):
    fit=next(r for r in fits if r['aim']==aim);data,br,src=action(base,mode,aim);offset=np.array(fit['offset_world_m']);delta=displacement(br,offset);checks=[]
    for i,phase in enumerate(data['indices']):
        check=apply(x,data,br,i,'lance',offset,delta);q,t=surface(x['new_lance']);bb=np.array([q.min(0),q.max(0)]);tree=BVHTree.FromPolygons(q,t,all_triangles=True);hits=[]
        for ob in guarded(x):
            if not overlap(bb,bbox(ob)):continue
            p,tr=surface(ob)
            if len(tr):
                pairs=tree.overlap(BVHTree.FromPolygons(p,tr,all_triangles=True))
                if pairs:hits.append({'object':ob.name,'pairs':len(pairs)})
        check['index']=int(phase);check['shaft_contacts']=hits;checks.append(check);assert not hits,(case,aim,int(phase),hits)
    readbacks.append({'aim':aim,'samples':checks});(H/(case+'_readback.json')).write_text(json.dumps(readbacks,indent=2)+'\n')
    assert all(stamp(bpy.data.objects[n])==h for n,h in x['protected'].items())
    folder=O/'frames'/case/str(aim);assert not folder.exists();folder.mkdir(parents=True);bb=np.array(fit['bounds']);target=bb.mean(0)
    shots=[(i,weapon,view,'loop') for i,f in enumerate(data['indices']) if f<120 and f%3==0 for weapon,view in [('lance','quarter'),('lance','back'),('saber','quarter')]]+[(list(data['indices']).index(55),'lance',v,'proof') for v in views]+[(list(data['indices']).index(55),'saber','back','proof')]
    for i,weapon,view,kind in shots:
        apply(x,data,br,i,weapon,offset,delta);assert x['new_lance'].hide_render==(weapon=='saber') and all(o.hide_render==(weapon=='saber') for o in x['support']) and x['old_lance'].hide_render
        renderer.old.gk.aim_camera(cam,target,views[view],1);bpy.context.view_layer.update();corners=[Vector((a,b,c)) for a in bb[:,0] for b in bb[:,1] for c in bb[:,2]];q=np.array([cam.matrix_world.inverted()@v for v in corners]);ortho=float(max(np.ptp(q[:,0]),np.ptp(q[:,1]))*1.10);renderer.old.gk.aim_camera(cam,target,views[view],ortho);s.cycles.samples=8 if kind=='proof' else 4
        path=folder/(kind+'_'+weapon+'_'+view+'_'+str(int(data['indices'][i])).zfill(3)+'.png');assert not path.exists();renderer.old.gk.render_png(cam,path,(640,640) if kind=='proof' else (448,448));images.append({'style':style,'mode':mode,'aim':aim,'weapon':weapon,'view':view,'kind':kind,'index':int(data['indices'][i]),'path':str(path),'sha256':sha(path),'camera':{'target':target.tolist(),'direction':views[view],'ortho':ortho}})
        if int(data['indices'][i])%30==0:print('## rendered action',case,aim,int(data['indices'][i]),weapon,view,flush=True)
    (H/(case+'_render.json')).write_text(json.dumps({'native':native,'images':images,'readback_aims':len(readbacks),'fps':10,'duration_ms':4000,'source_fps':30,'installed':False},indent=2)+'\n');print('## complete action preview',case,aim,flush=True)
assert sha(native['scene'])==native['sha256'];print('## all seven rendered',case,flush=True)
