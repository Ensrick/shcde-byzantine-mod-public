"""Identical-camera native before/after palm and sleeve inspection."""
import importlib.util
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r34_hand_review',HERE/'r35.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
sen=a.setup(True);root=a.m.prior.prior.source;root.OUT=a.OUT
for label,action in [('before','Sentinel_Alert_Idle_R34'),('after',a.ACTION)]:
    sen.rig.animation_data.action=bpy.data.actions[action];f=a.native(sen,0);root.render(sen,f,label+'_whole',0)
    cam=bpy.data.objects['Sentinel_Body_Review_Camera'];sen.tt.rotation_euler.z=0
    for view,eye in [('front',(0,-8,1.6)),('side',(-8,0,1.6))]:
        cam.location=eye;cam.rotation_euler=(Vector((-.37,-.10,1.23))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.92
        bpy.context.scene.render.filepath=str(a.OUT/f'{label}_hand_{view}.png');bpy.ops.render.render(write_still=True)
a.write('hand_review_receipt.json',{'candidate_sha256':a.c.shot.sha(a.CANDIDATE),'source_sha256':a.c.shot.sha(a.SOURCE),'script_sha256':a.c.shot.sha(HERE/'hands.py'),'camera_identical':True,'time_s':0,'source_action':'Sentinel_Alert_Idle_R34','candidate_action':a.ACTION})
