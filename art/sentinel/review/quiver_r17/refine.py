import importlib.util,json,sys,hashlib,math
from pathlib import Path
import bpy,bmesh
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent
ART=HERE.parents[2]
spec=importlib.util.spec_from_file_location('sentinel_r16_review',ART/'sentinel/review/shot_r16/review.py')
shot=importlib.util.module_from_spec(spec);spec.loader.exec_module(shot)
OUT=HERE/'out';OUT.mkdir(exist_ok=True)
SOURCE=shot.SOURCE
CANDIDATE=HERE/'Sentinel_Oval_Quiver_R17.blend'
P=json.loads((HERE/'contract.json').read_text())['initial_controls']
CASE_MAT='Sentinel_Quiver_Leather_R17'
LIP_MAT='Sentinel_Quiver_Rolled_Lip_R17'

def leather(name,rgb):
    mat=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF')
    linear=tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb)
    bs.inputs['Base Color'].default_value=(*linear,1);bs.inputs['Roughness'].default_value=.78
    bs.inputs['Metallic'].default_value=0;mat.diffuse_color=(*linear,1)
    return mat

def case_geometry():
    # Major axis follows the hip front/back (+Y); minor axis is outboard (+X).
    rx=P['case_minor_diameter_m']/2;ry=P['case_major_diameter_m']/2
    top=P['mouth_z_local_m'];bottom=top-P['case_length_m'];wall=P['wall_thickness_m'];n=48
    rings=[(bottom,rx*.86,ry*.86),(top-.018,rx,ry),
           (top-.006,rx+.0015,ry+.0015),(top+.002,rx+.001,ry+.001),
           (top+.002,rx-wall,ry-wall),(top-.018,rx-wall,ry-wall),
           (bottom+wall,rx*.86-wall,ry*.86-wall)]
    verts=[(a*math.cos(i*2*math.pi/n),b*math.sin(i*2*math.pi/n),z) for z,a,b in rings for i in range(n)]
    faces=[];mats=[]
    for k in range(len(rings)-1):
        for i in range(n):
            j=(i+1)%n;faces.append((k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i));mats.append(1 if 1<=k<=4 else 0)
    outer_center=len(verts);verts.append((0,0,bottom))
    inner_center=len(verts);verts.append((0,0,bottom+wall))
    for i in range(n):
        j=(i+1)%n
        faces.append((outer_center,j,i));mats.append(0)
        faces.append((inner_center,6*n+i,6*n+j));mats.append(0)
    return verts,faces,mats

