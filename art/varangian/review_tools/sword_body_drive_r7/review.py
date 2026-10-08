import bpy, hashlib, importlib.util, json, math, struct, sys
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_body_drive_r7'
r=json.loads((OUT/'manifest.json').read_text());candidate=OUT/r['candidate'];END=r['frames'][1];SAMPLES=2*(END-25)+1
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(candidate)==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height']
turn.rotation_euler.z=0
coverage={}
def tree(o,centers=False,lower_body=False):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
    v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];e.to_mesh_clear()
    if lower_body:
        assert len(v)==len(o.data.vertices),'Skinned topology differs from weighted selector'
        groups={g.index for g in o.vertex_groups if g.name.startswith(('thigh_','calf_','foot_','ball_'))}
        selected={p.index for p in o.data.vertices if sum(g.weight for g in p.groups if g.group in groups)>.5}
        t=[tri for tri in t if any(i in selected for i in tri)]
    key=o.name+(' | weighted lower body' if lower_body else '')
    coverage[key]={'vertices':len(v),'triangles':len(t)}
    assert len(v)>0 and len(t)>0,('Empty actual equipped surface',key)
    result=BVHTree.FromPolygons(v,t,all_triangles=True)
    return (result,[sum((v[i] for i in tri),Vector())/3 for tri in t]) if centers else result
if 'check' in sys.argv:
    # Cloth is explicitly outside this triangle audit; skip its frozen display
    # evaluation, while leaving every audited body/prop surface enabled.
    for o in sc.objects:
        if o.type=='MESH' and 'cloak |' in o.name:o.hide_viewport=True
    bad=[]
    for n,expected in r['protected_mesh_positions'].items():
        actual=hashlib.sha256(b''.join(struct.pack('fff',*v.co) for v in bpy.data.objects[n].data.vertices)).hexdigest()
        if actual!=expected:bad.append(n)
    fingers=0.;grip=0.;contacts=[];motion=[];previous=None
    for i in range(SAMPLES):
        t=25+i*.5;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
        for n,m in r['original_finger_pose'].items():fingers=max(fingers,max(abs(x-y) for a,b in zip(Matrix(m),rig.pose.bones[n].matrix_basis) for x,y in zip(a,b)))
        for n,m in r['mounts'].items():
            bone='hand_r' if n.endswith('Weapon') else ('lowerarm_l' if n.endswith('Shield') else 'spine_03')
            a=(rig.matrix_world@rig.pose.bones[bone].matrix).inverted()@bpy.data.objects[n].matrix_world
            grip=max(grip,max(abs(x-y) for a,b in zip(a,Matrix(m)) for x,y in zip(a,b)))
        current={b.name:b.matrix.to_quaternion() for b in rig.pose.bones}
        angles=[q.rotation_difference(previous[n]).angle for n,q in current.items()] if previous else [0]
        motion.append(max(min(a,2*math.pi-a) for a in angles));previous=current
        if i%2==0:
            surfaces={n:tree(bpy.data.objects[n]) for n in ('Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Mail','Varangian_Helmet_Coif')}
            surfaces.update({n+' | weighted lower body':tree(bpy.data.objects[n],lower_body=True) for n in ('Varangian_Armour_Torso','Varangian_Armour_BG')})
            weapon,weapon_centers=tree(bpy.data.objects['Varangian_Core_sword_shield_Weapon'],True);shield=tree(bpy.data.objects['Varangian_Core_sword_shield_Shield'])
            pairs={n:weapon.overlap(s) for n,s in surfaces.items()}
            bones={n:rig.matrix_world@rig.pose.bones[n].head for n in ('hand_r','lowerarm_r','upperarm_r','hand_l','lowerarm_l','upperarm_l','spine_03','thigh_r','thigh_l','neck_01')}
            locations={}
            for n,ps in pairs.items():
                indices={i for i,_ in ps}
                if not indices:continue
                near={};distance=[]
                for j in indices:
                    p=weapon_centers[j];bone=min(bones,key=lambda n:(p-bones[n]).length);near[bone]=near.get(bone,0)+1;distance.append((p-bones['hand_r']).length)
                locations[n]={'nearest_bones':near,'distance_to_right_hand_m':[min(distance),max(distance)]}
            contacts.append({'frame':t,'weapon':{n:len(ps) for n,ps in pairs.items()},'weapon_locations':locations,'shield':{n:len(shield.overlap(s)) for n,s in surfaces.items()},'weapon_shield':len(weapon.overlap(shield))})
    report={'candidate_sha256':sha(candidate),'sample_count':SAMPLES,'protected_mesh_changes':bad,'finger_matrix_max_error':fingers,'rigid_mount_matrix_max_error':grip,'actual_surface_coverage':coverage,
            'largest_half_frame_bone_rotation_deg':math.degrees(max(motion)), 'largest_half_frame_movement_neighborhood':[25+(motion.index(max(motion))-1)*.5,25+motion.index(max(motion))*.5], 'contacts':contacts,
            'limitations':['Surface intersections only, no containment proof or continuous collision certificate.','Native source has no anatomical control constraints; visual joint review remains necessary.','Cloak contacts excluded from this weapon/armor surface audit; separate native simulation and visual review.']}
    (OUT/'saved_checks.json').write_text(json.dumps(report,indent=2));print('CHECKS',json.dumps({k:v for k,v in report.items() if k!='contacts'}),flush=True)
    assert not bad and fingers<1e-5 and grip<.003
    assert not any(x['weapon_shield'] for x in contacts), 'Sword crosses shield'
    assert not any(v for x in contacts for prop in ('weapon','shield') for n,v in x[prop].items() if 'Helmet' in n or 'Head' in n), 'Prop crosses head/helmet'
    assert not any(v for x in contacts for n,v in x['weapon'].items() if 'weighted lower body' in n), 'Sword crosses actual weighted legs/boots'
    assert all(set(v['nearest_bones'])=={'hand_r'} and v['distance_to_right_hand_m'][1]<.13 for x in contacts for v in x['weapon_locations'].values()), 'Sword/body contact outside original grip region'
