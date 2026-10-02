"""Closer arm-loop and unobstructed diagnostic cameras for the R43 poses."""
import sys,json
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import hip_thrust_r43 as u
FINAL=u.OUT
u.OUT=FINAL
original_actor=u.shot.actor_from_stage
original_render=u.base.hc.gk.render_png
STAGE=None

def actor(stage,rest):
    global STAGE
    STAGE=stage
    return original_actor(stage,rest)

def render(cam,dest,res):
    dest=Path(dest)
    original_render(cam,dest,res)
    if dest.parent.name!='game':return
    dest=FINAL/'_work/arm_details/frames/game'/dest.name;dest.parent.mkdir(parents=True,exist_ok=True)
    STAGE.sc.tt.matrix_world=Matrix.Identity(4);bpy.context.view_layer.update()
    aim=u.base.hc.gk.aim_camera
    target=Vector((-.16,-.30,1.78))
    aim(cam,target,Vector((1,1,-.12)),1.75)
    original_render(cam,dest,(640,640))
    phase=int(dest.stem)
    if phase not in (0,16,38):return
    shield=bpy.data.objects['BR_Chi_Rho_Shield_Arm']
    for name,d,hidden in [('front',(0,1,-.08),False),('diagnostic',(1,1,-.12),True)]:
        before=shield.hide_render
        try:
            shield.hide_render=hidden
            aim(cam,target,Vector(d),1.75)
            path=FINAL/'_work/arm_details/proofs'/name/dest.name;path.parent.mkdir(parents=True,exist_ok=True)
            original_render(cam,path,(640,640))
        finally:shield.hide_render=before

u.shot.actor_from_stage=actor
u.base.hc.gk.render_png=render
u.main()
