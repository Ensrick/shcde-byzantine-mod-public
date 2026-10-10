"""Measured changes from exact native source joint rows, not preview fitting."""
import json,math
from pathlib import Path
H=Path(__file__).resolve().parent
def length(v):return math.sqrt(sum(x*x for x in v))
def sub(a,b):return [x-y for x,y in zip(a,b)]
def measure(path):
 rows=json.loads(path.read_bytes())['rows'];keys={r['frame']:r for r in rows};result={}
 for s in 'lr':
  flex=[r['arms'][s]['flex'] for r in rows];relative=[sub(r['arms'][s]['W'],r['arms'][s]['S']) for r in rows]
  result[s]={'elbow_flex_range_deg':[min(flex),max(flex)],'elbow_flex_excursion_deg':max(flex)-min(flex),'max_hand_excursion_relative_shoulder_m':max(length(sub(v,w)) for v in relative for w in relative),'elbow_preparation_to_press_m':length(sub(keys[97]['arms'][s]['E'],keys[49]['arms'][s]['E']))}
  if 'legs' in rows[0]:
   knee=[r['legs'][s]['flex'] for r in rows];result[s]['knee_flex_range_deg']=[min(knee),max(knee)]
 blade=[r['blade_bottom'] for r in rows];result['blade_range_m']=[min(blade),max(blade)];result['blade_excursion_m']=max(blade)-min(blade)
 return result
a=measure(H.parent/'dig_tgrip_amplitude_r45/out/motion_native.json');b=measure(H/'out/motion_native.json')
checks={'left_arm_excursion_greater':b['l']['max_hand_excursion_relative_shoulder_m']>a['l']['max_hand_excursion_relative_shoulder_m'],'right_arm_excursion_greater':b['r']['max_hand_excursion_relative_shoulder_m']>a['r']['max_hand_excursion_relative_shoulder_m'],'knees_bend_more':min(b[s]['knee_flex_range_deg'][1] for s in 'lr')>50,'blade_travel_greater':b['blade_excursion_m']>a['blade_excursion_m'],'blade_enters_ground':b['blade_range_m'][0]<-.10}
report={'r45':a,'r46':b,'checks':checks,'passed':all(checks.values()),'scope':'Native joint measurements; does not establish author style or actual equipment contact acceptance.'}
(H/'out/amplitude_comparison.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report,indent=2))
