"""Native preservation package: copied exact motion, scoped RAM bow recipe."""
import importlib.util,json,sys
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r29_common',HERE/'common.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);c=m.c
native=m.sample
def state():
    return {'assets':m.pk.protected_snapshot(),'materials':m.pk.p.materials(),'mounts':m.pk.old.mounts(),
            'actions':{a.name:m.pk.old.action_hash(a) for a in bpy.data.actions if a.name!=m.ACTION}}
def build():
    bpy.ops.wm.open_mainfile(filepath=str(m.SOURCE));before=state()
    original=bpy.data.actions[m.SOURCE_ACTION];action=original.copy();action.name=m.ACTION;action.use_fake_user=True
    action['source_sha256']=c.shot.sha(m.SOURCE);action['bow_deformation_recipe_sha256']=c.shot.sha(HERE/'bow.py')
    action['review']='R29 progressive working-recurve opening; exact saved R28 body/props/time; RAM gear renderer adapter required; author review pending'
    assert m.pk.old.action_hash(original)==m.pk.old.action_hash(action),'Body/prop keys changed'
    assert state()==before,'Protected native source changed'
    bpy.ops.wm.save_as_mainfile(filepath=str(m.CANDIDATE),check_existing=False)
    m.write('preservation.json',{'source_sha256':c.shot.sha(m.SOURCE),'candidate_sha256':c.shot.sha(m.CANDIDATE),'baseline':before,'new_action':m.ACTION,'fps':60,'frame_count':236,'duration_s':235/60,'phase_times_s':json.loads((HERE.parent/'upward_shot_r28/preservation.json').read_text())['phase_times_s'],'aim_start_s':2.05,'aim_end_s':2.65,'bow_recipe_sha256':c.shot.sha(HERE/'bow.py'),'vendor_meshes_saved':False})
    print('## R29 copied complete native motion; all prior actions/assets retained',flush=True)
def fresh():
    receipt=json.loads((HERE/'preservation.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(m.CANDIDATE))
    assert state()==receipt['baseline'],'Native preservation mismatch'
    assert m.pk.old.action_hash(bpy.data.actions[m.SOURCE_ACTION])==m.pk.old.action_hash(bpy.data.actions[m.ACTION]),'Body/prop keys changed'
    assert c.shot.sha(HERE/'bow.py')==receipt['bow_recipe_sha256']
    rig=bpy.data.objects[c.br.RIG]
    matrix_error=0.;controls_error=0.;source_action=bpy.data.actions[m.SOURCE_ACTION];candidate_action=bpy.data.actions[m.ACTION]
    for j in range(471):
        frame=1+j/2
        rig.animation_data.action=source_action;bpy.context.scene.frame_set(int(frame),subframe=frame-int(frame));bpy.context.view_layer.update()
        old_matrices={b.name:b.matrix.copy() for b in rig.pose.bones};old_controls={k:rig[k] for k in rig.keys() if k.startswith('R28_')}
        assert old_controls and old_matrices,'Empty native control or bone selection'
        rig.animation_data.action=candidate_action;bpy.context.scene.frame_set(int(frame),subframe=frame-int(frame));bpy.context.view_layer.update()
        matrix_error=max(matrix_error,max(abs(b.matrix[r][col]-old_matrices[b.name][r][col]) for b in rig.pose.bones for r in range(4) for col in range(4)))
        controls_error=max(controls_error,max([abs(float(rig[k])-float(v)) for k,v in old_controls.items()]+[0.]))
    assert matrix_error<1e-7 and controls_error<1e-7,(matrix_error,controls_error)
    m.write('saved_scene_audit.json',{'candidate_sha256':c.shot.sha(m.CANDIDATE),'source_action_count':len(receipt['baseline']['actions']),'exact_all_body_and_prop_fcurves_preserved':True,'protected_geometry_materials_weights_uvs_rest_mounts_and_old_actions_preserved':True,'fresh_reopen':True,'native_samples':471,'native_matrix_max_error':matrix_error,'control_max_error':controls_error,'vendor_meshes_saved':False})
    print('## R29 fresh exact source motion/assets verified',flush=True)
if __name__=='__main__':{'build':build,'fresh':fresh}[sys.argv[sys.argv.index('--')+1]]()
