import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
data=[]
for p in [APPEARANCE,SOURCE]:
 bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False);o=bpy.data.objects['Male_Peasant_Arms'];data.append({'groups':{g.index:g.name for g in o.vertex_groups},'weights':[{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in o.data.vertices]})
raw=[];semantic=[]
for i,(a,b) in enumerate(zip(data[0]['weights'],data[1]['weights'])):
 if a!=b:semantic.append({'vertex':i,'current':a,'fall':b})
write('weight_probe.json',{'current_groups':data[0]['groups'],'fall_groups':data[1]['groups'],'semantic_differences':semantic,'max_semantic_weight_error':max([abs(a.get(n,0)-b.get(n,0)) for a,b in zip(data[0]['weights'],data[1]['weights']) for n in set(a)|set(b)]+[0])});print('SEMANTIC_WEIGHT_PROBE',len(semantic),flush=True)
