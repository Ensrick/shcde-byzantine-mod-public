"""Keep C; use exact convex-hull slices and a narrower smooth back arc."""
import json
from pathlib import Path
O=Path(__file__).resolve().parent
s=(O/'local_back_path.py').read_text()
start=s.index('def required_back_slope(')
end=s.index('\ndef capture(',start)
replacement='''def required_back_slope(points, bearing, theta, side_slope, minimum, tree):
    back, side = axes(theta)
    req = [minimum]
    for z in np.linspace(max(bearing[2] + .04, points[:, 2].min()), points[:, 2].max(), 70):
        at_side = side @ bearing + side_slope * (z - bearing[2])
        start = side * at_side + np.array([0.,0.,z]) + back * (back @ np.array([0.,-.20,z]) + .85)
        point, normal, index, distance = tree.ray_cast(Vector(start),Vector(-back),1.7)
        if point is not None:
            req.append((back @ np.array(point) + .023 - back @ bearing) / (z - bearing[2]))
    return max(req)
'''
s=s[:start]+replacement+s[end:]
s=s.replace('theta = -180 + 75 * math.tanh((theta0 - 20 + .75 * yaw + 180) / 75)','theta = -175 + 50 * math.tanh((theta0 - 20 + .75 * yaw + 175) / 50)')
s=s.replace('sx, back @ (port - bearing_local) / dz)','sx, back @ (port - bearing_local) / dz, tree)')
s=s.replace('supports.append((points, bearing_local))','supports.append((points, bearing_local, tree))')
s=s.replace('filtered_side[j], raw_back[j]) for j, (p, b) in enumerate(supports)','filtered_side[j], raw_back[j], tree) for j, (p, b, tree) in enumerate(supports)')
(O/'local_back_path_D.py').write_text(s,encoding='utf-8')
for ident in ('standing_aim_3','standing_aim_4'):
 for role in ('build','audit','render'):
  s=(O/(role+'_'+ident+'_C.py')).read_text().replace(ident+'_C.',ident+'_D.').replace(ident+'_C_',ident+'_D_').replace('render_'+ident+'_C','render_'+ident+'_D').replace('R158C.blend','R158D.blend').replace('from local_back_path import','from local_back_path_D import')
  path=O/(role+'_'+ident+'_D.py');assert not path.exists();compile(s,str(path),'exec');path.write_text(s,encoding='utf-8')
failure={'round':'R158C','status':'SELF-REJECTED','observed':'The broad neighboring-vertex envelope overestimated the back support, making the shaft float away and tilt its extra lower length through the horse and lower outfit. Sleeve crossings were removed, but complete saved quarter-phase audits still failed: far-right285 hard hits, rear113. Original source actors remained preserved.','evidence':['saved_audit_standing_aim_3_C.json','saved_audit_standing_aim_4_C.json','crossing_identification_C.json','native_render_standing_aim_3_C.json','native_render_standing_aim_4_C.json'],'correction':'D measures exact BVH ray intersections at the shaft cross-section, not a broad near-vertex window. A single narrower smooth back-contact arc retains the saddle-side bearing and reduces the outward top lean.'}
(O/'FITTING_FAILURE_C.json').write_text(json.dumps(failure,indent=2)+'\n',encoding='utf-8')
print('Prepared D with exact torso ray slices; earlier candidate sources remain frozen.')
