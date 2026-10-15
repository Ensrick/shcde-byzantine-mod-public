"""Read-only anatomical arm transfer feasibility, before equipment changes."""
import json
import math
from pathlib import Path
from mathutils import Matrix, Vector

ROOT=Path('D:/SHCDE_Art_Review/hospitaller-icon-thrust-r29-20261015')
s=json.loads((ROOT/'icon_body.json').read_text())
t=json.loads(Path('D:/SHCDE_Art_Review/hospitaller-foot-byzantine-r28-20261015/target.json').read_text())
P='mixamorig:'
def frame(n,u):
    return Matrix((n,u,n.cross(u))).transposed()
rest={n:Matrix(v['rest']) for n,v in t['bones'].items()}
world={n:Matrix(v) for n,v in t['rows'][0]['bones'].items()}
up=(rest[P+'RightForeArm'].translation-rest[P+'RightArm'].translation).normalized()
lo=(rest[P+'RightHand'].translation-rest[P+'RightForeArm'].translation).normalized()
normal=up.cross(lo).normalized()
calibration=frame(normal,up).inverted()@rest[P+'RightArm'].to_3x3()
parent_rest=(rest[P+'RightShoulder'].inverted()@rest[P+'RightArm']).to_quaternion()
first={n:Matrix(v) for n,v in s['rows'][0]['bones'].items()}
rows=[]
for row in s['rows']:
    b={n:Matrix(v) for n,v in row['bones'].items()}
    upper=(b['lowerarm_r'].translation-b['upperarm_r'].translation).normalized()
    lower=(b['hand_r'].translation-b['lowerarm_r'].translation).normalized()
    n=upper.cross(lower).normalized()
    q=(frame(n,upper)@calibration).to_quaternion()
    parent=b['clavicle_r'].to_quaternion()@first['clavicle_r'].to_quaternion().inverted()@world[P+'RightShoulder'].to_quaternion()
    raw=(parent@parent_rest).inverted()@q
    rows.append(dict(frame=row['frame'],flex_degrees=math.degrees(upper.angle(lower)),
        upper_twist_degrees=math.degrees(raw.to_swing_twist('Y')[1])))
out=dict(source_sha256=s['sha256'],target_sha256=t['sha256'],scope='Analytic arm-plane only; no saved candidate or equipment/skin/appearance verdict',
    min_flex=min(r['flex_degrees'] for r in rows),max_flex=max(r['flex_degrees'] for r in rows),
    maximum_upper_twist=max(abs(r['upper_twist_degrees']) for r in rows),rows=rows)
(ROOT/'arm_feasibility.json').write_text(json.dumps(out,indent=2)+'\n')
print({k:v for k,v in out.items() if k!='rows'})
