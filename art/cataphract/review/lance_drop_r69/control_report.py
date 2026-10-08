"""Origin-only controlled physics comparison. Run with ordinary Python."""
from pathlib import Path
import json,math
H=Path(__file__).resolve().parent;r={}
for name,path in [('butt','butt_origin_control.json'),('midpoint','simulation.json')]:
 d=json.loads((H/path).read_text());rows=d['rows'];tail=rows[129:193];angles=[math.degrees(math.asin(min(1,abs(x['axis_z'])))) for x in rows[99:153]]
 travel=lambda field:sum(math.dist(a[field],b[field]) for a,b in zip(tail[1:],tail[:-1]))
 r[name]={'local_origin':d['origin_local'],'max_ground_angle_frames100_153_deg':max(angles),'tip_travel_frames130_193_m':travel('tip'),'butt_travel_frames130_193_m':travel('butt'),'raw_tip_max_displacement153_400_m':max(math.dist(x['tip'],rows[152]['tip']) for x in rows[152:]),'tip_height_frame153_m':rows[152]['tip'][2],'geometry_flat_after100':max(angles)<.1,'settled_by153':max(math.dist(x['tip'],rows[152]['tip']) for x in rows[152:])<.001}
assert not r['butt']['geometry_flat_after100'] and not r['butt']['settled_by153']
assert r['midpoint']['geometry_flat_after100'] and r['midpoint']['settled_by153']
report={'changed_parameter':'Collision proxy origin only:0 vs1.65m along original shaft. Identical shape/world mount/colliders/fps/mass/friction/restitution/damping/solver and400frames. Midpoint approximates uniform shaft, not measured spear mass distribution.','results':r,'scope':'Local Bullet causal comparison and raw native convergence, not general physics or game acceptance.'}
(H/'origin_only_regression.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