def oval_mesh(obj,arrows=True):
    src=obj.data
    materials=list(src.materials)
    for mat in (leather(CASE_MAT,(.42,.28,.15)),leather(LIP_MAT,(.28,.18,.10))):
        if mat not in materials:materials.append(mat)
    case_i=next(i for i,m in enumerate(materials) if m.name==CASE_MAT)
    lip_i=next(i for i,m in enumerate(materials) if m.name==LIP_MAT)
    verts,faces,regions=case_geometry()
    mats=[case_i if i==0 else lip_i for i in regions];smooth=[True]*len(faces)
    protected_arrows={}
    if arrows:
        arrow_mats={i for i,m in enumerate(src.materials) if m and m.name.startswith('recurve_bow_')}
        arrow_ids=sorted({v for p in src.polygons if p.material_index in arrow_mats for v in p.vertices})
        assert arrow_ids and len(arrow_ids)%3==0
        model_n=len(shot.bs.sg.rb.mesh('quiver_arrow').vertices)
        assert len(arrow_ids)==3*model_n and arrow_ids==list(range(min(arrow_ids),max(arrow_ids)+1))
        remap={};packed=bool(src.get('sentinel_r17_arrows_packed'))
        for k,column in enumerate(shot.bs.sg.QUIVER_ARROWS):
            old=Vector((*column[0],0));new=Vector((old.x*(P['case_minor_diameter_m']/2)/.09,old.y*(P['case_major_diameter_m']/2)/.09,0))
            delta=Vector() if packed else new-old
            ids=arrow_ids[k*model_n:(k+1)*model_n]
            for vi in ids:remap[vi]=len(verts);verts.append(tuple(src.vertices[vi].co+delta))
            # Pairwise offsets retain every vertex vector exactly, independent
            # of disconnected fletching parts; nearest-column assignment is avoided.
            centre=src.vertices[ids[0]].co
            protected_arrows[str(k)]={'vertices':len(ids),'translation_local_m':list(delta),
                                     'shape_sha256':shot.current.h.render.digest([list(src.vertices[v].co-centre) for v in ids])}
        for p in src.polygons:
            if p.material_index in arrow_mats:
                faces.append(tuple(remap[v] for v in p.vertices));mats.append(p.material_index);smooth.append(p.use_smooth)
    mesh=bpy.data.meshes.new('Sentinel_Oval_Quiver_R17_Mesh');mesh.from_pydata(verts,[],faces);mesh.update()
    for mat in materials:mesh.materials.append(mat)
    body_faces=len(case_geometry()[1])
    for i,p in enumerate(mesh.polygons):p.material_index=mats[i];p.use_smooth=smooth[i]
    # New case UVs are explicit and independent of borrowed arrow UVs.
    uv=mesh.uv_layers.new(name='Quiver_Case_UV_R17')
    for p in mesh.polygons[:body_faces]:
        for li,vi in zip(p.loop_indices,p.vertices):
            v=mesh.vertices[vi].co;uv.data[li].uv=(math.atan2(v.y/(P['case_major_diameter_m']/2),v.x/(P['case_minor_diameter_m']/2))/(2*math.pi)+.5,(v.z-(P['mouth_z_local_m']-P['case_length_m']))/P['case_length_m'])
    if arrows:
        for old_layer in src.uv_layers:
            layer=mesh.uv_layers.get(old_layer.name) or mesh.uv_layers.new(name=old_layer.name)
            src_faces=[p for p in src.polygons if p.material_index in arrow_mats]
            for old,new in zip(src_faces,mesh.polygons[body_faces:]):
                for ol,nl in zip(old.loop_indices,new.loop_indices):layer.data[nl].uv=old_layer.data[ol].uv
        model_uv=shot.bs.sg.rb.mesh('quiver_arrow').uv_layers.active
        if model_uv and model_uv.name in mesh.uv_layers:
            mesh.uv_layers.active=mesh.uv_layers[model_uv.name]
            for layer in mesh.uv_layers:layer.active_render=layer.name==model_uv.name
    tag=mesh.attributes.new('r17_case','BOOLEAN','FACE')
    for i,value in enumerate(tag.data):value.value=i<body_faces
    mesh['sentinel_r17_profile']=json.dumps(P,sort_keys=True)
    mesh['sentinel_r17_arrows_packed']=arrows
    if arrows:mesh['gear_model']=shot.bs.sg.rb.KEY
    return mesh,protected_arrows

def build():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    before=shot.snapshot();(HERE/'baseline_state.json').write_text(json.dumps(before,indent=2))
    q=bpy.data.objects['Sentinel_Hip_Quiver'];q.data,_=oval_mesh(q,arrows=False)
    import hip_quiver
    hip_quiver.PLACE.update(json.loads((ART/'sentinel/source_idle_r6/fit.json').read_text()))
    hip_quiver.PLACE.update(mouth=P['mouth_rest_m'],forward_deg=P['forward_deg'],in_deg=P['in_deg'])
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];action=rig.animation_data.action
    poses={p.name:p.matrix_basis.copy() for p in rig.pose.bones}
    rig.animation_data.action=None
    for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update();q.matrix_world=rig.matrix_world@hip_quiver.case_frame()
    rig.animation_data.action=action
    for name,m in poses.items():rig.pose.bones[name].matrix_basis=m
    bpy.context.view_layer.update()
    bpy.context.scene['sentinel_quiver_r17_controls']=json.dumps(P,sort_keys=True)
    bpy.context.scene['sentinel_quiver_r17_strap']=json.dumps({'width':.025,'thick':.003,'colour':[.42,.28,.15],'weights':'torso/pelvis; complete ring averaging; hip tails pelvis-only'})
    after=shot.snapshot()
    assert before['actions']==after['actions'] and before['rest_bones']==after['rest_bones']
    assert all(before['meshes'][n]==after['meshes'][n] for n in before['meshes'] if n!='Sentinel_Hip_Quiver')
    (HERE/'candidate_state.json').write_text(json.dumps(after,indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE))
    (HERE/'candidate.json').write_text(json.dumps({'source_sha256':shot.sha(SOURCE),'candidate_sha256':shot.sha(CANDIDATE),'controls':P,'changed_meshes':['Sentinel_Hip_Quiver'],'saved_actions_changed':[]},indent=2))
    print('## Saved clean case candidate, no borrowed arrow meshes',flush=True)

