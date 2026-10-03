"""Read-only pinpointing of native FK precision discrepancies."""
import importlib.util,json
from pathlib import Path
import bpy
HERE=Path(__file__).parent
sp=importlib.util.spec_from_file_location('r22_native_package',HERE/'package.py');p=importlib.util.module_from_spec(sp);sp.loader.exec_module(p)
bpy.ops.wm.open_mainfile(filepath=str(p.CANDIDATE));rig=bpy.data.objects[p.c.br.RIG];rig.animation_data.action=bpy.data.actions[p.ACTION]
receipt=json.loads((HERE/'preservation.json').read_text());fs=p.m.frames(type('Rig',(),{'rig':rig})());errors=[]
for f in fs:
    bpy.context.scene.frame_set(receipt['phase_starts'][str(f['phase'])]);bpy.context.view_layer.update()
    for n,mat in f['pose'].m.items():
        error=max(abs(rig.pose.bones[n].matrix[i][j]-mat[i][j]) for i in range(4) for j in range(4))
        if error>1e-5:errors.append({'phase':f['phase'],'bone':n,'error':error,'scale':list(f['pose'].basis()[n].to_scale()),'native_scale':list(rig.pose.bones[n].scale),'inherit':rig.data.bones[n].inherit_scale})
p.c.write('native_precision_probe.json',{'errors':sorted(errors,key=lambda x:-x['error'])})
print('## NATIVE PRECISION',json.dumps(sorted(errors,key=lambda x:-x['error'])[:5]),flush=True)
