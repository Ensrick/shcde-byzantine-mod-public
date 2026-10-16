"""Complete forward source replay, current appearance, current BR lance path."""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from adopt import *
style=sys.argv[sys.argv.index('--')+1];assert style in ['scale','lamellar']
fit=module('r113_native_review_render',H.parent/'design_r93/fit.py');records=[];images=[]
def stamp(ob):
    h=hashlib.sha256()
    if ob.type=='MESH':
        for v in ob.data.vertices:h.update(np.asarray(v.co,dtype='<f4').tobytes())
        for po in ob.data.polygons:h.update(np.asarray(po.vertices[:],dtype='<i4').tobytes());h.update(str(po.material_index).encode())
        for uv in ob.data.uv_layers:
            h.update(uv.name.encode());h.update(np.array([q.uv[:] for q in uv.data],dtype='<f4').tobytes())
    h.update(str([s.material.name if s.material else None for s in ob.material_slots]).encode());return h.hexdigest()
def bounds():
    bb=[]
    for ob in bpy.context.scene.objects:
        if ob.type not in ['MESH','CURVE'] or ob.hide_render or not ob.visible_camera:continue
        q,tr=cap.surface(ob)
        if len(tr):bb.extend([q.min(0),q.max(0)])
    a=np.array(bb);return np.array([a.min(0),a.max(0)])
for mode in ['stationary','riding']:
    x,data,br=load(style,mode);protected={ob.name:stamp(ob) for ob in x['copies']};checks=[];contacts=[];bbs=[]
    for i,phase in enumerate(data['indices']):
        check=apply(x,data,br,i,'lance');check['source_index']=int(phase);checks.append(check);bbs.append(bounds())
        qp,tp=cap.surface(x['new_lance']);tree=BVHTree.FromPolygons(qp,tp,all_triangles=True);lo=qp.min(0);hi=qp.max(0);hits=[]
        for ob in x['copies']+x['gear']+[x['bow'],x['string']]+([x['arrow']] if not x['arrow'].hide_render else []):
            if ob.hide_render:continue
            q,t=cap.surface(ob)
            if not len(t) or np.any(q.max(0)<lo) or np.any(q.min(0)>hi):continue
            pairs=tree.overlap(BVHTree.FromPolygons(q,t,all_triangles=True))
            if pairs:hits.append({'object':ob.name,'triangle_pairs':len(pairs)})
        if hits:contacts.append({'source_index':int(phase),'lance_surface_contacts':hits})
        assert all(stamp(bpy.data.objects[n])==h for n,h in protected.items()),'Current rider geometry/material/UV changed'
    apply(x,data,br,0,'lance');scene=bpy.context.scene;scene['Mameluke_R113_Setup']=json.dumps({'style':style,'mode':mode,'current_pose_source':x['source'],'border_rider_source':x['br_source'],'pole':x['new_lance'].name,'support':[o.name for o in x['support']],'old_pole':x['old_lance'].name,'original_appearance_sha256':protected,'note':'Initial-pose native review with exact sample replay via replay.py; not baked actions or an export bank.'})
    # All textures travel with the review setup, including donor sling leather.
    bpy.ops.file.pack_all();scene.render.fps=30;bpy.context.preferences.filepaths.save_version=0
    dest=O/('Mameluke_R113_'+style.title()+'_'+mode.title()+'_BR_Carry.blend');assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True);native_sha=old.sha(dest)
    objects={k:x[k].name for k in ['rig','bow','string','arrow','old_lance','new_lance']};gear=[o.name for o in x['gear']];copies=[o.name for o in x['copies']];support=[o.name for o in x['support']];neck=x['neck_offset']
    bpy.ops.wm.open_mainfile(filepath=str(dest));x.update({k:bpy.data.objects[n] for k,n in objects.items()});x['lance']=x['old_lance'];x['gear']=[bpy.data.objects[n] for n in gear];x['copies']=[bpy.data.objects[n] for n in copies];x['support']=[bpy.data.objects[n] for n in support];x['neck_offset']=neck
    reread=[]
    for i in range(len(data['indices'])):reread.append(apply(x,data,br,i,'lance'))
    assert all(stamp(bpy.data.objects[n])==h for n,h in protected.items());assert old.sha(dest)==native_sha
    rec={'style':style,'mode':mode,'scene':str(dest),'sha256':native_sha,'current_source':x['source'],'selected_border_rider':x['br_source'],'lance_length_m':x['pole_length'],'protected_appearance_objects':len(protected),'checked_source_samples':checks,'saved_readback_samples':len(reread),'lance_actual_surface_contacts':contacts,'support_scope':'Exact source evaluated sling/cuffs and guide copied; native sling/cuff drape not physical simulation. Full support/armor contact finishing not certified.','installed':False};records.append(rec)
    (H/(style+'_native_receipt.json')).write_text(json.dumps(records,indent=2)+'\n')
    bb=np.array([np.array(bbs)[:,0].min(0),np.array(bbs)[:,1].max(0)]);cam=fit.setup_render(4);scene=bpy.context.scene;scene.render.threads_mode='FIXED';scene.render.threads=2;scene.cycles.use_denoising=True;scene.render.use_persistent_data=True
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for dev in prefs.devices:dev.use=dev.type=='OPTIX'
    scene.cycles.device='GPU';folder=O/'frames'/(style+'_'+mode);assert not folder.exists();folder.mkdir(parents=True)
    views={'quarter':[.72,.7,-.24],'back':[0,-1,-.16],'side':[1,0,-.16],'front':[0,1,-.16],'left':[-1,0,-.16],'game':[-.7,1,-.7047458170621991]}
    shots=[(i,v,'loop') for i,f in enumerate(data['indices']) if f<120 and f%3==0 for v in ['quarter','back']]+[(list(data['indices']).index(55),v,'proof') for v in views]
    for i,view,kind in shots:
        apply(x,data,br,i,'lance');target=bb.mean(0);fit.old.gk.aim_camera(cam,target,views[view],1);bpy.context.view_layer.update();corners=[Vector((a,b,c)) for a in bb[:,0] for b in bb[:,1] for c in bb[:,2]];q=np.array([cam.matrix_world.inverted()@v for v in corners]);ortho=float(max(np.ptp(q[:,0]),np.ptp(q[:,1]))*1.10);fit.old.gk.aim_camera(cam,target,views[view],ortho);scene.cycles.samples=8 if kind=='proof' else 4
        path=folder/(kind+'_'+view+'_'+str(int(data['indices'][i])).zfill(3)+'.png');assert not path.exists();fit.old.gk.render_png(cam,path,(640,640) if kind=='proof' else (448,448));images.append({'style':style,'mode':mode,'view':view,'kind':kind,'source_index':int(data['indices'][i]),'path':str(path),'sha256':old.sha(path),'camera':{'target':target.tolist(),'direction':views[view],'ortho':ortho}})
        if int(data['indices'][i])%30==0:print('## BR carry review',style,mode,int(data['indices'][i]),view,flush=True)
    (H/(style+'_render_receipt.json')).write_text(json.dumps({'native':records,'images':images,'preview_fps':10,'duration_seconds':4,'installed':False},indent=2)+'\n')
print('## complete current BR carry',style,flush=True)
