"""Replace cropped dressed proof with measured actual evaluated framing."""
from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import fit
S=json.loads((H/'scene_receipt.json').read_text());V=json.loads((H/'render_receipt.json').read_text())
assert fit.g.sha(S['scene'])==S['scene_sha256']==V['scene_sha256']
history=H/'render_receipt_cropped_helmet_v1.json'
if history.exists():assert json.loads(history.read_text())==V
else:history.write_text(json.dumps(V,indent=2))
bpy.ops.wm.open_mainfile(filepath=S['scene']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
O=Path(S['scene']).parent/'saved_full_helmet_proof_v3';assert not O.exists();O.mkdir()
kit={fit.HEAD,fit.HELMET,fit.WRAP,'CC0_Eyes','CC0_Eyebrows','Mameluke_CC0_Black_Beard_R11'}
keep=kit|{fit.TORSO}
for o in bpy.context.scene.objects:
    if o.type in ['MESH','CURVE']:o.hide_render=o.name not in keep
# Use actual face-bearing evaluated points. Unused raw vertices or a cropped
# prior preview cannot define framing coverage.
points=[p for n in sorted(kit) for p in fit.face_points(bpy.data.objects[n])]
assert len(points)>100000
cam=fit.setup_render(16);rows=[]
views={'front':(0,1,-.02),'right':(1,0,-.02),'back':(0,-1,-.02),'left':(-1,0,-.02),'posterior_quarter':(1,-1,-.02)}
for name,d in views.items():
    target=Vector((0,-.315,2.08));fit.old.gk.aim_camera(cam,target,d,1.)
    bpy.context.view_layer.update()
    local=np.array([cam.matrix_world.inverted()@p for p in points]);lo,hi=local[:,:2].min(0),local[:,:2].max(0)
    center=(lo+hi)/2
    target+=cam.matrix_world.to_3x3().col[0]*float(center[0])+cam.matrix_world.to_3x3().col[1]*float(center[1])
    ortho=max(.72,float(np.max(hi-lo))/.84)
    fit.old.gk.aim_camera(cam,target,d,ortho);bpy.context.view_layer.update()
    projected=np.array([world_to_camera_view(bpy.context.scene,cam,p) for p in points]);bounds=[projected[:,:2].min(0).tolist(),projected[:,:2].max(0).tolist()]
    assert np.min(projected[:,:2])>.07999 and np.max(projected[:,:2])<.92001 and np.min(projected[:,2])>0,('Clipped head kit',name,bounds)
    q=fit.render(cam,O/('dressed_'+name+'.png'),d,ortho,tuple(target),720)
    rows.append(dict(key='dressed_'+name,camera=dict(direction=list(d),ortho_m=ortho,target=list(target)),
        actual_evaluated_kit_point_count=len(points),normalized_actual_kit_bounds=bounds,
        minimum_framing_padding_pixels=float(min(np.min(projected[:,:2]),1-np.max(projected[:,:2]))*720),**q))
    print('## R93 fully framed saved native',name,rows[-1]['minimum_framing_padding_pixels'],flush=True)
assert fit.g.sha(S['scene'])==S['scene_sha256']
V['images']=[q for q in V['images'] if not q['key'].startswith('dressed_')]+rows
V['superseded_cropped_dressed_receipt']=str(history)
V['framing']='Replacement dressed proofs frame every actual face-bearing head/helmet/wrap/eye/beard point with at least8%padding; no native model change.'
(H/'render_receipt.json').write_text(json.dumps(V,indent=2))
