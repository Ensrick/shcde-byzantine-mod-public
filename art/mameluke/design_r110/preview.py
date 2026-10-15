from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
import core as current_core
import lamellar_cuff
def actual_face_bounds(p):
    points=[];coverage={};source_checks=[];scope=lamellar_cuff.scope(current_core,p)
    capture=read('design_r110/capture_receipt.json')[p['loadout']];assert sha(capture['cache'])==capture['cache_sha256']
    with np.load(capture['cache']) as q:horse_cache={n:q['horse_display_'+str(i)] for i,n in enumerate(capture['display_order'])}
    reverse={new:src for src,new in p['galloping_display'].items()}
    for f in range(1,34,4):
        a.frame(f);limits(bpy.data.objects[a.ACTOR]);horse_errors={}
        for ob in bpy.context.scene.objects:
            if ob.type not in ['MESH','CURVE'] or ob.hide_render:continue
            e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
            try:
                if not len(me.loops):continue
                ids=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',ids);ids=np.unique(ids)
                co=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',co);co=co.reshape(-1,3)
                w=np.array(e.matrix_world);co=co@w[:3,:3].T+w[:3,3]
                if ob.name in reverse:
                    horse_errors[ob.name]=a.err(co,horse_cache[reverse[ob.name]][(f-1)*2]);assert horse_errors[ob.name]<2e-5,(p['id'],f,ob.name,'Saved source surface differs')
                co=co[ids];points.extend([co.min(0),co.max(0)]);coverage[ob.name]=len(ids)
            finally:e.to_mesh_clear()
        assert len(horse_errors)==26
        cuff=old.cuff_contacts(scope);metal=lamellar_cuff.metal(p)
        assert cuff[metal]['exposed_hand_crossings']==0,(p['id'],f,'Saved exposed-hand metal contact',cuff)
        weapon=old.weapon_contacts(p['loadout']);assert not weapon['unintended_crossings'] and weapon['weapon_floor_m']>-.002,(p['id'],f,weapon)
        source_checks.append({'frame':f,'horse_surface_errors':horse_errors,'cuff':cuff,'weapon':weapon})
    q=np.array(points);assert len(q)>100 and np.isfinite(q).all();bb=[q.min(0).tolist(),q.max(0).tolist()]
    write(p['id']+'_framing.json',{'native':bank['scene_sha256'],'frames':list(range(1,34,4)),'face_vertices_per_part':coverage,'actual_face_bounds':bb,'original_conservative_object_bounds':p['complete_equipped_bounds'],'saved_equipped_source_checks':source_checks,'scope':'Evaluated rendered face vertices, not rest/bind boxes or loose masked vertices; fixed entire-clip camera and16% padding.9 complete saved26-horse-surface/cuff/held-weapon observations per action. No native edit.'})
    return bb
