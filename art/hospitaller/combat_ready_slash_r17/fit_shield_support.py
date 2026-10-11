"""Actual supporting-chain auditions, preserving hand/board mount and fingers."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *

source=ROOT/'body_j/inspection_precloth.blend'
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Templar']
arm=rig.pose.bones[P+'LeftArm']
board=bpy.data.objects['R9 board | templar_heater']
board.hide_viewport=False
board.hide_set(False)
frame(161)
original=arm.rotation_quaternion.copy()
world=fit.world(rig,arm).to_quaternion()
parent=fit.world(rig,arm.parent).to_quaternion()
rest=(arm.parent.bone.matrix_local.inverted()@arm.bone.matrix_local).to_quaternion()
rows=[]
for degrees in (0,4,8,12,16):
    local=(parent@rest).inverted()@(Quaternion(Vector((0,1,0)),math.radians(-degrees))@world)
    maximum=0
    contacts=[]
    for f in [161]+list(range(221,282,2)):
        frame(f)
        arm.rotation_quaternion=local
        fit.update()
        shape=fit.evaluated(board)
        body=fit.evaluated(bpy.data.objects['Foot R1 | body'])
        crossing=fit.crossings(*shape,*body)
        regions={}
        obj=bpy.data.objects['Foot R1 | body']
        assert len(body[0])==len(obj.data.vertices)
        for _,index in crossing:
            scores={}
            for vertex_index in body[1][index]:
                for group in obj.data.vertices[vertex_index].groups:
                    name=obj.vertex_groups[group.group].name
                    scores[name]=scores.get(name,0)+group.weight
            name=max(scores,key=scores.get)
            regions[name]=regions.get(name,0)+1
        helmet=len(fit.crossings(*shape,*fit.evaluated(bpy.data.objects['Helmet'])))
        maximum=max(maximum,len(crossing),helmet)
        contacts.append(dict(frame=f,board_body=len(crossing),board_helmet=helmet,body_regions=regions))
    rows.append(dict(degrees_outward=degrees,local=list(local),maximum=maximum,contacts=contacts))
    dump(ROOT/'shield_support_dense_trials.json',rows)
    print('ACTUAL SHIELD SUPPORT',degrees,maximum,contacts,flush=True)
    if degrees==0:
        assert maximum>0, 'Failed baseline must reproduce'
    if maximum==0:
        break
assert rows[-1]['maximum']==0, 'No clear supporting-arm audition'
