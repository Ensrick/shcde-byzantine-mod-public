"""Bake a low mounted second jab on the protected R44 arm; review only."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import low_jab_r45 as jab
build=jab.build;controls=jab.controls;base=jab.base;OUT=jab.OUT
FRAMES=49;FPS=24
ACTION='Border_Rider_Low_Second_Jab_R45_REVIEW'

def ease(t):return t*t*(3-2*t)

def donor_at(rows,t):
    i=min(9,int(t));w=t-i
    a,b=rows[i],rows[i+1]
    return {'hand':a['hand'].lerp(b['hand'],w),'elbow':a['elbow']*(1-w)+b['elbow']*w,
            'chest':a['chest'].to_quaternion().slerp(b['chest'].to_quaternion(),w).to_matrix()}

def signature(obj):
    return {'geometry':build.geometry(obj),'materials':[build.persistent_material(m) for m in obj.data.materials]}

def setup_scene():
    source=json.loads((build.OUT/'rig_checks.json').read_text(encoding='utf-8'))
    assert base.sha(Path(bpy.data.filepath))==source['candidate_sha256']
    # R44 deliberately retains some unused equipment materials. Blender drops
    # zero-user blocks on Save As unless pinned; retain them for the next reopen.
    for name in source['persistent_material_signatures']:
        bpy.data.materials[name].use_fake_user=True
    rig=bpy.data.objects[base.br.RIG];rig.animation_data.action=None
    controls.validate_structure(rig,source['setup'])
    torso=rig.pose.bones['spine_02'];torso_base=torso.matrix.copy()
    shield=bpy.data.objects['BR_Chi_Rho_Shield_Arm']
    held=build.matrices(rig,['lowerarm_l'])['lowerarm_l']
    shield_local=(rig.matrix_world@held).inverted()@shield.matrix_world
    jab.bone_mount(shield,rig,'lowerarm_l',shield_local)
    socket=base.br.load_grip()['r']['socket'].copy()
    tilted=Matrix.Rotation(math.radians(-35),4,'X')@socket;tilted.translation=socket.translation;socket=tilted
    spear=bpy.data.objects['BR_Spear'];spear.hide_render=False
    spear_local=socket@Matrix.Translation((0,0,-build.old.ba.SPEAR_GRIP))
    jab.bone_mount(spear,rig,'hand_r',spear_local)
    bpy.data.objects['BR_Spear_Strap'].hide_render=True
    actor=jab.Arm(rig,source['setup'],socket)
    return source,rig,torso,torso_base,actor,socket,shield_local,spear_local

def torso_pose(torso,baseline,delta):
    q=Quaternion().slerp(delta,.25)
    torso.matrix=Matrix.Translation(baseline.translation)@q.to_matrix().to_4x4()@baseline.to_3x3().to_4x4()
    bpy.context.view_layer.update()

def build_action(source,rig,torso,torso_base,actor):
    donor,provenance=jab.donor_samples();seed=np.array([-15,15,-5,82,-58,0,0.])
    donor0=donor[0]['chest'];ready=Vector((-.35,-.40,1.65));back=Vector((-.35,-.32,1.65));reach=Vector((-.36,-.70,1.69))
    torso_pose(torso,torso_base,Quaternion())
    x_ready,ready_report=actor.solve(ready,build.matrices(rig,[actor.parent])[actor.parent],seed,80)
    keys=[]
    # Sample the donor's coordinated extension/recovery, then solve only bounded
    # whole-arm controls into the low mounted corridor. No independent fingers.
    for i in range(11):
        d=donor[i];delta=(d['chest']@donor0.inverted()).to_quaternion()
        torso_pose(torso,torso_base,delta)
        if i<=4:
            w=max(0,min(1,(donor[0]['hand'].y-d['hand'].y)/(donor[0]['hand'].y-donor[4]['hand'].y)))
            target=back.lerp(reach,w);flex=100+(30-100)*w
        else:
            w=max(0,min(1,(d['hand'].y-donor[4]['hand'].y)/(donor[10]['hand'].y-donor[4]['hand'].y)))
            target=reach.lerp(ready,w);flex=30+(80-30)*w
        if i==10:x,rep=x_ready.copy(),ready_report
        else:x,rep=actor.solve(target,build.matrices(rig,[actor.parent])[actor.parent],seed,flex)
        # A common seed prevents accumulated branch drift; interpolation is baked
        # densely so the native constraints, rather than a callback, play the jab.
        keys.append({'donor_frame':i,'controls':x.tolist(),'chest_delta':list(delta),'metrics':rep})
    action=bpy.data.actions.new(ACTION);rig.animation_data_create();rig.animation_data.action=action
    for frame in range(1,FRAMES+1):
        if frame<=7:
            w=ease((frame-1)/6);x=x_ready*(1-w)+np.array(keys[0]['controls'])*w;delta=Quaternion()
        elif frame<=17:
            t=4*(frame-7)/10;i=min(3,int(t));w=t-i
            x=np.array(keys[i]['controls'])*(1-w)+np.array(keys[i+1]['controls'])*w
            delta=Quaternion(keys[i]['chest_delta']).slerp(Quaternion(keys[i+1]['chest_delta']),w)
        elif frame<=20:
            x=np.array(keys[4]['controls']);delta=Quaternion(keys[4]['chest_delta'])
        elif frame<=43:
            t=4+6*(frame-20)/23;i=min(9,int(t));w=t-i
            x=np.array(keys[i]['controls'])*(1-w)+np.array(keys[i+1]['controls'])*w
            delta=Quaternion(keys[i]['chest_delta']).slerp(Quaternion(keys[i+1]['chest_delta']),w)
        else:x=x_ready;delta=Quaternion()
        # Do not evaluate an already-keyed frame before applying the new request.
        actor.apply(x);torso_pose(torso,torso_base,delta)
        for n in source['setup']['controls'].values():
            rig.pose.bones[n].keyframe_insert('rotation_euler',frame=frame,group=n)
        torso.rotation_mode='QUATERNION'
        for prop in ('location','rotation_quaternion','scale'):torso.keyframe_insert(prop,frame=frame,group=torso.name)
    # Blender 4.4 layered actions: use the owner's slot channelbag.
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for kp in fc.keyframe_points:kp.interpolation='LINEAR'
    bpy.context.scene.render.fps=FPS;bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=FRAMES
    bpy.context.scene.frame_set(1)
    return keys,provenance

def arm_skin_region(rig):
    obj=bpy.data.objects[base.warrior.ARMS]
    groups={g.index:g.name for g in obj.vertex_groups}
    # Separate wrist/forearm from permitted contact with the baked curled fingers.
    selected=[v.index for v in obj.data.vertices if sum(g.weight for g in v.groups
               if groups[g.group] in ('lowerarm_r','ANAT_R44_R_Forearm_Twist'))>.8]
    assert len(selected)>50,'Empty forearm/wrist skin selection'
    return obj,selected

def check_action(source,rig,socket,shield_local,spear_local):
    cal={k:Vector(v) if isinstance(v,list) else v for k,v in source['calibration'].items()}
    controls.validate_structure(rig,source['setup'])
    for name,h in source['protected_meshes'].items():assert build.geometry(bpy.data.objects[name])==h,name
    for name,h in source['persistent_material_signatures'].items():assert build.persistent_material(bpy.data.materials[name])==h,name
    bpy.context.scene.frame_set(1)
    fixed_names=['pelvis','thigh_r','calf_r','foot_r','thigh_l','calf_l','foot_l']
    fixed={n:m.copy() for n,m in build.matrices(rig,fixed_names).items()}
    # Every visible horse/tack mesh is tested; caches hidden in R44 are excluded.
    horse=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render
           and o.name.startswith(('Kenchoo_','BR_Tack','BR_R30_','BR_R31_'))]
    spear=bpy.data.objects['BR_Spear'];shield=bpy.data.objects['BR_Chi_Rho_Shield_Arm']
    # Explicit live outfit names, rather than permissive exclusion of the arm.
    outfit=[bpy.data.objects[x['object']] for x in source['visible_outfit_binding']]
    fixed_geometry={o.name:base.hc.ac.world_mesh(o)[0].copy() for o in horse}
    assert len(horse)>=1 and sum(len(v) for v in fixed_geometry.values())>100,'Empty horse selection'
    arm_obj,arm_ids=arm_skin_region(rig);records=[];transforms=[]
    for k in range(2*FRAMES-1):
        bpy.context.scene.frame_set(1+k//2,subframe=.5 if k%2 else 0)
        metrics=build.inspect(rig,cal,source['setup'])
        ids,coords=build.fist_local(rig);assert ids==source['right_fist_baseline']['ids']
        fist_error=float(np.max(np.abs(coords-np.array(source['right_fist_baseline']['hand_local_coordinates']))))
        assert fist_error<4e-6,('Changed fist',k,fist_error)
        m=build.matrices(rig,['upperarm_r','lowerarm_r','hand_r','lowerarm_l']+fixed_names)
        for n in fixed_names:assert np.max(np.abs(np.array(m[n])-np.array(fixed[n])))<4e-6,('Seat or leg drift',n,k)
        for o in horse:assert np.max(np.abs(base.hc.ac.world_mesh(o)[0]-fixed_geometry[o.name]))<4e-6,('Horse drift',o.name,k)
        expected=rig.matrix_world@m['hand_r']@spear_local
        prop_error=float(np.max(np.abs(np.array(spear.matrix_world)-np.array(expected))))
        assert prop_error<4e-6,('Spear slipped off socket',k,prop_error)
        expected_shield=rig.matrix_world@m['lowerarm_l']@shield_local
        assert np.max(np.abs(np.array(shield.matrix_world)-np.array(expected_shield)))<4e-6,('Shield slipped',k)
        grip=(rig.matrix_world@m['hand_r']@socket).translation
        axis=spear.matrix_world.to_3x3().col[2].normalized();wrist=(rig.matrix_world@m['hand_r']).translation
        wrist_gap=(wrist-grip).cross(axis).length
        assert wrist_gap>.05,('Shaft through wrist',k,wrist_gap)
        palm=(m['hand_r'].to_3x3()@jab.Arm(rig,source['setup'],socket).palm).normalized()
        assert -palm.z>.78,('Palm turned under spear',k,list(palm))
        # Triangle checks on actual evaluated horse and sleeve surfaces. The only
        # intentional shaft contact region is the hand's original palm/fingers.
        tree=base.bm.tree_of([spear])
        overlaps={o.name:base.bm.crossings([o],tree) for o in horse+outfit+[shield]}
        arm_world,arm_tris=base.hc.ac.world_mesh(arm_obj)
        near=np.linalg.norm(arm_world-wrist,axis=1)<.025
        wrist_tris=arm_tris[np.any(near[arm_tris],axis=1)]
        assert len(wrist_tris)>10,'Empty wrist skin geometry'
        wrist_tree=BVHTree.FromPolygons(arm_world.tolist(),wrist_tris.tolist(),all_triangles=True)
        wrist_pairs=len(tree.overlap(wrist_tree))
        assert wrist_pairs==0,('Spear crossed wrist skin',k,wrist_pairs)
        assert sum(overlaps.values())==0,('Spear clipping visible meshes',k,overlaps)
        records.append({'frame':1+k/2,'fist_error_m':fist_error,'prop_matrix_error':prop_error,
                        'wrist_shaft_gap_m':wrist_gap,'palm_down_dot':-palm.z,'grip':list(grip),
                        'spear_mesh_crossings':overlaps,'wrist_triangles':len(wrist_tris),
                        'wrist_crossings':wrist_pairs,**metrics})
        transforms.append({n:m[n].copy() for n in ('upperarm_r','lowerarm_r','hand_r')})
    def deg(a,b):
        v=math.degrees(a.to_quaternion().rotation_difference(b.to_quaternion()).angle)
        return min(v,360-v)
    speeds=[max(deg(a[n],b[n]) for n in a)*FPS*2 for a,b in zip(transforms,transforms[1:])]
    closure=max(deg(transforms[0][n],transforms[-1][n]) for n in transforms[0])
    assert closure<.05,('Open loop',closure)
    assert max(speeds)<700,('Abrupt joint jump',max(speeds))
    shoulder_motion=max(deg(transforms[0]['upperarm_r'],x['upperarm_r']) for x in transforms)
    assert shoulder_motion>25,'Only the forearm moved'
    travel=max(x['grip'][1] for x in records)-min(x['grip'][1] for x in records)
    assert travel>.3,'No full jab reach'
    bpy.context.scene.frame_set(1)
    return {'samples':records,'selected_horse_meshes':[o.name for o in horse],
            'selected_live_outfit_meshes':[o.name for o in outfit],'selected_forearm_vertices':len(arm_ids),
            'max_joint_rotation_speed_deg_s':max(speeds),'fixture_speed_limit_deg_s':700,
            'loop_closure_deg':closure,'upper_arm_excursion_deg':shoulder_motion,'jab_travel_m':travel,
            'scope':'Sampled native right-arm anatomy, unchanged cupped fist, fixed seat/horse, rigid grip and shaft/visible horse/outfit/wrist clearance. Not a universal whole-body anatomical certification.'}

def render_review():
    base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2;cam=base.hc.gk.ensure_camera('R45_Second_Jab_Review')
    views=[('side',Vector((1,0,-.06)),Vector((-.22,-.5,1.7)),2.3,(640,640)),
           ('threequarter',Vector((1,1,-.12)),Vector((-.15,-.45,1.75)),2.3,(640,640)),
           ('full_horse',base.hc.GAME_DIR,Vector((0,-.3,1.40)),5.0,(640,640))]
    for view,d,target,scale,size in views:
        for frame in range(1,FRAMES+1,2):
            bpy.context.scene.frame_set(frame);base.hc.gk.aim_camera(cam,target,d,scale)
            dest=OUT/'frames'/view/f'{frame:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,size)
        print('## R45 rendered',view,flush=True)
    for view,d in [('front',(0,1,-.08)),('back',(0,-1,-.08)),('side_unobstructed',(1,0,-.06))]:
        shield=bpy.data.objects['BR_Chi_Rho_Shield_Arm'];hide=shield.hide_render
        if view=='side_unobstructed':shield.hide_render=True
        for frame in (7,17):
            bpy.context.scene.frame_set(frame)
            base.hc.gk.aim_camera(cam,Vector((-.22,-.38,1.8)),Vector(d),2.1)
            dest=OUT/'keys'/view/f'{frame:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(640,640))
        shield.hide_render=hide
    bpy.context.scene.frame_set(1)

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    source,rig,torso,torso_base,actor,socket,shield_local,spear_local=setup_scene()
    keys,reference=build_action(source,rig,torso,torso_base,actor)
    checks=check_action(source,rig,socket,shield_local,spear_local)
    dest=OUT/'_work/Border_Rider_Low_Second_Jab_R45.blend';dest.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest))
    dependencies={}
    for module in list(sys.modules.values()):
        filename=getattr(module,'__file__',None)
        if filename:
            p=Path(filename).resolve()
            if p.suffix=='.py' and p.is_relative_to(base.REPO) and p.is_file():dependencies[str(p.relative_to(base.REPO))]=base.sha(p)
    recipe={'source_scene':source['candidate_scene'],'source_sha256':source['candidate_sha256'],
            'candidate_scene':str(dest),'candidate_sha256':base.sha(dest),'action':ACTION,'frames':[1,FRAMES],'fps':FPS,
            'reference':reference,'keys':keys,'setup':source['setup'],
            'socket_hand_local':list(map(list,socket)),'spear_hand_local':list(map(list,spear_local)),
            'shield_forearm_local':list(map(list,shield_local)),'socket_rigid_tilt_deg':-35,
            'checks':checks,'recipe_sha256':{str(Path(__file__).relative_to(base.REPO)):base.sha(Path(__file__)),
                                            str(Path(jab.__file__).relative_to(base.REPO)):base.sha(Path(jab.__file__))},
            'loaded_dependency_sha256':dependencies,'blender_version':bpy.app.version_string,
            'author_review':'pending','installed':False,'limitations':['Spear shoulder carry strap hidden while weapon is wielded; original mesh retained.','Review timing only; native carrier retiming follows author approval.','Stationary horse for isolated second-attack review.']}
    (OUT/'build_receipt.json').write_text(json.dumps(recipe,indent=2),encoding='utf-8')
    print('## R45 saved and checked',len(checks['samples']),'samples',flush=True)
    if '--checks-only' not in sys.argv:render_review()

if __name__=='__main__':main()
