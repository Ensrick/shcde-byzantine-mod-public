"""Protected native motion capture and review helpers; cloth solver is separate.

Use refit_saved_mantle_r89.py for current garment physics. This module no longer
runs the rejected broad-envelope/nearest-normal cloth experiments.
"""
import sys,json,math,hashlib
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import riding_shot_r80 as motion
import mantle_r58 as garment
base=motion.base
OUT=HERE.parents[1]/'review/mantle_motion_r89';WORK=OUT/'_work/segmented'
FPS=30;COUNT=120;WARM=90;CYCLES=3
# Shot the refit/loop stages read and write (R94: 'stationary_shot'); file
# names use its first word ('riding', 'stationary').
SHOT='riding_shot'
# Review camera for render(): the R89 close back/quarter views by default; the
# deaths (R114) use a wide ground-level framing so the fall stays in view.
CAM=dict(target=(0,-.2,1.95),distance=1.75,views={'back':(0,-1,-.16),'quarter':(-.8,-.6,-.16)})


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def coords(o):return np.array([tuple(v.co) for v in o.data.vertices],dtype=np.float32)

def mrows(m):return [list(r) for r in m]

def append_mantle(s):
    r=json.loads((OUT.parent/'mantle_neck_r60/receipt.json').read_text());path=Path(r['candidate'])
    assert sha(path)==r['candidate_sha256']
    names=('BR_R58_Mantle | native cloth','BR_R58_Mantle | baked native cloth display',
           'BR_R58_Upper_Chest_Clasp','BR_R58_Mantle_Neckline_Closure')
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        assert all(n in src.objects for n in names);dst.objects=list(names)
    raw,settled,clasp,closure=dst.objects
    co=np.array([tuple(v.co) for v in settled.data.shape_keys.key_blocks[-1].data],dtype=np.float32)
    assert co.shape==(735,3)
    raw.parent=None;raw.matrix_world=Matrix.Identity(4);raw.shape_key_clear()
    for mod in list(raw.modifiers):raw.modifiers.remove(mod)
    raw.data.vertices.foreach_set('co',co.ravel());raw.data.update()
    raw.name='BR_R89_Mantle_Native';raw.hide_render=False;raw.hide_set(False)
    for o in (raw,clasp,closure):
        if o.name not in bpy.context.scene.objects:bpy.context.scene.collection.objects.link(o)
    for o in (clasp,closure):
        o.parent=None;o.matrix_world=Matrix.Identity(4);o.shape_key_clear();o.animation_data_clear()
        o.name='BR_R89_'+('Chest_Clasp' if o==clasp else 'Neckline_Closure')
    bpy.data.objects.remove(settled,do_unlink=True)
    reference=s['stage'].sc.rig.matrix_world@s['rest']['pose'].m['spine_03']
    return raw,clasp,closure,reference,dict(path=str(path),sha256=sha(path),
        pattern='R60 settled native sample; tight neckline, waist hem, original woven team material',vertices=735)

def keys(o,states,clock):
    for i,co in enumerate(states):
        key=o.shape_key_add(name='Basis' if i==0 else f'Native sample {i:03d}')
        key.data.foreach_set('co',np.asarray(co,dtype=np.float32).ravel());key.interpolation='KEY_LINEAR'
    o.data.shape_keys.use_relative=False
    d=o.data.shape_keys.driver_add('eval_time').driver
    v=d.variables.new();v.name='sample';v.type='SINGLE_PROP';v.targets[0].id=clock;v.targets[0].data_path='["sample"]'
    d.expression='sample*10'

def hull_copy(source,states,indices,label):
    assert len(indices)>25,(label,len(indices))
    bm=bmesh.new();tag=bm.verts.layers.int.new('source_index')
    for i in indices:v=bm.verts.new(states[0][i]);v[tag]=int(i)
    bm.verts.ensure_lookup_table();bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
    unused=[v for v in bm.verts if not v.link_faces]
    if unused:bmesh.ops.delete(bm,geom=unused,context='VERTS')
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.verts.index_update()
    if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    chosen=[v[tag] for v in bm.verts];mesh=bpy.data.meshes.new(label);bm.to_mesh(mesh);bm.free()
    o=bpy.data.objects.new(label,mesh);bpy.context.scene.collection.objects.link(o)
    o.hide_render=True;o['proxy_source']=source.name;o['source_indices']=chosen
    assert len(mesh.polygons)>20
    return o,[co[chosen] for co in states]

def capture(s,mode):
    stage=s['stage'];up0=motion.upper(s,0)
    idle=motion.r28.synchronize_seat(stage,s['idle'][16])
    objects=None;states={};visibility={};chests=[];checks=[];strings=[]
    for i in range(COUNT+1):
        t=i/FPS;up=motion.upper(s,t)
        low=idle if mode=='stationary_shot' else motion.lower(s,t)
        f,carry=motion.combine(s,up,low);bow,fitting=motion.apply(s,f)
        check=motion.check(s,up,low,f,carry,bow,fitting)
        assert not check['failures'],(mode,i,check['failures'])
        checks.append(check)
        if i==COUNT:
            first=chests[0];last=stage.sc.rig.matrix_world@f['pose'].m['spine_03']
            assert float(np.abs(np.array(last)-np.array(first)).max())<5e-6
            continue
        if objects is None:
            objects=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.name.startswith('BR_R89_')
                and o!=s['string'] and (not o.hide_render and not o.hide_get() or o==s['arrow']) and len(o.data.vertices)>0]
            assert stage.sc.horse_mesh in objects and s['parts']['upper'] in objects
            for o in objects:states[o.name]=[];visibility[o.name]=[]
        for o in objects:
            co,tr=base.hc.ac.world_mesh(o)
            if states[o.name]:assert co.shape==states[o.name][0].shape,(o.name,co.shape)
            states[o.name].append(co.astype(np.float32));visibility[o.name].append(not o.hide_render)
        chests.append(stage.sc.rig.matrix_world@f['pose'].m['spine_03'])
        string=garment.world_copy(s['string']);string.name=f'BR_R89_Exact_String_{i:03d}'
        string['native_visible']=not s['string'].hide_render;string.hide_render=True;strings.append(string)
        if i%30==0:print('## R89 protected native capture',mode,i,flush=True)
    return objects,states,visibility,chests,checks,strings

