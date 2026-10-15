"""Preserve/reproduce failed actual clasp contacts before selecting a correction."""
from pathlib import Path
import hashlib, json, shutil, sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent
R=H.parents[4]
W=H/'_work/failure_A'
W.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/cataphract/review/relaxed_idle_r109'),str(R/'art/hoplite/sprites')]
import native as n, render_sprites as rs
rec=n.read(H/'candidate_receipt.json')
assert n.sha(R/rec['scene'])==rec['scene_sha256']
preserved=[]
for path in [H/'checks.json', H/'state_readback.json',H/'candidate_receipt.json', H/'clasp.py',H/'check_render.py',
             H.parent/'_work/downward_check_render_A.log',H.parent/'_work/downward_check_render_A.err']:
    dest=W/path.name
    assert not dest.exists()
    shutil.copyfile(path,dest)
    preserved.append({'original':path.relative_to(R).as_posix(),'copy':dest.relative_to(R).as_posix(),'sha256':n.sha(dest)})
(W/'preserved_manifest.json').write_text(json.dumps({'scene':rec['scene'],'scene_sha256':rec['scene_sha256'],'files':preserved,'scope':'Offline A failed finite contact gate; no game build/installation or author rejection.'},indent=2)+'\n',encoding='utf8')
bpy.ops.wm.open_mainfile(filepath=str(R/rec['scene']))
s=bpy.context.scene
clasp=bpy.data.objects[rec['clasp']]
torso=next(o for o in s.objects if not o.hide_render and o.name.endswith('Full_Original_Torso'))
rows=[]
for frame in [26.,26.25,26.5,26.75,27.,64.,65.,66.,67.,68.]:
    s.frame_set(int(frame),subframe=frame%1);bpy.context.view_layer.update()
    q,t=n.gk.world_mesh(torso);cq,ct=n.gk.world_mesh(clasp)
    body=BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True)
    disk=BVHTree.FromPolygons(cq.tolist(),ct.tolist(),all_triangles=True)
    pairs=body.overlap(disk)
    M=np.array(clasp.matrix_world);normal=M[:3,2].copy();normal/=np.linalg.norm(normal)
    translations=[]
    for mm in [0,1,2,3,4,5,6,8]:
        shifted=cq+normal*(mm/1000)
        tree=BVHTree.FromPolygons(shifted.tolist(),ct.tolist(),all_triangles=True)
        translations.append({'normal_translation_mm':mm,'actual_triangle_pairs':len(body.overlap(tree))})
    rows.append({'frame':frame,'pairs':pairs,'surface_translations':translations,
                 'body_intersection_triangles_world':[q[t[a]].tolist() for a,b in pairs],
                 'clasp_intersection_triangles_world':[cq[ct[b]].tolist() for a,b in pairs]})
assert max(len(x['pairs']) for x in rows)>0,'Failed A must reproduce'
(H/'contact_diagnosis.json').write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'baseline_RED':True,'rows':rows,'limits':'Finite exact source probes; displacement probes are diagnostic, not fitted/approved correction.'},indent=2)+'\n',encoding='utf8')
cfg=n.read(R/'art/cataphract/review/sprite_pilot_r96/sprite_config.json')
rs.setup_render(cfg,32);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d==gpu[0]
s.cycles.device='GPU'
cam=n.gk.ensure_camera('Downward A contact diagnosis')
views={'front':((-.15,-.31,2.0),(0,1,-.12),.45),'quarter':((-.15,-.31,2.0),(.65,1,-.12),.55),'whole':((0,-.1,1.25),(-.6,1,-.35),4.4)}
for frame in [26.5,65.,67.]:
    s.frame_set(int(frame),subframe=frame%1);bpy.context.view_layer.update()
    for name,(center,direction,ortho) in views.items():
        n.gk.aim_camera(cam,center,direction,ortho)
        dest=W/f'{name}_{frame:05.1f}.png';assert not dest.exists()
        n.gk.render_png(cam,dest,(448,448))
    print('## Downward failed-contact views',frame,flush=True)
assert n.sha(R/rec['scene'])==rec['scene_sha256']
