"""Eight complete forward-shot outfit/loadout reviews; source timing unchanged."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from outfit import *
from mathutils import Vector
fit=load('r112_render_fit',H.parent/'design_r93/fit.py')
rec=json.loads((H/'capture_receipt.json').read_text());style=sys.argv[sys.argv.index('--')+1]
views={'quarter':[.72,.7,-.24],'game':[-.7,1,-.7047458170621991],'back':[0,-1,-.16],'front':[0,1,-.16],'right':[1,0,-.16],'left':[-1,0,-.16]}
rows=[];native=[]
def facebounds():
    points=[]
    for ob in bpy.context.scene.objects:
        if ob.type not in ['MESH','CURVE'] or ob.hide_render:continue
        e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
        try:
            if not len(me.polygons):continue
            ids=np.unique([i for p in me.polygons for i in p.vertices]);co=np.array([v.co[:] for v in me.vertices]);m=np.array(e.matrix_world);q=(co@m[:3,:3].T+m[:3,3])[ids];points.extend([q.min(0),q.max(0)])
        finally:e.to_mesh_clear()
    q=np.array(points);assert len(q)>50 and np.isfinite(q).all();return np.array([q.min(0),q.max(0)])
for mode in ['stationary','riding']:
    record=rec[mode+'_forward'];assert sha(record['cache'])==record['sha256']
    with np.load(record['cache']) as bank:data={k:bank[k] for k in bank.files}
    x=open_style(style);install_mode(x,mode,record);checks=[]
    for i,f in enumerate(record['indices']):
        check=apply(x,data,i,'lance');check['source_index']=f
        check['gear_world_error_m']=max(err(np.array([v.co[:] for v in ob.data.vertices]),data['gear_'+str(j)][i]) for j,ob in enumerate(x['gear']))
        check['original_bow_world_error_m']=err(np.array([v.co[:] for v in x['bow'].data.vertices]),data['bow_vertices'][i]);assert max(v for k,v in check.items() if k!='source_index')<2e-5
        checks.append(check)
    apply(x,data,0,'lance');nativepath=O/('Mameluke_R112_'+style.title()+'_'+mode.title()+'_Forward_Review_Setup.blend');assert not nativepath.exists()
    setup={'style':style,'mode':mode,'cache':record,'rig':x['rig'].name,'mapping':x['mapping'],'gear':[o.name for o in x['gear']],'bow':x['bow'].name,'string':x['string'].name,'arrow':x['arrow'].name,'lance':x['lance'].name,'neck_offset':list(x['neck_offset']),'weight_adapter':x['weight_adapter'],'palette':x['palette'],'checks':checks,'scope':'Exact complete source sample replay, not a baked game action or independent clock/facing audit.'}
    bpy.context.scene['Mameluke_R112_Setup']=json.dumps(setup);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(nativepath),compress=True)
    native.append({'scene':str(nativepath),'sha256':sha(nativepath),'setup':setup})
    bpy.ops.wm.open_mainfile(filepath=str(nativepath))
    for k in ['rig','bow','string','arrow','lance']:x[k]=bpy.data.objects[setup[k]]
    x['gear']=[bpy.data.objects[n] for n in setup['gear']];x['copies']=[bpy.data.objects[n] for n in setup['mapping'].values()];x['shield']=bpy.data.objects[setup['mapping']['Mameluke_Seljuk_Eagle_Shield_R28']]
    for i in range(len(record['indices'])):apply(x,data,i,'lance')
    assert sha(nativepath)==native[-1]['sha256']
    cam=fit.setup_render(4);s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True;s.render.use_persistent_data=True
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();devices=[]
    for dev in prefs.devices:
        dev.use=dev.type=='OPTIX'
        if dev.use:devices.append(dev.name)
    assert devices;s.cycles.device='GPU'
    for weapon in ['saber','lance']:
        ident=style+'_'+mode+'_'+weapon;folder=O/'frames'/ident;assert not folder.exists();folder.mkdir(parents=True)
        bounds=[]
        for i in range(len(record['indices'])):apply(x,data,i,weapon);bounds.append(facebounds())
        bb=np.array([np.array(bounds)[:,0].min(0),np.array(bounds)[:,1].max(0)])
        shots=[(i,view,'loop') for i,f in enumerate(record['indices']) if f<120 and f%3==0 for view in ['quarter','game']]
        shots += [(record['indices'].index(55),v,'proof') for v in views]
        shots += [(record['indices'].index(f),'hands','proof') for f in [0,55,62,99]]
        for i,view,kind in shots:
            apply(x,data,i,weapon);phase=record['indices'][i]
            if view=='hands':target=list((x['rig'].matrix_world@x['rig'].pose.bones['hand_r'].matrix).translation+Vector((.10,0,.07)));direction=[1,.6,-.16];ortho=1.25
            else:
                target=bb.mean(0).tolist();direction=views[view];corners=[Vector((a,b,c)) for a in bb[:,0] for b in bb[:,1] for c in bb[:,2]]
                fit.old.gk.aim_camera(cam,target,direction,1);bpy.context.view_layer.update();q=np.array([list(cam.matrix_world.inverted()@v) for v in corners]);ortho=float(max(np.ptp(q[:,0]),np.ptp(q[:,1]))*1.12)
            fit.old.gk.aim_camera(cam,target,direction,ortho);s.cycles.samples=8 if kind=='proof' else 4
            file=folder/(kind+'_'+view+'_'+str(phase).zfill(3)+'.png');assert not file.exists()
            fit.old.gk.render_png(cam,file,(640,640) if kind=='proof' else (448,448))
            row={'id':ident,'style':style,'mode':mode,'weapon':weapon,'source_index':phase,'time_seconds':phase/30,'view':view,'kind':kind,'path':str(file),'sha256':sha(file),'camera':{'target':target,'direction':direction,'ortho':ortho}}
            rows.append(row);(H/(style+'_render_progress.json')).write_text(json.dumps(rows,indent=2)+'\n')
            if kind=='proof' or phase%30==0:print('## forward shot',ident,phase,view,kind,flush=True)
    (H/(style+'_native_receipt.json')).write_text(json.dumps(native,indent=2)+'\n')
(H/(style+'_render_receipt.json')).write_text(json.dumps({'images':rows,'native':native,'complete_forward_shots':4,'preview_fps':10,'duration_seconds':4,'gpu_devices':devices,'author_review':'pending','installed':False},indent=2)+'\n')
