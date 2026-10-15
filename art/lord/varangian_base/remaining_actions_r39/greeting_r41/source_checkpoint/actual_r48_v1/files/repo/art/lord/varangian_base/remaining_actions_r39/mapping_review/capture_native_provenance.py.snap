"""Read-only original native surface/material/skin/binding provenance capture.

Call on the protected source before pose edits. Adds no mesh attributes and
does not certify contact quality. Generated/masked mapping is explicit unknown.
"""
from pathlib import Path
import bpy,json,hashlib
import numpy as np

def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def weights(mesh,groups):
    result=np.zeros((len(mesh.vertices),len(groups)),dtype=np.float32)
    for v in mesh.vertices:
        for g in v.groups:
            if g.group>=len(groups):raise ValueError('Evaluated source group outside real object group table')
            result[v.index,g.group]=g.weight
    return result

def source_indices(mesh):
    result={}
    for attr in mesh.attributes:
        if attr.domain!='POINT' or attr.data_type!='INT' or not any(s in attr.name.lower() for s in ('source','original','orig_index')):continue
        values=np.empty(len(attr.data),dtype=np.int32);attr.data.foreach_get('value',values);result[attr.name]=values
    return result

def capture(out,source,source_sha,objects):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    if sha(source)!=source_sha:raise ValueError('Protected source checksum changed')
    dg=bpy.context.evaluated_depsgraph_get();dg.update();arrays={};rows=[]
    for index,name in enumerate(objects):
        ob=bpy.data.objects[name]
        if ob.type!='MESH':raise ValueError('Source physical selection is not a mesh '+name)
        prefix='object_'+str(index).zfill(3);raw=ob.data;raw.calc_loop_triangles();groups=[g.name for g in ob.vertex_groups]
        rp=np.array([v.co[:] for v in raw.vertices],dtype=float).reshape(-1,3)
        rt=np.array([t.vertices[:] for t in raw.loop_triangles],dtype=np.int32).reshape(-1,3)
        rpoly=np.array([t.polygon_index for t in raw.loop_triangles],dtype=np.int32)
        rmat=np.array([raw.polygons[t.polygon_index].material_index for t in raw.loop_triangles],dtype=np.int32)
        arrays[prefix+'_raw_points']=rp;arrays[prefix+'_raw_triangles']=rt;arrays[prefix+'_raw_polygon_ids']=rpoly
        arrays[prefix+'_raw_triangle_material_ids']=rmat;arrays[prefix+'_raw_weights']=weights(raw,groups)
        raw_indices=source_indices(raw)
        for n,(attr,values) in enumerate(raw_indices.items()):arrays[prefix+'_raw_source_index_'+str(n)]=values
        evaluated=ob.evaluated_get(dg);mesh=evaluated.to_mesh(preserve_all_data_layers=True,depsgraph=dg)
        try:
            mesh.calc_loop_triangles();ep=np.array([v.co[:] for v in mesh.vertices],dtype=float).reshape(-1,3)
            et=np.array([t.vertices[:] for t in mesh.loop_triangles],dtype=np.int32).reshape(-1,3)
            epoly=np.array([t.polygon_index for t in mesh.loop_triangles],dtype=np.int32)
            emat=np.array([mesh.polygons[t.polygon_index].material_index for t in mesh.loop_triangles],dtype=np.int32)
            arrays[prefix+'_evaluated_points_local']=ep;arrays[prefix+'_evaluated_triangles']=et
            arrays[prefix+'_evaluated_polygon_ids']=epoly;arrays[prefix+'_evaluated_triangle_material_ids']=emat
            arrays[prefix+'_evaluated_weights']=weights(mesh,groups)
            ei=source_indices(mesh)
            for n,(attr,values) in enumerate(ei.items()):arrays[prefix+'_evaluated_source_index_'+str(n)]=values
            active=[m.type for m in ob.modifiers if m.show_viewport or m.show_render]
            identity=(all(kind in ('ARMATURE','COLLISION') for kind in active) and len(raw.vertices)==len(mesh.vertices)
                      and np.array_equal(rt,et) and np.array_equal(rpoly,epoly) and np.array_equal(rmat,emat))
            # An allowed known topology-preserving stack plus exact real native
            # topology permits identity; equal counts alone do not.
            mapping='VERIFIED identity for known topology-preserving stack and exact raw/evaluated topology/material IDs' if identity else 'UNKNOWN generated/masked/remapped surface; no guessed nearest-vertex mapping'
            if identity:arrays[prefix+'_evaluated_to_raw_vertex']=np.arange(len(ep),dtype=np.int32)
            row=dict(name=name,prefix=prefix,raw_vertices=len(rp),raw_triangles=len(rt),evaluated_vertices=len(ep),evaluated_triangles=len(et),
                 physical_status='NONEMPTY actual native surface' if len(et) else 'EMPTY physical surface, no clearance claim',
                 group_names=groups,materials=[dict(index=i,link=s.link,material=s.material.name if s.material else None) for i,s in enumerate(ob.material_slots)],
                 raw_source_index_attributes=list(raw_indices),evaluated_source_index_attributes=list(ei),mapping=mapping,
                 evaluated_to_raw_identity=identity,parent=ob.parent.name if ob.parent else None,parent_type=ob.parent_type,parent_bone=ob.parent_bone,
                 matrix_parent_inverse=np.array(ob.matrix_parent_inverse).tolist(),matrix_basis=np.array(ob.matrix_basis).tolist(),
                 original_matrix_world=np.array(evaluated.matrix_world).tolist(),original_source_frame=bpy.context.scene.frame_current,
                 modifiers=[dict(name=m.name,type=m.type,viewport=m.show_viewport,render=m.show_render,
                       rig=m.object.name if m.type=='ARMATURE' and m.object else None,
                       preserve_volume=m.use_deform_preserve_volume if m.type=='ARMATURE' else None) for m in ob.modifiers])
            rows.append(row)
        finally:evaluated.to_mesh_clear()
    f=out/'SOURCE_PROVENANCE.npz';np.savez_compressed(f,**arrays)
    result=dict(status='READ-ONLY ORIGINAL NATIVE PROVENANCE; contact quality/visibility/penetration unclassified',source=str(source),source_sha256=source_sha,
                original_source_frame=bpy.context.scene.frame_current,recipe_sha256=sha(__file__),npz=str(f),npz_sha256=sha(f),objects=rows,
                coverage='Actual raw/evaluated triangles, real material/polygon IDs, real per-vertex weights/group tables, existing source-index attributes and root parenting/binding. No new attributes, material/mesh/weight/pose edits or nearest-point identity assumptions.',
                limits='Original single-pose source capture only. Identity mappings require known non-topology-changing stack and exact real topology/materials. Masked/generated surfaces stay unmapped. Skin/joint-local transport, signed depth, source/candidate seam visibility, continuous motion and author approval remain separate.')
    (out/'SOURCE_PROVENANCE.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    if sha(source)!=source_sha:raise ValueError('Protected original file changed during read-only capture')
    return result