def setup(after=True):
    if not after:return shot.setup()
    sys.path.insert(0,str(ART/'sentinel/gear'))
    import hip_quiver
    hip_quiver.CASE.update(radius=P['case_minor_diameter_m']/2,length=P['case_length_m'])
    hip_quiver.STRAP.update(width=.025,thick=.003,colour=(.42,.28,.15))
    hip_quiver.slim_mesh=lambda obj:oval_mesh(obj)[0]
    install=hip_quiver.install
    def fitted_install():
        hip_quiver.PLACE.update(mouth=P['mouth_rest_m'],forward_deg=P['forward_deg'],in_deg=P['in_deg'])
        return install()
    hip_quiver.install=fitted_install
    old=shot.current.candidate
    try:
        shot.current.candidate=lambda key:CANDIDATE
        sen=shot.setup()
    finally:shot.current.candidate=old
    # B3 calls dress a second time and restores the raw quiver arrows/case.
    # Rebuild once from that fresh mesh; preserve rigid arrow shape and placement.
    sen.quiver.data,arrow_proof=oval_mesh(sen.quiver)
    refine_strap(bpy.data.objects['Hip_Quiver_Strap'])
    (HERE/'arrow_preservation.json').write_text(json.dumps(arrow_proof,indent=2))
    return sen

def frames_for(sen,after=True):
    frames=shot.load_frames(sen)
    if not after:return frames
    prm=json.loads((ART/'sentinel/review/shot_r16/frames.json').read_text())['grip']
    changes=[]
    for f in frames:
        if (f['block'],f['phase']) not in {('draw',1),('draw',2),('release',8)}:continue
        pose=f['pose'];old=pose.m['hand_r']
        # Start this IK chain from its body-relative rest, as B3 does. Aiming
        # an already-solved lower arm retains its old axial roll and corrupts
        # the new wrist solution. Keep all other original local channels.
        basis=pose.basis();rest=sen.body_pose(f['spec'],0)[0].basis()
        for name in ('upperarm_r','lowerarm_r','hand_r'):basis[name]=rest[name]
        base=shot.bs.br.Pose(sen.rig).fk(basis)
        point,z=sen.right_point(pose,f['spec'],0,f['bow'],prm)
        if (f['block'],f['phase'])==('draw',2):
            # Align the grip with the actual withdrawn arrow, not with the
            # quiver's upright axis after the arrow has swung forward.
            qz=sen.quiver_frame(pose).to_3x3().col[2].normalized()
            z=(qz*.6-sen.chest_front(pose)*.55-shot.bs.TARGET*.35).normalized()
        axes=[z]
        if f['block']=='release':
            # Recovery holds no arrow. Let the empty hand relax while keeping
            # its return point and the original finger-local shape.
            front=sen.chest_front(pose)
            axes.extend([shot.bs.UP,-shot.bs.UP,front,-front,shot.bs.TARGET,-shot.bs.TARGET,
                         (shot.bs.UP*.6+front*.8).normalized(),(shot.bs.UP*.6-front*.8).normalized()])
        old_fist=(old@sen.sock_r).translation
        choices=[]
        for axis in axes:
            for roll in shot.bs.ROLLS:
                hand=shot.bs.frame_z(point,axis,roll,shot.bs.TARGET)@sen.sock_r.inverted()
                for swivel in shot.bs.SWIVELS:
                    candidate=base.clone();rep=sen.arm(candidate,'r',hand,swivel)
                    distance=(candidate.head('lowerarm_r')-pose.head('lowerarm_r')).length
                    angle=math.degrees(old.to_quaternion().rotation_difference(hand.to_quaternion()).angle)
                    angle=min(angle,360-angle)
                    score=rep['wrist_deg']+200*distance+.08*angle+100*max(0,rep['wrist_deg']-13)+1000*(rep['short_mm']>.1)
                    choices.append((score,swivel,roll,axis,candidate,rep))
        score,swivel,roll,axis,pose,rep=min(choices,key=lambda c:c[0])
        f['pose']=pose;f.update(sen.props(pose,f['spec'],f['bow'],point,prm,0))
        changes.append({'block':f['block'],'phase':f['phase'],'swivel':swivel,'roll':roll,'shaft_axis':list(axis),'report':rep,
                        'target_shift_m':list(point-old_fist),'grip_error_mm':((pose.m['hand_r']@sen.sock_r).translation-point).length*1000})
    (HERE/'retrieval_fit.json').write_text(json.dumps(changes,indent=2))
    return frames

