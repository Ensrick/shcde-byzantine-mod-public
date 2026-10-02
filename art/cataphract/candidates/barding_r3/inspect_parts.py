import sys,json
from pathlib import Path
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from fitted_armor import components,R
ob=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'];co=np.array([list(v.co) for v in ob.data.vertices]);parts=[]
for ids in components(ob.data):
 q=co[ids];parts.append({'vertices':len(ids),'min':q.min(0).tolist(),'max':q.max(0).tolist(),'centre':q.mean(0).tolist()})
out=R/'art/cataphract/review/barding_r3/_work/source_components.json';out.write_text(json.dumps(parts,indent=2));print('## source islands',parts,flush=True)
