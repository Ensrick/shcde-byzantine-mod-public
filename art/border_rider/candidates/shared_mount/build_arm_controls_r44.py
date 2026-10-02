"""Assemble, stress-test and save the protected right-arm study. No attack."""
import sys,json,math,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import hip_thrust_r43 as old
import arm_joint_audit_r44 as audit
import arm_controls_r44 as control
OUT=old.base.ART/'border_rider/review/arm_controls_r44'

def geometry(o):
    return hashlib.sha256(json.dumps({'co':[list(v.co) for v in o.data.vertices],
        'faces':[list(p.vertices) for p in o.data.polygons],
        'uv':[[list(x.uv) for x in l.data] for l in o.data.uv_layers]},sort_keys=True).encode()).hexdigest()

def persistent_material(mat):
    # Save As remaps relative image paths. Check image content plus shader
    # values/links, so an equivalent remap does not masquerade as an art edit.
    nodes=[]
    for n in mat.node_tree.nodes:
        inputs=[]
        for s in n.inputs:
            if not hasattr(s,'default_value'):continue
            v=s.default_value
            try:v=list(v)
            except TypeError:pass
            inputs.append((s.identifier,v))
        image=getattr(n,'image',None);im=None
        if image:
            if image.packed_file:content=hashlib.sha256(image.packed_file.data).hexdigest()
            elif image.source=='GENERATED':content=hashlib.sha256(np.array(image.pixels[:],dtype=np.float32).tobytes()).hexdigest()
            else:
                path=Path(bpy.path.abspath(image.filepath,library=image.library))
                if not path.is_file():raise RuntimeError('Unverified texture content: '+str(path))
                content=hashlib.sha256(path.read_bytes()).hexdigest()
            im={'content_sha256':content,'colorspace':image.colorspace_settings.name,'alpha_mode':image.alpha_mode}
        nodes.append((n.name,n.bl_idname,inputs,im,getattr(n,'interpolation',None),getattr(n,'extension',None)))
    links=sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in mat.node_tree.links)
    return hashlib.sha256(json.dumps([nodes,links],sort_keys=True).encode()).hexdigest()

def matrices(rig,names):
    bpy.context.view_layer.update();r=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return {n:r.pose.bones[n].matrix.copy() for n in names}

def bind_visible_outfit(stage):
    """Bind the posed/draped render cache to this native rig, preserving neutral shape.

    The legacy drape output is a static evaluated copy. Moving only the rig leaves
    its sleeves behind. Inverse LBS binds each derived display vertex using the
    corresponding source weights, including the new forearm-twist weights.
    """
    base=old.base;rig=stage.sc.rig;state=base.warrior._STATE
    source=state['source'];arm=next(m for m in source.modifiers if m.type=='ARMATURE')
    assert not arm.use_deform_preserve_volume,'Inverse LBS requires the source linear skinning mode'
    bones=rig.data.bones;posed=matrices(rig,bones.keys())
    deform={n:posed[n]@b.matrix_local.inverted() for n,b in bones.items()}
    groups={g.index:g.name for g in source.vertex_groups}
    parts=state.get('parts') or {'whole':(state['display'],np.arange(len(source.data.vertices)))}
    report=[]
    for role,(cached,index) in parts.items():
        if cached.hide_render:continue
        baseline=base.hc.ac.world_mesh(cached)[0].copy()
        obj=bpy.data.objects.new(cached.name+'_R44_Live',cached.data.copy())
        bpy.context.scene.collection.objects.link(obj);obj.matrix_world=cached.matrix_world.copy()
        obj.parent=rig;obj.matrix_parent_inverse=rig.matrix_world.inverted()
        to_rig=rig.matrix_world.inverted()@obj.matrix_world;from_rig=to_rig.inverted()
        vg={n:obj.vertex_groups.new(name=n) for n in bones.keys()}
        # BMesh display parts can retain numeric deform layers without names.
        for group in vg.values():group.remove(list(range(len(obj.data.vertices))))
        selected=0
        for v,source_i in zip(obj.data.vertices,index):
            weights=[(groups[g.group],g.weight) for g in source.data.vertices[int(source_i)].groups
                     if groups[g.group] in deform and g.weight>1e-8]
            total=sum(w for _,w in weights)
            if total<1e-8:continue
            matrix=Matrix(np.zeros((4,4)).tolist())
            for n,w in weights:
                matrix+=deform[n]*(w/total);vg[n].add([v.index],w/total,'REPLACE')
            assert abs(matrix.determinant())>1e-5,('Singular outfit bind',role,v.index)
            v.co=from_rig@matrix.inverted()@to_rig@v.co
            selected+=1
        modifier=obj.modifiers.new('Native R44 outfit skin','ARMATURE');modifier.object=rig
        modifier.use_deform_preserve_volume=False
        obj['derived_render_cache']=cached.name;obj['rig_binding']='R44 inverse linear skinning at source-neutral pose'
        bpy.context.view_layer.update()
        now=base.hc.ac.world_mesh(obj)[0]
        error=float(np.max(np.abs(now-baseline)));assert error<5e-6,(role,'Outfit neutral shape changed',error)
        cached.hide_render=True
        report.append({'object':obj.name,'cached_source':cached.name,'vertices':selected,
                       'neutral_evaluated_error_m':error})
    assert report,'No visible outfit cache rebound'
    return report

