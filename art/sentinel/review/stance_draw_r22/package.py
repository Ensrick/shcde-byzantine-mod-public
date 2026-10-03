"""Clean native whole-body candidate with retained source scenes and local flex adapter."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r22_motion_package',HERE/'motion.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);c=m.c
sp=importlib.util.spec_from_file_location('r22_preservation',HERE.parent/'border_shot_r20/package.py');old=importlib.util.module_from_spec(sp);sp.loader.exec_module(old);p=old.p
CANDIDATE=HERE/'Sentinel_Full_Body_Flex_Bow_R22.blend';ACTION='Sentinel_Full_Body_Flex_Bow_R22'
def mounts():return old.mounts()
def action_hash(action):
    """Same historical digest schema, reading key arrays in bulk."""
    curves=list(action.fcurves) if action.is_action_legacy else [fc for layer in action.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
    labels={item.value:item.identifier for item in bpy.types.Keyframe.bl_rna.properties['interpolation'].enum_items}
    result=[]
    for fc in curves:
        count=len(fc.keyframe_points);arrays=[]
        for prop in ('co','handle_left','handle_right'):
            data=np.empty(count*2,dtype=np.float64);fc.keyframe_points.foreach_get(prop,data);arrays.append(data.reshape(-1,2).tolist())
        modes=np.empty(count,dtype=np.int32);fc.keyframe_points.foreach_get('interpolation',modes)
        result.append([fc.data_path,fc.array_index,[[a,b,d,labels[int(mode)]] for a,b,d,mode in zip(*arrays,modes)]])
    return c.shot.current.h.render.digest(result)
def hash_probe():
    receipt=json.loads((HERE/'preservation.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(c.SOURCE))
    fresh={a.name:action_hash(a) for a in bpy.data.actions}
    assert fresh==receipt['original_actions'],'Bulk key digest differs from historical schema'
    c.write('bulk_hash_equivalence.json',{'source_sha256':c.shot.sha(c.SOURCE),'original_action_count':len(fresh),'all_source_action_digests_equal_original_per_key_reader':True})
    print('## R22 bulk RNA schema identical for every source action',len(fresh),flush=True)
def build():
    audit=json.loads((HERE/'audit.json').read_text());mechanics=json.loads((HERE/'mechanics.json').read_text())
    assert audit['frames_sha256']==c.shot.sha(HERE/'frames.json')
    assert audit['contacts_pass'] and audit['mechanics_pass'] and audit['fixed_grip_pass']
    assert all(sum(sum(x.values()) for x in f['prop_surface_pairs_outside_12cm_grips'].values())==0 for f in audit['phases'])
    support=json.loads((HERE/'support_audit.json').read_text())
    assert support['frames_sha256']==c.shot.sha(HERE/'frames.json')
    assert support['sole_min_all_m']>=-.00001 and support['loop_connected_max_m']<.00002
    assert support['full_draw_before_after']['ankle_separation_m'][1]>.50 and support['left_step_travel_m']>.20
    assert max(support['planted_ankle_max_drift_m'].values())<.00002
    bpy.ops.wm.open_mainfile(filepath=str(c.SOURCE))
    baseline=c.shot.snapshot();materials=p.materials();actions={a.name:action_hash(a) for a in bpy.data.actions};attachments=mounts()
    rig=bpy.data.objects[c.br.RIG];original_action=rig.animation_data.action;original_frame=bpy.context.scene.frame_current
    pose={b.name:b.matrix_basis.copy() for b in rig.pose.bones};fs=m.frames(type('Rig',(),{'rig':rig})())
    action=bpy.data.actions.new(ACTION);action.use_fake_user=True;rig.animation_data.action=action
    starts={}
    for i,phase in enumerate(c.a.DONOR['shot_table']):
        t=i*2+1;starts.setdefault(str(phase),t)
        for n,basis in fs[phase-1]['pose'].basis().items():
            b=rig.pose.bones[n];b.matrix_basis=basis
            for path in ('location','rotation_quaternion' if b.rotation_mode=='QUATERNION' else 'rotation_euler','scale'):b.keyframe_insert(path,frame=t,group=n)
        for side in ('upper','lower'):
            prop='R22_'+side+'_bow_bend';rig[prop]=mechanics['frames'][phase-1]['bow'][side]['bend_radians'];rig.keyframe_insert(data_path='["'+prop+'"]',frame=t,group='R22_Bow_Adapter')
        rig['R22_phase']=phase;rig.keyframe_insert(data_path='["R22_phase"]',frame=t,group='R22_Bow_Adapter')
    for fc in action.fcurves:
        for k in fc.keyframe_points:k.interpolation='CONSTANT'
    action['source']='Immutable Sentinel R21 geometry/actions; R20 diagnostic path, widened stance, supported step and deeper whole-arm draw'
    action['review']='R22 pending author visual review; source cadence 1.95 seconds; local bow flex/dressing adapter required'
    action['phase_starts']=json.dumps(starts);rig['R22_string_portion_lengths_m']=json.dumps(mechanics['selection']['string_portion_lengths_m'])
    rig.animation_data.action=original_action;bpy.context.scene.frame_set(original_frame)
    for n,basis in pose.items():rig.pose.bones[n].matrix_basis=basis
    bpy.context.view_layer.update();current=c.shot.snapshot()
    assert current['meshes']==baseline['meshes'] and current['rest_bones']==baseline['rest_bones']
    assert p.materials()==materials and mounts()==attachments
    assert {a.name:action_hash(a) for a in bpy.data.actions if a.name!=ACTION}==actions
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),check_existing=False)
    c.write('preservation.json',{'source_sha256':c.shot.sha(c.SOURCE),'candidate_sha256':c.shot.sha(CANDIDATE),'baseline':baseline,
                              'materials':materials,'mounts':attachments,'original_actions':actions,'new_action':ACTION,'phase_starts':starts})
def fresh():
    receipt=json.loads((HERE/'preservation.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE));snap=c.shot.snapshot()
    assert snap['meshes']==receipt['baseline']['meshes'] and snap['rest_bones']==receipt['baseline']['rest_bones']
    assert p.materials()==receipt['materials'] and mounts()==receipt['mounts']
    assert {a.name:action_hash(a) for a in bpy.data.actions if a.name!=ACTION}==receipt['original_actions']
    rig=bpy.data.objects[c.br.RIG];rig.animation_data.action=bpy.data.actions[ACTION];fs=m.frames(type('Rig',(),{'rig':rig})());maxerror=0.;scalarerror=0.;digiterror=0.
    mechanics=json.loads((HERE/'mechanics.json').read_text())
    source=json.loads((HERE.parent/'border_shot_r20/frames.json').read_text())['frames']
    for f in fs:
        bpy.context.scene.frame_set(receipt['phase_starts'][str(f['phase'])]);bpy.context.view_layer.update()
        maxerror=max(maxerror,max(abs(rig.pose.bones[n].matrix[i][j]-mat[i][j]) for n,mat in f['pose'].m.items() for i in range(4) for j in range(4)))
        assert rig['R22_phase']==f['phase']
        for side in ('upper','lower'):
            scalarerror=max(scalarerror,abs(rig['R22_'+side+'_bow_bend']-mechanics['frames'][f['phase']-1]['bow'][side]['bend_radians']))
        for n in source[f['phase']-1]['basis']:
            if n.startswith(('index_','middle_','ring_','pinky_','thumb_')):
                digiterror=max(digiterror,max(abs(rig.pose.bones[n].matrix_basis[i][j]-source[f['phase']-1]['basis'][n][i][j]) for i in range(4) for j in range(4)))
    assert maxerror<2e-5,maxerror
    assert scalarerror<1e-6 and digiterror<2e-5,(scalarerror,digiterror)
    assert json.loads(rig['R22_string_portion_lengths_m'])==mechanics['selection']['string_portion_lengths_m']
    c.write('saved_scene_audit.json',{'candidate_sha256':c.shot.sha(CANDIDATE),'fresh_reopen':True,'protected_geometry_materials_weights_uvs_rest_mounts_and_old_actions_preserved':True,'native_matrix_max_error':maxerror,'phases':32,'native_bow_scalar_controls_verified':True,'native_bow_scalar_max_error':scalarerror,'original_digit_local_max_error':digiterror,'vendor_meshes_saved':False})
def clips():
    c.a.r18.CANDIDATE=CANDIDATE;sen=c.setup();m.flex_setup(sen);fs=m.frames(sen)
    front=sen.H.to_3x3()@sen.chest_front(fs[20]['pose']);zero=-90-math.degrees(math.atan2(front.y,front.x))
    for f in fs:
        for name,turn in [('close',45),('front',zero),('side',zero+90)]:m.render(sen,f,name,turn)
        m.render(sen,f,'game',45,native=True)
        hidden=sen.review_shield+[sen.quiver,bpy.data.objects['Hip_Quiver_Strap']]
        for obj in hidden:obj.hide_render=True
        m.render(sen,f,'unobstructed',zero)
        for obj in hidden:obj.hide_render=False
        print('## R22 rendered',f['phase'],flush=True)
    c.write('review_inputs.json',{'candidate_sha256':c.shot.sha(CANDIDATE),'frames_sha256':c.shot.sha(HERE/'frames.json'),
                                'source_inputs':c.shot.inputs(),'review_helpers_sha256':{p.name:c.shot.sha(p) for p in HERE.glob('*.py')},
                                'coverage':'All 32 motion phases: current equipped close/front/side, unobstructed chain and atlas camera/light/tint. Fixed-string bow geometry; source review cadence 1.95 seconds.','author_review':'pending','installed':False})
if __name__=='__main__':{'build':build,'fresh':fresh,'clips':clips,'hash_probe':hash_probe}[sys.argv[sys.argv.index('--')+1]]()
