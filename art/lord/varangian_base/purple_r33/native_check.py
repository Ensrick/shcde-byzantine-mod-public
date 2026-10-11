"""Read-only exact R32 model capture; motion hashes avoid bulky frame caches."""
import bpy, hashlib, importlib.util, json, sys
from pathlib import Path
import numpy as np
REPO = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
OWN = Path(__file__).resolve().parent
SOURCE = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/donor_fit/patch_v3/Lord_R32_Exact_Source_Elbow_Patches.blend')
SOURCE_SHA = 'f68c4539d51339a7e89ae5d329e9bcd19549f6c6a40c0ce7c51cafedbe063ce6'
sys.path[:0] = [str(REPO/'art/lord/varangian_base/donor_arms_r30'), str(REPO/'art/lord/varangian_base/skirt_restore_r29'), str(REPO/'art/lord/varangian_base/elbow_fit_r32/audit_preservation')]
from stable_signature import signature
import modifier_metadata_v3 as mm
spec = importlib.util.spec_from_file_location('r33_supplement', REPO/'art/lord/varangian_base/waist_connection_r31/audit_preservation/scoped_guard.py')
supp = importlib.util.module_from_spec(spec); spec.loader.exec_module(supp)

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(v): return hashlib.sha256(json.dumps(v, sort_keys=True, allow_nan=False).encode()).hexdigest()
def write(p,v): Path(p).write_text(json.dumps(v,indent=2,allow_nan=False),encoding='utf-8')
def b_hash(seq, prop, dtype, count):
    a=np.empty(count,dtype=dtype);seq.foreach_get(prop,a);return hashlib.sha256(a.tobytes()).hexdigest()
def state():
    bpy.context.scene.frame_set(240);bpy.context.view_layer.update()
    slots={o.name:[{'link':s.link,'material':s.material.name if s.material else None} for s in o.material_slots] for o in bpy.data.objects if o.type=='MESH'}
    attrs={}
    fields={'INT32_2D':'value','INT16_2D':'value','INT':'value','BOOLEAN':'value','FLOAT':'value','FLOAT2':'vector','FLOAT_VECTOR':'vector','BYTE_COLOR':'color','FLOAT_COLOR':'color'}
    for m in bpy.data.meshes:
        attrs[m.name]={}
        for a in m.attributes:
            assert a.data_type in fields,('Unhandled attribute',a.name,a.data_type)
            prop=fields[a.data_type]
            attrs[m.name][a.name]={'domain':a.domain,'type':a.data_type,'data':digest([mm.plain(getattr(d,prop),m.name+'/'+a.name) for d in a.data])}
    nodes={m.name:{'flags':{p:mm.plain(getattr(m,p),m.name+'/'+p) for p in ['surface_render_method','use_backface_culling','use_nodes','use_screen_refraction'] if hasattr(m,p)},'properties':{k:mm.plain(m[k],m.name+'/'+k) for k in m.keys()},'nodes':{n.name:{p:mm.plain(getattr(n,p),m.name+'/'+n.name+'/'+p) for p in ['operation','blend_type','data_type','layer_name','attribute_name','noise_dimensions','space','uv_map'] if hasattr(n,p)} for n in m.node_tree.nodes} if m.node_tree else {},'drivers':bool(m.animation_data or (m.node_tree and m.node_tree.animation_data))} for m in bpy.data.materials}
    return {'signature':signature(),'supplement':supp.supplemental_metadata(),'modifiers':mm.capture(),'slots':slots,'attributes':attrs,'materials':nodes}

def motion():
    s=bpy.context.scene
    names=sorted(o.name for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.hide_viewport and not o.hide_get())
    rigs=sorted(o.name for o in bpy.data.objects if o.type=='ARMATURE')
    rows=[];counts={};shader_rows=[]
    for i in range(241):
        frame=240+i*.5;s.frame_set(int(frame),subframe=frame-int(frame));bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();h=hashlib.sha256()
        for name in names:
            o=bpy.data.objects[name];ev=o.evaluated_get(dg);m=ev.to_mesh()
            a=np.empty(len(m.vertices)*3,dtype=np.float32);m.vertices.foreach_get('co',a)
            co=a.reshape(-1,3).astype(np.float64);mat=np.array(ev.matrix_world,dtype=np.float64);world=co@mat[:3,:3].T+mat[:3,3]
            assert np.isfinite(world).all();h.update(name.encode());h.update(world.tobytes())
            h.update(b_hash(m.loops,'vertex_index',np.int32,len(m.loops)).encode());h.update(b_hash(m.polygons,'loop_total',np.int32,len(m.polygons)).encode());h.update(b_hash(m.vertices,'normal',np.float32,len(m.vertices)*3).encode())
            count=[len(m.vertices),len(m.polygons),len(m.loops)];counts.setdefault(name,count);assert counts[name]==count,(name,'Evaluated topology changes',i)
            ev.to_mesh_clear()
        for name in rigs:
            o=bpy.data.objects[name];h.update(np.array(o.matrix_world,dtype=np.float64).tobytes())
            for b in o.pose.bones:h.update(b.name.encode());h.update(np.array(b.matrix,dtype=np.float64).tobytes())
        mace=bpy.data.objects['Lord_Mace'];h.update(np.array(mace.matrix_world,dtype=np.float64).tobytes())
        rows.append(h.hexdigest())
        shader_rows.append(digest({n:[(q.material.name if q.material else None,q.link) for q in bpy.data.objects[n].material_slots] for n in names}))
        if i%60==0:print('## R33 native motion',i,'/240',flush=True)
    s.frame_set(240);bpy.context.view_layer.update()
    assert len(set(shader_rows))==1,'Material assignments change with motion'
    return {'frames':[240+i*.5 for i in range(241)],'phase_sha256':rows,'evaluated_counts':counts,'all_rigs':rigs,'assignment_phase_sha256':shader_rows[0]}

def protect(old,new,plan):
    # Only five actual OBJECT-linked slots change; shared mesh DATA stays exact.
    import copy
    q=copy.deepcopy(new)
    for n,r in plan['objects'].items():
        assert old['slots'][n]==r['source_slots'];assert new['slots'][n]==[{'link':'OBJECT','material':r['purple_material']}]
        q['slots'][n]=old['slots'][n]
    for n in plan['new_materials']:
        for scope in ('materials',):assert n in q[scope];del q[scope][n]
        assert n in q['signature']['materials'];del q['signature']['materials'][n]
        assert n in q['supplement']['material_image_bindings'];del q['supplement']['material_image_bindings'][n]
    assert digest(old)==digest(q),'Protected native model/shaders/rig state changed'
    return {'all_existing_native_fields':'EXACT within exact declared material-slot exception','new_materials':plan['new_materials']}
