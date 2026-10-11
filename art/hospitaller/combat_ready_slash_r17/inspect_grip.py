"""Read actual evaluated blade/hand matrices, not a cached build mount alone."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *

source=ROOT/'body_g/inspection_precloth.blend'
build=json.loads(source.with_name('build.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Templar']
for n in build['mounts']:
    bpy.data.objects[n].hide_viewport=False
    bpy.data.objects[n].hide_set(False)
frame(121)
fixed = '--fixed-socket-mode' in sys.argv
bases = {n:bpy.data.objects[n].matrix_basis.copy() for n in SWORD}
if fixed:
    for n in SWORD:
        bpy.data.objects[n].animation_data_clear()
rows=[]
for f in (121,161,235,241,255,281):
    frame(f)
    if fixed:
        for n in SWORD:
            bpy.data.objects[n].matrix_basis = bases[n]
        fit.update()
    row=dict(frame=f,hand=list(fit.position(rig,rig.pose.bones[P+'RightHand'])),props={})
    for n in SWORD:
        obj=bpy.data.objects[n]
        ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        expected=fit.world(rig,rig.pose.bones[P+'RightHand'])@Matrix(build['mounts'][n]['matrix'])
        row['props'][n]=dict(error=float(np.max(np.abs(np.array(ev.matrix_world)-np.array(expected)))),
            center=list(ev.matrix_world@(sum((v.co for v in obj.data.vertices),Vector())/len(obj.data.vertices))),
            parent=obj.parent.name if obj.parent else None,constraints=[(c.name,c.type) for c in obj.constraints])
    rows.append(row)
maximum=max(v['error'] for row in rows for v in row['props'].values())
dump(ROOT/'body_g'/('grip_constant_socket.json' if fixed else 'grip_inspection.json'),
    dict(mode='constant native socket' if fixed else 'duplicated world motion',maximum_error=maximum,rows=rows))
assert (maximum<1e-4) if fixed else (maximum>1), maximum
print('EXPECTED', 'GREEN' if fixed else 'RED', maximum,flush=True)
