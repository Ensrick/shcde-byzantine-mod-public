"""Review-only chest-clasped mantle; native Blender cloth over preserved idle samples.

The live source is never saved. World-space evaluated review copies retain its
UV/material assignments. Only neckline pins follow the animated chest; shoulders
are free cloth supported by actual colliders, not sewn broad shoulder rows.
"""
import sys,json,math,os
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shoot_shield_r57 as shot
base=shot.base
OUT=Path(os.environ.get('BR_MANTLE_REVIEW_DIR',str(base.ART/'border_rider/review/mantle_r58')))
WARM=60;FPS=20

def world_copy(obj):
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get())
    mesh.transform(ev.matrix_world)
    out=bpy.data.objects.new(obj.name+' | R58 preserved display',mesh)
    bpy.context.scene.collection.objects.link(out)
    out['source_object']=obj.name
    return out

def shape_samples(obj,states,clock):
    for i,co in enumerate(states):
        key=obj.shape_key_add(name='Basis' if i==0 else f'Preserved source phase {i+1:02d}')
        key.data.foreach_set('co',np.asarray(co,dtype=np.float32).ravel())
        key.interpolation='KEY_LINEAR'
    obj.data.shape_keys.use_relative=False
    d=obj.data.shape_keys.driver_add('eval_time').driver
    v=d.variables.new();v.name='sample';v.type='SINGLE_PROP';v.targets[0].id=clock;v.targets[0].data_path='["sample"]'
    d.expression='sample*10'

def fabric():
    mat=bpy.data.materials.new('BR R58 subdued team-colour woven mantle');mat.use_nodes=True
    mat['team_colour']=True;mat['team_colour_region']='mantle';mat['team_colour_tint_node']='BR_R58_Team_Tint'
    nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.86
    bs.inputs['Sheen Weight'].default_value=.12
    rgb=nt.nodes.new('ShaderNodeRGB');rgb.name='BR_R58_Team_Tint';rgb.outputs[0].default_value=(*base.cs.RED[:3],1)
    tex=nt.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=135;tex.inputs['Detail'].default_value=2
    ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.10,.10,.10,1);ramp.color_ramp.elements[1].color=(.22,.22,.22,1)
    nt.links.new(tex.outputs['Fac'],ramp.inputs[0])
    dye=nt.nodes.new('ShaderNodeMixRGB');dye.blend_type='MULTIPLY';dye.inputs[0].default_value=1
    nt.links.new(rgb.outputs[0],dye.inputs[1]);nt.links.new(ramp.outputs[0],dye.inputs[2]);nt.links.new(dye.outputs[0],bs.inputs['Base Color'])
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.18;bump.inputs['Distance'].default_value=.0006
    nt.links.new(tex.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],bs.inputs['Normal'])
    return mat

def mantle(pose,rig):
    # Character forward is -Y, verified from face/horse in the R57 source proof.
    shoulders=[rig.matrix_world@pose.head('upperarm_'+s) for s in ('l','r')]
    center=sum(shoulders,Vector())/2
    neck=rig.matrix_world@pose.head('neck_01')
    print('## R58 anatomical landmarks',list(center),list(neck),[list(p) for p in shoulders],flush=True)
    # Continuous shoulder mantle: front opening, small neckline, short back hem.
    # Rest lengths come from this already-draped pattern, not a raised flat disk.
    rings=15;steps=49;points=[];faces=[]
    ztop=neck.z-.015
    for j in range(rings):
        t=j/(rings-1)
        for i in range(steps):
            angle=math.radians(22+(360-44)*i/(steps-1))
            side=abs(math.sin(angle));back=(1-math.cos(angle))/2
            shoulder=min(t/.42,1)
            xrad=.083+(.285-.083)*shoulder
            yrad=.068+(.20-.068)*shoulder
            if t>.42:
                xrad-=.025*(t-.42)/.58
                yrad+=.045*(t-.42)/.58
            drop=.080*min(t/.42,1)+max(0,(t-.42)/.58)*(.21+.17*back)
            x=center.x+xrad*math.sin(angle)
            y=center.y-yrad*math.cos(angle)
            z=ztop-drop
            # Chest opening converges to the sewn clasp instead of floating off it.
            if j==0:
                z-=.045*(1-back)
            points.append((x,y,z))
    for j in range(rings-1):
        for i in range(steps-1):
            a=j*steps+i;faces.append((a,a+1,a+1+steps,a+steps))
    mesh=bpy.data.meshes.new('Border Rider short shoulder mantle pattern')
    mesh.from_pydata(points,[],faces);mesh.update()
    obj=bpy.data.objects.new('BR_R58_Mantle | native cloth',mesh);bpy.context.scene.collection.objects.link(obj)
    mesh.materials.append(fabric())
    for p in mesh.polygons:p.use_smooth=True
    uv=mesh.uv_layers.new(name='Mantle woven pattern')
    for poly in mesh.polygons:
        for loop in poly.loop_indices:
            j,i=divmod(mesh.loops[loop].vertex_index,steps);uv.data[loop].uv=(i/(steps-1),j/(rings-1))
    pins=obj.vertex_groups.new(name='Sewn neckline and chest clasp ONLY');pins.add(list(range(steps)),1.,'REPLACE')
    # Front tips meet a small clasp lying against the upper chest below the neck.
    clasp_point=Vector((center.x,center.y-.10,ztop-.058))
    bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=20,v_segments=10,radius=1)
    for v in bm.verts:v.co=clasp_point+Vector((v.co.x*.031,v.co.y*.009,v.co.z*.020))
    mat=bpy.data.materials.new('BR_R58_Clasp_Brass');mat.use_nodes=True
    shader=mat.node_tree.nodes.get('Principled BSDF');shader.inputs['Base Color'].default_value=(.38,.23,.065,1)
    shader.inputs['Metallic'].default_value=.85;shader.inputs['Roughness'].default_value=.30
    clasp=base.br.mesh_object('BR_R58_Upper_Chest_Clasp',bm,mat)
    # Short leather/cloth closure across the front gap, anchored to the chest.
    bm=bmesh.new();base.br.add_tube(bm,[Vector(points[0]),clasp_point,Vector(points[steps-1])],.006,8)
    closure=base.br.mesh_object('BR_R58_Mantle_Neckline_Closure',bm,obj.data.materials[0])
    obj['role']='short chest-clasped shoulder mantle';obj['pin_vertices']=steps
    return obj,clasp,closure,dict(center=list(center),neck=list(neck),shoulders=[list(p) for p in shoulders],vertices=len(points),faces=len(faces),pinned_vertices=steps,clasp=list(clasp_point))