fit=load('r110_production_fit',H.parent/'design_r93/fit.py')
VIEWS={'game':[-.7,1,-.7047458170621991],'quarter':[-.7,1,-.28],'front':[0,1,-.16],'right':[1,0,-.16],'back':[0,-1,-.16],'left':[-1,0,-.16]}
style=sys.argv[sys.argv.index('--')+1];bank=read('design_r110/'+style+'_scene_receipt.json')
assert sha(bank['scene'])==bank['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=bank['scene'])
cam=fit.setup_render(4);s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True;s.render.use_persistent_data=True
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
devices=[]
for dev in prefs.devices:
    dev.use=dev.type=='OPTIX'
    if dev.use:devices.append(dev.name)
assert devices;s.cycles.device='GPU'
config=a.R/'art/hoplite/sprites/sprite_config.json';assert sha(config)=='dbb18422e54d3e1bdd5ab787f5d92490ecab1be20e7f0c5e9605defa970dd087'
rows=[]
for ident,p in bank['presets'].items():
    activate(p);p['complete_equipped_bounds']=actual_face_bounds(p);folder=O/'frames'/ident;assert not folder.exists();folder.mkdir(parents=True)
    # Original integer40fps phases, complete cycle with no time change. Both
    # cameras per native pose avoid reevaluating the same heavy outfit twice.
    shots=[(view,f,'loop') for f in range(1,33) for view in ['game','quarter']]
    shots += [(v,9,'proof') for v in VIEWS]+[('grip',9,'proof')]
    for view,f,stage in shots:
        if s.frame_current!=f or s.frame_subframe:a.frame(f)
        r=bpy.data.objects[a.ACTOR];axes=limits(r)
        pose=np.array([b.matrix for b in r.pose.bones]);horse=np.array([b.matrix for b in bpy.data.objects[a.HORSE].pose.bones]);world=np.array([bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]])
        if view=='grip':target=list((r.matrix_world@r.pose.bones['hand_r'].matrix).translation+Vector((0,0,.02)));direction=[1,.4,-.12];ortho=.65
        else:
            bb=np.array(p['complete_equipped_bounds']);target=bb.mean(0).tolist();direction=VIEWS[view]
            corners=[Vector((x,y,z)) for x in bb[:,0] for y in bb[:,1] for z in bb[:,2]]
            fit.old.gk.aim_camera(cam,target,direction,1);bpy.context.view_layer.update()
            points=np.array([list(cam.matrix_world.inverted()@v) for v in corners]);ortho=float(max(np.ptp(points[:,0]),np.ptp(points[:,1]))*1.16)
        fit.old.gk.aim_camera(cam,target,direction,ortho);s.cycles.samples=8 if stage=='proof' else 4
        file=folder/(stage+'_'+view+'_'+str(f).zfill(3)+'.png');assert not file.exists();fit.old.gk.render_png(cam,file,(640,640) if stage=='proof' else (448,448));bpy.context.view_layer.update()
        error=max(a.err(pose,[b.matrix for b in r.pose.bones]),a.err(horse,[b.matrix for b in bpy.data.objects[a.HORSE].pose.bones]),a.err(world,[bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]]));assert error<2e-5
        rows.append({'id':ident,'view':view,'frame':f,'stage':stage,'path':str(file),'sha256':sha(file),'native_sha256':bank['scene_sha256'],'render_pose_error':error,'native_limit_axes':axes,'camera':{'target':target,'direction':direction,'ortho':ortho}})
        write(style+'_render_progress.json',rows)
        print('## native full-speed riding preview',ident,stage,view,f,flush=True)
if style=='lamellar':
    p=bank['presets']['lamellar_lance_gallop'];activate(p);a.frame(9);r=bpy.data.objects[a.ACTOR]
    target=list((r.matrix_world@r.pose.bones['hand_r'].matrix).translation+Vector((0,0,.02)));fit.old.gk.aim_camera(cam,target,[1,.4,-.12],.65);s.cycles.samples=8
    before_pose=np.array([b.matrix for b in r.pose.bones]);pair=p['cuff_pair'];bpy.data.objects[pair['original']].hide_render=False;bpy.data.objects[pair['lance']].hide_render=True;bpy.context.view_layer.update()
    before=O/'lamellar_cuff_original_at_gallop_pose.png';assert not before.exists();fit.old.gk.render_png(cam,before,(640,640));original_contacts=old.cuff_contacts(old.cuff_scope('lamellar'))
    lamellar_cuff.visibility(p);bpy.context.view_layer.update();assert a.err(before_pose,[b.matrix for b in r.pose.bones])<2e-5
    after_contacts=old.cuff_contacts(lamellar_cuff.scope(current_core,p));assert after_contacts[lamellar_cuff.DERIVED]['exposed_hand_crossings']==0
    after=O/'frames/lamellar_lance_gallop/proof_grip_009.png'
    write('lamellar_cuff_comparison.json',{'before':str(before),'before_sha256':sha(before),'after':str(after),'after_sha256':sha(after),'same_native_pose_frame':9,'native':bank['scene_sha256'],'original_contacts':original_contacts,'fitted_contacts':after_contacts,'scope':'Matched actual native640px production close-ups, original bracer versus separate2.5mm cuff-relief copy. Pose, fist, materials and camera identical.'})
write(style+'_render_receipt.json',{'images':rows,'native':bank['scene_sha256'],'production_config_sha256':sha(config),'gpu_devices':devices,'native_fps':40,'loop_frames':32,'loop_seconds':0.8,'author_review':'pending'})
