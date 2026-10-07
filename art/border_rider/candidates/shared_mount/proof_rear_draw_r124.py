"""Equipped front/quarter and unobstructed arm proof at complete action phases."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
OUT=R/'art/border_rider/review/rear_draw_r124'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    rec=json.loads((OUT/'rear_draw_r124_receipt.json').read_text())
    p=R/rec['candidate'];assert sha(p)==rec['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(p));cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
    rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU';cam=gk.ensure_camera('R124_Arm_Proof')
    frames={};phases=(0,8,14,20,38,59);hidden=[]
    for view,d in (('front',(0,1,-.08)),('front_quarter',(1,1,-.10)),('arm_unobstructed',(1,0,-.06))):
        for i in phases:
            bpy.context.scene.frame_set(rec['start']+i)
            if view=='arm_unobstructed':
                for obj in bpy.context.scene.objects:
                    if obj.type=='MESH' and not obj.hide_render and ('VikingShiel' in obj.name or obj.name=='BR_R89_Loop_Fitted_Cloth'):
                        if obj.animation_data and obj.animation_data.action:
                            act=obj.animation_data.action.copy();obj.animation_data.action=act
                            for fc in list(act.fcurves):
                                if fc.data_path=='hide_render':act.fcurves.remove(fc)
                        obj.hide_render=True
                        hidden.append(obj.name)
            gk.aim_camera(cam,Vector((-.15,-.35,1.7)),Vector(d),2.8)
            dest=OUT/'_work/proof'/view/f'{i+1:03d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            gk.render_png(cam,dest,(640,640));frames[dest.relative_to(OUT).as_posix()]=sha(dest)
    (OUT/'arm_proof_frames.json').write_text(json.dumps(dict(candidate_sha256=rec['candidate_sha256'],
        frames=frames,phases=list(phases),fps=30,
        diagnostic_hidden='arm_unobstructed only: round shield and cloak; saved scene unchanged',hidden_objects=sorted(set(hidden)),
        candidate_unchanged=sha(p)==rec['candidate_sha256'],recipe_sha256=sha(__file__)),indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
