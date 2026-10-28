"""Compare native whole reference against independently visible depth layers.

Feasibility only: no sprite bank, source scene or game installation is changed.
All true materials remain visible to non-camera rays. A proof failure must stop
promotion; this is not assumed to be equivalent at antialiased contacts.
"""
from pathlib import Path
import argparse,bpy,json,math,sys,time
import numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3]
p=argparse.ArgumentParser();p.add_argument('--attempt',type=int,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
O=Path(f'C:/CodexArtReviews/byzantine-cataphract-variant-transport-20261028/attempt{a.attempt}')
O.mkdir(parents=True,exist_ok=False)
D=R/'_work/cataphract-full-variants-20261028'/f'transport_fields_{a.attempt}';D.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(H),str(H.parent/'first_test_20261022'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/review/variant_fit_finish_r114')]
import source_fit as sf,render_sprites as rs
from materials import team_depth_copy
from layer_packet import encode
n=sf.n;inp=n.read(H/'inputs.json');item=next(v for v in inp['actions'] if v['action']=='mace_rest')
refs=sf.references();update,protected,finger,changed=sf.prepare(item,refs,False);s=bpy.context.scene
visible=[o for o in s.objects if o.type in ['MESH','CURVE'] and not o.hide_render and not o.hide_get() and o.name!='Ground']
for o in s.objects:
    if o.type in ['LIGHT','CAMERA'] or o.name=='Ground':o.hide_render=True
cfg=n.read(R/'art/cataphract/review/sprite_pilot_r96/sprite_config.json')
cfg['px_per_m']*=2
for k in ['width','height']:cfg['canvas'][k]*=2
cfg['canvas']['pivot_px']=[v*2 for v in cfg['canvas']['pivot_px']]
rs.setup_render(cfg,64);rs.setup_lights(cfg,cfg['lighting']['preset']);cam=rs.Camera(cfg)
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d==gpu[0]
s.cycles.device='GPU';s.render.threads=2
beauty={slot.material.name:team_depth_copy(slot.material,False) for o in visible for slot in o.material_slots if slot.material}
depth_aov=bpy.context.view_layer.aovs.add();depth_aov.name='CAT_NATIVE_Z';depth_aov.type='VALUE'
team_aov=bpy.context.view_layer.aovs.add();team_aov.name='CAT_NATIVE_TEAM';team_aov.type='VALUE'
for material in beauty.values():
    nt=material.node_tree;camera_node=nt.nodes.new('ShaderNodeCameraData');aov=nt.nodes.new('ShaderNodeOutputAOV');aov.name='CAT_NATIVE_Z'
    if hasattr(aov,'aov_name'):aov.aov_name='CAT_NATIVE_Z'
    nt.links.new(camera_node.outputs['View Z Depth'],aov.inputs['Value'])
    # Same model-authored eligibility as the approved R101/R114 adapter, emitted
    # alongside the actual PBR closure. Do not replace the beauty closure with
    # emission: that can change opacity/refraction on fixed native materials.
    eligible=[node for node in nt.nodes if node.name.startswith('Sprite_Team_Mask_R')];assert len(eligible)<=1
    output=nt.nodes.new('ShaderNodeOutputAOV');output.name='CAT_NATIVE_TEAM'
    if hasattr(output,'aov_name'):output.aov_name='CAT_NATIVE_TEAM'
    if eligible:nt.links.new(eligible[0].outputs[0],output.inputs['Value'])
    elif material.get('team_colour'):output.inputs['Value'].default_value=1
    elif any(node.get('team_preview') for node in nt.nodes):
        attr=nt.nodes.new('ShaderNodeAttribute');attr.attribute_type='GEOMETRY';attr.attribute_name='sprite_team';nt.links.new(attr.outputs['Fac'],output.inputs['Value'])
    else:output.inputs['Value'].default_value=0
dg=bpy.context.evaluated_depsgraph_get();clones=[];matrices={};roles={};maximum=0.
for source in visible:
    if source.type=='MESH':
        marked=[i for i,slot in enumerate(source.material_slots) if slot.material and slot.material.get('team_colour')]
        if marked:
            attr=source.data.attributes.get('sprite_team') or source.data.attributes.new('sprite_team','FLOAT','FACE')
            attr.data.foreach_set('value',np.array([float(p.material_index in marked) for p in source.data.polygons],np.float32));source.data.update()
            bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    ev=source.evaluated_get(dg);mesh=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg);ob=bpy.data.objects.new('CAT_VARIANT_PROOF_'+source.name,mesh);s.collection.objects.link(ob);ob.matrix_world=ev.matrix_world.copy()
    for i,slot in enumerate(ob.material_slots):slot.link='OBJECT';slot.material=beauty[source.material_slots[i].material.name]
    q,t=n.gk.world_mesh(source);v,vt=n.gk.world_mesh(ob);error=float(np.max(np.abs(q-v))) if len(v) else 0.;assert np.array_equal(t,vt) and error<4e-6;maximum=max(maximum,error)
    roles[ob.name]='horse' if source.name.startswith('Kenchoo_') else 'shield' if source.name.startswith(('R97_R72_10_','R114_Round_')) else 'core'
    matrices[ob.name]=ob.matrix_world.copy();clones.append(ob);source.hide_render=True
assert set(roles.values())=={'horse','shield','core'}
view=bpy.context.view_layer;view.use_pass_z=True;s.use_nodes=True;s.render.use_compositing=True;nt=s.node_tree;nt.nodes.clear()
layer=nt.nodes.new('CompositorNodeRLayers');out=nt.nodes.new('CompositorNodeOutputFile');out.base_path=str(O)
out.format.file_format='OPEN_EXR';out.format.color_mode='RGBA';out.format.color_depth='32';out.format.exr_codec='ZIP';out.file_slots.clear()
for key,socket in [('rgba','Image'),('z','Depth'),('zaid','CAT_NATIVE_Z'),('team','CAT_NATIVE_TEAM')]:out.file_slots.new(key);nt.links.new(layer.outputs[socket],out.inputs[key])
def array(path):
    image=bpy.data.images.load(str(path),check_existing=False);w,h=image.size;v=np.empty(w*h*4,np.float32);image.pixels.foreach_get(v);bpy.data.images.remove(image);return v.reshape(h,w,4)[::-1].copy()
def render(label):
    for key,slot in zip(['rgba','z','zaid','team'],out.file_slots):slot.path=label+'_'+key+'_'
    bpy.context.view_layer.update();bpy.ops.render.render()
    files={key:next(O.glob(label+'_'+key+'_*.exr')) for key in ['rgba','z','zaid','team']}
    rgba=array(files['rgba']);z=array(files['z'])[:,:,0];aid=array(files['zaid'])[:,:,0];alpha=rgba[:,:,3];team_raw=array(files['team'])[:,:,0]
    if not label.endswith('_mask'):
        edge=(alpha>.05)&(alpha<.95)&(z<100)&(aid>0)
        mode='straight';error_direct=error_divide=None
        if edge.any():
            error_direct=float(np.median(np.abs(aid[edge]-z[edge])));error_divide=float(np.median(np.abs(aid[edge]/alpha[edge]-z[edge])))
            mode='premultiplied' if error_divide<error_direct else 'straight'
        covered=alpha>0;repaired=aid/np.maximum(alpha,1e-20) if mode=='premultiplied' else aid
        use=covered&(~np.isfinite(z)|(z>100))
        z[use]=repaired[use]
        assert np.isfinite(z[covered]).all() and z[covered].min()>0 and z[covered].max()<65.534,('Missing native covered depth',label,mode,error_direct,error_divide)
        depth_checks.append({'label':label,'aov_mode':mode,'edge_samples':int(edge.sum()),'edge_direct_median_m':error_direct,'edge_divided_median_m':error_divide,'filtered_AOV_used_pixels':int(use.sum())})
    else:raise AssertionError('Emission-mask depth is not a qualified packet source')
    team=team_raw if mode=='premultiplied' else team_raw*alpha
    assert np.isfinite(team).all() and team.min()>-.0001 and float((team-alpha).max())<=.01,('Native AOV coverage invalid',label,mode,float(team.min()),float((team-alpha).max()))
    team=np.clip(team,0,alpha)
    for path in files.values():path.unlink()
    return rgba,z,team
def over(layers):
    stack=np.stack([v[0] for v in layers]);depth=np.stack([v[1] for v in layers]);depth=np.where(stack[:,:,:,3]>.00001,depth,np.inf)
    order=np.argsort(depth,axis=0)[::-1];rgb=np.zeros_like(stack[0,:,:,:3]);alpha=np.zeros_like(stack[0,:,:,3])
    for i in range(len(layers)):
        pix=np.take_along_axis(stack,order[i][None,:,:,None],axis=0)[0];a=pix[:,:,3]
        # EXR loaded pixels carry premultiplied RGB. Preserve scene-linear values.
        rgb=pix[:,:,:3]+rgb*(1-a[:,:,None]);alpha=a+alpha*(1-a)
    return np.dstack([rgb,alpha])
rows=[];depth_checks=[];packets=[];started=time.monotonic()
for facing in range(8):
    rot=Matrix.Rotation(math.radians((3-facing)*45),4,'Z')
    for ob in clones:ob.matrix_world=rot@matrices[ob.name];ob.visible_camera=True
    reference,_,reference_team=render(f'f{facing}_reference');layers=[]
    reference_mask=np.zeros_like(reference);reference_mask[:,:,0]=reference_team;reference_mask[:,:,3]=reference[:,:,3]
    for role in ['core','horse','shield']:
        for ob in clones:ob.visible_camera=roles[ob.name]==role
        rgba,z,team=render(f'f{facing}_{role}');layers.append((rgba,z))
        try:packet,info=encode(rgba,z,team)
        except Exception:
            np.savez_compressed(D/f'failed_f{facing}_{role}.npz',rgba=rgba,depth=z,team=team);raise
        path=D/f'f{facing}_{role}.cly';path.write_bytes(packet);packets.append(dict(info,facing=facing,role=role,file=path.name))
    composite=over(layers);alpha=reference[:,:,3];active=alpha>.05
    difference=np.abs(reference-composite);opaque=alpha>.99
    row={'facing':facing,'linear_RGB_mean':float(difference[:,:,:3][active].mean()),'linear_RGB_p99':float(np.quantile(difference[:,:,:3][active],.99)),'linear_RGB_max':float(difference[:,:,:3][active].max()),'alpha_max':float(difference[:,:,3].max()),'alpha_mean_active':float(difference[:,:,3][active].mean()),'opaque_RGB_mean':float(difference[:,:,:3][opaque].mean())}
    # Current proof pixels only. No full raw-frame tree or duplicate source scene.
    np.savez_compressed(D/f'f{facing}.npz',reference=reference.astype(np.float16),reference_mask=reference_mask.astype(np.float16),composite=composite.astype(np.float16))
    rows.append(row);print('## native depth composition',json.dumps(row),flush=True)
assert all(n.action_hash(bpy.data.actions[k])==v for k,v in protected.items()) and n.c.digest(sf.coord(bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']).tolist())==finger
assert n.sha(R/item['scene'])==item['sha256']
result={'status':'FEASIBILITY_ONLY_NOT_PRODUCTION_QUALIFIED','rows':rows,'depth_checks':depth_checks,'packets':packets,'native_phase':0,'facings':8,'resolution_scale':2,'samples':64,'source':item,'snapshot_error_m':maximum,'camera':cam.info(),'original_motion_fists_and_source_preserved':True,'seconds':time.monotonic()-started,'review_directory':str(O),'data_directory':str(D),'limits':'Independent camera visibility retains true other-part materials for secondary rays; per-pixel depth composition may fail at antialiased/contact pixels. Other appearances/actions and runtime untested. Do not promote based on opaque means alone.'}
(R/'_work/cataphract-full-variants-20261028'/f'transport_proof_{a.attempt}.json').write_text(json.dumps(result,indent=2)+'\n')
