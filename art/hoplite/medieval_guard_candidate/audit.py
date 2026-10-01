"""Reopen the fitted torso; check extraction, preservation, UVs and sampled motion."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build import sha,beard_variant,b1,PART,HIDDEN,UNDERSHIRT
sys.path.insert(0,str(HERE.parent/'sprites'))
import render_sprites as rs

manifest=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'))
assert sha(Path(bpy.data.filepath))==manifest['candidate_sha256']
assert sha(Path(manifest['source']))==manifest['source_sha256']
obj=bpy.data.objects[PART]
protected=[o for o in bpy.data.objects if o.name not in HIDDEN+[UNDERSHIRT] and o!=obj]
assert beard_variant.protected_digest(protected)==manifest['protected_other_objects_sha256']
assert 'Byzantine_Mail_Gorget' not in bpy.data.objects
assert all(bpy.data.objects[n].hide_render and bpy.data.objects[n].hide_viewport for n in HIDDEN)
assert len(obj.data.vertices)==68425 and len(obj.data.polygons)==68312
assert set(p.material_index for p in obj.data.polygons)=={1,3,5}
influences,error=b1.gk.influence_stats(obj);assert influences<=4 and error<1e-5
ctx=b1.Ctx();pose=b1.capture(ctx.rig)
report={'candidate_sha256':manifest['candidate_sha256'],'reopened':True,
        'protected_objects_preserved':True,'weights_max_influences':influences,
        'weights_sum_error_max':error,'selected_faces':len(obj.data.polygons),'selected_vertices':len(obj.data.vertices),
        'samples':[],'coverage':'Extraction/UV/material and saved-object preservation; 16 sampled walk/run poses plus relaxed rest. Surface pair counts are diagnostics, not a universal fit or author approval.'}
edges=np.array([tuple(e.vertices) for e in obj.data.edges])
co=np.array([list(v.co) for v in obj.data.vertices]);lengths=np.linalg.norm(co[edges[:,0]]-co[edges[:,1]],axis=1)
nonzero=lengths>1e-5
component_ids=np.array([v.value for v in obj.data.attributes['guard_source_component'].data])
for action,source,phases in [('Hoplite_B3_Walk_Phases','b3/walk.json',(0,2,4,6,8,10,12,14)),
                             ('Hoplite_Run_Phases','run_candidate/round2/run.json',(0,2,4,6,8,10,12,14)),
                             ('Hoplite_B6_Rest_Relaxed_D3_Phases','b6_rest_relaxed/D3/rest.json',(20,))]:
    poses,_,_=rs.load_block({'blocks':{'clip':{'source':source,'action':action}}},'clip')
    for phase in phases:
        b1.apply_pose(ctx,poses[phase])
        verts,tris=b1.gk.world_mesh(obj)
        current=np.linalg.norm(verts[edges[:,0]]-verts[edges[:,1]],axis=1)
        row={'action':action,'phase':phase,'edge_length_ratio_min':float((current[nonzero]/lengths[nonzero]).min()),
             'edge_length_ratio_max':float((current[nonzero]/lengths[nonzero]).max())}
        worst=np.where(nonzero)[0][np.argmax(current[nonzero]/lengths[nonzero])]
        row['worst_strain_edge']={'component':int(component_ids[edges[worst,0]]),'rest_length_m':float(lengths[worst]),
                                 'vertices':[int(i) for i in edges[worst]]}
        tree=BVHTree.FromPolygons(verts.tolist(),tris.tolist(),all_triangles=True)
        for label,name in [('trousers','Male_Peasant_Legs'),('helmet_mail','Byzantine_Fitted_Helmet'),('beard',beard_variant.OBJECT)]:
            other,other_tris=b1.gk.world_mesh(bpy.data.objects[name])
            other_tree=BVHTree.FromPolygons(other.tolist(),other_tris.tolist(),all_triangles=True)
            pairs=tree.overlap(other_tree)
            row[label+'_surface_pairs']=len(pairs)
            touched=sorted({a for a,b in pairs})
            if touched:
                components={}
                for a in touched:
                    c=int(component_ids[tris[a,0]]);components[c]=components.get(c,0)+1
                coords=verts[np.unique(tris[touched])]
                row[label+'_locations']={'components':components,'bbox_world':[coords.min(axis=0).tolist(),coords.max(axis=0).tolist()]}
        report['samples'].append(row)
b1.apply_pose(ctx,pose)
assert beard_variant.protected_digest(protected)==manifest['protected_other_objects_sha256']
with bpy.data.libraries.load(str(HERE/'source/guard_imported.blend'),link=False) as (src,dst):dst.objects=['Char']
source=dst.objects[0]
face_ids=obj.data.attributes['guard_source_face'].data;vertex_ids=obj.data.attributes['guard_source_vertex'].data
uv=obj.data.uv_layers.active.data;source_uv=source.data.uv_layers.active.data
for face in obj.data.polygons:
    original=source.data.polygons[face_ids[face.index].value-1]
    assert face.material_index==original.material_index
    coordinates={source.data.loops[l].vertex_index:list(source_uv[l].uv) for l in original.loop_indices}
    assert {vertex_ids[i].value-1 for i in face.vertices}==set(original.vertices)
    for loop in face.loop_indices:
        old_index=vertex_ids[obj.data.loops[loop].vertex_index].value-1
        assert max(abs(a-b) for a,b in zip(uv[loop].uv,coordinates[old_index]))<1e-6
report['original_uvs_and_face_materials_preserved']=True
(HERE/'audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## Guard audit',len(report['samples']),'poses, weights/UVs/protected objects verified',flush=True)
print('## Diagnostic maxima',{k:max(r[k] for r in report['samples']) for k in ('trousers_surface_pairs','helmet_mail_surface_pairs','beard_surface_pairs','edge_length_ratio_max')},flush=True)
