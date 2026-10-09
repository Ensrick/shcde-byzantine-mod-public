"""Read actual imported cloth/ornament dependencies, without modifying a scene."""
import bpy,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
names=['IB_Cut_Response_R14_Frozen_IB_Banner','IB_Cut_Response_R14_Frozen_IB_Standard_Side_Cloth_Left','IB_Cut_Response_R14_Frozen_IB_Standard_Side_Cloth_Right']+[f'IB_Cut_Response_R12_Pendant_{i}' for i in range(1,6)]+['IB_Cut_Response_R12_Conforming_Eagle_Print']
src='D:/CodexArtReviews/icon_bearer_varangian_cut_response_r14/icon_bearer_varangian_cut_response_r14_LOCAL.blend'
with bpy.data.libraries.load(src,link=False) as (data,loaded):loaded.objects=list(names)
rows=[]
for expected,o in zip(names,loaded.objects):
    rows.append({'requested':expected,'actual':o.name,'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,'constraints':[{'type':c.type,'name':c.name,'target':getattr(getattr(c,'target',None),'name',None),'influence':c.influence} for c in o.constraints],'modifiers':[m.type for m in o.modifiers],'action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None,'shape_action':o.data.shape_keys.animation_data.action.name if o.data.shape_keys and o.data.shape_keys.animation_data and o.data.shape_keys.animation_data.action else None,'material_slots':[m.name if m else None for m in o.data.materials]})
out={'source_sha256':hashlib.sha256(Path(src).read_bytes()).hexdigest(),'rows':rows,'all_imported_objects':[{'name':o.name,'type':o.type} for o in bpy.data.objects]}
(HERE/'banner_dependencies.json').write_text(json.dumps(out,indent=2)+'\n');print('## banner dependencies',json.dumps(out),flush=True)
