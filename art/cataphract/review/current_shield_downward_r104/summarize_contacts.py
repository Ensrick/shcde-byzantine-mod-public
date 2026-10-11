"""Report actual failed contact samples without modifying or repairing them."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent
read=lambda p:json.loads(p.read_text(encoding='utf8'))
checks=read(H/'checks.json');rows=[]
for key,v in checks['variants'].items():
 contacts=v['crossing_phases'];targets={}
 for phase in contacts:
  for part,bodies in phase['crossings'].items():
   for body,count in bodies.items():
    n=targets.setdefault(body,{'phases':set(),'max_triangle_pairs':0,'shield_parts':set()})
    n['phases'].add(phase['frame']);n['shield_parts'].add(part);n['max_triangle_pairs']=max(n['max_triangle_pairs'],count)
 for n in targets.values():n['phases']=sorted(n['phases']);n['shield_parts']=sorted(n['shield_parts'])
 rows.append({'key':key,'checked_phases':v['samples'],'crossing_phases':len(contacts),'first_crossing_frame':contacts[0]['frame'] if contacts else None,'last_crossing_frame':contacts[-1]['frame'] if contacts else None,'targets':targets})
result={'scene_sha256':checks['source_sha256'],'candidate_sha256':checks['candidate_sha256'],'baseline_original_round_crossing_phases':len(checks['native_visible_shield_baseline']),'styles':rows,'status':checks['status'],'scope':'Observed finite surface crossings only. Diagnostic preservation, not a correction, equipment approval or live game rejection. Original source and all previous approvals unchanged.'}
(H/'contact_summary.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
for n in rows:print(n['key'],n['crossing_phases'],n['first_crossing_frame'],n['last_crossing_frame'],{k:v['max_triangle_pairs'] for k,v in n['targets'].items()})
