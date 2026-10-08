import bpy,json,math
from pathlib import Path
from mathutils import Matrix
R=Path(__file__).absolute().parents[4];O=R/'art/varangian/review/sword_disease_r3';m=json.loads((O/'manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(O/m['candidate']),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
for o in sc.objects:
    if 'cloak |' in o.name:o.hide_viewport=True
maxima={}
for i in range(325):
    t=i/2;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
    for n,ref in m['mounts'].items():
        if n.endswith('Weapon') and t>=2:continue
        if n.endswith('Shield') and t>1:continue
        bone='hand_r' if n.endswith('Weapon') else ('lowerarm_l' if n.endswith('Shield') else 'spine_03');rel=(rig.matrix_world@rig.pose.bones[bone].matrix).inverted()@bpy.data.objects[n].matrix_world;expected=Matrix(ref);err=max(abs(a-b) for row1,row2 in zip(rel,expected) for a,b in zip(row1,row2))
        if err>maxima.get(n,{}).get('matrix_error',-1):maxima[n]={'frame':t,'matrix_error':err,'translation_m':(rel.translation-expected.translation).length,'rotation_deg':math.degrees(rel.to_quaternion().rotation_difference(expected.to_quaternion()).angle)}
(O/'mount_audit.json').write_text(json.dumps(maxima,indent=2));print(json.dumps(maxima),flush=True)
