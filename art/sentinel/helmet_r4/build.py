import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import helmet_common as c
import bpy
assert (c.HERE/'selection.json').exists()
# Snapshot actions before dressing mutates movement/celebration preview clips.
rig,helmet=c.dress_source(True,preserve_actions=True)
obj=bpy.data.objects[helmet.SKIRT_NAME]
obj['fit_revision']='R4: refitted in corrected standing study frame 1'
bpy.ops.wm.save_as_mainfile(filepath=str(c.CANDIDATE))
manifest={'source':str(c.SOURCE),'source_sha256':c.EXPECTED,'candidate':str(c.CANDIDATE),'candidate_sha256':c.h.base.sha(c.CANDIDATE),'action':c.ACTION,'frame':1,'original_design':['Sentinel_Walk',1],'new_design':[c.ACTION,1],'selected_object':obj.name,'vertices':len(obj.data.vertices),'faces':len(obj.data.polygons),'skirt_parameters':helmet.SKIRT,'lappet_parameters':helmet.LAPPETS,'operation':'Re-drape and bind existing nine leather panels in corrected standing pose. Same rim, length parameters, thickness and material; human helmet unchanged.','status':'static review pending; motion unverified; no sprites/install'}
(c.HERE/'manifest.json').write_text(json.dumps(manifest,indent=2))
print('## saved helmet candidate',str(c.CANDIDATE),flush=True)
