import sys,json,math
from pathlib import Path
import bpy
from mathutils import Vector,Matrix,Quaternion
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'relaxed_r5'))
import idle_common as prior
h=prior.h;CLEAN=prior.CLEAN;SOURCE=prior.CANDIDATE
CANDIDATE=HERE/'Sentinel_Source_Idle_R6.blend';ACTION='Sentinel_Source_Idle_R6'
def setup_render():
    h.render.HERE=HERE;(HERE/'out').mkdir(exist_ok=True);cfg,cam=h.render.setup();return cfg,cam
def setup_after():
    bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE))
    import faolan_helmet as helmet,hip_quiver
    helmet.DESIGN=(ACTION,1)
    fit=json.loads((HERE/'fit.json').read_text());hip_quiver.PLACE.update(fit)
    posing=h.render.unit.Posing();rig=posing.rig;h.carry.b1.ac.play(rig,bpy.data.actions[ACTION]);bpy.context.scene.frame_set(1);posing.show(h.render.unit.LOW)
    if (HERE/'bow_fit.json').exists():
        angle=json.loads((HERE/'bow_fit.json').read_text())['chosen']['angle'];centre=Vector(h.carry.sg.GRIP_CENTRE)
        delta=Matrix.Translation(centre)@Matrix.Rotation(math.radians(angle),4,'Z')@Matrix.Translation(-centre)
        for name in ['Sentinel_Bow_Low_Carry','Sentinel_Bowstring_Low_Carry']:
            o=bpy.data.objects[name];o.matrix_basis=o.matrix_basis@delta
        bpy.context.view_layer.update()
    cfg,cam=setup_render();h.render.team(cfg,(.68,.055,.04));return rig,cam
