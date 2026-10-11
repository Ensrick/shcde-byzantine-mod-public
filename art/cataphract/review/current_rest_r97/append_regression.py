from pathlib import Path
import bpy,json,sys
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path.insert(0,str(H))
from append_objects import append_objects
ref=json.loads((H.parent/'horse_scale_r91/scene_receipt.json').read_text());p=R/ref['scene']
failed=['Cataphract_Helmet']
with bpy.data.libraries.load(str(p),link=False) as (src,dst):dst.objects=failed
red=not isinstance(failed[0],str);assert red,'Actual library mutation not reproduced'
names=['Cataphract_Helmet'];objects,materials=append_objects(p,names)
green=names==['Cataphract_Helmet'] and len(objects)==1 and objects[0].type=='MESH';assert green
(H/'append_regression.json').write_text(json.dumps({'baseline_actual_native_list_mutation_reproduced':red,'candidate_actual_production_helper_keeps_names':green,'source':ref['scene'],'coverage':'Actual Blender4.4 library append, not a mock. Does not certify fitting/motion/cloth.'},indent=2)+'\n')
print('## R97 actual library RED/GREEN passed',flush=True)