def build():
    OUT.mkdir(parents=True,exist_ok=True);work=OUT/'_work';work.mkdir(exist_ok=True)
    s=shot.setup();stage=s['stage'];shot.apply(s,0)
    stage.kit['bow_string'].hide_render=False;s['string'].hide_render=True;s['arrow'].hide_render=True
    source=str(Path(bpy.data.filepath));source_sha=base.sha(Path(source))
    visible=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.hide_get()]
    assert stage.sc.horse_mesh in visible and s['shieldparts'][0] in visible
    originals={o.name:shot.prior.cloth.geometry_digest(o) for o in visible}
    copies={o.name:world_copy(o) for o in visible}
    samples={o.name:[] for o in visible};chests=[];fist_errors=[]
    for idx,f in enumerate(s['idle']):
        shot.prior.r23.apply(stage,f,True)
        shot.prior.reins.apply(s['gear'],stage,base,{**f,'pose':s['rest']['pose']})
        s['shield'].matrix_basis=stage.sc.rig.matrix_world@f['pose'].m['lowerarm_l']@s['mount']
        # Static original bow string is correct for the relaxed idle.
        stage.kit['bow_string'].hide_render=False;s['string'].hide_render=True;s['arrow'].hide_render=True
        bpy.context.view_layer.update()
        for o in visible:
            co,tr=base.hc.ac.world_mesh(o)
            assert len(co)==len(copies[o.name].data.vertices),(o.name,len(co),len(copies[o.name].data.vertices))
            samples[o.name].append(co)
        chests.append(stage.sc.rig.matrix_world@f['pose'].m['spine_03'])
        ids,co=shot.prior.source.source_hand_local(stage)
        assert ids==s['reference']['ids'];error=float(np.max(np.abs(co-np.array(s['reference']['hand_local_coordinates']))));assert error<3e-6
        fist_errors.append(error)
    # Remove display copies of the hidden drawn-string; reveal source brace string
    # copy if it was not visible in the initial snapshot.
    clock=bpy.data.objects.new('BR_R58_Source_Phase_Clock',None);bpy.context.scene.collection.objects.link(clock);clock['sample']=0.
    clock.keyframe_insert(data_path='["sample"]',frame=1);clock.keyframe_insert(data_path='["sample"]',frame=WARM+1)
    for k,phase in enumerate(base.bid.IDLE_TABLE+[1]):
        clock['sample']=float(phase-1);clock.keyframe_insert(data_path='["sample"]',frame=WARM+1+k*3)
    for fc in clock.animation_data.action.fcurves:
        for key in fc.keyframe_points:key.interpolation='LINEAR'
    for name,obj in copies.items():shape_samples(obj,samples[name],clock)
    for o in bpy.data.objects:
        if o.type=='MESH' and o not in copies.values():o.hide_render=True;o.hide_set(True)
    for o in (stage.sc.rig,stage.sc.hr if hasattr(stage.sc,'hr') else bpy.data.objects.get('AnimalArmature')):
        if o:o.hide_set(True)
    scene=bpy.context.scene;scene.render.fps=FPS;scene.frame_start=1;scene.frame_end=WARM+1+len(base.bid.IDLE_TABLE)*3
    scene.frame_set(1)
    cape,clasp,closure,landmarks=mantle(s['rest']['pose'],stage.sc.rig)
    for obj in (cape,clasp,closure):
        co=np.array([tuple(v.co) for v in obj.data.vertices]);states=[]
        for chest in chests:
            delta=chest@chests[0].inverted();states.append(np.array([delta@Vector(v) for v in co]))
        shape_samples(obj,states,clock)
    # Real colliders on evaluated review meshes. Hidden native inputs are not
    # relied on: they may have intentionally disabled physics modifiers.
    colliders=[]
    names=[n for n in copies if n in ('Male_Peasant_Arms','CC0_Head_Only') or n==stage.sc.horse_mesh.name or n==s['parts']['upper'].name or n in [o.name for o in s['shieldparts']] or 'Helmet' in n or 'quiver' in n.lower() or n==stage.kit['spear'].name]
    assert 'Male_Peasant_Arms' in names and s['parts']['upper'].name in names
    for name in names:
        obj=copies[name];mod=obj.modifiers.new('Actual animated cloth collision','COLLISION');mod.show_viewport=mod.show_render=True
        obj.collision.thickness_outer=.006;obj.collision.thickness_inner=.004;obj.collision.cloth_friction=.25
        colliders.append(dict(name=obj.name,source=name,vertices=len(obj.data.vertices),enabled=True))
    cloth=cape.modifiers.new('Native short mantle gravity cloth','CLOTH')
    cfg=cloth.settings;cfg.quality=12;cfg.mass=.22;cfg.air_damping=5
    cfg.tension_stiffness=25;cfg.compression_stiffness=25;cfg.shear_stiffness=12;cfg.bending_stiffness=.7
    cfg.vertex_group_mass=cape.vertex_groups[0].name;cfg.pin_stiffness=1
    cfg.effector_weights.all=1;cfg.effector_weights.gravity=1
    for name in ('wind','turbulence','force','vortex','magnetic','harmonic','charge','lennardjones','boid','smokeflow','texture'):
        if hasattr(cfg.effector_weights,name):setattr(cfg.effector_weights,name,0)
    cc=cloth.collision_settings;cc.use_collision=True;cc.distance_min=.008;cc.collision_quality=8;cc.friction=.25
    cc.use_self_collision=True;cc.self_distance_min=.006;cc.self_friction=2
    cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=scene.frame_end;cloth.point_cache.use_disk_cache=True;cloth.point_cache.name='BR_Mantle_R58_Idle'
    scene.gravity=(0,0,-9.81)
    bpy.context.preferences.filepaths.save_version=0
    dest=work/'Border_Rider_Chest_Clasp_Mantle_R58_IDLE_DRAFT.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    if '--historical-full-bake' not in sys.argv:
        record=dict(source=source,source_sha256=source_sha,candidate=str(dest),candidate_sha256=base.sha(dest),
                    colliders=colliders,landmarks=landmarks,source_fist_max_error_m=max(fist_errors),
                    original_idle_samples_retained=True,preserved_display_objects=list(copies),checks=[],
                    native_cloth=False,author_review='bootstrap only; not a review result',installed=False)
        (OUT/'bootstrap_receipt.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
        (OUT/'receipt.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
        print('## R58 preserved input built; simulation deliberately not started',flush=True)
        return
    bpy.context.view_layer.objects.active=cape
    with bpy.context.temp_override(object=cape,active_object=cape,point_cache=cloth.point_cache):bpy.ops.ptcache.bake(bake=True)
    assert cloth.point_cache.is_baked
    states=[];checks=[]
    for f in range(1,scene.frame_end+1):
        scene.frame_set(f);co,tr=base.hc.ac.world_mesh(cape)
        assert co.shape==(landmarks['vertices'],3) and np.isfinite(co).all()
        states.append(co)
        if f>=WARM+1:
            counts={name:base.bm.crossings([cape],base.bm.tree_of([copies[name]])) for name in names if name in (s['parts']['upper'].name,'Male_Peasant_Arms',s['shieldparts'][1].name,stage.sc.horse_mesh.name)}
            checks.append(dict(frame=f,triangle_pairs=counts,maximum_world_step_m=float(np.linalg.norm(co-states[-2],axis=1).max()) if len(states)>1 else 0))
    # Freeze exactly the native free-cloth samples for reproducible review. Native
    # simulation + disk cache remain in the saved file, hidden from the display.
    np.savez_compressed(work/'native_cloth_samples.npz',world=np.asarray(states,dtype=np.float32))
    display=world_copy(cape);display.name='BR_R58_Mantle | baked native cloth display'
    for f,co in enumerate(states):
        key=display.shape_key_add(name='Basis' if f==0 else f'Native cloth frame {f+1:03d}');key.data.foreach_set('co',co.astype(np.float32).ravel());key.interpolation='KEY_LINEAR'
    display.data.shape_keys.use_relative=False;display.data.shape_keys.driver_add('eval_time').driver.expression=f'min(max(frame-1,0),{len(states)-1})*10'
    smooth=display.modifiers.new('Smooth native cloth surface','SUBSURF');smooth.levels=smooth.render_levels=1
    solid=display.modifiers.new('Woven cloth thickness','SOLIDIFY');solid.thickness=.002;solid.offset=0
    cape.hide_render=True;cape.hide_set(True);cloth.show_viewport=cloth.show_render=False
    for row in colliders:
        for mod in bpy.data.objects[row['name']].modifiers:
            if mod.type=='COLLISION':mod.show_viewport=mod.show_render=False
    scene.frame_set(WARM+1);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    receipt=dict(source=source,source_sha256=source_sha,candidate=str(dest),candidate_sha256=base.sha(dest),
        render_frames=[WARM+1,scene.frame_end],fps=FPS,idle_table=base.bid.IDLE_TABLE,entry_ms=150,
        native_cloth=True,native_samples=str(work/'native_cloth_samples.npz'),colliders=colliders,landmarks=landmarks,
        source_fist_max_error_m=max(fist_errors),preserved_display_objects=list(copies),
        coverage='32 unchanged source idle samples with current shield; native cloth over 3s settle + 10.65s idle. Body and equipment contacts sampled each output frame. Other motions, directions of aim and death cloth not tested.',
        author_review='pending',installed=False,checks=checks)
    (OUT/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    assert base.sha(Path(source))==source_sha
    print('## R58 cloth saved',str(dest),'contacts',max(sum(r['triangle_pairs'].values()) for r in checks),flush=True)

def render():
    r=json.loads((OUT/'receipt.json').read_text());assert base.sha(Path(bpy.data.filepath))==r['candidate_sha256']
    base.rs.setup_render(base.CFG,12);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('BR_R58_Mantle_Review')
    views={'front':(0,1,-.12),'side':(-1,0,-.16),'back':(0,-1,-.14),'game':base.hc.GAME_DIR}
    bpy.context.scene.frame_set(r['render_frames'][1])
    for view,d in views.items():
        base.hc.gk.aim_camera(cam,Vector((0,-.12,1.80)),Vector(d),1.55)
        path=OUT/f'mantle_{view}.png';base.hc.gk.render_png(cam,path,(600,600))
        cape=bpy.data.objects['BR_R58_Mantle | baked native cloth display']
        clasp=bpy.data.objects['BR_R58_Upper_Chest_Clasp'];closure=bpy.data.objects['BR_R58_Mantle_Neckline_Closure']
        saved={obj:obj.hide_render for obj in (cape,clasp,closure)}
        spear=next((o for o in bpy.data.objects if o.get('source_object')=='BR_Spear'),None)
        spear_matrix=spear.matrix_world.copy() if spear else None
        for obj in (cape,clasp,closure):obj.hide_render=True
        if spear and r.get('slung_spear_display_offset_m'):spear.matrix_world=Matrix.Identity(4)
        base.hc.gk.render_png(cam,OUT/f'before_{view}.png',(600,600))
        for obj,hidden in saved.items():obj.hide_render=hidden
        if spear:spear.matrix_world=spear_matrix
    (OUT/'render_receipt.json').write_text(json.dumps(dict(candidate_sha256=r['candidate_sha256'],frame=r['render_frames'][1],
       images={f'{kind}_{view}.png':base.sha(OUT/f'{kind}_{view}.png') for view in views for kind in ('mantle','before')},
       render='Native Cycles with unit atlas lighting; no generated/repainted model pixels.'),indent=2),encoding='utf-8')
    print('## R58 mantle stills complete',flush=True)

def audit():
    r=json.loads((OUT/'receipt.json').read_text());assert base.sha(Path(bpy.data.filepath))==r['candidate_sha256']
    assert base.sha(Path(r['source']))==r['source_sha256']
    candidate=r['candidate']
    def protected():
        rows={}
        for obj in bpy.data.objects:
            if obj.type=='MESH' and obj.get('source_object') and not obj.get('source_object').startswith('BR_R58'):
                coordinates=np.array([[tuple(v.co) for v in k.data] for k in obj.data.shape_keys.key_blocks],dtype=np.float32) if obj.data.shape_keys else np.array([tuple(v.co) for v in obj.data.vertices],dtype=np.float32)
                rows[obj.name]=dict(geometry=shot.prior.cloth.geometry_digest(obj),keys=__import__('hashlib').sha256(coordinates.tobytes()).hexdigest(),
                                   material_indices=[p.material_index for p in obj.data.polygons],
                                   materials=[shot.prior.r14.r6.material_signature(m) if m.node_tree else dict(diffuse=list(m.diffuse_color),roughness=m.roughness,metallic=m.metallic) for m in obj.data.materials if m])
        assert rows and any('Male_Peasant_Arms' in n for n in rows)
        return rows
    actual=protected()
    baseline=OUT/'_work/Border_Rider_Chest_Clasp_Mantle_R58_IDLE_DRAFT.blend'
    bpy.ops.wm.open_mainfile(filepath=str(baseline));expected=protected()
    assert actual==expected, 'Changed protected body/horse/equipment sample geometry, UVs or material'
    bpy.ops.wm.open_mainfile(filepath=candidate)
    stored=np.load(r['native_samples'])['world']
    display=bpy.data.objects['BR_R58_Mantle | baked native cloth display']
    data=display.data.shape_keys.key_blocks
    assert len(data)==len(stored)
    maximum=max(float(np.abs(np.array([tuple(v.co) for v in k.data])-stored[i]).max()) for i,k in enumerate(data))
    assert maximum<1e-6
    cloth=next(m for m in bpy.data.objects['BR_R58_Mantle | native cloth'].modifiers if m.type=='CLOTH')
    assert cloth.point_cache.is_baked
    assert cloth.settings.effector_weights.wind==0 and cloth.settings.effector_weights.turbulence==0
    report=dict(saved_native_cloth_cache_baked=True,frozen_display_matches_native_samples_max_m=maximum,
                all_native_samples=len(stored),original_source_unchanged=True,protected_review_meshes_and_all_32_samples_preserved=len(actual),
                render_interval=r['render_frames'],wind=0,turbulence=0,
                sampled_contact_maxima={name:max(q['triangle_pairs'][name] for q in r['checks']) for name in r['checks'][0]['triangle_pairs']},
                author_review='pending',installed=False)
    (OUT/'saved_checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('## R58 saved audit',json.dumps(report),flush=True)

def clips():
    r=json.loads((OUT/'receipt.json').read_text());assert base.sha(Path(bpy.data.filepath))==r['candidate_sha256']
    base.rs.setup_render(base.CFG,10);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('BR_R58_Mantle_Review')
    frames=list(range(r['render_frames'][0],r['render_frames'][1]+1,6))
    if frames[-1]!=r['render_frames'][1]:frames.append(r['render_frames'][1])
    views={'game':base.hc.GAME_DIR,'back_quarter':(-1,-1,-.16)}
    for f in frames:
        bpy.context.scene.frame_set(f)
        for view,d in views.items():
            base.hc.gk.aim_camera(cam,Vector((0,0,1.48)),Vector(d),3.90)
            dest=OUT/'_work/frames'/view/f'{f:03d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(480,480))
        print('## R58 idle cloth preview frame',f,flush=True)
    (OUT/'clip_frames.json').write_text(json.dumps(dict(frames=frames,fps=FPS,views=list(views)),indent=2),encoding='utf-8')

def inspect():
    for obj in bpy.data.objects:
        if obj.type=='MESH':
            cols=[dict(name=m.name,viewport=m.show_viewport,render=m.show_render) for m in obj.modifiers if m.type in ('COLLISION','CLOTH')]
            if cols or not obj.hide_render:print('## R58 mesh',obj.name,len(obj.data.vertices),'render',not obj.hide_render,'physics',cols,'collision_use',obj.collision.use if obj.collision else None,flush=True)
            if any(m.type=='CLOTH' for m in obj.modifiers):
                cloth=next(m for m in obj.modifiers if m.type=='CLOTH');g=obj.vertex_groups[cloth.settings.vertex_group_mass]
                ids=[v.index for v in obj.data.vertices if any(q.group==g.index and q.weight>.9 for q in v.groups)]
                print('## R58 pin count',len(ids),'pressure',cloth.settings.use_pressure,'gravity',cloth.settings.effector_weights.gravity,'wind',cloth.settings.effector_weights.wind,'self collision',cloth.collision_settings.use_self_collision,flush=True)

def fit():
    """Small static fitting bake before spending time on the complete motion.

    Input is the saved, pre-bake R58 scene. Original idle samples remain in all
    protected display keys and the clock action is retained under a fake user.
    This fitting file deliberately does not certify moving/shooting cloth.
    """
    work=OUT/'_work';scene=bpy.context.scene
    clock=bpy.data.objects['BR_R58_Source_Phase_Clock'];clock.animation_data.action.use_fake_user=True
    clock.animation_data_clear();clock['sample']=0.;scene.frame_set(1)
    cape=bpy.data.objects['BR_R58_Mantle | native cloth'];cloth=next(m for m in cape.modifiers if m.type=='CLOTH')
    cloth.settings.quality=6;cloth.collision_settings.collision_quality=4
    scene.render.fps=20;scene.frame_end=51
    cloth.point_cache.frame_end=51;cloth.point_cache.name='BR_Mantle_R58_Stationary_Fit'
    colliders=[]
    for obj in bpy.data.objects:
        for m in obj.modifiers:
            if m.type=='COLLISION' and m.show_viewport:
                colliders.append(dict(name=obj.name,source=obj.get('source_object',obj.name),vertices=len(obj.data.vertices),enabled=True))
    assert len(colliders)>=7
    dest=work/'Border_Rider_Chest_Clasp_Mantle_R58_FIT_DRAFT.blend'
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    bpy.context.view_layer.objects.active=cape
    with bpy.context.temp_override(object=cape,active_object=cape,point_cache=cloth.point_cache):
        bpy.ops.ptcache.free_bake();bpy.ops.ptcache.bake(bake=True)
    assert cloth.point_cache.is_baked
    states=[];checks=[]
    for f in range(1,52):
        scene.frame_set(f);co,tr=base.hc.ac.world_mesh(cape);assert co.shape==(735,3) and np.isfinite(co).all();states.append(co)
        targets=[row for row in colliders if row['source'] in ('Male_Peasant_Arms','Warrior_Part_Upper','Kenchoo_Body_CC0_Gaits_PROOF') or 'VikingShieldWood' in row['source']]
        counts={row['source']:base.bm.crossings([cape],base.bm.tree_of([bpy.data.objects[row['name']]])) for row in targets}
        checks.append(dict(frame=f,triangle_pairs=counts,maximum_world_step_m=float(np.linalg.norm(co-states[-2],axis=1).max()) if len(states)>1 else 0))
    np.savez_compressed(work/'fit_native_cloth_samples.npz',world=np.asarray(states,dtype=np.float32))
    display=world_copy(cape);display.name='BR_R58_Mantle | baked native cloth display'
    for f,co in enumerate(states):
        key=display.shape_key_add(name='Basis' if f==0 else f'Native cloth frame {f+1:03d}');key.data.foreach_set('co',co.astype(np.float32).ravel());key.interpolation='KEY_LINEAR'
    display.data.shape_keys.use_relative=False;display.data.shape_keys.driver_add('eval_time').driver.expression='min(max(frame-1,0),50)*10'
    smooth=display.modifiers.new('Smooth native cloth surface','SUBSURF');smooth.levels=smooth.render_levels=1
    solid=display.modifiers.new('Woven cloth thickness','SOLIDIFY');solid.thickness=.002;solid.offset=0
    cape.hide_render=True;cape.hide_set(True);cloth.show_viewport=cloth.show_render=False
    for row in colliders:
        for m in bpy.data.objects[row['name']].modifiers:
            if m.type=='COLLISION':m.show_viewport=m.show_render=False
    scene.frame_set(51);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    source=base.ART/'shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend'
    r=dict(source=str(source),source_sha256=base.sha(source),candidate=str(dest),candidate_sha256=base.sha(dest),
           render_frames=[31,51],fps=20,colliders=colliders,native_cloth=True,native_samples=str(work/'fit_native_cloth_samples.npz'),
           original_idle_samples_retained=True,author_review='pending',installed=False,checks=checks,
           coverage='Stationary 51-frame / 2.5-second native gravity-cloth fitting only. Original 32 idle samples retained in mesh keys; body is held at the approved first relaxed pose. No moving/shooting/death cloth approval implied.')
    (OUT/'receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
    print('## R58 static fitting saved',json.dumps({k:v for k,v in r.items() if k not in ('checks','colliders')}),flush=True)

def refit():
    # Keep the failed candidate as diagnostic history; project only the NEW
    # garment out of the actual visible armor, without inflating the body.
    old=json.loads((OUT/'receipt.json').read_text())
    (OUT/'failed_fit_receipt.json').write_text(json.dumps(old,indent=2),encoding='utf-8')
    scene=bpy.context.scene;clock=bpy.data.objects['BR_R58_Source_Phase_Clock'];clock['sample']=0.;scene.frame_set(1)
    for row in old['colliders']:
        for m in bpy.data.objects[row['name']].modifiers:
            if m.type=='COLLISION':m.show_viewport=m.show_render=True
    display=bpy.data.objects.get('BR_R58_Mantle | baked native cloth display')
    if display:bpy.data.objects.remove(display,do_unlink=True)
    cape=bpy.data.objects['BR_R58_Mantle | native cloth'];cape.hide_set(False);cape.hide_render=False
    cloth=next(m for m in cape.modifiers if m.type=='CLOTH');cloth.show_viewport=cloth.show_render=False
    original=np.array([tuple(v.co) for v in cape.data.shape_keys.key_blocks[0].data])
    upper=next(bpy.data.objects[row['name']] for row in old['colliders'] if row['source']=='Warrior_Part_Upper')
    tree=base.bm.tree_of([upper]);center=Vector((.0097337589,-.275295854,1.966294527));neck=Vector((-.00027656,-.310719699,2.034544706))
    points=[];projected=[]
    for j in range(15):
        t=j/14;shoulder=min(t/.42,1)
        for i in range(49):
            angle=math.radians(22+316*i/48);back=(1-math.cos(angle))/2
            xy=neck.lerp(center,shoulder)
            xr=.115+(.300-.115)*shoulder;yr=.100+(.215-.100)*shoulder
            if t>.42:xr-=.025*(t-.42)/.58;yr+=.04*(t-.42)/.58
            z=neck.z-.012-.015*shoulder-max(0,(t-.42)/.58)*(.245+.15*back)
            if j==0:z-=.045*(1-back)
            v=Vector((xy.x+xr*math.sin(angle),xy.y-yr*math.cos(angle),z))
            axis=Vector((v.x-xy.x,v.y-xy.y,0)).normalized();origin=Vector((xy.x,xy.y,z))+axis*1.2
            hit,normal,idx,dist=tree.ray_cast(origin,-axis,1.2)
            if hit is not None and (v-Vector((xy.x,xy.y,z))).dot(axis)<(hit-Vector((xy.x,xy.y,z))).dot(axis)+.018:
                v=hit+axis*.018;projected.append(j*49+i)
            points.append(v)
    assert projected
    # Carry the revised starting pattern through the original saved chest frames.
    a0=original-original.mean(axis=0);new=np.array([tuple(v) for v in points]);before=[]
    for key in cape.data.shape_keys.key_blocks:
        oldco=np.array([tuple(v.co) for v in key.data]);before.append(oldco)
        u,_,vt=np.linalg.svd(a0.T@(oldco-oldco.mean(axis=0)));rotation=u@vt
        revised=(new-original.mean(axis=0))@rotation+oldco.mean(axis=0)
        key.data.foreach_set('co',revised.astype(np.float32).ravel())
    cape.data.vertices.foreach_set('co',new.astype(np.float32).ravel());cape.data.update()
    # The chest clasp follows the real front surface, rather than its old guessed Y.
    z=neck.z-.095;hit,_,_,_=tree.ray_cast(Vector((neck.x,-2,z)),Vector((0,1,0)),3)
    assert hit is not None
    clasp_point=hit+Vector((0,-.015,0))
    clasp=bpy.data.objects['BR_R58_Upper_Chest_Clasp'];closure=bpy.data.objects['BR_R58_Mantle_Neckline_Closure']
    clasp0=np.array([tuple(v.co) for v in clasp.data.shape_keys.key_blocks[0].data]);delta=clasp_point-Vector(tuple(clasp0.mean(axis=0)))
    for key in clasp.data.shape_keys.key_blocks:
        for v in key.data:v.co+=delta
    for v in clasp.data.vertices:v.co+=delta
    # Recreate the chest closure with the actual revised sewn end positions.
    bm=bmesh.new();base.br.add_tube(bm,[points[0],clasp_point,points[48]],.006,8)
    old_mat=closure.data.materials[0];bpy.data.objects.remove(closure,do_unlink=True)
    closure=base.br.mesh_object('BR_R58_Mantle_Neckline_Closure',bm,old_mat)
    # Fitting stage is static; the animated closure attachment is restored when
    # this approved pattern is applied to the later motion bake.
    cloth.show_viewport=cloth.show_render=True;cloth.settings.quality=8;cloth.collision_settings.collision_quality=4
    cloth.point_cache.name='BR_Mantle_R58_Exterior_Fit';cloth.point_cache.frame_end=71;scene.frame_end=71
    dest=OUT/'_work/Border_Rider_Chest_Clasp_Mantle_R58_EXTERIOR_FIT_DRAFT.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    if '--historical-layered-bake' not in sys.argv:
        old.update(candidate=str(dest),candidate_sha256=base.sha(dest),projected_initial_garment_vertices=projected,
                   clasp=list(clasp_point),checks=[],native_cloth=False,author_review='prepared pattern only')
        (OUT/'prepared_fit_receipt.json').write_text(json.dumps(old,indent=2),encoding='utf-8')
        (OUT/'receipt.json').write_text(json.dumps(old,indent=2),encoding='utf-8')
        print('## R58 exterior pattern prepared; no rejected layered-collider bake repeated',flush=True)
        return
    bpy.context.view_layer.objects.active=cape
    with bpy.context.temp_override(object=cape,active_object=cape,point_cache=cloth.point_cache):
        bpy.ops.ptcache.free_bake();bpy.ops.ptcache.bake(bake=True)
    states=[];checks=[]
    for f in range(1,72):
        scene.frame_set(f);co,tr=base.hc.ac.world_mesh(cape);assert co.shape==(735,3) and np.isfinite(co).all();states.append(co)
        if f%5==1 or f==71:
            counts={row['source']:base.bm.crossings([cape],base.bm.tree_of([bpy.data.objects[row['name']]])) for row in old['colliders'] if row['source'] in ('Warrior_Part_Upper','Male_Peasant_Arms','Kenchoo_Body_CC0_Gaits_PROOF') or 'VikingShieldWood' in row['source']}
            checks.append(dict(frame=f,triangle_pairs=counts,maximum_world_step_m=float(np.linalg.norm(co-states[-2],axis=1).max()) if len(states)>1 else 0))
    np.savez_compressed(OUT/'_work/exterior_fit_native_cloth_samples.npz',world=np.asarray(states,dtype=np.float32))
    display=world_copy(cape);display.name='BR_R58_Mantle | baked native cloth display'
    for f,co in enumerate(states):
        key=display.shape_key_add(name='Basis' if f==0 else f'Native cloth frame {f+1:03d}');key.data.foreach_set('co',co.astype(np.float32).ravel());key.interpolation='KEY_LINEAR'
    display.data.shape_keys.use_relative=False;display.data.shape_keys.driver_add('eval_time').driver.expression='min(max(frame-1,0),70)*10'
    smooth=display.modifiers.new('Smooth native cloth surface','SUBSURF');smooth.levels=smooth.render_levels=1
    solid=display.modifiers.new('Woven cloth thickness','SOLIDIFY');solid.thickness=.002;solid.offset=0
    cape.hide_render=True;cape.hide_set(True);cloth.show_viewport=cloth.show_render=False
    for row in old['colliders']:
        for m in bpy.data.objects[row['name']].modifiers:
            if m.type=='COLLISION':m.show_viewport=m.show_render=False
    scene.frame_set(71);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    old.update(candidate=str(dest),candidate_sha256=base.sha(dest),render_frames=[51,71],native_samples=str(OUT/'_work/exterior_fit_native_cloth_samples.npz'),
               checks=checks,projected_initial_garment_vertices=projected,clasp=list(clasp_point),
               coverage='Stationary 71-frame / 3.5s native cloth fitting. Only new mantle initial geometry projected outside actual armor; unchanged original rider/horse/equipment copies. No motion approval implied.')
    (OUT/'receipt.json').write_text(json.dumps(old,indent=2),encoding='utf-8')
    print('## R58 exterior mantle saved; last contacts',checks[-1],flush=True)

def closed_fit():
    """Closed convex collision proxy of the real armor, with final-skin audit.

    Visible source geometry is protected. The layered source armor's open and
    nested surfaces produced unstable cloth, so the solver uses a closed proxy;
    its provenance and disabled detailed collider are explicit in the receipt.
    """
    r=json.loads((OUT/'receipt.json').read_text());scene=bpy.context.scene;scene.frame_set(1)
    (OUT/'failed_exterior_fit_receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
    cape=bpy.data.objects['BR_R58_Mantle | native cloth'];cape.hide_set(False);cape.hide_render=False
    oldcloth=next(m for m in cape.modifiers if m.type=='CLOTH');bpy.context.view_layer.objects.active=cape
    with bpy.context.temp_override(object=cape,active_object=cape,point_cache=oldcloth.point_cache):bpy.ops.ptcache.free_bake()
    cape.modifiers.remove(oldcloth)
    display=bpy.data.objects.get('BR_R58_Mantle | baked native cloth display')
    if display:bpy.data.objects.remove(display,do_unlink=True)
    upper=next(bpy.data.objects[row['name']] for row in r['colliders'] if row['source']=='Warrior_Part_Upper')
    co,tr=base.hc.ac.world_mesh(upper)
    bm=bmesh.new()
    for v in co:bm.verts.new(v)
    bm.verts.ensure_lookup_table();result=bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
    unused=[v for v in bm.verts if not v.link_faces]
    if unused:bmesh.ops.delete(bm,geom=unused,context='VERTS')
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    proxy=base.br.mesh_object('BR_R58_Closed_Armor_Cloth_Collider',bm,upper.data.materials[0])
    proxy.hide_render=True;proxy['source_visible_mesh']=upper.name;proxy['source_vertices']=len(co)
    tree=base.bm.tree_of([proxy]);center=Vector((.0097337589,-.275295854,1.966294527))
    points=np.array([tuple(v.co) for v in cape.data.shape_keys.key_blocks[0].data]);fitids=[]
    for i,row in enumerate(points):
        p=Vector(row);xy=Vector((center.x,center.y,p.z));axis=(p-xy).normalized()
        hit,normal,_,dist=tree.ray_cast(xy+axis*1.2,-axis,1.2)
        if hit is not None and (p-xy).length<(hit-xy).length+.015:
            points[i]=hit+axis*.015;fitids.append(i)
    assert fitids
    # Fitting pass is held in one pose. Saved original idle sample copies remain
    # untouched; moving-cloth recaching is deferred until silhouette approval.
    cape.shape_key_clear();cape.data.vertices.foreach_set('co',points.astype(np.float32).ravel());cape.data.update()
    bm=bmesh.new();bm.from_mesh(cape.data);bmesh.ops.reverse_faces(bm,faces=list(bm.faces));bm.to_mesh(cape.data);bm.free()
    cape.data.update()
    for row in r['colliders']:
        for m in bpy.data.objects[row['name']].modifiers:
            if m.type=='COLLISION':m.show_viewport=m.show_render=(row['source']!='Warrior_Part_Upper')
        row['enabled']=row['source']!='Warrior_Part_Upper'
    proxy.modifiers.new('Closed real-armor envelope collision','COLLISION')
    proxy.collision.thickness_outer=.006;proxy.collision.cloth_friction=.15
    r['colliders'].append(dict(name=proxy.name,source=upper.name,vertices=len(proxy.data.vertices),enabled=True,kind='closed convex envelope; visible source unchanged'))
    cloth=cape.modifiers.new('Fresh native mantle gravity cloth','CLOTH');cfg=cloth.settings
    cfg.quality=10;cfg.mass=.22;cfg.air_damping=6;cfg.tension_stiffness=30;cfg.compression_stiffness=30;cfg.shear_stiffness=15;cfg.bending_stiffness=.5
    cfg.vertex_group_mass=cape.vertex_groups[0].name;cfg.pin_stiffness=1
    cfg.effector_weights.wind=0;cfg.effector_weights.turbulence=0
    cc=cloth.collision_settings;cc.use_collision=True;cc.distance_min=.007;cc.collision_quality=5;cc.friction=.15
    cc.use_self_collision=True;cc.self_distance_min=.004;cc.self_friction=2
    scene.frame_end=71;cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=71;cloth.point_cache.use_disk_cache=True;cloth.point_cache.name='BR_Mantle_R58_Closed_Fit'
    dest=OUT/'_work/Border_Rider_Chest_Clasp_Mantle_R58_CLOSED_FIT_DRAFT.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    if '--prepare-only' in sys.argv:
        r.update(candidate=str(dest),candidate_sha256=base.sha(dest),render_frames=[51,71],fps=20,checks=[],native_cloth=False)
        (OUT/'receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
        print('## R58 closed collision input prepared; no diagnostic bake',flush=True);return
    with bpy.context.temp_override(object=cape,active_object=cape,point_cache=cloth.point_cache):bpy.ops.ptcache.bake(bake=True)
    states=[];checks=[]
    for f in range(1,72):
        scene.frame_set(f);raw,tr=base.hc.ac.world_mesh(cape);assert raw.shape==(735,3) and np.isfinite(raw).all();states.append(raw)
        if f%5==1 or f==71:
            targets=[row for row in r['colliders'] if row['source'] in ('Warrior_Part_Upper','Male_Peasant_Arms','Kenchoo_Body_CC0_Gaits_PROOF') or 'VikingShieldWood' in row['source']]
            counts={row['source']:base.bm.crossings([cape],base.bm.tree_of([bpy.data.objects[row['name']]])) for row in targets}
            counts['slung_spear']=base.bm.crossings([cape],base.bm.tree_of([bpy.data.objects['BR_Spear | R58 preserved display']]))
            checks.append(dict(frame=f,triangle_pairs=counts,maximum_world_step_m=float(np.linalg.norm(raw-states[-2],axis=1).max()) if len(states)>1 else 0))
    path=OUT/'_work/closed_fit_native_cloth_samples.npz';np.savez_compressed(path,world=np.asarray(states,dtype=np.float32))
    display=world_copy(cape);display.name='BR_R58_Mantle | baked native cloth display'
    for f,row in enumerate(states):
        key=display.shape_key_add(name='Basis' if f==0 else f'Native cloth frame {f+1:03d}');key.data.foreach_set('co',row.astype(np.float32).ravel());key.interpolation='KEY_LINEAR'
    display.data.shape_keys.use_relative=False;display.data.shape_keys.driver_add('eval_time').driver.expression='min(max(frame-1,0),70)*10'
    smooth=display.modifiers.new('Smooth native cloth surface','SUBSURF');smooth.levels=smooth.render_levels=1
    solid=display.modifiers.new('Woven cloth thickness','SOLIDIFY');solid.thickness=.002;solid.offset=0
    cape.hide_render=True;cape.hide_set(True);cloth.show_viewport=cloth.show_render=False
    for row in r['colliders']:
        for m in bpy.data.objects[row['name']].modifiers:
            if m.type=='COLLISION':m.show_viewport=m.show_render=False
    scene.frame_set(71);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    r.update(candidate=str(dest),candidate_sha256=base.sha(dest),native_samples=str(path),checks=checks,render_frames=[51,71],fps=20,native_cloth=True,author_review='pending',
             closed_proxy_source_vertices=len(co),closed_proxy_vertices=len(proxy.data.vertices),initial_cloak_fit_vertices=fitids,
             coverage='71-frame / 3.5s stationary cloth fitting. Closed convex collider derived from the 6885-vertex visible armor replaces its unstable layered collision surface. Actual visible armor, arms, shield, horse and spear intersections sampled every 5 frames; no body/equipment edits. Motion remains untested.')
    (OUT/'receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
    print('## R58 closed armor fit saved',checks[-1],flush=True)

def stable_fit():
    r=json.loads((OUT/'receipt.json').read_text());scene=bpy.context.scene;scene.frame_set(1)
    (OUT/'failed_closed_fit_receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
    cape=bpy.data.objects['BR_R58_Mantle | native cloth'];cape.hide_set(False);cape.hide_render=False
    display=bpy.data.objects.get('BR_R58_Mantle | baked native cloth display')
    if display:bpy.data.objects.remove(display,do_unlink=True)
    old=next(m for m in cape.modifiers if m.type=='CLOTH');cape.modifiers.remove(old)
    proxy=bpy.data.objects['BR_R58_Closed_Armor_Cloth_Collider'];proxy.hide_render=False
    bm=bmesh.new();bm.from_mesh(proxy.data);volume=bm.calc_volume(signed=True)
    if volume<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces));bm.to_mesh(proxy.data)
    bm.free();assert abs(volume)>.001
    enabled=[]
    for row in r['colliders']:
        obj=bpy.data.objects[row['name']]
        active=row['name']==proxy.name or row['source'] in ('Male_Peasant_Arms','Kenchoo_Body_CC0_Gaits_PROOF') or 'VikingShield' in row['source']
        row['enabled']=active
        for m in obj.modifiers:
            if m.type=='COLLISION':m.show_viewport=m.show_render=active
        if active:enabled.append(obj)
    collection=bpy.data.collections.new('BR_R58_Explicit_Cloth_Colliders');scene.collection.children.link(collection)
    for obj in enabled:collection.objects.link(obj)
    cloth=cape.modifiers.new('Native mantle explicit body collisions','CLOTH');cfg=cloth.settings
    cfg.quality=10;cfg.mass=.3;cfg.air_damping=7;cfg.bending_stiffness=.08
    cfg.vertex_group_mass=cape.vertex_groups[0].name;cfg.pin_stiffness=1
    cfg.effector_weights.wind=0;cfg.effector_weights.turbulence=0;cfg.use_pressure=False
    cc=cloth.collision_settings;cc.use_collision=True;cc.collection=collection;cc.distance_min=.01;cc.collision_quality=4;cc.friction=.15;cc.use_self_collision=False
    scene.frame_end=41;cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=41;cloth.point_cache.use_disk_cache=True;cloth.point_cache.name='BR_Mantle_R58_Explicit_Fit'
    dest=OUT/'_work/Border_Rider_Chest_Clasp_Mantle_R58_EXPLICIT_FIT_DRAFT.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True);bpy.context.view_layer.objects.active=cape
    if '--prepare-only' in sys.argv:
        r.update(candidate=str(dest),candidate_sha256=base.sha(dest),collision_collection=collection.name,checks=[],native_cloth=False)
        (OUT/'receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
        print('## R58 explicit collision input prepared; no diagnostic bake',flush=True);return
    with bpy.context.temp_override(object=cape,active_object=cape,point_cache=cloth.point_cache):bpy.ops.ptcache.bake(bake=True)
    states=[];checks=[]
    for f in range(1,42):
        scene.frame_set(f);raw,tr=base.hc.ac.world_mesh(cape);assert raw.shape==(735,3) and np.isfinite(raw).all();states.append(raw)
        targets=[row for row in r['colliders'] if row['source'] in ('Warrior_Part_Upper','Male_Peasant_Arms','Kenchoo_Body_CC0_Gaits_PROOF') or 'VikingShieldWood' in row['source']]
        counts={row['source']:base.bm.crossings([cape],base.bm.tree_of([bpy.data.objects[row['name']]])) for row in targets}
        for n in ('BR_Spear','BR_Quiver'):counts[n]=base.bm.crossings([cape],base.bm.tree_of([bpy.data.objects[n+' | R58 preserved display']]))
        checks.append(dict(frame=f,triangle_pairs=counts,maximum_world_step_m=float(np.linalg.norm(raw-states[-2],axis=1).max()) if len(states)>1 else 0))
    path=OUT/'_work/explicit_fit_native_cloth_samples.npz';np.savez_compressed(path,world=np.asarray(states,dtype=np.float32))
    display=world_copy(cape);display.name='BR_R58_Mantle | baked native cloth display'
    for f,row in enumerate(states):
        key=display.shape_key_add(name='Basis' if f==0 else f'Native cloth frame {f+1:03d}');key.data.foreach_set('co',row.astype(np.float32).ravel());key.interpolation='KEY_LINEAR'
    display.data.shape_keys.use_relative=False;display.data.shape_keys.driver_add('eval_time').driver.expression='min(max(frame-1,0),40)*10'
    smooth=display.modifiers.new('Smooth native cloth surface','SUBSURF');smooth.levels=smooth.render_levels=1
    solid=display.modifiers.new('Woven cloth thickness','SOLIDIFY');solid.thickness=.002;solid.offset=0
    cape.hide_render=True;cape.hide_set(True);cloth.show_viewport=cloth.show_render=False;proxy.hide_render=True
    for obj in enabled:
        for m in obj.modifiers:
            if m.type=='COLLISION':m.show_viewport=m.show_render=False
    scene.frame_set(41);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    r.update(candidate=str(dest),candidate_sha256=base.sha(dest),native_samples=str(path),checks=checks,render_frames=[31,41],fps=20,
             native_cloth=True,author_review='pending',solver_self_collision=False,collision_collection=collection.name,
             closed_proxy_signed_volume_m3=volume,
             coverage='41-frame stationary cloth diagnostic with explicit closed body/arm/shield/horse collision collection. Self-collision and spear/quiver colliders disabled for isolation; actual spear/quiver intersections still measured. No motion approval implied.')
    (OUT/'receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8');print('## R58 explicit fit',checks[-1],flush=True)

def shoulder_fit():
    r=json.loads((OUT/'receipt.json').read_text());scene=bpy.context.scene;scene.frame_set(1)
    (OUT/'failed_explicit_fit_receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
    cape=bpy.data.objects['BR_R58_Mantle | native cloth'];cape.hide_render=False;cape.hide_set(False)
    cape.modifiers.remove(next(m for m in cape.modifiers if m.type=='CLOTH'))
    prior_display=bpy.data.objects.get('BR_R58_Mantle | baked native cloth display')
    if prior_display:bpy.data.objects.remove(prior_display,do_unlink=True)
    upper=next(bpy.data.objects[row['name']] for row in r['colliders'] if row['source']=='Warrior_Part_Upper')
    raw,tr=base.hc.ac.world_mesh(upper)
    oldproxy=bpy.data.objects['BR_R58_Closed_Armor_Cloth_Collider'];bpy.data.objects.remove(oldproxy,do_unlink=True)
    r['colliders']=[row for row in r['colliders'] if row['name']!='BR_R58_Closed_Armor_Cloth_Collider']
    selections={'torso':np.flatnonzero((np.abs(raw[:,0])<.19)&(raw[:,2]<2.025)),
                'left_shoulder':np.flatnonzero((raw[:,0]>.145)&(raw[:,2]>1.77)&(raw[:,2]<2.075)),
                'right_shoulder':np.flatnonzero((raw[:,0]<-.145)&(raw[:,2]>1.77)&(raw[:,2]<2.075)),
                'hood_head':np.flatnonzero((np.abs(raw[:,0])<.18)&(raw[:,2]>=2.025))}
    proxies=[];selection_counts={}
    for role,ids in selections.items():
        assert len(ids)>25,(role,len(ids));selection_counts[role]=len(ids)
        bm=bmesh.new()
        for v in raw[ids]:bm.verts.new(v)
        bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
        unused=[v for v in bm.verts if not v.link_faces]
        if unused:bmesh.ops.delete(bm,geom=unused,context='VERTS')
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
        obj=base.br.mesh_object('BR_R58_Cloth_Collider_'+role,bm,upper.data.materials[0]);obj['proxy_region']=role
        obj.modifiers.new('Closed segmented armor collision','COLLISION');obj.collision.thickness_outer=.006;obj.collision.cloth_friction=.15
        proxies.append(obj)
    # Keep the neckline around the actual neck; shoulder proxies must not push
    # it outward to the pauldron edges. Front corners descend toward the clasp.
    neck=Vector((-.00027656,-.310719699,2.034544706));center=Vector((.0097337589,-.275295854,1.966294527))
    points=[];trees=[base.bm.tree_of([p]) for p in proxies]
    for j in range(15):
        t=j/14;sh=min(t/.42,1)
        for i in range(49):
            angle=math.radians(22+316*i/48);back=(1-math.cos(angle))/2
            c=neck.lerp(center,sh)
            xr=.120+(.292-.120)*sh;yr=.130+(.215-.130)*sh
            if t>.42:xr-=.012*(t-.42)/.58;yr+=.030*(t-.42)/.58
            z=neck.z+.040-.045*sh-max(0,(t-.42)/.58)*(.115+.245*back*back)
            z-=.055*max(math.cos(angle),0)**6*(1-sh)
            v=Vector((c.x+xr*math.sin(angle),c.y-yr*math.cos(angle),z))
            axis=Vector((v.x-c.x,v.y-c.y,0)).normalized();origin=Vector((c.x,c.y,z))+axis*1.2
            for tree in trees:
                hit,normal,_,_=tree.ray_cast(origin,-axis,1.2)
                if hit is not None and (v-Vector((c.x,c.y,z))).dot(axis)<(hit-Vector((c.x,c.y,z))).dot(axis)+.013:
                    v=hit+axis*.013
            points.append(v)
    cape.data.vertices.foreach_set('co',np.array(points,dtype=np.float32).ravel());cape.data.update()
    # The neckline must actually stay narrow. Record pin coordinates, not only
    # a nonzero vertex-group count, which missed the rejected curtain geometry.
    pinwidth=max(v.x for v in points[:49])-min(v.x for v in points[:49]);assert pinwidth<.45,pinwidth
    closure=bpy.data.objects['BR_R58_Mantle_Neckline_Closure'];mat=closure.data.materials[0];bpy.data.objects.remove(closure,do_unlink=True)
    clasp=bpy.data.objects['BR_R58_Upper_Chest_Clasp'];clasp_point=sum((v.co for v in clasp.data.vertices),Vector())/len(clasp.data.vertices)
    bm=bmesh.new();base.br.add_tube(bm,[points[0],clasp_point,points[48]],.006,8)
    base.br.mesh_object('BR_R58_Mantle_Neckline_Closure',bm,mat)
    enabled=proxies[:]
    for row in r['colliders']:
        obj=bpy.data.objects[row['name']];active=row['source'] in ('Male_Peasant_Arms','Kenchoo_Body_CC0_Gaits_PROOF') or 'VikingShield' in row['source']
        row['enabled']=active
        for m in obj.modifiers:
            if m.type=='COLLISION':m.show_viewport=m.show_render=active
        if active:enabled.append(obj)
    collection=bpy.data.collections.new('BR_R58_Segmented_Mantle_Colliders');scene.collection.children.link(collection)
    for obj in enabled:collection.objects.link(obj)
    for obj in proxies:r['colliders'].append(dict(name=obj.name,source=upper.name,enabled=True,vertices=len(obj.data.vertices),kind='closed segmented '+obj['proxy_region']))
    cloth=cape.modifiers.new('Native shoulder mantle cloth','CLOTH');cfg=cloth.settings
    cfg.quality=8;cfg.mass=.3;cfg.air_damping=7;cfg.bending_stiffness=.08;cfg.vertex_group_mass=cape.vertex_groups[0].name;cfg.pin_stiffness=1
    cfg.effector_weights.wind=0;cfg.effector_weights.turbulence=0;cfg.use_pressure=False
    cc=cloth.collision_settings;cc.use_collision=True;cc.collection=collection;cc.distance_min=.008;cc.collision_quality=4;cc.friction=.15;cc.use_self_collision=False
    scene.frame_end=61;cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=61;cloth.point_cache.use_disk_cache=True;cloth.point_cache.name='BR_Mantle_R58_Shoulder_Fit'
    dest=OUT/'_work/Border_Rider_Chest_Clasp_Mantle_R58_SHOULDER_FIT_DRAFT.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True);bpy.context.view_layer.objects.active=cape
    if '--prepare-only' in sys.argv:
        r.update(candidate=str(dest),candidate_sha256=base.sha(dest),neckline_width_m=pinwidth,proxy_selections=selection_counts,
                 collision_collection=collection.name,render_frames=[41,61],checks=[],native_cloth=False)
        (OUT/'receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
        print('## R58 shoulder pattern prepared; no intermediate bake',flush=True);return
    with bpy.context.temp_override(object=cape,active_object=cape,point_cache=cloth.point_cache):bpy.ops.ptcache.bake(bake=True)
    states=[];checks=[]
    for f in range(1,62):
        scene.frame_set(f);co,tr=base.hc.ac.world_mesh(cape);assert co.shape==(735,3) and np.isfinite(co).all();states.append(co)
        if f%5==1 or f==61:
            names=['Warrior_Part_Upper','Male_Peasant_Arms','Kenchoo_Body_CC0_Gaits_PROOF','BR_Spear','BR_Quiver']
            targets={n:next(o for o in bpy.data.objects if o.get('source_object')==n) for n in names}
            targets['shield_board']=next(bpy.data.objects[row['name']] for row in r['colliders'] if 'VikingShieldWood' in row['source'])
            counts={n:base.bm.crossings([cape],base.bm.tree_of([obj])) for n,obj in targets.items()}
            checks.append(dict(frame=f,triangle_pairs=counts,maximum_world_step_m=float(np.linalg.norm(co-states[-2],axis=1).max()) if len(states)>1 else 0))
    path=OUT/'_work/shoulder_fit_native_cloth_samples.npz';np.savez_compressed(path,world=np.asarray(states,dtype=np.float32))
    display=world_copy(cape);display.name='BR_R58_Mantle | baked native cloth display'
    for f,row in enumerate(states):
        key=display.shape_key_add(name='Basis' if f==0 else f'Native cloth frame {f+1:03d}');key.data.foreach_set('co',row.astype(np.float32).ravel());key.interpolation='KEY_LINEAR'
    display.data.shape_keys.use_relative=False;display.data.shape_keys.driver_add('eval_time').driver.expression='min(max(frame-1,0),60)*10'
    smooth=display.modifiers.new('Smooth native cloth surface','SUBSURF');smooth.levels=smooth.render_levels=1
    solid=display.modifiers.new('Woven cloth thickness','SOLIDIFY');solid.thickness=.002;solid.offset=0
    cape.hide_render=True;cape.hide_set(True);cloth.show_viewport=cloth.show_render=False
    for obj in proxies:obj.hide_render=True
    for obj in enabled:
        for m in obj.modifiers:
            if m.type=='COLLISION':m.show_viewport=m.show_render=False
    scene.frame_set(61);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    r.update(candidate=str(dest),candidate_sha256=base.sha(dest),native_samples=str(path),checks=checks,render_frames=[41,61],
             neckline_width_m=pinwidth,proxy_selections=selection_counts,collision_collection=collection.name,
             coverage='61-frame / 3s stationary native cloth fitting; segmented closed torso, shoulders and hood proxies preserve the neck cavity. Actual visible armor, arms, shield, horse, spear and quiver contacts sampled every 5 frames. Self collision and spear/quiver solver colliders remain off; motion remains untested.')
    (OUT/'receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8');print('## R58 shoulder fit',checks[-1],flush=True)

def back_fit(refit_back=True,label='BACK'):
    """Only tuck the new back panels under the protected slung spear."""
    r=json.loads((OUT/'receipt.json').read_text());scene=bpy.context.scene;scene.frame_set(1)
    (OUT/'shoulder_fit_receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
    cape=bpy.data.objects['BR_R58_Mantle | native cloth'];cape.hide_render=False;cape.hide_set(False)
    cape.modifiers.remove(next(m for m in cape.modifiers if m.type=='CLOTH'))
    prior_display=bpy.data.objects.get('BR_R58_Mantle | baked native cloth display')
    if prior_display:bpy.data.objects.remove(prior_display,do_unlink=True)
    proxyrows=[q for q in r['colliders'] if q.get('kind','').startswith('closed segmented')]
    proxies=[bpy.data.objects[q['name']] for q in proxyrows];trees=[base.bm.tree_of([p]) for p in proxies]
    center=Vector((.0097337589,-.275295854,1.966294527));changed=[]
    for v in cape.data.vertices:
        j,i=divmod(v.index,49);t=max(0,(j/14-.42)/.58);angle=math.radians(22+316*i/48);back=max(0,-math.cos(angle))
        if refit_back and t>0 and back>0:
            v.co.y-=.105*t*back;v.co.x=center.x+(v.co.x-center.x)*(1-.12*t*back);changed.append(v.index)
            xy=Vector((center.x,center.y,v.co.z));axis=(v.co-xy).normalized();origin=xy+axis*1.2
            for tree in trees:
                hit,_,_,_=tree.ray_cast(origin,-axis,1.2)
                if hit is not None and (v.co-xy).dot(axis)<(hit-xy).dot(axis)+.012:v.co=hit+axis*.012
    if refit_back:assert changed
    cape.data.update()
    enabled=[]
    for row in r['colliders']:
        obj=bpy.data.objects[row['name']]
        for m in obj.modifiers:
            if m.type=='COLLISION':m.show_viewport=m.show_render=row['enabled']
        if row['enabled']:enabled.append(obj)
    for p in proxies:p.hide_render=False
    collection=bpy.data.collections[r['collision_collection']]
    cloth=cape.modifiers.new('Native mantle fitted beneath back equipment','CLOTH');cfg=cloth.settings
    cfg.quality=8;cfg.mass=.3;cfg.air_damping=7;cfg.bending_stiffness=.03;cfg.vertex_group_mass=cape.vertex_groups[0].name;cfg.pin_stiffness=1
    cfg.effector_weights.wind=0;cfg.effector_weights.turbulence=0;cfg.use_pressure=False
    cc=cloth.collision_settings;cc.use_collision=True;cc.collection=collection;cc.distance_min=.008;cc.collision_quality=4;cc.friction=.15;cc.use_self_collision=False
    scene.frame_end=61;cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=61;cloth.point_cache.use_disk_cache=True;cloth.point_cache.name=f'BR_Mantle_R58_{label}_Fit'
    dest=OUT/f'_work/Border_Rider_Chest_Clasp_Mantle_R58_{label}_FIT_DRAFT.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True);bpy.context.view_layer.objects.active=cape
    if '--prepare-only' in sys.argv:
        r.update(candidate=str(dest),candidate_sha256=base.sha(dest),back_fit_vertices=changed,checks=[],native_cloth=False)
        (OUT/'receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
        print('## R58 back pattern prepared; no intermediate bake',flush=True);return
    with bpy.context.temp_override(object=cape,active_object=cape,point_cache=cloth.point_cache):bpy.ops.ptcache.bake(bake=True)
    states=[];checks=[]
    for f in range(1,62):
        scene.frame_set(f);co,tr=base.hc.ac.world_mesh(cape);assert co.shape==(735,3) and np.isfinite(co).all();states.append(co)
        if f%5==1 or f==61:
            names=['Warrior_Part_Upper','Male_Peasant_Arms','Kenchoo_Body_CC0_Gaits_PROOF','BR_Spear','BR_Quiver']
            targets={n:next(o for o in bpy.data.objects if o.get('source_object')==n) for n in names}
            targets['shield_board']=next(bpy.data.objects[row['name']] for row in r['colliders'] if 'VikingShieldWood' in row['source'])
            counts={n:base.bm.crossings([cape],base.bm.tree_of([obj])) for n,obj in targets.items()}
            checks.append(dict(frame=f,triangle_pairs=counts,maximum_world_step_m=float(np.linalg.norm(co-states[-2],axis=1).max()) if len(states)>1 else 0))
    path=OUT/f'_work/{label.lower()}_fit_native_cloth_samples.npz';np.savez_compressed(path,world=np.asarray(states,dtype=np.float32))
    display=world_copy(cape);display.name='BR_R58_Mantle | baked native cloth display'
    for f,row in enumerate(states):
        key=display.shape_key_add(name='Basis' if f==0 else f'Native cloth frame {f+1:03d}');key.data.foreach_set('co',row.astype(np.float32).ravel());key.interpolation='KEY_LINEAR'
    display.data.shape_keys.use_relative=False;display.data.shape_keys.driver_add('eval_time').driver.expression='min(max(frame-1,0),60)*10'
    smooth=display.modifiers.new('Smooth native cloth surface','SUBSURF');smooth.levels=smooth.render_levels=1
    solid=display.modifiers.new('Woven cloth thickness','SOLIDIFY');solid.thickness=.002;solid.offset=0
    offset=0.
    if label=='CLASP':
        # The carried spear is not a hand-held attack weapon in this review.
        # Make room for added fabric with a measured rigid rearward carry fit;
        # its mesh/UV/scale and all original source scenes remain unchanged.
        spear=next(o for o in bpy.data.objects if o.get('source_object')=='BR_Spear')
        cape_trees=[]
        for f in range(1,62,5):scene.frame_set(f);cape_trees.append(base.bm.tree_of([display]))
        for step in range(31):
            offset=step*.005;spear.matrix_world=Matrix.Translation((0,offset,0));bpy.context.view_layer.update()
            if all(base.bm.crossings([spear],tree)==0 for tree in cape_trees):break
        else:raise AssertionError('No bounded carried-spear fit clears cape')
        r['slung_spear_display_offset_m']=[0,offset,0]
        r['slung_spear_fit_sampled_frames']=list(range(1,62,5))
        r['slung_spear_fit_contacts']=0
        r['slung_spear_fit_scope']='Review-only rigid carry offset; no active palm/melee mount changed. Sling regeneration and moving-clip attachment deferred.'
    cape.hide_render=True;cape.hide_set(True);cloth.show_viewport=cloth.show_render=False
    for p in proxies:p.hide_render=True
    for obj in enabled:
        for m in obj.modifiers:
            if m.type=='COLLISION':m.show_viewport=m.show_render=False
    scene.frame_set(61);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    r.update(candidate=str(dest),candidate_sha256=base.sha(dest),native_samples=str(path),checks=checks,back_fit_vertices=changed,native_cloth=True,
             author_review='pending',render_frames=[41,61],fps=20,checks_before_slung_spear_refit=(label=='CLASP'),
             coverage='61-frame stationary native cloth fitting with tucked back panels and unchanged neckline/front. Segmented closed body proxies; actual armor, arm, shield, horse, spear and quiver intersections sampled every 5 frames. Self collision and spear/quiver solver colliders off. Motion remains untested.')
    (OUT/'receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8');print('## R58 back fit',checks[-1],flush=True)

def clasp_fit():
    r=json.loads((OUT/'receipt.json').read_text());scene=bpy.context.scene;scene.frame_set(1)
    cape=bpy.data.objects['BR_R58_Mantle | native cloth']
    clasp=bpy.data.objects['BR_R58_Upper_Chest_Clasp'];clasp.matrix_world.translation.y-=.008
    bpy.context.view_layer.update();co,tr=base.hc.ac.world_mesh(clasp);target=Vector(tuple(co.mean(axis=0)))
    for v in cape.data.vertices:
        j,i=divmod(v.index,49);edge=min(i,48-i)
        if j<=5 and edge<=3:
            w=(1-edge/4)*(1-j/6)
            tip=Vector((target.x+(.022 if i<24 else -.022),target.y+.004,target.z))
            v.co=v.co.lerp(tip,w)
    cape.data.update()
    bpy.data.objects['BR_R58_Mantle_Neckline_Closure'].hide_render=True
    r['closure']='Actual cloth front tips pinned beside chest clasp; rejected thin cord hidden'
    r['clasp_center']=list(target)
    (OUT/'receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
    back_fit(False,'CLASP')

def rebuild_final(input_only=False):
    """Rebuild fitted mantle from source without repeating rejected bakes."""
    build()
    clock=bpy.data.objects['BR_R58_Source_Phase_Clock'];clock.animation_data.action.use_fake_user=True
    clock.animation_data_clear();clock['sample']=0.;bpy.context.scene.frame_set(1)
    sys.argv.append('--prepare-only')
    refit();closed_fit();stable_fit();shoulder_fit();back_fit()
    if not input_only:sys.argv.remove('--prepare-only')
    clasp_fit()

def check_rebuild():
    r=json.loads((OUT/'receipt.json').read_text())
    def inputs():
        native=bpy.data.objects['BR_R58_Mantle | native cloth']
        objects=[native,bpy.data.objects['BR_R58_Upper_Chest_Clasp']]
        objects += [o for o in bpy.data.objects if o.type=='MESH' and ((o.get('source_object') and not o.get('source_object').startswith('BR_R58')) or o.get('proxy_region'))]
        meshes={o.name:dict(co=np.array([tuple(v.co) for v in o.data.vertices]),
                           topology=json.dumps(dict(faces=[list(p.vertices) for p in o.data.polygons],
                               weights=[[(g.group,g.weight) for g in v.groups] for v in o.data.vertices],
                               uv=[[list(d.uv) for d in layer.data] for layer in o.data.uv_layers]))) for o in objects}
        return meshes,shot.prior.r14.r6.material_signature(native.data.materials[0])
    rebuilt=inputs();bpy.ops.wm.open_mainfile(filepath=r['candidate']);reference=inputs()
    assert rebuilt[0].keys()==reference[0].keys()
    deltas={name:float(np.max(np.abs(row['co']-reference[0][name]['co']))) for name,row in rebuilt[0].items()}
    topology={name:row['topology']==reference[0][name]['topology'] for name,row in rebuilt[0].items()}
    # BMesh's sphere construction can rotate/order UV loops across processes.
    # The new clasp uses a flat-color metallic shader, not a UV texture. Require
    # the same oriented face connectivity and weights, without claiming its
    # unused UV loops are byte-identical. All original body and cloak UVs remain
    # under the strict comparison above.
    clasp='BR_R58_Upper_Chest_Clasp'
    a=json.loads(rebuilt[0][clasp]['topology']);b=json.loads(reference[0][clasp]['topology'])
    def faces(rows):
        return sorted(min(tuple(face[i:]+face[:i]) for i in range(len(face))) for face in rows)
    topology[clasp]=faces(a['faces'])==faces(b['faces']) and a['weights']==b['weights']
    maximum=max(deltas.values());passed=maximum<3e-6 and all(topology.values()) and rebuilt[1]==reference[1]
    (OUT/'rebuild_input_checks.json').write_text(json.dumps(dict(
         full_source_preparation_rebuilt_without_rejected_bakes=True,
         initial_cloth_uv_weights_shader_clasp_body_proxy_geometry_match=passed,
         passed=passed,coordinate_maximum_error_m=maximum,coordinates_by_mesh=deltas,topology_by_mesh=topology,
         native_bake_of_combined_command_repeated=False,
         clasp_unused_uv_loop_order_excluded=True,
         note='Preparation compared to the saved candidate. Native bake was already audited separately; combined fresh-run simulation not repeated.'),indent=2),encoding='utf-8')
    assert passed, ('Rebuilt fitting inputs differ',maximum,[n for n,v in topology.items() if not v])
    print('## R58 source reconstruction inputs match the saved fitting candidate',flush=True)

if __name__=='__main__':
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'build'
    {'build':build,'render':render,'audit':audit,'clips':clips,'inspect':inspect,'fit':fit,'refit':refit,'closed-fit':closed_fit,'stable-fit':stable_fit,'shoulder-fit':shoulder_fit,'back-fit':back_fit,'clasp-fit':clasp_fit,'rebuild-final':rebuild_final,'rebuild-input':lambda:rebuild_final(True),'check-rebuild':check_rebuild}[mode]()
