import sys,json
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import head_common as h
which=sys.argv[-1];assert which in ['before','after'];manifest=json.loads((HERE/'manifest.json').read_text());h.render.HERE=HERE;(HERE/'out').mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(h.SOURCE if which=='before' else h.CANDIDATE));cfg,cam=h.render.setup();posing=h.render.unit.Posing();rig=posing.rig;h.carry.b1.ac.play(rig,bpy.data.actions[h.SOURCE_ACTION if which=='before' else h.ACTION]);bpy.context.scene.frame_set(1);posing.show(h.render.unit.LOW);h.render.team(cfg,(.68,.055,.04))
bpy.context.scene.render.resolution_x=480;bpy.context.scene.render.resolution_y=560
for suffix,a in [('front',0),('side',90),('threequarter',45),('back',180)]:h.render.render(which+'_'+suffix,a)
cam.data.ortho_scale=.88;target=Vector((0,0,1.30));cam.location=(0,-8,1.46);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.scene.render.resolution_x=480;bpy.context.scene.render.resolution_y=480
for suffix,a in [('front',0),('side',90),('threequarter',45),('back',180)]:h.render.render(which+'_head_'+suffix,a)
print('## head review complete',which,flush=True)
