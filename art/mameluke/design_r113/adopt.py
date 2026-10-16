"""Reuse current Mameluke appearance/pose and exact selected BR support path."""
from pathlib import Path
import sys,json,hashlib,importlib.util
import bpy,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;P=H.parent/'design_r112';R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');O=Path(json.loads((H/'TASK.json').read_text())['output'])
def module(name,path):
    sp=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
old=module('r113_original_current_outfit',P/'outfit.py')
cap=module('r113_source_surface',H/'surface.py')
def load(style,mode):
    row=next(z for z in json.loads((P/'CURRENT_REVIEW.json').read_text())['native_setups'] if z['style']==style and z['mode']==mode)
    assert old.sha(row['scene'])==row['sha256'];assert old.sha(row['cache'])==row['cache_sha256'];bpy.ops.wm.open_mainfile(filepath=row['scene'])
    setup=json.loads(bpy.context.scene['Mameluke_R112_Setup']);x={k:bpy.data.objects[setup[k]] for k in ['rig','bow','string','arrow','lance']};x['gear']=[bpy.data.objects[n] for n in setup['gear']];x['neck_offset']=setup['neck_offset'];x['mapping']=setup['mapping'];x['copies']=[bpy.data.objects[n] for n in setup['mapping'].values()]
    with np.load(row['cache']) as z:data={k:z[k] for k in z.files}
    old.apply(x,data,0,'lance');q,tri=cap.surface(x['lance']);axis=np.array(x['lance'].matrix_world.to_3x3()@Vector((0,0,1)));axis/=np.linalg.norm(axis)
    projection=q@axis;bottom=q.mean(0)+axis*(projection.min()-q.mean(0)@axis)
    rot=Vector((0,0,1)).rotation_difference(Vector(axis)).to_matrix();canonical=(q-bottom)@np.array(rot)
    mats=[s.material for s in x['lance'].material_slots];ev=x['lance'].evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles();matids=[t.material_index for t in me.loop_triangles]
    source_uv={uv.name:np.array([uv.data[k].uv[:] for tr in me.loop_triangles for k in tr.loops],dtype=np.float32) for uv in me.uv_layers}
    ev.to_mesh_clear();assert len(matids)==len(tri)
    me=bpy.data.meshes.new('R113_Current_Arabic_Lance');me.from_pydata(canonical.tolist(),[],tri.tolist());me.update()
    for ma in mats:me.materials.append(ma)
    for po,idx in zip(me.polygons,matids):po.material_index=idx;po.use_smooth=True
    for name,uv in source_uv.items():
        layer=me.uv_layers.new(name=name);layer.data.foreach_set('uv',uv.ravel());assert np.max(np.abs(np.array([q.uv[:] for q in layer.data])-uv))<1e-7
    pole=bpy.data.objects.new('Mameluke_R113_BR_Supported_Lance',me);bpy.context.scene.collection.objects.link(pole);x['lance'].hide_render=True;x['old_lance']=x['lance'];x['new_lance']=pole
    selected=next(z for z in json.loads((H/'capture_receipt.json').read_text()) if z['mode']==mode);assert old.sha(selected['cache'])==selected['sha256']
    with np.load(selected['cache']) as z:br={k:z[k] for k in z.files}
    names=[selected['objects']['sling'],selected['objects']['cuffs']]
    with bpy.data.libraries.load(str(R/selected['source']['candidate']),link=False) as(src,dst):dst.objects=names
    support=[]
    for role,ob in zip(['sling','cuffs'],dst.objects):
        assert ob;bpy.context.scene.collection.objects.link(ob);ob.animation_data_clear();ob.parent=None
        if ob.data.shape_keys:ob.shape_key_clear()
        ob.modifiers.clear();ob.matrix_world=Matrix.Identity(4);me=ob.data.copy();ob.data=me;me.clear_geometry();me.from_pydata(br[role][0].tolist(),[],br[role+'_triangles'].tolist());me.update();ob.name='Mameluke_R113_'+role.title();ob.hide_render=False;ob.visible_camera=True
        for po in me.polygons:po.use_smooth=True
        support.append(ob)
    x['support']=support;x['pole_length']=float(np.ptp(projection));x['source']=row;x['br_source']=selected
    return x,data,br
def apply(x,data,br,i,weapon):
    check=old.apply(x,data,i,weapon);x['old_lance'].hide_render=True
    g=br['guide'][i];axis=Vector(g[1]-g[0]).normalized();rotation=Vector((0,0,1)).rotation_difference(axis).to_matrix().to_4x4();rotation.translation=Vector(g[0]);x['new_lance'].matrix_world=rotation;x['new_lance'].hide_render=weapon!='lance'
    for ob,role in zip(x['support'],['sling','cuffs']):ob.data.vertices.foreach_set('co',br[role][i].astype(np.float32).ravel());ob.data.update();ob.hide_render=weapon!='lance'
    bpy.context.view_layer.update()
    bow,_=cap.surface(x['bow']);check['selected_BR_bow_world_max_error_m']=float(np.linalg.norm(bow-br['bow'][i],axis=1).max());assert check['selected_BR_bow_world_max_error_m']<.00005
    return check
