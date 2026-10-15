"""Export the saved approved geometry/cloth with independent lower/upper layers.

Never import an action builder or save a source scene. Team IDs come from the
original 3D materials/attributes, including fractional patterned-blanket masks.
Camera-only holdouts preserve horse occlusion and indirect-light geometry.
"""
import bpy,sys,json,hashlib,math,time
from pathlib import Path
import numpy as np
from mathutils import Matrix
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/hoplite/sprites'),str(R/'art/tools')]
import render_sprites as rs
import gear_kit as gk
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
args=sys.argv[sys.argv.index('--')+1:]; block=args[0]; smoke='smoke' in args
bank=json.loads((O/'inputs.json').read_bytes()); row=next(a for a in bank['actions'] if a['id']==block)
path=R/row['candidate'];assert sha(path)==row['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(path));sc=bpy.context.scene
cfg=bank['config']; rs.setup_render(cfg,64);rs.setup_lights(cfg,cfg['lighting']['preset'])
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
assert any(d.type=='OPTIX' for d in prefs.devices),'Expected GPU is unavailable; stop instead of silent CPU fallback'
for d in prefs.devices:d.use=d.type=='OPTIX'
sc.cycles.device='GPU';sc.render.threads_mode='FIXED';sc.render.threads=2;cam=rs.Camera(cfg)
times=[row['source_phases'][0]] if smoke else row['source_phases']
# Include time-dependent arrows/strings/blood, rather than only first-pose meshes.
active=set()
for f in row['source_phases']:
    sc.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
    active.update(o for o in sc.objects if o.type in ('MESH','CURVE') and not o.hide_render)
assert active
root=bpy.data.objects.new('R138_Render_Facing',None);sc.collection.objects.link(root)
sc.frame_set(math.floor(times[0]),subframe=times[0]%1)
for o in active:
    assert o.parent is None or o.parent.type=='EMPTY',('Unexpected visible live rig instead of frozen display',o.name)
    world=o.matrix_world.copy();o.parent=root;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_world=world
lower_terms=('Kenchoo','BR_Tack','Fitted_Harness','R30_Reins','Rear_Saddle_Connections','Part_Skirt_','Part_Leg_','R136_','Ground_Blood')
lower={o for o in active if any(w in o.name for w in lower_terms)};upper=active-lower
assert any('Kenchoo_Body' in o.name for o in lower) and any('Warrior_Part_Upper' in o.name for o in upper)
sys.path.insert(0,str(O));import layer_visibility as lv
original_camera=lv.camera_flags(active)
original_slots={o:[s.material for s in o.material_slots] for o in active}
team_report=[]; materials={m for mats in original_slots.values() for m in mats if m}
for m in materials:
    if not m.use_nodes:continue
    team=bool(m.get('team_colour')) or bool(m.get('team_color_region'))
    if not team:continue
    tint=[n for n in m.node_tree.nodes if n.type=='RGB' and 'Tint' in n.name or n.type=='RGB' and n.name=='SHCDE_Team_Color']
    assert tint,('Team material missing original tint control',m.name)
    for n in tint:
        original=list(n.outputs[0].default_value);v=max(original[:3]);n.outputs[0].default_value=(v,v,v,1)
        team_report.append(dict(material=m.name,tint_node=n.name,original=original,neutral=v,region_mask=m.get('team_colour_mask_node',m.get('team_mask_output','whole material'))))
assert len(team_report)>=5,'No complete 3D team setup found'
def mask_copy(m):
    x=m.copy();x.name='R138_ID_'+m.name;x.use_nodes=True;nt=x.node_tree
    out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
    em=nt.nodes.new('ShaderNodeEmission');em.inputs['Strength'].default_value=1
    src=None
    if m.get('team_colour_mask_node'):src=nt.nodes[m['team_colour_mask_node']].outputs[int(m.get('team_colour_mask_socket',0))]
    elif m.get('team_mask_output'):src=nt.nodes[m['team_mask_output'].split(':')[0]].outputs[0]
    if src:nt.links.new(src,em.inputs['Color'])
    else:
        v=1. if m.get('team_colour') or m.get('team_color_region') else 0.
        em.inputs['Color'].default_value=(v,v,v,1)
    nt.links.new(em.outputs[0],out.inputs['Surface']);return x
idmat={m:mask_copy(m) for m in materials}
def hold_copy(m):
    x=m.copy();x.name='R138_Camera_Holdout_'+m.name;x.use_nodes=True;nt=x.node_tree
    out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output);surface=out.inputs['Surface'].links[0].from_socket
    hold=nt.nodes.new('ShaderNodeHoldout');mix=nt.nodes.new('ShaderNodeMixShader');ray=nt.nodes.new('ShaderNodeLightPath')
    nt.links.new(ray.outputs['Is Camera Ray'],mix.inputs[0]);nt.links.new(surface,mix.inputs[1]);nt.links.new(hold.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],out.inputs['Surface']);return x
holdmat={m:hold_copy(m) for m in materials}; holdids={m:hold_copy(idmat[m]) for m in materials}
def slots(ids=False,holds=False):
    for o in active:
        for i,m in enumerate(original_slots[o]):
            if not m:continue
            o.material_slots[i].link='OBJECT';o.material_slots[i].material=(holdids[m] if ids else holdmat[m]) if holds and o in lower else idmat[m] if ids else m