def refine_strap(obj):
    # The old nearest-coat transfer puts parts of the lower strap on leg/arm
    # groups. Keep each rectangular cross-section together and the hip tails
    # on the pelvis so it cannot fold into a zigzag with the shooting stance.
    assert len(obj.data.vertices)%4==0
    names={g.index:g.name for g in obj.vertex_groups}
    groups={g.name:g for g in obj.vertex_groups}
    allowed={'pelvis','spine_01','spine_02','spine_03'}
    for start in range(0,len(obj.data.vertices),4):
        ids=list(range(start,start+4));z=sum(obj.data.vertices[i].co.z for i in ids)/4
        weights={}
        for i in ids:
            for g in obj.data.vertices[i].groups:
                name=names[g.group]
                if name in allowed:weights[name]=weights.get(name,0)+g.weight/4
        if z<1.10:weights={'pelvis':1.0}
        elif not weights:
            t=max(0,min(1,(z-1.10)/.20));weights={'pelvis':1-t,'spine_03':t}
        total=sum(weights.values());weights={n:w/total for n,w in weights.items() if w>1e-5}
        for g in obj.vertex_groups:g.remove(ids)
        for name,w in weights.items():
            if name not in groups:groups[name]=obj.vertex_groups.new(name=name)
            groups[name].add(ids,w,'REPLACE')
    obj['r17_refinement']='25mm matching leather; complete cross-section weights, hip tails pelvis-only; torso groups only'

def render_close(sen,f,label,top=False):
    sen.show(f);sen.tt.rotation_euler.z=math.radians(45);bpy.context.view_layer.update()
    q=sen.quiver;cam=bpy.data.objects['Sentinel_Body_Review_Camera']
    target=q.matrix_world@Vector((0,0,P['mouth_z_local_m'] if top else .01))
    # Identical local camera relationship for before and after.
    offset=q.matrix_world.to_3x3()@Vector((0,-2,2.5 if top else 1.1))
    cam.location=target+offset;cam.rotation_euler=(-offset).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=.36 if top else .72
    scene=bpy.context.scene;scene.camera=cam;scene.render.resolution_x=400;scene.render.resolution_y=440
    scene.render.filepath=str(OUT/f'{label}.png');bpy.ops.render.render(write_still=True)

