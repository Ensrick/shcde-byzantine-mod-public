import bpy,numpy as np,json
from pathlib import Path
from mathutils import Matrix
H=Path(__file__).resolve().parent;O=Path('D:/CodexArt/shcde-mameluke-design/design_r55');r=json.loads((O/'original_reference.json').read_text(encoding='utf-8'));B0=Matrix(r['back_matrix']);rig=bpy.data.objects['AnimalArmature'];rows=[]
for ph in range(32):
 bpy.context.scene.frame_set(ph);bpy.context.view_layer.update();m=rig.matrix_world@rig.pose.bones['Back'].matrix@B0.inverted()
 rows.append({'phase':ph,'scale_singular_values':np.linalg.svd(np.array(m)[:3,:3],compute_uv=False).tolist()})
(H/'native_scale_inspection.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
print('## native Back linear scale deviation max',max(abs(v-1) for row in rows for v in row['scale_singular_values']))
