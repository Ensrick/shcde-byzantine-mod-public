"""Lamellar-only original wrist visibility probe, no mesh/pose deformation."""
from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff_fit as f
sys.path.insert(0,str(H.parent/'design_r93'));import fit
f.open_source();ob=bpy.data.objects[f.c.common.HAND];mask=next(m for m in ob.modifiers if m.type=='MASK');group=ob.vertex_groups[mask.vertex_group];mapping={g.index:g.name for g in ob.vertex_groups}
restore=json.loads((H.parent/'design_r101/real_wrist_mesh_delta.json').read_text())
ids=[2216,2220,2221,2682];assert set(ids)<=set(restore['restored_mask_vertices'])
rows=[]
z=np.load(H/'inventory.npz');lookup={int(raw):q for q,raw in enumerate(z['hand_raw'])}
for i in ids:
 v=ob.data.vertices[i];weights={mapping[w.group]:w.weight for w in v.groups};old=restore['old_mask_weights'][str(i)]
 # These are proximal wrist/thumb-root flap points, not distal fingers.
 # Minor original thumb-root weights are real and remain unchanged.
 station,radial=f.c.inside(z['hand_world'][[lookup[i]]]);assert -.010<station[0]<.055 and radial[0]<.045
 assert weights['hand_r']>.75 and weights.get('thumb_01_r',0)<.20
 assert weights[group.name]==1 and old==0
 group.add([i],old,'REPLACE');rows.append({'vertex':i,'deform_weights':{n:w for n,w in weights.items() if n!=group.name},'original_R101_source_mask':old,'R102_mask':1,'axial_station_m':float(station[0]),'radial_distance_m':float(radial[0])})
ob.data.update();bpy.context.view_layer.update()
out=f.O/'proof_mask';assert not out.exists();out.mkdir(parents=True)
bank={r['name']:r for r in json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text())['images']}
cam=fit.setup_render(8);bpy.context.scene.render.threads_mode='FIXED';bpy.context.scene.render.threads=2;bpy.context.scene.cycles.use_denoising=True;shot=bank['grip_detail'];fit.old.gk.aim_camera(cam,shot['target'],shot['direction'],shot['ortho_m']);fit.old.gk.render_png(cam,out/'grip_detail.png',(900,900))
(H/'proof_mask.json').write_text(json.dumps({'source_sha256':f.S['scene_sha256'],'operation':'Lamellar-only restore original visibility on four proximal wrist-flap points, keep other76 original wrist restorations. Original raw hand, skinning, fingers, poses, grip and bracer geometry unchanged.','points':rows,'image':str(out/'grip_detail.png'),'contact':f.contacts()},indent=2),encoding='utf-8');print('## wrist visibility proof',rows,flush=True)
