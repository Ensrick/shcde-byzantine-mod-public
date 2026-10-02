"""Fresh-open native-constraint/fist tests and forearm-roll proof renders."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_arm_controls_r44 as build
import arm_controls_r44 as control
OUT=build.OUT;base=build.old.base

def main():
    r=json.loads((OUT/'rig_checks.json').read_text(encoding='utf-8'))
    assert Path(bpy.data.filepath).resolve()==Path(r['candidate_scene']).resolve()
    assert base.sha(Path(bpy.data.filepath))==r['candidate_sha256']
    for rel,h in r['recipe_sha256'].items():assert base.sha(base.REPO/rel)==h,rel
    rig=bpy.data.objects[base.br.RIG];setup=r['setup']
    cal={k:Vector(v) if isinstance(v,list) else v for k,v in r['calibration'].items()}
    control.validate_structure(rig,setup)
    for name,h in r['protected_meshes'].items():assert build.geometry(bpy.data.objects[name])==h,name
    for name,h in r['persistent_material_signatures'].items():assert build.persistent_material(bpy.data.materials[name])==h,name
    # The outfit's visible cache must move with the forearm, not just its hidden source.
    live_regions={};movement=[]
    for item in r['visible_outfit_binding']:
        obj=bpy.data.objects[item['object']];names={g.index:g.name for g in obj.vertex_groups}
        selected=[v.index for v in obj.data.vertices if sum(g.weight for g in v.groups
                  if names[g.group] in ('lowerarm_r',setup['controls']['Forearm_Twist']))>.8]
        if selected:live_regions[obj.name]=selected
    assert sum(len(x) for x in live_regions.values())>50,'Empty visible forearm selection'
    rows=[];rotations=[]
    for i in range(49):
        bpy.context.scene.frame_set(1+i//2,subframe=.5 if i%2 else 0)
        metrics=build.inspect(rig,cal,setup)
        ids,coords=build.fist_local(rig);assert ids==r['right_fist_baseline']['ids']
        error=float(np.max(np.abs(coords-np.array(r['right_fist_baseline']['hand_local_coordinates']))))
        assert error<4e-6,('Saved fist changed',i,error)
        rows.append({'half_frame':i,'right_fist_error_m':error,**metrics})
        rotations.append({n:m.to_quaternion() for n,m in build.matrices(rig,['upperarm_r','lowerarm_r','hand_r']).items()})
        if i in (0,24):
            movement.append({n:base.hc.ac.world_mesh(bpy.data.objects[n])[0][ids].copy()
                             for n,ids in live_regions.items()})
    outfit_travel=max(float(np.linalg.norm(movement[1][n]-movement[0][n],axis=1).max()) for n in live_regions)
    assert outfit_travel>.05,('Visible sleeve stayed frozen',outfit_travel)
    # Fixture-specific continuity, not a universal human motion-speed bound.
    speeds=[max(math.degrees(abs(a[n].rotation_difference(b[n]).angle))/.05 for n in a)
            for a,b in zip(rotations,rotations[1:])]
    assert max(speeds)<80,('Joint-test discontinuity',max(speeds))
    closure=max(math.degrees(abs(rotations[0][n].rotation_difference(rotations[-1][n]).angle)) for n in rotations[0])
    assert closure<.1,('Joint-test loop discontinuity',closure)
    # The known rejected animation must fail the same axis/roll diagnostics.
    rejected=json.loads((OUT/'rejected_audit.json').read_text(encoding='utf-8'))['rejected_R43']
    negatives=[x for x in rejected if x['hinge_plane_error_deg']>1 or abs(x['wrist_local_axial_roll_deg'])>1]
    assert len(negatives)==len(rejected)==145
    saved=rig.animation_data.action;rig.animation_data.action=None
    tamper_tests=[]
    fixtures=[(setup['controls']['Wrist'],'Anatomical bounds R44','mute',True),
              (setup['controls']['Elbow_Hinge'],'No joint translation R44','mute',True),
              (setup['controls']['Forearm_Twist'],'No limb stretch R44','max_x',2),
              ('hand_r','Anatomical bounds R44','max_y',2),
              ('lowerarm_r','No joint translation R44','owner_space','WORLD')]
    for bone,label,field,value in fixtures:
        c=rig.pose.bones[bone].constraints[label];original=getattr(c,field);setattr(c,field,value)
        try:control.set_pose(rig,setup)
        except ValueError:tamper_tests.append({'bone':bone,'guard':label,'field':field,'detected':True})
        else:raise AssertionError('Changed constraints accepted: '+bone+' / '+label)
        finally:setattr(c,field,original)
    for roll in (-70,0,70):
        control.set_pose(rig,setup,elbow_flex=75,forearm_roll=roll)
        build.inspect(rig,cal,setup)
    rig.animation_data.action=saved;bpy.context.scene.frame_set(1)
    dependencies={}
    for module in list(sys.modules.values()):
        filename=getattr(module,'__file__',None)
        if not filename:continue
        path=Path(filename).resolve()
        if path.suffix=='.py' and path.is_relative_to(base.REPO) and path.is_file():
            dependencies[str(path.relative_to(base.REPO))]=base.sha(path)
    (OUT/'saved_checks.json').write_text(json.dumps({'scene_sha256':r['candidate_sha256'],
        'recipe_sha256':r['recipe_sha256'],'half_frame_checks':rows,'rejected_R43_failures':len(negatives),
        'disabled_guard_detected':True,'constraint_tamper_tests':tamper_tests,
        'diagnostic_continuity':{'samples':49,'max_rotation_speed_deg_s':max(speeds),
                               'fixture_limit_deg_s':80,'loop_closure_deg':closure},
        'visible_forearm_check':{'selected_vertices':sum(len(x) for x in live_regions.values()),
                                'max_movement_between_flex45_and90_m':outfit_travel},
        'verifier_sha256':base.sha(Path(__file__)),
        'loaded_dependency_sha256':dependencies,'blender_version':bpy.app.version_string,
        'author_review':'pending','scope':r['scope']},indent=2),encoding='utf-8')
    print('## R44 fresh-open checks',len(rows),'rejected R43 samples',len(negatives),flush=True)
    if '--checks-only' in sys.argv:return
    base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2;cam=base.hc.gk.ensure_camera('R44_saved_proofs')
    # Standalone game-camera joint-test loop, without changing any unit action.
    for i in range(1,25,2):
        bpy.context.scene.frame_set(i)
        base.hc.gk.aim_camera(cam,Vector((0,0,1.45)),base.hc.GAME_DIR,4.7)
        dest=OUT/'frames/game'/f'{i:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
        base.hc.gk.render_png(cam,dest,(480,480))
    rig.animation_data.action=None
    proofs=[]
    for roll in (-35,0,35):
        control.set_pose(rig,setup,elbow_flex=75,forearm_roll=roll)
        for view,d in [('side',(1,0,-.06)),('threequarter',(1,1,-.12))]:
            base.hc.gk.aim_camera(cam,Vector((-.15,-.28,1.76)),Vector(d),1.65)
            dest=OUT/'forearm_proof'/view/f'{roll:+03d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(640,640))
        proofs.append({'forearm_roll_deg':roll,**build.inspect(rig,cal,setup)})
    rig.animation_data.action=saved;bpy.context.scene.frame_set(1)
    # Whole arm from behind, plus views with the shield hidden for inspection.
    shield=bpy.data.objects['BR_Chi_Rho_Shield_Arm'];original_visibility=shield.hide_render
    for view,d,hidden in [('back',(0,-1,-.08),False),
                          ('front_unobstructed',(0,1,-.08),True),
                          ('side_unobstructed',(1,0,-.06),True)]:
        shield.hide_render=hidden
        base.hc.gk.aim_camera(cam,Vector((-.15,-.28,1.76)),Vector(d),1.65)
        dest=OUT/'joint_proof'/f'{view}.png';dest.parent.mkdir(parents=True,exist_ok=True)
        base.hc.gk.render_png(cam,dest,(640,640))
    shield.hide_render=original_visibility
    (OUT/'forearm_proofs.json').write_text(json.dumps(proofs,indent=2),encoding='utf-8')
    print('## R44 saved-file proof renders complete',flush=True)

if __name__=='__main__':main()
