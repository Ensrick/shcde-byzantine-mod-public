"""Native evaluated snapshots, original motion, 3D material mask, no live facing rotation."""
from pathlib import Path
import argparse,hashlib,json,math,sys,time
import bpy
import numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(H),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/review/variant_fit_finish_r114')]
import source_fit as sf
from plan import plan
import render_sprites as rs
from materials import team_depth_copy,mask_copy
p=argparse.ArgumentParser();p.add_argument('--action',required=True);p.add_argument('--out',required=True);p.add_argument('--limit',type=int);p.add_argument('--black',action='store_true');p.add_argument('--bounds-only',action='store_true');p.add_argument('--canvas')
args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);item=next(x for x in plan() if x['action']==args.action);O=Path(args.out).resolve();O.mkdir(parents=True,exist_ok=True)
assert not list(O.glob('*.png')) and not (O/'frames.json').exists(),'Do not overwrite partial/completed export'
refs=sf.references();update,protected,finger,changed=sf.prepare(item,refs,item['lance']);n=sf.n;s=bpy.context.scene
visible=[o for o in s.objects if o.type in ['MESH','CURVE'] and not o.hide_render and not o.hide_get() and o.name!='Ground'];assert len(visible)>=35
for o in s.objects:
    if o.type in ['LIGHT','CAMERA'] or o.name=='Ground':o.hide_render=True
cfg=n.read(R/'art/cataphract/review/sprite_pilot_r96/sprite_config.json')
if 'death' in item['action']:
    # Keep pixels/metre and the approved independent weapon drop unchanged.
    cfg['canvas'].update(width=512,height=512,pivot_px=[256,208])
if args.canvas:
    measured=json.loads(Path(args.canvas).read_text(encoding='utf8'));assert measured['source']==item and measured['complete']
    cfg['canvas'].update(measured['canvas'])
rs.setup_render(cfg,64);lights=rs.setup_lights(cfg,cfg['lighting']['preset']);cam=rs.Camera(cfg)
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d==gpu[0]
s.cycles.device='GPU';s.render.threads=2
materials={slot.material.name:slot.material for o in visible for slot in o.material_slots if slot.material};beauty={k:team_depth_copy(m,args.black) for k,m in materials.items()};masks={k:mask_copy(v)[0] for k,v in beauty.items()}
slots={(o.name,i):slot.material.name for o in visible for i,slot in enumerate(o.material_slots) if slot.material}
for o in visible:
    if o.type=='MESH':
        marked=[i for i,slot in enumerate(o.material_slots) if slot.material and slot.material.get('team_colour')]
        if marked:
            attr=o.data.attributes.get('sprite_team') or o.data.attributes.new('sprite_team','FLOAT','FACE');attr.data.foreach_set('value',np.array([float(p.material_index in marked) for p in o.data.polygons],np.float32));o.data.update()
    o.hide_render=True
clones=[];matrices={};active=None;current='beauty';maximum=0.
def snapshot(frame):
    global active,clones,matrices,maximum
    if frame==active:return
    for ob in clones:
        data=ob.data;bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(data)
    clones=[];matrices={};update(frame);dg=bpy.context.evaluated_depsgraph_get()
    for source in visible:
        ev=source.evaluated_get(dg);mesh=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg);ob=bpy.data.objects.new('CAT_TEST_'+source.name,mesh);s.collection.objects.link(ob);ob.matrix_world=ev.matrix_world.copy()
        for i,slot in enumerate(ob.material_slots):
            key=slots.get((source.name,i))
            if key:slot.link='OBJECT';slot.material=beauty[key] if current=='beauty' else masks[key]
        expected,tri=n.gk.world_mesh(source);actual,ct=n.gk.world_mesh(ob);error=float(np.max(np.abs(expected-actual))) if len(actual) else 0.
        assert expected.shape==actual.shape and np.array_equal(tri,ct) and error<4e-6,(source.name,error);maximum=max(maximum,error)
        clones.append(ob);matrices[ob.name]=ev.matrix_world.copy()
    active=frame;bpy.context.view_layer.update()
