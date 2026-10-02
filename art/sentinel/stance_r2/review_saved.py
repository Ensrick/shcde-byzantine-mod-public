import sys,json
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'hoplite_body_candidate'),str(HERE.parent/'stance_r1')]
import common as c,review as r,carry
r.HERE=HERE;which=sys.argv[-1];assert which in ['before','after'];manifest=json.loads((HERE/'manifest.json').read_text());(HERE/'out').mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE) if which=='before' else manifest['candidate'])
cfg,cam=r.setup();posing=r.unit.Posing();rig=posing.rig
if which=='before':posing.pose('rest',12,False)
else:carry.b1.ac.play(rig,bpy.data.actions[manifest['action']]);bpy.context.scene.frame_set(1);posing.show(r.unit.LOW)
r.team(cfg,(.68,.055,.04));bpy.context.scene.render.resolution_x=480;bpy.context.scene.render.resolution_y=560
for suffix,a in [('front',0),('side',90),('threequarter',45),('back',180)]:r.render('saved_'+which+'_'+suffix,a)
# Separate diagnostic: reveal the actual entire arm chain without props.
for o in bpy.data.objects:
    if o.type=='MESH' and o.name.startswith('Sentinel_'):o.hide_render=True
cam.data.ortho_scale=1.2;target=Vector((0,0,1.09));cam.location=(0,-8,1.42);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.scene.render.resolution_x=640;bpy.context.scene.render.resolution_y=640
for suffix,a in [('front',0),('side',90),('threequarter',45),('back',180)]:r.render('saved_'+which+'_bare_'+suffix,a)
print('## saved standing pose rendered',which,flush=True)
