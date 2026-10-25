"""Current fitted B proofs, including actual inner left arm and clear diagnostic."""
import bpy,sys,json,math,importlib.util
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
x=json.loads((S/'manifest_b.json').read_text());assert sha(x['candidate'])==x['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=x['candidate'],load_ui=False)
spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(480,6)
sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False;comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look'])
turn=bpy.data.objects['Shared_Humanoid_Height'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rows=[]
for view,facing,scale,hidden in [('front',3,2.4,False),('inside',7,1.1,False),('arm_clear',6,1.1,True),('back',7,2.4,False)]:
    for f in [0,15,30,45]:
        sc.frame_set(f);turn.rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update()
        for n in [x['shield'],x['shield']+'__ReviewPaint']+list(x['hardware_mounts'])+x['cloth']:bpy.data.objects[n].hide_render=hidden
        focus=(rig.matrix_world@rig.pose.bones['upperarm_l'].head+rig.matrix_world@rig.pose.bones['hand_l'].head)/2 if scale<2 else Vector((0,0,.9))
        angle=math.radians(12);sc.camera.location=focus+Vector((0,-5*math.cos(angle),5*math.sin(angle)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=scale
        p=M/'proofs_b'/view/f'{f:03}.png';p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();comp.shot(p);rows.append(dict(path=str(p),sha256=sha(p),view=view,frame=f,diagnostic_shield_cloak_hidden=hidden))
record('proof_receipt_b.json',dict(candidate_sha256=x['candidate_sha256'],files=rows));print('AXE_WALK_B_PROOFS_COMPLETE',flush=True)
