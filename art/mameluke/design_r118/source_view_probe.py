"""Check actual eight-facing camera/light orbit without rendering pixels."""
from pathlib import Path
import sys,json,importlib.util
import bpy,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).parent;sys.path.insert(0,str(H));from variant_scene import *
spec=importlib.util.spec_from_file_location('r118_view_lighting',H.parent/'design_r93/fit.py');fit=importlib.util.module_from_spec(spec);spec.loader.exec_module(fit);rows=[]
for style in ['scale','lamellar']:
 report=setup(dict(style=style,finish='blue_grey',trim='silver',weapon='lance',team='blue',coat='grey'));cam=fit.setup_render(4);fit.old.gk.aim_camera(cam,(0,0,1.4),[-.7,1,-.704745817],4.6);bpy.context.view_layer.update();baseline=cam.matrix_world.copy();assert (cam.matrix_world.inverted()@Vector((0,0,1.4))).z < -20;turn=lighting_orbit(cam);visible=[o for o in bpy.context.scene.objects if o.type in ['MESH','CURVE'] and not o.hide_render and o.visible_camera];points={o.name:surface(o) for o in visible};checks=[]
 for facing in range(8):
  turn(facing);cam.matrix_world=Matrix.Rotation(-facing*np.pi/4,4,'Z')@baseline;bpy.context.view_layer.update();error=max(float(abs(surface(o)-points[o.name]).max()) for o in visible);assert error<2e-5;checks.append({'facing':facing,'surface_error':error,'lights':len([o for o in bpy.context.scene.objects if o.type=='LIGHT'])})
 rows.append({'style':style,'checks':checks,'geometry':report['geometry_sha256'],'rendered':False});print('## native eight-facing fixed-pose audit',style,flush=True)
(H/'source_view_probe.json').write_text(json.dumps(rows,indent=2)+'\n')
