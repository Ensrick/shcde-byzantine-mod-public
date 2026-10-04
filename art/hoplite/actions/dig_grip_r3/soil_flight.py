"""Keep free soil's original scatter/flight; translate its launch to refitted blade."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
source=json.loads((HERE.parent/'dig_back_fix_r2/dig.json').read_text());data=json.loads((HERE/'dig.json').read_text());before=source['meta']['objects_armature_space_4x4_row_major'];after=data['meta']['objects_armature_space_4x4_row_major']
# Clod0 at first visible phase defines the emitted source point. Translate the
# whole flight as a unit; do not rotate each later cloud with the held shovel.
old=before['B3_Soil_Clod_0'][11];current=after['B3_Soil_Clod_0'][11];shift=[current[i*4+3]-old[i*4+3] for i in range(3)]
names=[n for n in before if 'Soil_Clod' in n];minimum=min(before[n][i][11] for n in names for i in (11,12));shift[2]=max(shift[2],.075-minimum)
for name in names:
 rows=[r[:] for r in before[name]]
 for row in rows:
  for axis,v in enumerate(shift):row[axis*4+3]+=v
 after[name]=rows
data['meta']['soil_flight']={'policy':'translate original free-clod flight as one unit to fitted release; retain original scatter, orientation, relative trajectories and timing','translation_armature_m':shift,'minimum_visible_clod_center_m':minimum+shift[2]}
(HERE/'dig.json').write_text(json.dumps(data,indent=1)+'\n');print('SOIL_FLIGHT',data['meta']['soil_flight'])