def stills(after):
    sen=setup(after);frames=frames_for(sen,after);f=frames[0]
    shot.OUT=OUT;tag='after' if after else 'before'
    for label,a in [('front',0),('threequarter',45),('side',90),('back',180)]:shot.render(sen,f,f'{tag}_{label}',a)
    render_close(sen,f,f'{tag}_case_close');render_close(sen,f,f'{tag}_mouth_close',top=True)
    render_close(sen,frames[1],f'{tag}_mouth_open',top=True)
    if after:
        for block,p in [('draw',2),('draw',4),('draw',8),('release',6),('release',8)]:
            f=next(f for f in frames if (f['block'],f['phase'])==(block,p));shot.render(sen,f,'after_key',45)
        shot.render(sen,frames[0],'after_game',45,native=True)

def probe_fit():
    sen=setup(True)
    import hip_quiver
    rows=[]
    for mouth_x,forward,inward in [(-.32,25,-10),(-.32,35,-15),(-.32,35,-25),(-.30,25,-20)]:
        for bone in sen.rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update()
        hip_quiver.PLACE.update(mouth=(mouth_x,.16,1.02),forward_deg=forward,in_deg=inward)
        sen.quiver.matrix_world=sen.rig.matrix_world@hip_quiver.case_frame()
        bpy.context.view_layer.update();sen.quiver_rest=sen.H.inverted()@sen.quiver.matrix_world
        frames=frames_for(sen,True)
        fits=json.loads((HERE/'retrieval_fit.json').read_text())
        rows.append({'mouth_x':mouth_x,'forward_deg':forward,'in_deg':inward,'fits':fits})
        print('## mount probe',forward,inward,[(f['phase'],round(f['report']['wrist_deg'],1)) for f in fits],flush=True)
    (HERE/'mount_probe.json').write_text(json.dumps(rows,indent=2))

def case_tree(obj,world=False):
    from mathutils.bvhtree import BVHTree
    mesh=obj.data;mesh.calc_loop_triangles()
    selected=[t for t in mesh.loop_triangles if mesh.attributes.get('r17_case') and mesh.attributes['r17_case'].data[t.polygon_index].value]
    assert selected
    coords=[obj.matrix_world@v.co if world else v.co for v in mesh.vertices]
    return BVHTree.FromPolygons(coords,[tuple(t.vertices) for t in selected],all_triangles=True)

