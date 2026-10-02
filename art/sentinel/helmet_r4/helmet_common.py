import sys,json,math
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'stance_r3'))
import head_common as h
SOURCE=h.CANDIDATE
ACTION=h.ACTION
EXPECTED='6c6182e5e32b9b2b467027594e5e79c6a0e2a3e460a37db367e4f854e168b652'
CANDIDATE=HERE/'Sentinel_Helmet_Leather_R4.blend'
def dress_source(corrected=False,preserve_actions=False):
    assert h.base.sha(SOURCE)==EXPECTED
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    originals={}
    if preserve_actions:
        for action in list(bpy.data.actions):
            backup=action.copy();backup.name=action.name+'_Protected_R4';backup.use_fake_user=True
            originals[action.name]=backup
    import faolan_helmet as helmet
    helmet.DESIGN=(ACTION,1) if corrected else ('Sentinel_Walk',1)
    posing=h.render.unit.Posing();rig=posing.rig
    h.carry.b1.ac.play(rig,bpy.data.actions[ACTION]);bpy.context.scene.frame_set(1)
    posing.show(h.render.unit.LOW)
    if preserve_actions:
        for name,backup in originals.items():
            altered=bpy.data.actions.get(name)
            if altered is not None:altered.name=name+'_GearPreview_R4'
            backup.name=name
        h.carry.b1.ac.play(rig,bpy.data.actions[ACTION]);bpy.context.scene.frame_set(1)
    return rig,helmet
def setup(corrected=False):
    assert h.base.sha(SOURCE)==EXPECTED
    import faolan_helmet as helmet
    if corrected and CANDIDATE.exists():
        bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE));rig=bpy.data.objects[h.base.RIG]
        h.carry.b1.ac.play(rig,bpy.data.actions[ACTION]);bpy.context.scene.frame_set(1)
    else:rig,helmet=dress_source(corrected)
    h.render.HERE=HERE
    (HERE/'out').mkdir(exist_ok=True)
    cfg,cam=h.render.setup()
    h.render.team(cfg,(.68,.055,.04))
    return rig,cam,helmet
def close_camera(cam):
    cam.data.ortho_scale=.66;target=Vector((0,0,1.40));cam.location=(0,-8,1.48)
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.render.resolution_x=480;bpy.context.scene.render.resolution_y=480
VIEWS=[('rear',252.2),('rear_threequarter',207.2),('side',162.2),('front',72.2)]
