"""Causal RED and GREEN through actual saved native animation evaluation."""
import bpy,json,sys,math,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';sys.path[:0]=[str(H),str(R/'art/tools')]
import migrate_c,anim_cookbook as ac
x=json.loads((O/'inventory.json').read_text());b=json.loads((O/'saved_probe_b.json').read_text());z=next(r for r in b['rows'] if r['frame']==26);red=max(abs(z['controls'][k]-z['prekey']['controls'][k]) for k in ['swing_x','swing_z','twist']);assert red>.5
bpy.ops.wm.open_mainfile(filepath=str(R/x['source']),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rig.animation_data.action=None;p=migrate_c.install(rig,x['profile']);sh=rig.pose.bones[p['names']['Shoulder']];before={k:sh[k] for k in ['swing_x','swing_z','twist']};probe=dict(swing_x=math.radians(110),swing_z=math.radians(20),twist=math.radians(45));keys={}
for k in before:keys[(f'pose.bones["{sh.name}"]["{k}"]',0)]=[0,before[k],10,probe[k],20,before[k]]
ac.play(rig,ac.write_keys('Saved property hard-bound regression C',rig,keys));sc.frame_set(10);bpy.context.view_layer.update();matrix=rig.pose.bones['hand_r'].matrix.copy();test=O/'guard_saved_d.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(test),compress=True);bpy.ops.wm.open_mainfile(filepath=str(test),load_ui=False);sc=bpy.context.scene;sc.frame_set(10);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sh=rig.pose.bones[p['names']['Shoulder']];bpy.context.view_layer.update();err=max(abs(sh[k]-probe[k]) for k in probe);matrixerr=max(abs(a-b) for ar,br in zip(matrix,rig.pose.bones['hand_r'].matrix) for a,b in zip(ar,br));assert err<2e-7 and matrixerr<3e-6,(err,matrixerr);migrate_c.validate(rig,p)
old=sh.id_properties_ui('swing_x').as_dict()['max'];sh.id_properties_ui('swing_x').update(max=old+.1)
try:migrate_c.validate(rig,p)
except ValueError:pass
else:raise AssertionError('Altered UI bound admitted')
sh.id_properties_ui('swing_x').update(max=old)
(H/'ATTACK_PROFILE_C.json').write_text(json.dumps(p,indent=2)+'\n');(O/'guard_saved_d.json').write_text(json.dumps({'state':'NATIVE_SAVED_PROPERTY_REGRESSION_PASS','old_B_RED_max_property_error_rad':red,'correct_C_GREEN_max_property_error_rad':err,'saved_hand_matrix_error':matrixerr,'postfreeze_UI_mutation_refused':True,'previous_native_guard_tests':json.loads((O/'guard_regression.json').read_text())['tests'],'source_unchanged':True,'scope':'Actual saved native F-curve control hard bounds; no motion or visual-quality certification.'},indent=2)+'\n');print('SAVED_PROPERTY_RED_GREEN',red,err,matrixerr,flush=True)
