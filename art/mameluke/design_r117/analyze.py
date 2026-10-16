from pathlib import Path
import json,numpy as np
H=Path(__file__).parent;d=json.loads((H/'inventory.json').read_text());rows=[]
for style in ['scale','lamellar']:
 a=next(r for r in d[style]['rigs'] if r['name']=='Mameluke_R111_Current_Outfit_Melee_Rig')
 for kind in ['ordinary_saber','cheer_saber']:
  b=next(r for r in d[kind]['rigs'] if r['name']=='Shared_Humanoid_CC0_Rig');common=set(a['bones'])&set(b['bones']);errors={n:float(np.abs(np.array(a['bones'][n]['rest'])-np.array(b['bones'][n]['rest'])).max()) for n in common};parents=[n for n in common if a['bones'][n]['parent']!=b['bones'][n]['parent']];rows.append({'style':style,'source':kind,'common':len(common),'max_rest_error':max(errors.values()),'rest_differences':{k:v for k,v in errors.items() if v>2e-6},'parent_differences':parents,'current_only':sorted(set(a['bones'])-common),'source_only':sorted(set(b['bones'])-common)})
(H/'rest_comparison.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows,indent=2))
for style in ['scale','lamellar']:
 print(style,'CURRENT BODY')
 for o in d[style]['visible']:
  if 'Mameluke_R111_Current_Outfit_Melee_Rig' in o['armatures'] or o['parent']=='Mameluke_R111_Current_Outfit_Melee_Rig':print(o['name'],o['bone'],o['armatures'])
