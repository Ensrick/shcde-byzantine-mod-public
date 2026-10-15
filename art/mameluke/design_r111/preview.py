"""Full native production-material attacks, saved scene only; fixed full-model views."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
fit=load('r111_render_fit',H.parent/'design_r93/fit.py')
VIEWS={'quarter':[.72,.7,-.24],'right':[1,0,-.16],'front':[0,1,-.16],'back':[0,-1,-.16],'left':[-1,0,-.16],'game':[-.7,1,-.7047458170621991]}
style=sys.argv[sys.argv.index('--')+1];bank=read('design_r111/'+style+'_scene_receipt.json')
assert not bank['failed_fit_samples'] and sha(bank['scene'])==bank['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=bank['scene'])
cam=fit.setup_render(4);s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True;s.render.use_persistent_data=True
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();devices=[]
for dev in prefs.devices:
    dev.use=dev.type=='OPTIX'
    if dev.use:devices.append(dev.name)
assert devices;s.cycles.device='GPU'
config=a.R/'art/hoplite/sprites/sprite_config.json'
assert sha(config)=='dbb18422e54d3e1bdd5ab787f5d92490ecab1be20e7f0c5e9605defa970dd087'
rows=[]
for ident,p in bank['presets'].items():
    activate(p);points=[];coverage={};saved_contacts=[];scope=cuff_scope(p)
    metal_name=metal(p)
    for f in sorted(set([1,p['end']]+list(range(1,p['end']+1,5)))):
        a.frame(f);limits(bpy.data.objects[a.ACTOR])
        for ob in bpy.context.scene.objects:
            if ob.type not in ['MESH','CURVE'] or ob.hide_render:continue
            e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
            try:
                if not len(me.loops):continue
                ids=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',ids);ids=np.unique(ids)
                co=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',co);co=co.reshape(-1,3)
                w=np.array(e.matrix_world);co=(co@w[:3,:3].T+w[:3,3])[ids];points.extend([co.min(0),co.max(0)]);coverage[ob.name]=len(ids)
            finally:e.to_mesh_clear()
        cuff=old.cuff_contacts(scope);weapon=old.weapon_contacts(p['loadout'])
        assert cuff[metal_name]['exposed_hand_crossings']==0 and not weapon['unintended_crossings'] and weapon['weapon_floor_m']>-.002,(ident,f,'Saved equipped fit changed',cuff,weapon)
        saved_contacts.append({'frame':f,'cuff':cuff,'weapon':weapon})
    q=np.array(points);assert len(q)>100 and np.isfinite(q).all();bb=np.array([q.min(0),q.max(0)])
    write(ident+'_framing.json',{'native':bank['scene_sha256'],'actual_face_bounds':bb.tolist(),'face_vertices_per_part':coverage,'saved_equipped_contacts':saved_contacts,'scope':'Actual visible rendered face vertices across full action; fixed whole-clip bounds with16% padding. Original-time complete action, twenty preview frames/sec.'})
    folder=O/'frames'/ident;assert not folder.exists();folder.mkdir(parents=True)
    period=p['end']-1
    # One original attack and recovery, previewed every other native40fps phase.
    shots=[(view,f,'loop') for f in range(1,p['end'],2) for view in ['quarter','right']]
    mid={'saber_downward':29,'saber_upward':29,'lance_medium':46,'lance_downward':46}[p['stroke']]
    shots += [(v,mid,'proof') for v in VIEWS]
    shots += [('grip',f,'proof') for f in [1,mid,int(period*.8)+1]]
    for view,f,stage in shots:
        a.frame(f);r=bpy.data.objects[a.ACTOR];axes=limits(r)
        pose=np.array([b.matrix for b in r.pose.bones]);horse=np.array([b.matrix for b in bpy.data.objects[a.HORSE].pose.bones]);world=np.array([bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]])
        if view=='grip':
            target=list((r.matrix_world@r.pose.bones['hand_r'].matrix).translation+Vector((0,0,.02)));direction=[1,.4,-.12];ortho=.65
        else:
            target=bb.mean(0).tolist();direction=VIEWS[view];corners=[Vector((x,y,z)) for x in bb[:,0] for y in bb[:,1] for z in bb[:,2]]
            fit.old.gk.aim_camera(cam,target,direction,1);bpy.context.view_layer.update();coords=np.array([list(cam.matrix_world.inverted()@v) for v in corners]);ortho=float(max(np.ptp(coords[:,0]),np.ptp(coords[:,1]))*1.16)
        fit.old.gk.aim_camera(cam,target,direction,ortho);s.cycles.samples=8 if stage=='proof' else 4
        file=folder/(stage+'_'+view+'_'+str(f).zfill(3)+'.png');assert not file.exists()
        fit.old.gk.render_png(cam,file,(640,640) if stage=='proof' else (448,448));bpy.context.view_layer.update()
        error=max(a.err(pose,[b.matrix for b in r.pose.bones]),a.err(horse,[b.matrix for b in bpy.data.objects[a.HORSE].pose.bones]),a.err(world,[bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]]));assert error<2e-5
        rows.append({'id':ident,'view':view,'frame':f,'stage':stage,'path':str(file),'sha256':sha(file),'native_sha256':bank['scene_sha256'],'render_pose_error':error,'native_limit_axes':axes,'camera':{'target':target,'direction':direction,'ortho':ortho}})
        write(style+'_render_progress.json',rows)
        print('## melee native preview',ident,stage,view,f,flush=True)
write(style+'_render_receipt.json',{'images':rows,'native':bank['scene_sha256'],'production_config_sha256':sha(config),'gpu_devices':devices,'native_fps':40,'preview_fps':20,'complete_actions':4,'author_review':'pending'})
