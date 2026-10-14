"""R39 observer: source polygons stay fixed; native n-gon diagonals may vary.

No mesh edit. This only admits tessellation after actual source/evaluated loop,
vertex order, material and topology-preserving modifier evidence agrees.
"""
from collections import Counter
import numpy as np

def polygon_triangles(polygons, triangles, polygon_ids):
    """Exact oriented polygon boundary, no missing/extra/reversed triangle."""
    triangles=np.asarray(triangles,dtype=np.int64)
    polygon_ids=np.asarray(polygon_ids,dtype=np.int64)
    if triangles.ndim!=2 or triangles.shape[1]!=3 or polygon_ids.shape!=(len(triangles),):
        raise RuntimeError('Malformed actual tessellation')
    if set(polygon_ids.tolist())!=set(range(len(polygons))):
        raise RuntimeError('Changed/deleted actual polygon IDs')
    for index,vertices in enumerate(polygons):
        rows=triangles[polygon_ids==index]
        if len(vertices)<3 or len(set(vertices))!=len(vertices) or len(rows)!=len(vertices)-2:
            raise RuntimeError('Changed/degenerated polygon tessellation '+str(index))
        edges=Counter()
        for triangle in rows:
            if len(set(triangle.tolist()))!=3 or not set(triangle.tolist())<=set(vertices):
                raise RuntimeError('Triangle escapes original polygon '+str(index))
            edges.update((int(triangle[i]),int(triangle[(i+1)%3])) for i in range(3))
        for a,b in list(edges):
            count=min(edges[(a,b)],edges[(b,a)])
            if count:edges[(a,b)]-=count;edges[(b,a)]-=count
        boundary=Counter({edge:count for edge,count in edges.items() if count})
        expected=Counter((vertices[i],vertices[(i+1)%len(vertices)]) for i in range(len(vertices)))
        if boundary!=expected:
            raise RuntimeError('Actual triangles do not preserve oriented polygon '+str(index))
    return True

def source_snapshot(obj):
    polygons=[tuple(p.vertices[:]) for p in obj.data.polygons]
    return dict(points=np.array([v.co[:] for v in obj.data.vertices],dtype=float),
                polygons=polygons,material_ids=[p.material_index for p in obj.data.polygons],
                materials=[(s.link,s.material.name if s.material else None) for s in obj.material_slots],
                modifiers=[(m.name,m.type,m.show_viewport,m.show_render,
                    m.object.name if m.type=='ARMATURE' and m.object else None,
                    m.use_deform_preserve_volume if m.type=='ARMATURE' else None) for m in obj.modifiers])

def observe(obj, original, expected_triangles):
    import bpy
    current=source_snapshot(obj)
    evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=evaluated.to_mesh(preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get())
    try:
        mesh.calc_loop_triangles()
        record=dict(raw_points=current['points'],raw_polygons=current['polygons'],
                    raw_material_ids=current['material_ids'],
                    evaluated_points_local=np.array([v.co[:] for v in mesh.vertices],dtype=float),
                    evaluated_polygons=[tuple(p.vertices[:]) for p in mesh.polygons],
                    evaluated_material_ids=[p.material_index for p in mesh.polygons],
                    triangles=np.array([t.vertices[:] for t in mesh.loop_triangles],dtype=np.int64),
                    triangle_polygon_ids=np.array([t.polygon_index for t in mesh.loop_triangles],dtype=np.int64),
                    source_vertex_ids=np.arange(len(mesh.vertices),dtype=np.int64))
    finally:evaluated.to_mesh_clear()
    # Return observation and any refusal together so caller records failing
    # phase arrays before throwing. Identity is confined to known ARMATURE /
    # COLLISION stacks, unchanged native vertex order and exact polygon loops.
    errors=[]
    if any(m[1] not in ('ARMATURE','COLLISION') for m in original['modifiers']):errors.append('Unproved topology-preserving modifier stack')
    if current['modifiers']!=original['modifiers']:errors.append('Original modifier stack changed')
    if current['materials']!=original['materials']:errors.append('Original material slots changed')
    if not np.array_equal(current['points'],original['points']):errors.append('Original raw vertices changed')
    if current['polygons']!=original['polygons'] or current['material_ids']!=original['material_ids']:errors.append('Original raw polygon connectivity/materials changed')
    if len(record['evaluated_points_local'])!=len(original['points']):errors.append('Evaluated vertex count changed')
    if record['evaluated_polygons']!=original['polygons']:errors.append('Evaluated polygon/source-index correspondence changed')
    if record['evaluated_material_ids']!=original['material_ids']:errors.append('Evaluated polygon materials changed')
    if not np.array_equal(record['triangles'],expected_triangles):errors.append('Captured surface and actual tessellation disagree')
    try:polygon_triangles(record['evaluated_polygons'],record['triangles'],record['triangle_polygon_ids'])
    except RuntimeError as error:errors.append(str(error))
    return record,errors

def pack(prefix,variants,indices,original):
    arrays={prefix+'_triangulation_index':np.array(indices,dtype=np.int16),
            prefix+'_source_polygon_vertices':np.array([v for p in original['polygons'] for v in p],dtype=np.int64),
            prefix+'_source_polygon_offsets':np.cumsum([0]+[len(p) for p in original['polygons']]),
            prefix+'_source_polygon_material_ids':np.array(original['material_ids'],dtype=np.int16)}
    for index,(triangles,polygon_ids) in enumerate(variants):
        arrays[prefix+'_triangles_variant_'+str(index).zfill(3)]=triangles
        arrays[prefix+'_triangle_polygon_ids_variant_'+str(index).zfill(3)]=polygon_ids
    info=dict(phase_triangle_lookup=prefix+'_triangulation_index',variants=len(variants),
        triangle_key_pattern=prefix+'_triangles_variant_NNN',polygon_id_key_pattern=prefix+'_triangle_polygon_ids_variant_NNN',
        correspondence='Actual unchanged raw/evaluated ordered polygon loops, source vertex identity, material IDs and known topology-preserving stack; actual per-phase native tessellation, no contact waiver.')
    return arrays,info