else:
    spec=importlib.util.spec_from_file_location('production',ROOT/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp)
    comp.setup_camera(320,6);sc.cycles.device='CPU';sc.render.use_motion_blur=False;sc.render.use_persistent_data=True
    comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look'])
    bank={}
    views=[('quarter',2,12,3.5),('side',1,10,3.5),('game',2,30,3.6)]
    if 'proof' in sys.argv:views=[('side',1,10,3.5),('quarter',2,12,3.5),('arms_clear',2,12,3.5)]
    if 'peak' in sys.argv:views=[('side',1,10,3.5),('quarter',2,12,3.5)]
    for name,facing,elev,ortho in views:
        folder=OUT/('peak' if 'peak' in sys.argv else ('proof_reach' if 'proof' in sys.argv else 'frames'))/name;folder.mkdir(parents=True,exist_ok=True)
        turn.rotation_euler.z=math.radians((3-facing)*45)
        focus=Vector((0,-.04,1.25));angle=math.radians(elev)
        sc.camera.location=focus+Vector((0,-6*math.cos(angle),6*math.sin(angle)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=ortho
        hidden=[]
        if name=='arms_clear':
            for o in sc.objects:
                if not o.hide_render and ('Shield' in o.name or 'cloak |' in o.name):hidden.append(o);o.hide_render=True
        for f in (sorted(set(round(t) for a in r['phase_frames'].values() for t in a)) if 'proof' in sys.argv else ([round(r['delivery_frames'][1])] if 'peak' in sys.argv else range(25,END+1))):
            p=folder/f'{f:03}.png'
            if p.exists():continue
            sc.frame_set(f);bpy.context.view_layer.update();comp.shot(p)
        for o in hidden:o.hide_render=False
        bank[name]={'facing':facing,'elevation_deg':elev,'ortho_scale':ortho,'camera_matrix':[list(x) for x in sc.camera.matrix_world]}
        print('RENDERED',name,flush=True)
    (OUT/('proof_cameras.json' if 'proof' in sys.argv else 'cameras.json')).write_text(json.dumps(bank,indent=2))
