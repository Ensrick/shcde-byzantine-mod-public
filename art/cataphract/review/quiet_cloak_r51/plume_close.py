"""Actual native-physics plume at a fixed tighter production camera."""
import bpy,json,sys,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent
recipe=H/'render.py';text=recipe.read_text();marker="probe='--probe' in sys.argv"
assert text.count(marker)==1
ns={'__file__':str(recipe),'__name__':'r51_plume_camera'}
exec(compile(text[:text.index(marker)],str(recipe),'exec'),ns)
q=ns['raw']['Cataphract_Plume']
target=(q.max(axis=(0,1))+q.min(axis=(0,1)))*.5
target[2]-=.08
W=ns['W'];out=W/'frames/plume';out.mkdir(parents=True,exist_ok=True)
for phase in range(32):
    ns['update'](phase)
    before={o.name:{b.name:b.matrix.copy() for b in o.pose.bones} for o in [ns['rig'],ns['horse']]}
    ns['gk'].aim_camera(ns['cam'],ns['Vector'](target),(1,0,-.12),.72)
    ns['gk'].render_png(ns['cam'],out/f'p{phase:02d}.png',(640,640))
    bpy.context.view_layer.update()
    drift=max(max(abs(o.pose.bones[n].matrix[i][j]-m[i][j]) for i in range(4) for j in range(4)) for o in [ns['rig'],ns['horse']] for n,m in before[o.name].items())
    assert drift<2e-6
    ns['render_checks'].append({'image':str(out/f'p{phase:02d}.png'),'pose_drift':drift})
    print('## plume closeup',phase+1,'of 32',flush=True)
(H/'plume_close_manifest.json').write_text(json.dumps({'camera_target':target.tolist(),'orthographic_scale':.72,'post_render_checks':ns['render_checks'],'status':'PROPOSED; tighter production view of the same complete new native plume cycle'},indent=2))