def clock_setup():
    clock=bpy.data.objects.new('BR_R89_Native_Clock',None);bpy.context.scene.collection.objects.link(clock)
    clock['sample']=0.;clock.keyframe_insert(data_path='["sample"]',frame=1)
    clock.keyframe_insert(data_path='["sample"]',frame=WARM+1)
    for j in range(CYCLES*COUNT+1):
        clock['sample']=float(j%COUNT);clock.keyframe_insert(data_path='["sample"]',frame=WARM+1+j)
    for fc in clock.animation_data.action.fcurves:
        for p in fc.keyframe_points:p.interpolation='LINEAR'
    return clock

def stage_quiver(s):return bpy.data.objects['BR_Quiver']

def render(mode,receipt):
    base.rs.setup_render(base.CFG,12);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU'
    cam=base.hc.gk.ensure_camera('BR_R89_Cape_Review');frames={}
    views=CAM['views']
    for i in range(COUNT):
        bpy.context.scene.frame_set(receipt['start']+i)
        for view,direction in views.items():
            path=WORK/mode/view/f'{i+1:03d}.png';path.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.aim_camera(cam,Vector(CAM['target']),Vector(direction),CAM['distance'])
            base.hc.gk.render_png(cam,path,(512,512));frames[str(path.relative_to(OUT)).replace('\\','/')]=sha(path)
        if i%30==0:print('## R89 cloth rendered',mode,i,flush=True)
    receipt['frames']=frames;receipt['render_root']=str(WORK/mode)
    (OUT/(mode+'_receipt.json')).write_text(json.dumps(receipt,indent=2),encoding='utf-8')

def prepare_capture(s,mode):
    frozen={str(Path(m.__file__)):sha(Path(m.__file__)) for m in list(sys.modules.values())
        if getattr(m,'__file__',None) and Path(m.__file__).parent==HERE}
    guarded=(base.warrior._STATE['source'],bpy.data.objects[base.warrior.ARMS],s['stage'].sc.horse_mesh,*s['shieldparts'])
    digest=motion.c.old.prior.cloth.geometry_digest
    geometry={o.name:digest(o) for o in guarded}
    signature=motion.c.old.prior.r14.r6.material_signature
    materials={m.name:signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    original,states,visibility,chests,checks,strings=capture(s,mode)
    cape,clasp,closure,reference,provenance=append_mantle(s)
    clock=clock_setup();copies={}
    s['string'].hide_render=True
    for i,obj in enumerate(strings):
        driver=obj.driver_add('hide_render').driver
        v=driver.variables.new();v.name='sample';v.type='SINGLE_PROP';v.targets[0].id=clock;v.targets[0].data_path='["sample"]'
        driver.expression=f'abs(sample-{i})>0.4' if obj['native_visible'] else 'True'
    for obj in original:
        copy=garment.world_copy(obj);copy.name='BR_R89_Display_'+obj.name;copies[obj.name]=copy
        keys(copy,states[obj.name],clock)
        for j in range(CYCLES*COUNT+1):
            copy.hide_render=not visibility[obj.name][j%COUNT];copy.keyframe_insert(data_path='hide_render',frame=WARM+1+j)
        copy.hide_render=not visibility[obj.name][0];copy.keyframe_insert(data_path='hide_render',frame=1)
        obj.hide_render=True
    for obj in (cape,clasp,closure):
        initial=coords(obj)
        samples=[np.array([tuple(chest@reference.inverted()@Vector(v)) for v in initial],dtype=np.float32) for chest in chests]
        obj.data.vertices.foreach_set('co',samples[0].ravel());obj.data.update();keys(obj,samples,clock)
    assert all(digest(o)==geometry[o.name] for o in guarded)
    assert all(signature(bpy.data.materials[name])==value for name,value in materials.items())
    assert all(sha(path)==value for path,value in frozen.items())
    equipment=[s['stage'].sc.horse_mesh,*s['shieldparts'],stage_quiver(s),s['stage'].kit['spear']]
    planned=[dict(name=copies[o.name].name,kind='exact animated equipment/horse surface',enabled=False) for o in equipment]
    scene=bpy.context.scene;scene.render.fps=FPS;scene.frame_start=1;scene.frame_end=WARM+CYCLES*COUNT+1;scene.frame_set(1)
    candidate=WORK/(mode+'_capture.blend');bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
    result=dict(mode=mode,candidate=str(candidate),candidate_sha256=sha(candidate),cloth_source=provenance,
        fps=FPS,checks=checks,colliders=planned,native_capture_samples=COUNT,
        original_rider_motion_unchanged=True,protected_geometry_preserved=True,protected_materials_preserved=True,
        frozen_sources=frozen,capture_only=True,native_cache_baked=False,installed=False,
        note='These equipment entries plan the separate solver collection; no Cloth or Collision modifiers were enabled by capture.')
    (OUT/(mode+'_capture_receipt.json')).write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('## R89 protected capture saved, no physics',mode,flush=True)

def main():
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'riding_shot'
    assert mode in ('riding_shot','stationary_shot');OUT.mkdir(exist_ok=True);WORK.mkdir(parents=True,exist_ok=True)
    prepare_capture(motion.setup(),mode)

if __name__=='__main__':main()
