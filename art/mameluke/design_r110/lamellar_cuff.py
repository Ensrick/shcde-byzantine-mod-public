"""Isolated millimetre cuff relief; original mesh/hand/stance stay untouched."""
import ast,math
import bpy,numpy as np
from mathutils import Vector
ORIGINAL='Mameluke_R102_Lamellar_Cataphract_Varangian_Bracers_Greaves_Boo'
DERIVED='Mameluke_R110_Lance_Lamellar_Cuff_Clearance'
def create(core):
    source=bpy.data.objects[ORIGINAL];ob=source.copy();ob.data=source.data.copy();ob.name=DERIVED;ob.data.name='Mameluke_R110_Lance_Cuff_Mesh';bpy.context.scene.collection.objects.link(ob);ob.hide_render=True
    assert ob.data.shape_keys is None
    return {'original':ORIGINAL,'lance':DERIVED}
def visibility(p):
    pair=p.get('cuff_pair')
    if pair:
        original=bpy.data.objects[pair['original']];derived=bpy.data.objects[pair['lance']]
        for j,s in enumerate(original.material_slots):derived.material_slots[j].link='OBJECT';derived.material_slots[j].material=s.material
        bpy.data.objects[pair['original']].hide_render=p['loadout']=='lance';bpy.data.objects[pair['lance']].hide_render=p['loadout']!='lance'
def scope(core,p):
    s=core.old.cuff_scope(p['style'])
    if p.get('cuff_pair') and p['loadout']=='lance':s[p['cuff_pair']['lance']]=s.pop(p['cuff_pair']['original'])
    return s
def metal(p):return DERIVED if p.get('cuff_pair') and p['loadout']=='lance' else ORIGINAL if p['style']=='lamellar' else 'Mameluke_R88_Cataphract_R83_Full_Original_boots'
def apply(core,p):
    a=core.a;old=core.old;ob=bpy.data.objects[DERIVED];original=bpy.data.objects[ORIGINAL]
    ids=np.array(core.read('design_r103/mesh_delta_final.json')['parts'][ORIGINAL]['changed_vertex_ids'],np.int32);assert len(ids)==602
    # Reuse the actual exercised LBS inverse, without importing its old builder.
    path=core.H.parent/'design_r100/fit_cuff.py';text=path.read_text();node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='skin_world_matrix');env={'np':np,'bpy':bpy};exec(compile(ast.get_source_segment(text,node),str(path),'exec'),env);skin=env['skin_world_matrix']
    raw=np.array([v.co[:] for v in ob.data.vertices],np.float32);assert np.array_equal(raw,np.array([v.co[:] for v in original.data.vertices],np.float32))
    attr=ob.data.attributes.new('R110_CUFF_RAW_ID','INT','POINT');attr.data.foreach_set('value',np.arange(len(raw),dtype=np.int32));ob.data.update();bpy.context.view_layer.update()
    e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
    try:
        sourceids=np.empty(len(me.vertices),np.int32);me.attributes['R110_CUFF_RAW_ID'].data.foreach_get('value',sourceids);world=np.array([list(e.matrix_world@v.co) for v in me.vertices]);lookup={int(i):world[j] for j,i in enumerate(sourceids)}
    finally:e.to_mesh_clear();ob.data.attributes.remove(attr);ob.data.update();bpy.context.view_layer.update()
    rig=bpy.data.objects[a.ACTOR];w=np.array((rig.matrix_world@rig.pose.bones['hand_r'].matrix).translation);elbow=np.array((rig.matrix_world@rig.pose.bones['lowerarm_r'].matrix).translation);d=w-elbow;d/=np.linalg.norm(d)
    maps={};deltas={};reconstruction=[]
    for i in ids:
        i=int(i)
        if i not in lookup:continue
        m=skin(ob,ob.data.vertices[i]);v=(m@np.r_[raw[i],1])[:3];reconstruction.append(float(np.max(np.abs(v-lookup[i]))));assert reconstruction[-1]<2e-6
        t=float((v-w)@d);r=v-w-t*d;radius=np.linalg.norm(r)
        if radius<.005:continue
        fade=float(np.clip((t+.060)/.060,0,1));fade=fade*fade*(3-2*fade)
        if fade<=0:continue
        maps[i]=m;deltas[i]=(r/radius)*fade
    assert len(maps)>100,'Actual current cuff selection required'
    trials=[];s=scope(core,p)
    for clearance in [.0005,.001,.0015,.002,.0025,.003]:
        # Every trial starts from exact original coordinates, never accumulates.
        ob.data.vertices.foreach_set('co',raw.reshape(-1))
        for i,m in maps.items():
            v=(m@np.r_[raw[i],1])[:3]+deltas[i]*clearance;ob.data.vertices[i].co=(np.linalg.inv(m)@np.r_[v,1])[:3]
        ob.data.update();bpy.context.view_layer.update();core.limits(rig)
        cuff=old.cuff_contacts(s);row={'clearance_m':clearance,'cuff':cuff};trials.append(row)
        if cuff[DERIVED]['exposed_hand_crossings']:continue
        weapon=old.weapon_contacts('lance');row['weapon']=weapon
        if weapon['unintended_crossings'] or weapon['weapon_floor_m']<=-.002:continue
        final=np.array([v.co[:] for v in ob.data.vertices],np.float32);changed=np.flatnonzero(np.any(final!=raw,axis=1));assert set(changed)<=set(ids)
        fixed=np.setdiff1d(np.arange(len(raw)),changed);assert np.array_equal(final[fixed],raw[fixed]);assert a.g.geo(original)==p['original_cuff_geometry_sha256']
        result={'original':ORIGINAL,'derived':DERIVED,'selected_clearance_m':clearance,'selected_original_region':602,'changed_vertex_ids':changed.tolist(),'original_coordinates':raw[changed].tolist(),'fitted_coordinates':final[changed].tolist(),'maximum_raw_delta_m':float(np.max(np.linalg.norm(final[changed]-raw[changed],axis=1))),'native_LBS_reconstruction_error_m':max(reconstruction),'trials':trials,'operation':'Outward existing cuff cross-section relief, smooth fade to zero60mm proximally. Original irregular lip/topology/UV/skin/masks/materials preserved in a separate copied mesh. Source pose/fist unchanged. Original bracer remains the saber/default geometry.','scope':'At most3mm fitted visible cuff clearance; full saved gait and visual review required. No original geometry/finger/joint/limit/material edits.'}
        core.write('lamellar_lance_cuff_geometry.json',result);return result
    ob.data.vertices.foreach_set('co',raw.reshape(-1));ob.data.update();core.write('lamellar_lance_geometry_failure.json',trials);raise AssertionError('No3mm local cuff relief clears original exposed hand')