def audit():
    from mathutils.bvhtree import BVHTree
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    baseline=shot.snapshot();assert baseline==json.loads((HERE/'baseline_state.json').read_text())
    old_q=bpy.data.objects['Sentinel_Hip_Quiver'];old_q.data.calc_loop_triangles()
    old_tree=BVHTree.FromPolygons([v.co for v in old_q.data.vertices],[tuple(t.vertices) for t in old_q.data.loop_triangles],all_triangles=True)
    old_hit=old_tree.ray_cast(Vector((0,0,.4)),Vector((0,0,-1)),1)
    bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE))
    state=shot.snapshot();assert state==json.loads((HERE/'candidate_state.json').read_text())
    assert state['actions']==baseline['actions'] and state['rest_bones']==baseline['rest_bones']
    assert all(state['meshes'][n]==baseline['meshes'][n] for n in baseline['meshes'] if n!='Sentinel_Hip_Quiver')
    q=bpy.data.objects['Sentinel_Hip_Quiver'];tree=case_tree(q)
    hit=tree.ray_cast(Vector((0,0,.4)),Vector((0,0,-1)),1)
    bottom=P['mouth_z_local_m']-P['case_length_m']+P['wall_thickness_m']
    assert hit[0] and abs(hit[0].z-bottom)<1e-5
    bm=bmesh.new();bm.from_mesh(q.data)
    assert all(len(e.link_faces)==2 for e in bm.edges)
    manifold={'vertices':len(bm.verts),'faces':len(bm.faces),'boundary_edges':sum(len(e.link_faces)==1 for e in bm.edges)};bm.free()
    report={'clean_source_preserved':True,'candidate_sha256':shot.sha(CANDIDATE),'case_manifold':manifold,
            'old_center_ray_hit_z':old_hit[0].z,'new_center_ray_hit_z':hit[0].z,
            'opening_inner_diameters_m':[P['case_minor_diameter_m']-2*P['wall_thickness_m'],P['case_major_diameter_m']-2*P['wall_thickness_m']],
            'phases':[],'author_review':'pending','other_actions':'standing/walk/run/up/down shooting not audited in R17',
            'known_shot_issue':'Inherited R16 string/armor contact unresolved; full drawing/release body poses are unchanged.'}
    sen=setup(True);frames=frames_for(sen,True);original=shot.load_frames(sen)
    # Verify actual dressed arrows independently against the human prepared
    # mesh and each rigid placement, rather than only trusting the edit recipe.
    mesh=sen.quiver.data;model=shot.bs.sg.rb.mesh('quiver_arrow')
    arrow_mats={i for i,m in enumerate(mesh.materials) if m and m.name.startswith('recurve_bow_')}
    ids=sorted({v for p in mesh.polygons if p.material_index in arrow_mats for v in p.vertices})
    assert len(ids)==3*len(model.vertices)
    end=Vector((0,0,shot.bs.sg.rb.data()['arrow']['nock_end_z']))
    errors=[]
    for k,((x,y),(tx,ty),roll) in enumerate(shot.bs.sg.QUIVER_ARROWS):
        x*=P['case_minor_diameter_m']/2/.09;y*=P['case_major_diameter_m']/2/.09
        M=Matrix.Translation((x,y,shot.bs.sg.QUIVER_END_Z))@Matrix.Rotation(math.radians(tx),4,'X')@Matrix.Rotation(math.radians(ty),4,'Y')@Matrix.Rotation(math.pi,4,'X')@Matrix.Rotation(math.radians(roll),4,'Z')@Matrix.Translation(-end)
        errors.extend((mesh.vertices[vi].co-M@v.co).length for vi,v in zip(ids[k*len(model.vertices):(k+1)*len(model.vertices)],model.vertices))
    report['stored_arrow_max_error_mm']=max(errors)*1000;assert max(errors)<1e-6
    model_uv=model.uv_layers.active
    if model_uv:
        assert mesh.uv_layers.active.name==model_uv.name
        expected=[tuple(d.uv) for p in model.polygons for d in [model_uv.data[li] for li in p.loop_indices]]*3
        actual=[tuple(mesh.uv_layers[model_uv.name].data[li].uv) for p in mesh.polygons if p.material_index in arrow_mats for li in p.loop_indices]
        assert actual==expected
    report['stored_arrow_uv_preserved']=True
    mesh.calc_loop_triangles();arrow_tree=BVHTree.FromPolygons([v.co for v in mesh.vertices],[tuple(t.vertices) for t in mesh.loop_triangles if mesh.polygons[t.polygon_index].material_index in arrow_mats],all_triangles=True)
    report['stored_arrow_case_triangle_pairs']=len(case_tree(sen.quiver).overlap(arrow_tree))
    affected={('draw',1),('draw',2),('release',8)};allowed={'upperarm_r','lowerarm_r','hand_r'}
    report['protected_pose_max_error']=0
    for f,old in zip(frames,original):
        current_basis=f['pose'].basis();old_basis=old['pose'].basis()
        for n,m in current_basis.items():
            if (f['block'],f['phase']) in affected and n in allowed:continue
            error=max(abs(m[i][j]-old_basis[n][i][j]) for i in range(4) for j in range(4))
            report['protected_pose_max_error']=max(report['protected_pose_max_error'],error)
        sen.show(f);case=case_tree(sen.quiver,world=True)
        counts={};body_trees={}
        for o in sen.body+sen.review_shield:
            co,tr=shot.bs.hc.ac.world_mesh(o);assert len(co) and len(tr)
            body_trees[o.name]=BVHTree.FromPolygons(co,tr,all_triangles=True)
            counts[o.name]=len(case.overlap(body_trees[o.name]))
        strap=bpy.data.objects['Hip_Quiver_Strap']
        sc,st=shot.bs.hc.ac.world_mesh(strap);strap_tree=BVHTree.FromPolygons(sc,st,all_triangles=True)
        row={'block':f['block'],'phase':f['phase'],'case_contacts':{n:v for n,v in counts.items() if v},
             'strap_body_triangle_pairs':sum(len(strap_tree.overlap(t)) for n,t in body_trees.items() if n!=strap.name),
             'held_arrow_visible':not sen.arrow.hide_render}
        report['phases'].append(row)
    assert report['protected_pose_max_error']<1e-5
    report['retrieval_fit']=json.loads((HERE/'retrieval_fit.json').read_text())
    report['inputs_sha256']={**shot.inputs(),str(CANDIDATE.relative_to(ART.parent)).replace('\\','/'):shot.sha(CANDIDATE),
                            str((ART/'sentinel/review/shot_r16/frames.json').relative_to(ART.parent)).replace('\\','/'):shot.sha(ART/'sentinel/review/shot_r16/frames.json')}
    (HERE/'audit.json').write_text(json.dumps(report,indent=2))
    print('## R17 audit',report['stored_arrow_case_triangle_pairs'],'stored arrow/case pairs; protected pose error',report['protected_pose_max_error'],flush=True)

