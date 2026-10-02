import sys,json,math
from pathlib import Path
import bpy
from mathutils import Vector,Matrix,Quaternion
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'helmet_r4'))
import helmet_common as old
h=old.h
SOURCE=old.CANDIDATE
CLEAN=old.SOURCE
CANDIDATE=HERE/'Sentinel_Relaxed_Idle_R5.blend'
ACTION='Sentinel_Relaxed_Idle_R5'
def source():
    assert h.base.sha(SOURCE)=='bffa010a459b3182ff4bbd983416fef2e0840e73a669bc07c414d177aad7172f'
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE));rig=bpy.data.objects[h.base.RIG]
    h.carry.b1.ac.play(rig,bpy.data.actions[old.ACTION]);bpy.context.scene.frame_set(1)
    return rig
def setup(which):
    if which=='before':rig=source()
    else:
        bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE))
        import faolan_helmet as helmet
        helmet.DESIGN=(ACTION,1)
        import hip_quiver
        fit=json.loads((HERE/'fit.json').read_text())
        x,y,z=hip_quiver.PLACE['mouth'];hip_quiver.PLACE['mouth']=(x-fit.get('quiver_out_m',0),y+fit.get('quiver_back_m',0),z)
        posing=h.render.unit.Posing();rig=posing.rig
        h.carry.b1.ac.play(rig,bpy.data.actions[ACTION]);bpy.context.scene.frame_set(1);posing.show(h.render.unit.LOW)
    h.render.HERE=HERE;(HERE/'out').mkdir(exist_ok=True)
    cfg,cam=h.render.setup();h.render.team(cfg,(.68,.055,.04))
    return rig,cam
