"""R90's initial exterior placement only; never project simulated output."""
from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
rec=read(H/'head_turn_setup_receipt_L.json');p=R/rec['setup'];assert sha(p)==rec['setup_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;ob=bpy.data.objects['R109_Current_Idle_Cloth'];m=next(m for m in ob.modifiers if m.type=='CLOTH');m.show_viewport=m.show_render=False
s.frame_set(1);bpy.context.view_layer.update()
original=np.load(W/'head_turn_input_A.npz');q=original['cape'][0].copy();old=q.copy();rows=[]
for kind in ['back','top']:
    cache=np.load(W/f'head_turn_exterior_{kind}_J.npz');a=cache['points'][0];t=cache['triangles'];tree=BVHTree.FromPolygons(a.tolist(),t.tolist(),all_triangles=True)
    for i in range(15,285):
        point=q[i];origin=Vector((point[0],1.5,point[2])) if kind=='back' else Vector((point[0],point[1],3.2));direction=Vector((0,-1,0)) if kind=='back' else Vector((0,0,-1));hit=tree.ray_cast(origin,direction);axis=1 if kind=='back' else 2
        if hit[0] is not None and point[axis]<hit[0][axis]+.025:q[i,axis]=hit[0][axis]+.025
cantle=bpy.data.objects['R109 Collider Cataphract_R6_Curved_Cantle'];a,t=gk.world_mesh(cantle);tree=BVHTree.FromPolygons(a.tolist(),t.tolist(),all_triangles=True)
for i in range(15,285):
    hit=tree.ray_cast(Vector((q[i,0],q[i,1],3.2)),Vector((0,0,-1)))
    if hit[0] is not None and q[i,2]<hit[0].z+.025:q[i,2]=hit[0].z+.025
delta=q-old;assert np.max(np.abs(delta[:15]))==0
inputs=original['cape'].copy();anchor=Matrix(original['chests'][0])
for f in range(145):
    transform=Matrix(original['chests'][f])@anchor.inverted();inputs[f]+=delta@np.array(transform.to_3x3()).T
    ob.data.shape_keys.key_blocks[f'R109F_Input_{f:03d}'].data.foreach_set('co',inputs[f].astype(np.float32).ravel())
ob.data.vertices.foreach_set('co',q.astype(np.float32).ravel());ob.data.shape_keys.key_blocks['Basis'].data.foreach_set('co',q.astype(np.float32).ravel());ob.data.update();ob.data.shape_keys.update_tag()
assert c.digest([list(v.co) for v in m.settings.rest_shape_key.data])==rec['physical_pattern_sha256']
np.savez_compressed(W/'head_turn_input_M.npz',cape=inputs,plume=original['plume'],helmets=original['helmets'],chests=original['chests'])
(H/'initial_fit_M.json').write_text(json.dumps({'initial_max_shift_m':float(np.linalg.norm(delta,axis=1).max()),'shifted_points':int((np.linalg.norm(delta,axis=1)>1e-7).sum()),'initial_drape_height_m':float(np.ptp(q[:,2])),'pinned15_error_m':0,'method':'R90 back/top/cantle rays place the initial garment25mm outside actual current exterior surfaces. Initial-only fit follows chest frame; physical pattern unchanged. No simulated-output projection or loop blending.'},indent=2)+'\n',encoding='utf8')
m.show_viewport=m.show_render=True;s.frame_set(0);bpy.context.view_layer.update();retain();bpy.context.preferences.filepaths.save_version=0
dest=W/'head_turn_Native_Setup_M.blend';assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
new=dict(rec);new.update(setup=dest.relative_to(R).as_posix(),setup_sha256=sha(dest),cache_version='M',
    cloth_solver=rec['cloth_solver']+' R90 initial back/top/cantle exterior placement restored before simulation; original15 collar pins and physical pattern exact. Never fit simulated output.')
(H/'head_turn_setup_receipt_M.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf8')
(H/'head_turn_setup_receipt.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf8')
print('## R109 initial source-method placement restored',float(np.linalg.norm(delta,axis=1).max()),flush=True)
