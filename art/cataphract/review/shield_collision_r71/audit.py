from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intake import *
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(R/'art/tools'))
import gear_kit as gk
bpy.ops.wm.open_mainfile(filepath=str(S));s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
boards=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and any(x in o.name for x in ['Round_','Variant_'])]
print('## actual visible shield',[(o.name,len(o.data.vertices)) for o in boards],flush=True)
targets=[bpy.data.objects[n] for n in ['Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Varangian_Gloved_Hands_R2','Kenchoo_Body_CC0_Gaits_PROOF']]
report=[]
for f in [1,15,29,41,49,61,73,113,193]:
 s.frame_set(f);bpy.context.view_layer.update();item={'frame':f,'boards':[]}
 for o in boards:
  v,t=gk.world_mesh(o);a=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True);pairs={}
  for target in targets:pairs[target.name]=len(a.overlap(gk.world_bvh(target)))
  item['boards'].append({'name':o.name,'parent':o.parent.name if o.parent else None,'bounds':[v.min(0).tolist(),v.max(0).tolist()],'center':v.mean(0).tolist(),'world':np.array(o.matrix_world).tolist(),'overlap_pairs':pairs})
 item['arm']={b.name:list(rig.matrix_world@b.head) for b in rig.pose.bones if b.name in ['lowerarm_l','hand_l','upperarm_l']};report.append(item)
(H/'baseline_contact.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('## actual shield audit',json.dumps(report),flush=True)