rows=[];bounds=[];start=time.monotonic();frames=item['frames'][:args.limit] if args.limit else item['frames']
for passname in (['beauty'] if args.bounds_only else ['beauty','mask']):
    current=passname;active=None;rs.set_view(s,'Standard' if current=='beauty' else 'Raw','None')
    for phase,frame in enumerate(frames):
        snapshot(frame)
        for facing in range(8):
            rot=Matrix.Rotation(math.radians((3-facing)*45),4,'Z')
            for ob in clones:ob.matrix_world=rot@matrices[ob.name]
            bpy.context.view_layer.update();key=f'{item["action"]}_f{facing}_p{phase:03d}';dest=O/(key+('' if current=='beauty' else '_raw_m')+'.png')
            if current=='beauty':
                points=[];shadows=[];triangles=[];offset=0
                for ob in clones:
                    q,tri=n.gk.world_mesh(ob);points.append(cam.to_px(q))
                    if 'Cataphract_Lance' in ob.name or 'Blood' in ob.name:continue
                    z=np.maximum(q[:,2]-cfg['ground_z'],0);shear=cfg['shadow']['shear'];v=np.column_stack([q[:,0]+shear[0]*z,q[:,1]+shear[1]*z,np.full(len(q),cfg['ground_z'])]);shadows.append(cam.to_px(v));triangles.append(tri+offset);offset+=len(q)
                q=np.vstack(points+shadows);box=[float(q[:,0].min()),float(q[:,1].min()),float(q[:,0].max()),float(q[:,1].max())];margin=cfg['canvas']['margin_px']
                bounds.append(box)
                if args.bounds_only:continue
                assert min(box[0],box[1])>margin and box[2]<cam.W-margin and box[3]<cam.H-margin,(item['action'],frame,facing,'canvas',box)
                tri=np.vstack(triangles);top='topology_'+hashlib.sha256(tri.tobytes()).hexdigest()[:16]+'.npy'
                if not (O/top).exists():np.save(O/top,tri)
                np.savez_compressed(O/(key+'.shadow.npz'),pts32=np.rint(np.vstack(shadows)*32).astype(np.int32),topology=np.array(top))
                rows.append({'key':key,'phase':phase,'facing':facing,'native_sample_frame':frame,'image':key+'.png','raw_mask':key+'_raw_m.png','shadow':key+'.shadow.npz','bounds_px':box,'slot':phase*8+facing,'x_slot':None})
            if not args.bounds_only:rs.render_to(dest)
        if phase%8==0:
            (O/'progress.json').write_text(json.dumps({'action':item['action'],'pass':current,'phases_done':phase+1,'total_phases':len(frames),'seconds':time.monotonic()-start})+'\n',encoding='utf8');print('## CAT first-test',item['action'],current,phase+1,'/',len(frames),flush=True)
    print('## Pass seconds',current,time.monotonic()-start,flush=True)
assert sf.n.c.digest(sf.coord(bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']).tolist())==finger
assert all(n.action_hash(bpy.data.actions[name])==v for name,v in protected.items()),'Original source motion changed'
assert n.sha(R/item['scene'])==item['sha256']
if args.bounds_only:
    q=np.array(bounds);extents=[float(q[:,0].min()),float(q[:,1].min()),float(q[:,2].max()),float(q[:,3].max())]
    pad=cfg['canvas']['margin_px']+8;left=math.floor(extents[0]-pad);top=math.floor(extents[1]-pad)
    width=int(math.ceil((extents[2]+pad-left)/64)*64);height=int(math.ceil((extents[3]+pad-top)/64)*64)
    # The camera configuration pivot is bottom-left; measured extents are top-left.
    oldx,oldy=cfg['canvas']['pivot_px'];canvas={'width':width,'height':height,'pivot_px':[oldx-left,height-(cam.H-oldy-top)]}
    (O/'bounds.json').write_text(json.dumps({'source':item,'complete':not bool(args.limit),'extents':extents,'canvas':canvas,'snapshot_maximum_error_m':maximum},indent=2)+'\n',encoding='utf8')
    print('## CAT bounds',item['action'],extents,canvas,flush=True);raise SystemExit(0)
manifest={'source':item,'camera':cam.info(),'shadow':cfg['shadow'],'mask':cfg['mask'],'lighting':lights,'frames':rows,
          'source_scene_unchanged':True,'original_actions_unchanged':True,'original_fist_coordinates_unchanged':True,
          'snapshot_maximum_error_m':maximum,'appearance':'regular steel/full-scale/Black horse/small-round-white-flower','black_owner_material':args.black,'partial':bool(args.limit),'seconds':time.monotonic()-start}
(O/'frames.json').write_text(json.dumps(manifest,indent=1)+'\n',encoding='utf8');print('## CAT complete',item['action'],len(rows),manifest['seconds'],flush=True)
