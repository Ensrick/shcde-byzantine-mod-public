import bpy, hashlib, importlib.util, json, math, struct, sys
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_backswing_r4'
r=json.loads((OUT/'manifest.json').read_text());candidate=OUT/r['candidate']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(candidate)==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height']
turn.rotation_euler.z=0
def tree(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
    v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];e.to_mesh_clear()
    return BVHTree.FromPolygons(v,t,all_triangles=True)
if 'check' in sys.argv:
    bad=[]
    for n,expected in r['protected_mesh_positions'].items():
        actual=hashlib.sha256(b''.join(struct.pack('fff',*v.co) for v in bpy.data.objects[n].data.vertices)).hexdigest()
        if actual!=expected:bad.append(n)
    fingers=0.;grip=0.;contacts=[];motion=[];previous=None
    for i in range(97):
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
            weapon=tree(bpy.data.objects['Varangian_Core_sword_shield_Weapon']);shield=tree(bpy.data.objects['Varangian_Core_sword_shield_Shield'])
            contacts.append({'frame':t,'weapon':{n:len(weapon.overlap(s)) for n,s in surfaces.items()},'shield':{n:len(shield.overlap(s)) for n,s in surfaces.items()},'weapon_shield':len(weapon.overlap(shield))})
    report={'candidate_sha256':sha(candidate),'sample_count':97,'protected_mesh_changes':bad,'finger_matrix_max_error':fingers,'rigid_mount_matrix_max_error':grip,
            'largest_half_frame_bone_rotation_deg':math.degrees(max(motion)),'contacts':contacts,
            'limitations':['Surface intersections only, no containment proof or continuous collision certificate.','Native source has no anatomical control constraints; visual joint review remains necessary.','Cloak contacts not included in this first weapon/armor surface audit.']}
    (OUT/'saved_checks.json').write_text(json.dumps(report,indent=2));print('CHECKS',json.dumps({k:v for k,v in report.items() if k!='contacts'}),flush=True)
    assert not bad and fingers<1e-5 and grip<.003
else:
    spec=importlib.util.spec_from_file_location('production',ROOT/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp)
    comp.setup_camera(400,6);sc.cycles.device='CPU';sc.render.use_motion_blur=False;sc.render.use_persistent_data=True
    comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look'])
    bank={}
    views=[('quarter',2,12,3.5),('side',1,10,3.5),('game',2,30,3.6)]
    if 'proof' in sys.argv:views=[('front',3,10,3.5),('side',1,10,3.5),('quarter',2,12,3.5),('arms_clear',2,12,3.5)]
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
        for f in ([43] if 'peak' in sys.argv else ([43,53,55,60] if 'proof' in sys.argv else range(25,74,2))):
            p=folder/f'{f:03}.png'
            if p.exists():continue
            sc.frame_set(f);bpy.context.view_layer.update();comp.shot(p)
        for o in hidden:o.hide_render=False
        bank[name]={'facing':facing,'elevation_deg':elev,'ortho_scale':ortho,'camera_matrix':[list(x) for x in sc.camera.matrix_world]}
        print('RENDERED',name,flush=True)
    (OUT/('proof_cameras.json' if 'proof' in sys.argv else 'cameras.json')).write_text(json.dumps(bank,indent=2))