def mouth(after):
    sen=setup(after);frames=frames_for(sen,after)
    render_close(sen,frames[1],('after' if after else 'before')+'_mouth_open',top=True)

def clips():
    sen=setup(True);frames=frames_for(sen,True);shot.OUT=OUT
    for f in frames:
        shot.render(sen,f,'close',45)
        shot.render(sen,f,'game',45,native=True)

def inspect():
    sen=shot.setup()
    frames=shot.load_frames(sen);sen.show(frames[0])
    names=[o.name for o in bpy.data.objects if o.type=='MESH' and (o.name in ('Sentinel_Hip_Quiver','Hip_Quiver_Strap','Shared_Humanoid_Rectangular_Buckle') or 'Belt' in o.name or 'belt' in o.name)]
    data={}
    for name in names:
        o=bpy.data.objects[name]
        data[name]={'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'dimensions_m':list(o.dimensions),
                    'parent':o.parent.name if o.parent else None,'parent_bone':o.parent_bone,
                    'matrix_world':shot.plain(o.matrix_world),'matrix_basis':shot.plain(o.matrix_basis),
                    'materials':[m.name if m else None for m in o.data.materials],
                    'material_regions':{str(i):{'faces':sum(p.material_index==i for p in o.data.polygons),
                                               'vertices':len({v for p in o.data.polygons if p.material_index==i for v in p.vertices})}
                                        for i,m in enumerate(o.data.materials)}}
    q=sen.quiver
    arrow_ids=sorted({v for p in q.data.polygons if p.material_index>=3 for v in p.vertices})
    data['quiver_arrow_vertex_ids']={'count':len(arrow_ids),'contiguous':arrow_ids==list(range(min(arrow_ids),max(arrow_ids)+1)),
                                   'model_vertices':len(shot.bs.sg.rb.mesh('quiver_arrow').vertices)}
    for n in ('Byzantine_Quilted_Cuirass','Male_Peasant_Body'):
        o=bpy.data.objects[n]
        data[n]={'vertices':len(o.data.vertices),'materials':[m.name if m else None for m in o.data.materials]}
    (HERE/'selection.json').write_text(json.dumps(data,indent=2))
    print('## Relevant parts',json.dumps(data),flush=True)
    shot.OUT=OUT
    for label,angle in [('before_front',0),('before_threequarter',45),('before_side',90),('before_back',180)]:
        shot.render(sen,frames[0],label,angle)
    current=shot.current.h.render
    proof=current.diagnostic(names)
    (HERE/'selection_nonempty.json').write_text(json.dumps(proof,indent=2))
    shot.render(sen,frames[0],'selection',45)

if __name__=='__main__':
    mode=sys.argv[sys.argv.index('--')+1]
    {'inspect':inspect,'build':build,'before':lambda:stills(False),'after':lambda:stills(True),'probe_fit':probe_fit,'audit':audit,'clips':clips,'mouth_before':lambda:mouth(False),'mouth_after':lambda:mouth(True)}[mode]()
