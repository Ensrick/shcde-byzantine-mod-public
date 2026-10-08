from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intake import *
import bpy,numpy as np
from mathutils import Matrix
sys.path.insert(0,str(R/'art/tools'))
import gear_kit as gk
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=str(S));s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();carrier=bpy.data.objects['Cataphract_Shield'];first=carrier.matrix_world.copy();carrier.animation_data_clear();carrier.parent=None
raw=np.load(W/'round_trial_raw.npz');rows=raw['world'];center=raw['center'];report=[]
for f in [1,15,29,41,49,61,73,113,153,193,300,400]:
 s.frame_set(min(f,193));bpy.context.view_layer.update();carrier.matrix_world=Matrix(rows[f-1])@Matrix.Translation(-center)@first;bpy.context.view_layer.update();boards=[o for o in s.objects if not o.hide_render and not o.hide_get() and 'Cataphract_Round_' in o.name];item={'frame':f,'parts':{}}
 for o in boards:
  v,t=gk.world_mesh(o);b=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True);item['parts'][o.name]={'lowest_z':float(v[:,2].min()),'pairs':{n:len(b.overlap(gk.world_bvh(bpy.data.objects[n]))) for n in ['Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Varangian_Gloved_Hands_R2','Kenchoo_Body_CC0_Gaits_PROOF']}}
 report.append(item)
(H/'round_trial_contact.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('## raw trial actual contact',json.dumps(report),flush=True)
s.frame_set(73);carrier.matrix_world=Matrix(rows[72])@Matrix.Translation(-center)@first;bpy.context.view_layer.update();bpy.ops.wm.save_as_mainfile(filepath=str(W/'round_point_trial.blend'),compress=True)
