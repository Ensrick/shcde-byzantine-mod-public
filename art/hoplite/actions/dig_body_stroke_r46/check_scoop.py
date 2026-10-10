"""Actual native blade curvature determines the scoop's opening direction."""
import bpy,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
p=H/'out/hoplite_tgrip_motion.blend';bpy.ops.wm.open_mainfile(filepath=str(p));o=bpy.data.objects['B3_Shovel'];v=[v.co for v in o.data.vertices if .87<v.co.z<1.02];center=[v.y for v in v if abs(v.x)<.035];edge=[v.y for v in v if abs(v.x)>.08];cy=sum(center)/len(center);ey=sum(edge)/len(edge);assert ey>cy+.005
rows=[]
for f in range(145,194):
 bpy.context.scene.frame_set(f);dot=o.matrix_world.to_3x3().col[1].normalized().z;rows.append({'frame':f,'actual_scoop_opening_up_dot':dot});assert dot>.5
r={'passed':True,'scene':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'actual_local_blade_center_mean_y':cy,'actual_local_blade_edge_mean_y':ey,'opening_direction':'local +Y, determined from actual cupped mesh edges relative to middle','rows':rows,'scope':'Actual corrected native blade cup faces up throughout lever-to-lift; source topology preserved, blade rolled once180degrees.'};(H/'out/scoop_checks.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print('SCOOP_CHECK',r['passed'],cy,ey,min(x['actual_scoop_opening_up_dot'] for x in rows),flush=True)