def evaluated(o):
    dg=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles()
    a=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',a);a=a.reshape(-1,3);mat=np.array(ev.matrix_world);a=a@mat[:3,:3].T+mat[:3,3]
    t=np.empty(len(me.loop_triangles)*3,dtype=np.int32);me.loop_triangles.foreach_get('vertices',t);ev.to_mesh_clear();return a,t.reshape(-1,3)
benchmark='benchmark' in args
out=O/'_work'/('proof' if 'proof' in args else 'batched_benchmark' if benchmark else 'raw')/block;out.mkdir(parents=True,exist_ok=True)
if benchmark:phase_indices=[0,len(times)//2,len(times)-1];facings=[0,3,6]
else:phase_indices=list(range(len(times)));facings=row['facings']
if 'proof' in args:phase_indices=[0,16,32,48,63] if row['samples']==64 else [0,len(times)//2,len(times)-1]
records=[];by_key={};began=time.time();W=cfg['canvas']['width'];H=cfg['canvas']['height']
legs=[o for o in active if 'Display_Warrior_Part_Leg_' in o.name]
assert len(legs)==2,'Both actual visible hip rings are required'
hip_ids={}
for o in legs:
    a,_=evaluated(o);ids=np.where(a[:,2]>a[:,2].max()-.04)[0];assert len(ids)>=3;hip_ids[o]=ids
# Capture precisely the original shadow/bounds once. Geometry and source clocks
# are unchanged; only GPU pass submission order differs.
for i in phase_indices:
    f=times[i];sc.frame_set(math.floor(f),subframe=f%1);root.rotation_euler.z=0;bpy.context.view_layer.update()
    visible=[o for o in active if not o.hide_render]
    for facing in facings:
        root.rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update();key=f'{i:03d}_{facing}'
        arrays=[];triangles=[];offset=0;bounds=[]
        hip=np.mean(np.vstack([evaluated(o)[0][hip_ids[o]] for o in legs]),axis=0)
        anchor=cam.to_px(hip[None,:])[0]
        for o in visible:
            a,t=evaluated(o);bounds.append(cam.to_px(a))
            if any(w in o.name for w in ('Spear','Ground_Blood','Exact_Arrow')):continue
            z=np.maximum(a[:,2]-cfg['ground_z'],0);a[:,0]+=cfg['shadow']['shear'][0]*z;a[:,1]+=cfg['shadow']['shear'][1]*z;a[:,2]=cfg['ground_z']
            arrays.append(cam.to_px(a));triangles.append(t+offset);offset+=len(a)
        points=np.vstack(arrays);tris=np.vstack(triangles);bb=np.vstack(bounds+[points]);margin=2
        assert np.all(bb.min(0)>=margin) and bb[:,0].max()<W-margin and bb[:,1].max()<H-margin,('Geometry clipping',block,i,facing)
        np.savez_compressed(out/(key+'.shadow.npz'),points=points.astype('<f4'),triangles=tris.astype('<i4'))
        record=dict(key=key,phase_index=i,source_frame=f,horse_facing=facing,relative_aim=row['relative_aim'],target_facing=(facing-row['relative_aim'])%8 if row['relative_aim'] is not None else facing,slot=row['custom_slot_base']+i*8+facing,seat_anchor_px=[float(anchor[0]-cam.info()['pivot_px_top_left'][0]),float(cam.info()['pivot_px_top_left'][1]-anchor[1])],images={},shadow_geometry=key+'.shadow.npz')
        records.append(record);by_key[key]=record
# Keep each material configuration across all phases/facings, avoiding four
# global shader/material updates for every individual frame.
for layer,ids in (('lower',False),('upper',False),('lower',True),('upper',True)):
    slots(ids,layer=='upper');rs.set_view(sc,'Raw' if ids else cfg['render']['view_transform']);sc.cycles.samples=1 if ids else 64
    for i in phase_indices:
        f=times[i];sc.frame_set(math.floor(f),subframe=f%1);root.rotation_euler.z=0;bpy.context.view_layer.update()
        original_hidden={o:o.hide_render for o in active}
        lv.set_layer(active,upper,layer,original_camera)
        for facing in facings:
            root.rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update();key=f'{i:03d}_{facing}'
            dest=out/(key+'_'+layer+('_id' if ids else '')+'.png')
            gk.render_png(cam.cam,dest,(W,H));lv.verify_after_render(active,upper,layer,original_camera);by_key[key]['images'][layer+('_id' if ids else '')]=dict(path=dest.name,sha256=sha(dest))
        for o in active:o.hide_render=original_hidden[o]
        print('## BATCHED',block,layer,ids,i,len(times),round(time.time()-began,1),flush=True)
assert sha(path)==row['candidate_sha256'],'Approved source changed during export'
receipt=dict(schema='border_rider_export_frames/1',action=block,input_candidate=row['candidate'],input_sha256=row['candidate_sha256'],exporter_sha256=sha(Path(__file__)),inputs_sha256=sha(O/'inputs.json'),camera=cam.info(),lighting=cfg['lighting']['preset'],samples=64,lower_objects=sorted(o.name for o in lower),upper_objects=sorted(o.name for o in upper),team_regions=team_report,duration_seconds=row['duration_seconds'],loop=row['loop'],complete=not benchmark and 'proof' not in args,frames=records,installed=False,submission_order='pass major; original Cycles64 beauty and Cycles1 ID')
lv.restore(original_camera)
(out/'frames.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('## BATCHED COMPLETE',block,len(records),round(time.time()-began,1),'seconds',flush=True)
