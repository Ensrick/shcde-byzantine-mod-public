"""Bake the R52 salute and measure the saved action; review-only."""
import sys, json, math
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Quaternion, Vector
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import victory_r52 as v
import team_cloth_r29, idle_padded_r6
base = v.base
FRAMES = 97
FPS = 24
BODY_NAMES = ('spine_01', 'spine_02', 'spine_03')
HEAD = 'Head'

def pose_hash(rig):
    return {b.name: list(map(list, b.matrix_basis)) for b in rig.pose.bones}

def eased(x):
    x = max(0, min(1, x))
    return x*x*x*(x*(x*6-15)+10)

def action_curves(action):
    return [f for layer in action.layers for strip in layer.strips
            for bag in strip.channelbags for f in bag.fcurves]

def sample_reference(rows, t):
    p = max(0, min(48, t * 48)); i = min(47, int(p)); w = p-i
    a, b = rows[i], rows[i+1]
    return dict(hand=Vector(a['hand']).lerp(Vector(b['hand']), w),
        chest=Matrix(a['chest']).to_quaternion().slerp(Matrix(b['chest']).to_quaternion(), w),
        head=Matrix(a['head']).to_quaternion().slerp(Matrix(b['head']).to_quaternion(), w))

def build():
    source, source_row, rig, original, body, arm, seed = v.prepare()
    snapshot = pose_hash(rig)
    meshes = {o.name: team_cloth_r29.geometry_digest(o) for o in bpy.data.objects if o.type=='MESH'}
    materials = {m.name: idle_padded_r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    donor, provenance = v.donor()
    bpy.context.scene.frame_set(1)
    probe = json.loads((v.OUT / 'probe_v2.json').read_text())
    low = np.array(probe['keys'][0]['metrics']['controls'])
    high = np.array(probe['keys'][1]['metrics']['controls'])
    zmin = min(r['hand'][2] for r in donor); zmax = max(r['hand'][2] for r in donor)
    reference0 = sample_reference(donor, 0)
    def gesture(t):
        r = sample_reference(donor, t)
        lift = (r['hand'].z-zmin)/(zmax-zmin)
        return low*(1-lift)+high*lift, r
    top, _ = gesture(0)
    head_basis = rig.pose.bones[HEAD].matrix_basis.copy()
    allowed = tuple(v.SETUP['controls'].values()) + BODY_NAMES + (HEAD,)
    poses = []
    for frame in range(1, FRAMES+1):
        if frame <= 19:
            amount = eased((frame-1)/18)
            x = seed*(1-amount)+top*amount
            r = reference0
        elif frame <= 67:
            t = ((frame-19)/24) % 1
            amount = 1
            x, r = gesture(t)
        else:
            amount = 1-eased((frame-67)/30)
            x = seed*(1-amount)+top*amount
            r = reference0
        chest_delta = r['chest'] @ reference0['chest'].inverted()
        head_delta = r['head'] @ reference0['head'].inverted()
        # The human donor gives the shared body rhythm. Scale down the dance turn
        # for a seated soldier; retain its timing rather than random limb noise.
        q = Quaternion().slerp(chest_delta, .18 * amount)
        # Small synchronized backward opening while displaying the lance.
        q = Quaternion(Vector((1,0,0)), math.radians(-3*amount)) @ q
        body.pose(q)
        arm.apply(x)
        pb = rig.pose.bones[HEAD]
        pb.matrix_basis = head_basis.copy()
        m = pb.matrix.copy()
        head_q = Quaternion().slerp(head_delta, .12 * amount)
        pb.matrix = Matrix.Translation(m.translation) @ head_q.to_matrix().to_4x4() @ m.to_3x3().to_4x4()
        pb.rotation_mode = 'QUATERNION'
        # Explicitly pin local joint offsets after the world-rotation setter.
        # Floating-point decomposition previously drifted Head at one sampled
        # midpoint; neither head translation nor stretch is part of the action.
        for n in BODY_NAMES + (HEAD,):
            joint = rig.pose.bones[n]
            old = Matrix(snapshot[n])
            joint.location = old.translation
            joint.scale = old.to_scale()
        bpy.context.view_layer.update()
        poses.append({n: rig.pose.bones[n].matrix_basis.copy() for n in allowed})
    original.use_fake_user = True
    action = bpy.data.actions.new(v.ACTION)
    action.use_fake_user = True
    rig.animation_data.action = action
    for frame, pose in enumerate(poses, 1):
        for n, matrix in pose.items():
            pb = rig.pose.bones[n]; pb.matrix_basis = matrix
            if n in v.SETUP['controls'].values():
                pb.rotation_mode='XYZ'; pb.keyframe_insert('rotation_euler', frame=frame, group=n)
            else:
                pb.rotation_mode='QUATERNION'
                for prop in ('location','rotation_quaternion','scale'):
                    pb.keyframe_insert(prop, frame=frame, group=n)
    for f in action_curves(action):
        for k in f.keyframe_points: k.interpolation='LINEAR'
    scene=bpy.context.scene
    scene.frame_start=1;scene.frame_end=FRAMES;scene.render.fps=FPS
    scene.frame_set(1)
    for name, h in meshes.items(): assert team_cloth_r29.geometry_digest(bpy.data.objects[name])==h, name
    for name, h in materials.items(): assert idle_padded_r6.material_signature(bpy.data.materials[name])==h, name
    candidate=v.OUT/'_work/Border_Rider_Mounted_Lance_Salute_R52_DRAFT.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate), compress=True)
    receipt=dict(source=str(source),source_sha256=source_row['candidate_sha256'],candidate=str(candidate),
        candidate_sha256=base.sha(candidate),action=v.ACTION,frame_range=[1,FRAMES],fps=FPS,
        reference=provenance,source_pose=snapshot,allowed_bones=list(allowed),
        mesh_hashes=meshes,material_hashes=materials,author_review='pending',installed=False,
        scope='New four-second lance salute; two donor-coordinated lifts; grounded horse/seat/legs and original hands preserved.',
        limitations=['No mounted victory donor available; adapted human dance body rhythm is a draft.',
                     'Horse Archer carrier has no native victory block; later exact-tagged mapping required.',
                     'No sprites exported or game installed.'])
    (v.OUT/'build_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    assert base.sha(source)==source_row['candidate_sha256']
    print('## R52 baked mounted salute',candidate,flush=True)

def check():
    receipt=json.loads((v.OUT/'build_receipt.json').read_text())
    assert base.sha(Path(bpy.data.filepath))==receipt['candidate_sha256']
    rig=bpy.data.objects[base.br.RIG]
    assert rig.animation_data.action.name==v.ACTION
    bpy.context.scene.frame_set(1)
    v.jab.r.jab.controls.validate_structure(rig,v.SETUP)
    fist_ids, fist0=v.jab.build.fist_local(rig)
    unchanged=set(receipt['source_pose'])-set(receipt['allowed_bones'])
    spear=bpy.data.objects['BR_Spear']
    board=bpy.data.objects['BR_Sentinel_Shield_chi_rho']
    hand0=v.jab.build.matrices(rig,['hand_r','lowerarm_l'])
    weapon_local=(rig.matrix_world@hand0['hand_r']).inverted()@spear.matrix_world
    shield_local=(rig.matrix_world@hand0['lowerarm_l']).inverted()@board.matrix_world
    horse=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render
           and o.name.startswith(('Kenchoo_','BR_Tack','BR_R30_','BR_R31_'))]
    assert horse and sum(len(o.data.vertices) for o in horse)>100
    fixed_horse={o.name:base.hc.ac.world_mesh(o)[0].copy() for o in horse}
    outfit_names=json.loads((v.jab.build.OUT/'rig_checks.json').read_text())['visible_outfit_binding']
    outfit=[bpy.data.objects[r['object']] for r in outfit_names]
    shields=list(board.children)
    rows=[]; matrices=[]
    for k in range(2*FRAMES-1):
        bpy.context.scene.frame_set(1+k//2,subframe=.5 if k%2 else 0)
        for n in unchanged:
            assert np.max(np.abs(np.array(rig.pose.bones[n].matrix_basis)-np.array(receipt['source_pose'][n])))<5e-6,(k,n)
        for n in receipt['allowed_bones']:
            b=rig.pose.bones[n]
            assert (b.matrix_basis.translation-Matrix(receipt['source_pose'][n]).translation).length<5e-6,(k,n,'translation')
            assert (b.matrix_basis.to_scale()-Matrix(receipt['source_pose'][n]).to_scale()).length<5e-6,(k,n,'stretch')
        ids, points=v.jab.build.fist_local(rig)
        assert ids==fist_ids
        fist_error=float(np.max(np.abs(points-fist0)))
        assert fist_error<5e-6,(k,'fist changed',fist_error)
        m=v.jab.build.matrices(rig,['upperarm_r','lowerarm_r','hand_r','lowerarm_l','spine_03'])
        prop_error=float(np.max(np.abs(np.array(spear.matrix_world)-np.array(rig.matrix_world@m['hand_r']@weapon_local))))
        shield_error=float(np.max(np.abs(np.array(board.matrix_world)-np.array(rig.matrix_world@m['lowerarm_l']@shield_local))))
        assert prop_error<5e-6 and shield_error<5e-6,(k,'mount drift')
        for o in horse:
            assert np.max(np.abs(base.hc.ac.world_mesh(o)[0]-fixed_horse[o.name]))<5e-6,(k,o.name,'horse drift')
        grip=(rig.matrix_world@m['hand_r']@v.SOCKET).translation
        axis=spear.matrix_world.to_3x3().col[2].normalized()
        wrist=(rig.matrix_world@m['hand_r']).translation
        wrist_gap=(wrist-grip).cross(axis).length
        assert wrist_gap>.05,(k,'shaft near wrist',wrist_gap)
        # Sample relevant actual shaft contacts; grip contact with cupped fingers
        # is intended. The bound sleeve and whole visible horse remain included.
        overlaps={}
        if k%4==0 or k in (36,132,192):
            tree=base.bm.tree_of([spear])
            overlaps={o.name:base.bm.crossings([o],tree) for o in horse+outfit+shields}
            assert sum(overlaps.values())==0,(k,'shaft collision',overlaps)
        metrics=v.jab.build.inspect(rig,{n:Vector(x) if isinstance(x,list) else x for n,x in v.CAL.items()},v.SETUP)
        rows.append(dict(frame=1+k/2,fist_error_m=fist_error,spear_mount_error=prop_error,shield_mount_error=shield_error,
            wrist_shaft_gap_m=wrist_gap,grip=list(grip),shaft=list(axis),shaft_triangle_pairs=overlaps,**metrics))
        matrices.append({n:m[n].copy() for n in ('upperarm_r','lowerarm_r','hand_r','spine_03')})
    def angle(a,b):
        x=math.degrees(a.to_quaternion().rotation_difference(b.to_quaternion()).angle)
        return min(x,360-x)
    speed=max(max(angle(a[n],b[n]) for n in a)*FPS*2 for a,b in zip(matrices,matrices[1:]))
    closure=max(angle(matrices[0][n],matrices[-1][n]) for n in matrices[0])
    assert speed<400,('abrupt motion',speed)
    assert closure<.1,('open loop',closure)
    for name,h in receipt['mesh_hashes'].items():assert team_cloth_r29.geometry_digest(bpy.data.objects[name])==h,name
    for name,h in receipt['material_hashes'].items():assert idle_padded_r6.material_signature(bpy.data.materials[name])==h,name
    bpy.context.scene.frame_set(1)
    (v.OUT/'saved_checks.json').write_text(json.dumps(dict(samples=rows,maximum_joint_speed_deg_s=speed,
        loop_closure_deg=closure,protected_bones=len(unchanged),right_fist_vertices=len(fist_ids),
        coverage='193 fresh-saved half-frame pose/grip/mount/horse samples; 49 shaft-vs-horse/outfit/shield triangle tests. '
                 'Existing native joint guards retained. No complete body self-collision or continuous contact certificate.'),indent=2),encoding='utf-8')
    print('## R52 saved check',len(rows),'samples; max joint speed',speed,flush=True)

def render():
    receipt=json.loads((v.OUT/'build_receipt.json').read_text())
    assert base.sha(Path(bpy.data.filepath))==receipt['candidate_sha256']
    assert (v.OUT/'saved_checks.json').exists()
    base.rs.setup_render(base.CFG,16)
    base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('Mounted_Victory_Review')
    cameras={'game':(-.45,1,-math.tan(math.radians(30))),
             'shield_side':(-1,1,-.18),'weapon_side':(1,1,-.18)}
    for name, direction in cameras.items():
        for frame in range(1,97,2):
            bpy.context.scene.frame_set(frame)
            base.hc.gk.aim_camera(cam,(0,-.06,1.76),direction,4.40)
            dest=v.OUT/'_work/frames'/name/f'{frame:03d}.png'
            dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(440,440))
        print('## R52 rendered',name,flush=True)

if __name__=='__main__':
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'build'
    {'build':build,'check':check,'render':render}[mode]()
