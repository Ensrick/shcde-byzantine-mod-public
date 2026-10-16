"""Exact sampled full-body action on the approved equipped R113 native."""
from pathlib import Path
import json,sys,hashlib,importlib.util
import bpy,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;T=json.loads((H/'TASK.json').read_text());O=Path(T['output']);P=H.parent/'design_r113'
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
old=module('r114_unchanged_outfit_apply',H.parent/'design_r112/outfit.py')
def sha(p):return old.sha(p)
def npz(p):
    with np.load(p) as z:return {k:z[k] for k in z.files}
def resolve_file(path,*fallbacks):
    paths=[Path(path)]+[Path(p) for p in fallbacks];return next((p for p in paths if p.exists()),paths[0])
def native_file(record):return resolve_file(record['scene'],O/'native'/Path(record['scene']).name)
def cache(record,role):
    name=Path(record['cache']).name;p=resolve_file(record['cache'],O/role/name,O/'deps'/name,O.parent/'deps'/name);expected=record.get('cache_sha256',record.get('sha256'));assert expected and sha(p)==expected;return npz(p)
def surface(ob):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    try:
        co=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',co);m=np.array(ev.matrix_world);co=co.reshape(-1,3)@m[:3,:3].T+m[:3,3];me.calc_loop_triangles();tr=np.empty(len(me.loop_triangles)*3,np.int32);me.loop_triangles.foreach_get('vertices',tr);return co,tr.reshape(-1,3)
    finally:ev.to_mesh_clear()
def bbox(ob):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=np.array(ev.matrix_world);q=np.array(ev.bound_box)@m[:3,:3].T+m[:3,3];return np.array([q.min(0),q.max(0)])
def overlap(a,b):return not (np.any(a[1]<b[0]) or np.any(a[0]>b[1]))
def stamp(ob):
    h=hashlib.sha256();me=ob.data
    if ob.type=='MESH':
        q=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',q);h.update(q.tobytes());q=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',q);h.update(q.tobytes());q=np.empty(len(me.polygons),np.int32);me.polygons.foreach_get('material_index',q);h.update(q.tobytes())
        for uv in me.uv_layers:
            q=np.empty(len(uv.data)*2,np.float32);uv.data.foreach_get('uv',q);h.update(uv.name.encode());h.update(q.tobytes())
    h.update(str([s.material.name if s.material else None for s in ob.material_slots]).encode());return h.hexdigest()
def bind():
    p=json.loads(bpy.context.scene['Mameluke_R112_Setup']);n=json.loads(bpy.context.scene['Mameluke_R113_Setup']);x={k:bpy.data.objects[p[k]] for k in ['rig','bow','string','arrow','lance']};x.update(old_lance=bpy.data.objects[n['old_pole']],new_lance=bpy.data.objects[n['pole']],support=[bpy.data.objects[z] for z in n['support']],gear=[bpy.data.objects[z] for z in p['gear']],copies=[bpy.data.objects[z] for z in p['mapping'].values()],neck_offset=p['neck_offset']);return x,p
def load(style,mode,native=None):
    row=next(z for z in json.loads((P/'CURRENT_REVIEW.json').read_text())['native_setups'] if z['style']==style and z['mode']==mode)
    path=resolve_file(native,O/'native'/Path(native).name) if native else Path(row['scene']);assert native or sha(path)==row['sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));x,p=bind();base=cache(p['cache'],'base');x['source']=row;x['style']=style;x['mode']=mode;x['protected']={ob.name:stamp(ob) for ob in x['copies']};return x,base
def action(base,mode,aim):
    row=next(r for r in json.loads((H/'motion_receipt.json').read_text()) if r['id']==mode+'_'+str(aim));data=dict(base);data.update(cache(row,'motion'));assert np.array_equal(data['indices'],base['indices'])
    name=('standing' if mode=='stationary' else 'moving')+'_aim_'+str(aim);brrow=next(r for r in json.loads((H/'donor_receipt.json').read_text()) if r['id']==name);br=cache(brrow,'donor');err=float(np.linalg.norm(data['bow_vertices']-br['bow'],axis=2).max());assert err<.00005,(name,err);return data,br,{'motion':row,'donor':brrow,'actual_bow_max_difference_m':err}
def displacement(br,offset):
    centers=br['sling'].reshape(len(br['indices']),-1,6,3).mean(2);g=br['guide'];axis=g[:,1]-g[:,0];axis/=np.linalg.norm(axis,axis=1)[:,None];v=centers-g[:,None,0];distance=np.linalg.norm(v-np.sum(v*axis[:,None,:],axis=2)[:,:,None]*axis[:,None,:],axis=2);w=np.clip(1-distance/.18,0,1);w=w*w*(3-2*w);return np.repeat(w,6,axis=1)[:,:,None]*np.array(offset)[None,None,:]
def apply(x,data,br,i,weapon,offset,delta=None):
    # Camera/loadout comparisons of exactly the same sample need only visibility
    # changes. Keep references (not recycled id values), and never skip a changed
    # action/index/mount. This leaves the source pose readbacks intact.
    if x.get('_last_data') is data and x.get('_last_br') is br and x.get('_last_index')==i and np.array_equal(x.get('_last_offset'),offset):
        x['old_lance'].hide_render=True;x['new_lance'].hide_render=weapon!='lance'
        for ob in x['support']:ob.hide_render=weapon!='lance'
        bpy.context.view_layer.update();return dict(x['_last_check'])
    check=old.apply(x,data,i,weapon);x['old_lance'].hide_render=True;g=br['guide'][i];rot=Vector((0,0,1)).rotation_difference(Vector(g[1]-g[0]).normalized()).to_matrix().to_4x4();rot.translation=Vector(g[0]+offset);x['new_lance'].matrix_world=rot;x['new_lance'].hide_render=weapon!='lance'
    if delta is None:delta=displacement(br,offset)
    for ob,role,points in [(x['support'][0],'sling',br['sling'][i]+delta[i]),(x['support'][1],'cuffs',br['cuffs'][i]+offset)]:
        assert len(ob.data.vertices)==len(points) and len(ob.data.polygons)==len(br[role+'_triangles']);ob.data.vertices.foreach_set('co',points.astype(np.float32).ravel());ob.data.update();ob.hide_render=weapon!='lance'
    bpy.context.view_layer.update();x.update(_last_data=data,_last_br=br,_last_index=i,_last_offset=np.array(offset).copy(),_last_check=dict(check));return check
def guarded(x):return [o for o in x['copies']+x['gear']+[x['bow'],x['string'],x['arrow']] if not o.hide_render and o.visible_camera]
def bounds():
    boxes=[bbox(o) for o in bpy.context.scene.objects if o.type in ['MESH','CURVE'] and not o.hide_render and o.visible_camera];return np.array([np.array(boxes)[:,0].min(0),np.array(boxes)[:,1].max(0)])
