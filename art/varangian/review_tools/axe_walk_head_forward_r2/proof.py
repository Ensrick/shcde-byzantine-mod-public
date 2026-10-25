"""Matched weapon orientation/whole-arm proofs, unchanged production materials."""
import bpy,sys,json,math,importlib.util
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
x=json.loads((S/'manifest.json').read_text());assert sha(x['candidate'])==x['candidate_sha256']
rows=[]
for label,path in [('before',SOURCE),('after',Path(x['candidate']))]:
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(480,6)
    sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False;comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look'])
    turn=bpy.data.objects['Shared_Humanoid_Height'];rig=bpy.data.objects[RIG]
    views=[('front',3,12,2.4,0,False),('quarter',4,12,2.4,0,False),('side',5,10,2.4,0,False)]
    if label=='after':views += [('grip_diagnostic_000',2,15,1.5,0,True),('grip_diagnostic_030',2,15,1.5,30,True)]
    for view,facing,elev,scale,f,hidden in views:
        sc.frame_set(f);turn.rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update()
        if hidden:
            for o in bpy.data.objects:
                if o.name.startswith('Left shield |') or o.name.startswith('Walk R2 cloak |') or o.name.startswith('Varangian_Core_sword_shield_Shield'):o.hide_render=True
        focus=Vector((0,0,.9)) if not hidden else (rig.matrix_world@rig.pose.bones['upperarm_r'].head+bpy.data.objects[WEAPON].matrix_world@Vector((0,0,.5)))/2
        a=math.radians(elev);sc.camera.location=focus+Vector((0,-5*math.cos(a),5*math.sin(a)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=scale
        p=M/'proofs'/f'{label}_{view}.png';p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();comp.shot(p);rows.append(dict(path=str(p),sha256=sha(p),scene_sha256=SOURCE_SHA if label=='before' else x['candidate_sha256'],label=label,view=view,frame=f,diagnostic_shield_cloak_hidden=hidden))
record('proof_receipt.json',dict(candidate_sha256=x['candidate_sha256'],files=rows))
