"""Preserve the cropped camera trial; frame the full native action, not one pose."""
from pathlib import Path
import json,shutil,sys
import bpy
import numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[4];W=H/'_work/whole_fitted_B';W.mkdir(parents=True,exist_ok=True)
F=H/'_work/framing_B';F.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/cataphract/review/relaxed_idle_r109'),str(R/'art/hoplite/sprites')]
import native as n,render_sprites as rs
preserved=[]
for path in [H/'render_receipt.json',H/'media_receipt.json',H/'audit_delivery.py',H/'check_render.py']:
    dest=F/path.name;assert not dest.exists();shutil.copyfile(path,dest)
    preserved.append({'path':path.relative_to(R).as_posix(),'copy':dest.relative_to(R).as_posix(),'sha256':n.sha(dest)})
old=n.read(F/'render_receipt.json');bad=[]
for row in old['rows']:
    if row['view']!='quarter':continue
    im=bpy.data.images.load(str(R/row['path']),check_existing=False)
    pixels=np.empty(len(im.pixels),dtype=np.float32);im.pixels.foreach_get(pixels)
    a=pixels.reshape(im.size[1],im.size[0],4)[:,:,3];y,x=np.where(a>8/255)
    bpy.data.images.remove(im)
    margin=min(int(x.min()),int(y.min()),a.shape[1]-1-int(x.max()),a.shape[0]-1-int(y.max()))
    if margin<=0:bad.append(row['frame'])
assert bad,'Original camera failure must reproduce'
(H/'framing_regression.json').write_text(json.dumps({'status':'RED original one-pose-sized camera','cropped_native_frames':bad,'preserved':preserved,'scene_unchanged':True},indent=2)+'\n',encoding='utf8')
rec=n.read(H/'candidate_receipt.json');path=R/rec['scene'];assert n.sha(path)==rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene
cfg=n.read(R/'art/cataphract/review/sprite_pilot_r96/sprite_config.json');rs.setup_render(cfg,32);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d==gpu[0]
s.cycles.device='GPU';cam=n.gk.ensure_camera('Downward full-action fixed camera')
n.gk.aim_camera(cam,(0,-.1,1.5),(-1.,.65,-.3),4.)
basis=cam.matrix_world.to_3x3();right=np.array(basis.col[0]);up=np.array(basis.col[1]);forward=np.array(basis.col[2]);points=[];counts=[]
for frame in range(0,101,2):
    s.frame_set(frame);bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get();count=0
    for ob in s.objects:
        if ob.hide_render or ob.name=='Ground' or ob.type not in ['MESH','CURVE']:continue
        evaluated=ob.evaluated_get(deps)
        points.extend([np.array(evaluated.matrix_world@Vector(p)) for p in evaluated.bound_box]);count+=1
    counts.append(count)
q=np.array(points);plane=np.column_stack([q@right,q@up]);low=plane.min(0);high=plane.max(0);middle=(low+high)/2
center=right*middle[0]+up*middle[1]+forward*float(np.median(q@forward))
size=(960,768);ortho=float(max(high[1]-low[1],(high[0]-low[0])/(size[0]/size[1]))*1.10)
n.gk.aim_camera(cam,center.tolist(),(-1.,.65,-.3),ortho)
rows=[x for x in old['rows'] if x['view']!='quarter']
for frame in range(0,101,2):
    s.frame_set(frame);bpy.context.view_layer.update();dest=W/f'{frame:03d}.png';assert not dest.exists()
    n.gk.render_png(cam,dest,size)
    rows.append({'frame':frame,'view':'quarter_full','path':dest.relative_to(R).as_posix(),'sha256':n.sha(dest)})
    if frame%20==0:print('## Downward full-reach camera',frame,flush=True)
out=dict(old,rows=rows,full_action_camera={'size':size,'center':center.tolist(),'ortho':ortho,'visible_object_count_range':[min(counts),max(counts)],'scope':'One fixed camera fitted to evaluated visible object bounds at all51 native review phases, including the full lance; no native scene or motion edit.'})
(H/'render_receipt.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
assert n.sha(path)==rec['scene_sha256']
