import bpy,json
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3]
ref=json.loads((H/'capture_receipt.json').read_text())['source']
bpy.ops.wm.open_mainfile(filepath=str(R/ref['scene']))
out={}
for name in ['Cataphract_R10_Hind_Leather_Hem','Cataphract_R15_Split_Front_Leather_Hem','Cataphract_R15_Open_Front_Seam_Leather']:
 ob=bpy.data.objects[name]
 out[name]={'materials':[m.name for m in ob.data.materials],'polygon_slots':sorted(set(p.material_index for p in ob.data.polygons))}
(H/'trim_materials.json').write_text(json.dumps(out,indent=2));print('## trim materials',json.dumps(out),flush=True)