def fist_local(rig):
    obj=bpy.data.objects[old.base.warrior.ARMS]
    flags=[(m,m.show_viewport) for m in obj.modifiers if m.type=='MASK']
    try:
        for m,v in flags:m.show_viewport=False
        bpy.context.view_layer.update()
        ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
        try:
            names={g.index:g.name for g in obj.vertex_groups}
            ids=[v.index for v in me.vertices if sum(g.weight for g in v.groups if names[g.group].endswith('_r') and names[g.group].startswith(('hand_','index_','middle_','ring_','pinky_','thumb_')))>.9995]
            assert len(ids)>100,'Empty/unverified right-fist selection'
            inv=(rig.matrix_world@matrices(rig,['hand_r'])['hand_r']).inverted()
            return ids,np.array([list(inv@ev.matrix_world@me.vertices[i].co) for i in ids])
        finally:ev.to_mesh_clear()
    finally:
        for m,v in flags:m.show_viewport=v
        bpy.context.view_layer.update()

def inspect(rig,c,setup):
    names=('upperarm_r','lowerarm_r','hand_r');m=matrices(rig,names)
    s,e,w=(m[n].translation for n in names)
    u=(e-s).normalized();f=(w-e).normalized();h=(m[names[0]].to_3x3()@c['hinge_upper']).normalized()
    n=u.cross(f).normalized()
    evaluated=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
    values={k:list(evaluated.pose.bones[v].matrix_basis.to_euler('XYZ')) for k,v in setup['controls'].items()}
    # matrix_basis stores the request; use parent/rest transforms to recover
    # what the constraints actually evaluated, including adversarial inputs.
    result={}
    for k,v in setup['controls'].items():
        pb=evaluated.pose.bones[v];b=rig.data.bones[v]
        parent=evaluated.pose.bones[pb.parent.name].matrix if pb.parent else Matrix.Identity(4)
        rel=rig.data.bones[b.parent.name].matrix_local.inverted()@b.matrix_local if b.parent else b.matrix_local
        actual=(parent@rel).inverted()@pb.matrix
        angles=[math.degrees(x) for x in actual.to_euler('XYZ')]
        lo,hi=setup['limits_deg'][k]
        assert all(a-1e-3<=v<=b+1e-3 for v,a,b in zip(angles,lo,hi)),(k,angles,lo,hi)
        assert max(abs(x) for x in actual.translation)<2e-6,(k,'translated joint')
        assert max(abs(x-1) for x in actual.to_scale())<2e-6,(k,'scaled limb')
        result[k]=angles
    flex=math.degrees(u.angle(f));error=math.degrees(n.angle(h))
    assert 4.99<=flex<=130.01,flex
    if error>=.1:
        print('## R44 hinge diagnostic',{'error':error,'flex':flex,'hinge_expected':list(h),'plane_actual':list(n),
          'control_x':list(evaluated.pose.bones[setup['controls']['Elbow_Hinge']].matrix.to_3x3().col[0]),
          'setup_rest_hinge':setup['hinge_world_rest'],'controls':result},flush=True)
    assert error<.1,('off anatomical hinge',error)
    for side in ('r',):
        for a,b in (('upperarm','lowerarm'),('lowerarm','hand')):
            current=(m[a+'_'+side].translation-m[b+'_'+side].translation).length
            source=(rig.data.bones[a+'_'+side].head_local-rig.data.bones[b+'_'+side].head_local).length
            assert abs(current-source)<3e-6,(a,current,source)
    return {'elbow_flex_deg':flex,'hinge_plane_error_deg':error,'evaluated_controls_deg':result}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    base=old.base;source=old.source
    ref=source.reference_snapshot();stage,originals,_=old.r14.prepare();source.validate_reference(stage,ref)
    socket=Matrix(json.loads((HERE/'wrist_inward_r20_receipt.json').read_text())['socket_hand_local'])
    idle,_,_=old.r28.build(stage,originals,socket,.50)
    idle=[old.r28.gesture(stage,old.r28.synchronize_seat(stage,f)) for f in idle]
    old.r28.r26.install_horse_samples(stage,idle);rest=idle[0];old.r23.apply(stage,rest,True)
    dye=old.cloth.install(stage,base);old.cloth.tint(dye,base,base.cs.RED)
    gear=old.reins.rear.build(stage,base);old.reins.rear.r30.tint(gear,base,base.cs.RED)
    actor=old.shot.actor_from_stage(stage,rest)
    p,_,_=old.body(actor,rest,0)
    f={**rest,'pose':p,'bow_m':actor.case(p)@Matrix.Translation((0,0,-.28))}
    old.r23.apply(stage,f,True);old.free.free_reins(gear,stage,base,f);base.rr.carry_for('melee')
    stage.kit['spear'].hide_render=True
    rig=stage.sc.rig
    if rig.animation_data:rig.animation_data.action=None
    if stage.sc.horse.animation_data:stage.sc.horse.animation_data.action=None
    protected={o.name:geometry(o) for o in bpy.data.objects if o.type=='MESH'}
    materials={m.name:old.r14.r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    # Blender drops unused, non-fake-user datablocks on reopen. Persistently
    # compare every referenced shader; separately check all in-memory shaders.
    persistent={m.name:persistent_material(m) for m in bpy.data.materials if m.users>0 and m.use_nodes and m.node_tree}
    nonright=[n for n in p.order if n not in p.subtree('upperarm_r')]
    before=matrices(rig,nonright)
    skin_before={o.name:base.hc.ac.world_mesh(o)[0].copy() for o in bpy.data.objects if o.type=='MESH'
                 and any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers)}
    c=audit.calibration(actor.rider.pose0,'r')
    fist_ids,fist_before=fist_local(rig)
    setup=control.install(rig,'r')
    control.set_pose(rig,setup,elbow_flex=setup['source_flex_deg'])
    identity_error={}
    for n,co in skin_before.items():
        now=base.hc.ac.world_mesh(bpy.data.objects[n])[0]
        err=float(np.max(np.abs(co-now)));assert err<4e-6,(n,err)
        identity_error[n]=err
    outfit_binding=bind_visible_outfit(stage)
    protected.update({x['object']:geometry(bpy.data.objects[x['object']]) for x in outfit_binding})
    checks=[]
    def verify(tag):
        control.validate_structure(rig,setup)
        ids,points=fist_local(rig);assert ids==fist_ids
        error=float(np.max(np.abs(points-fist_before)));assert error<4e-6,(tag,'fist changed',error)
        checks.append({'test':tag,'right_fist_local_error_m':error,**inspect(rig,c,setup)})
    verify('source neutral: no shape change')
    for flex in (5,30,58,90,120,130):
        control.set_pose(rig,setup,elbow_flex=flex);verify('hinge '+str(flex))
    for roll in (-70,-35,0,35,70):
        control.set_pose(rig,setup,elbow_flex=75,forearm_roll=roll);verify('forearm roll '+str(roll))
    api_rejections=[]
    for args in ({'elbow_flex':-10},{'elbow_flex':160},{'forearm_roll':149},{'wrist':(90,0)},
                 {'wrist':(0,60)},{'shoulder':(0,149,0)},{'wrist':(0,0,149)}):
        try:control.set_pose(rig,setup,**args)
        except ValueError:api_rejections.append(args)
        else:raise AssertionError('Unsafe request accepted: '+str(args))
    # Deliberately bypass the API, as old matrix writers/UI edits might do.
    for key,value in [('Elbow_Hinge',(-180,95,90)),('Elbow_Hinge',(250,-90,80)),
                      ('Wrist',(90,149,90)),('Forearm_Twist',(80,149,70)),('Shoulder',(100,149,100))]:
        control.set_pose(rig,setup,elbow_flex=58)
        pb=rig.pose.bones[setup['controls'][key]];pb.rotation_euler=tuple(math.radians(x) for x in value)
        pb.location=(.2,.2,.2);pb.scale=(1.5,1.5,1.5)
        bpy.context.view_layer.update();verify('raw-channel clamp '+key)
        pb.location=(0,0,0);pb.scale=(1,1,1)
    control.set_pose(rig,setup,elbow_flex=58)
    for n in ('upperarm_r','lowerarm_r','hand_r'):
        pb=rig.pose.bones[n];pb.rotation_euler=(1.5,2.6,1);pb.location=(.2,0,0);pb.scale=(2,1,1)
        bpy.context.view_layer.update();verify('raw deform bone blocked '+n)
        pb.matrix_basis=Matrix.Identity(4)
    # Pure rig diagnostic, not a unit attack or human-authored motion clip.
    rig.animation_data_create();action=bpy.data.actions.new('R44_Right_Arm_Hinge_Diagnostic')
    rig.animation_data.action=action
    for frame,flex in ((1,45),(13,90),(25,45)):
        control.set_pose(rig,setup,elbow_flex=flex)
        for name in setup['controls'].values():rig.pose.bones[name].keyframe_insert('rotation_euler',frame=frame)
    scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=25;scene.render.fps=10
    for i in range(49):
        scene.frame_set(1+i//2,subframe=.5 if i%2 else 0);verify('saved action half-frame '+str(i))
    scene.frame_set(1)
    for n,m in before.items():assert np.allclose(np.array(matrices(rig,[n])[n]),np.array(m),atol=4e-6),n
    for name,d in protected.items():assert geometry(bpy.data.objects[name])==d,name
    for name,d in materials.items():assert old.r14.r6.material_signature(bpy.data.materials[name])==d,name
    for name,d in persistent.items():assert persistent_material(bpy.data.materials[name])==d,name
    path=OUT/'_work/Border_Rider_Arm_Controls_R44.blend';path.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    report={'source_scene':str(source.REFERENCE),'source_sha256':base.sha(source.REFERENCE),
            'candidate_scene':str(path),'candidate_sha256':base.sha(path),'setup':setup,'checks':checks,
            'api_rejections':api_rejections,'neutral_evaluated_mesh_error_m':identity_error,
            'right_fist_baseline':{'ids':fist_ids,'hand_local_coordinates':fist_before.tolist()},
            'calibration':{k:list(v) if isinstance(v,Vector) else v for k,v in c.items()},
            'recipe_sha256':{str(p.relative_to(base.REPO)):base.sha(p) for p in (Path(__file__),Path(control.__file__),Path(audit.__file__),Path(old.__file__))},
            'protected_meshes':protected,'material_signatures':materials,'persistent_material_signatures':persistent,'author_review':'pending','installed':False,
            'visible_outfit_binding':outfit_binding,
            'scope':'Right arm native constraint foundation only. No attack clip. Left arm/legs and whole-body motion limits are not covered.'}
    (OUT/'rig_checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('## R44 saved controls',path,'checks',len(checks),'API rejections',len(api_rejections),flush=True)
    if '--no-render' in sys.argv:return
    base.rs.setup_render(base.CFG,12);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2;cam=base.hc.gk.ensure_camera('R44_arm_controls')
    for i in range(1,25,2):
        scene.frame_set(i)
        for view,d in [('side',(1,0,-.06)),('front',(0,1,-.08)),('threequarter',(1,1,-.12))]:
            base.hc.gk.aim_camera(cam,Vector((-.15,-.28,1.76)),Vector(d),1.65)
            dest=OUT/'frames'/view/f'{i:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(640,640))
    scene.frame_set(1)
    print('## R44 review renders complete',flush=True)

if __name__=='__main__':main()
