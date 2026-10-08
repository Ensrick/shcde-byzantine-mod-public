import bpy,json
from pathlib import Path
from mathutils import Matrix
R=Path(__file__).absolute().parents[4];O=R/'art/varangian/review/sword_disease_r3';r7=json.loads((R/'art/varangian/review/sword_body_drive_r7/manifest.json').read_text());m=json.loads((O/'manifest.json').read_text());reports={}
for label,path,frame in [('source_R7_guard25',R/'art/varangian/review/sword_body_drive_r7/Varangian_Sword_Horizontal_Drive_R7.blend',25),('R2_guard0',R/'art/varangian/review/sword_disease_r2/Varangian_Sword_Disease_R2.blend',0),('candidate',O/m['candidate'],0)]:
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);bpy.context.scene.frame_set(frame);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];row={}
    for n,mount in r7['mounts'].items():
        bone='hand_r' if n.endswith('Weapon') else ('lowerarm_l' if n.endswith('Shield') else 'spine_03');obj=bpy.data.objects[n];rel=(rig.matrix_world@rig.pose.bones[bone].matrix).inverted()@obj.matrix_world
        row[n]={'matrix_max_error_to_R7_calibrated_mount':max(abs(x-y) for a,b in zip(rel,Matrix(mount)) for x,y in zip(a,b)),'relative_matrix':[list(v) for v in rel]}
    reports[label]=row
(O/'guard_equipment_audit.json').write_text(json.dumps(reports,indent=2));print(json.dumps({label:{n:x['matrix_max_error_to_R7_calibrated_mount'] for n,x in row.items()} for label,row in reports.items()}),flush=True)
