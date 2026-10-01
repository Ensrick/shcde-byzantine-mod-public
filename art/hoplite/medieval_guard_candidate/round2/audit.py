"""Fresh saved-file checks of preservation, shoulder contacts and rigid cuirass motion."""
import sys,json,itertools
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build import sha,b1,beard_variant,rs,PART,SHOULDERS,EXCLUDED
manifest=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'))
assert sha(Path(bpy.data.filepath))==manifest['candidate_sha256']
assert sha(Path(manifest['source']))==manifest['source_sha256']
protected=[o for o in bpy.data.objects if o.name not in EXCLUDED]
assert beard_variant.protected_digest(protected)==manifest['protected_object_sha256']
obj=bpy.data.objects[PART]
assert len(obj.data.vertices)==67905 and len(obj.data.polygons)==67844
assert set(p.material_index for p in obj.data.polygons)=={3,5}
assert 'Byzantine_Mail_Gorget' not in bpy.data.objects
body=bpy.data.objects['Male_Peasant_Body']
assert not body.hide_render and any(m.type=='MASK' and m.vertex_group=='Guard_Restore_Original_Skirt' for m in body.modifiers)
assert not bpy.data.objects['Byzantine_Mail_Front_Slit_Liner'].hide_render
names={g.index:g.name for g in obj.vertex_groups}
components=np.array([v.value for v in obj.data.attributes['guard_source_component'].data])
rigid=[]
for v in obj.data.vertices:
    weights={names[g.group]:g.weight for g in v.groups if g.weight>1e-7}
    assert abs(sum(weights.values())-1)<1e-5
    if weights=={'spine_02':.5,'spine_03':.5}:rigid.append(v.index)
assert len(rigid)>50000
rest=np.array([list(v.co) for v in obj.data.vertices])
edges=np.array([tuple(e.vertices) for e in obj.data.edges])
rigid_set=set(rigid);edge_mask=np.array([a in rigid_set and b in rigid_set for a,b in edges])
re=edges[edge_mask];lengths=np.linalg.norm(rest[re[:,0]]-rest[re[:,1]],axis=1)
nonzero=lengths>1e-5
landmarks=sorted({rigid[int(np.argmin(rest[rigid,a]))] for a in range(3)}|{rigid[int(np.argmax(rest[rigid,a]))] for a in range(3)})
pairs=np.array(list(itertools.combinations(landmarks,2)))
distances=np.linalg.norm(rest[pairs[:,0]]-rest[pairs[:,1]],axis=1)
obj.data.calc_loop_triangles()
tri_components=np.array([components[t.vertices[0]] for t in obj.data.loop_triangles])
shoulder_mask=np.array([c in SHOULDERS for c in tri_components])
ctx=b1.Ctx();saved=b1.capture(ctx.rig)
report={'candidate_sha256':manifest['candidate_sha256'],'protected_objects_and_pose_preserved':True,
        'original_skirt_restored':True,'rigid_cuirass_vertices':len(rigid),'samples':[],
        'coverage':'Every 16 walk and 16 run phase plus relaxed rest. Rigid cuirass edge lengths and six extreme-landmark distances; shoulder triangle contacts with sleeves/underlayer/headgear/beard. These discrete samples are not a continuous collision certificate or an author visual verdict.'}
for source,action,phases in [('b6_rest_relaxed/D3/rest.json','Hoplite_B6_Rest_Relaxed_D3_Phases',[20]),('b3/walk.json','Hoplite_B3_Walk_Phases',range(16)),('run_candidate/round2/run.json','Hoplite_Run_Phases',range(16))]:
    poses,_,_=rs.load_block({'blocks':{'clip':{'source':source,'action':action}}},'clip')
    for phase in phases:
        b1.apply_pose(ctx,poses[phase]);co,tris=b1.gk.world_mesh(obj)
        current=np.linalg.norm(co[re[:,0]]-co[re[:,1]],axis=1)
        distortion=float(np.max(abs(current[nonzero]/lengths[nonzero]-1)))
        pair_error=float(np.max(abs(np.linalg.norm(co[pairs[:,0]]-co[pairs[:,1]],axis=1)-distances)))
        assert distortion<1e-3 and pair_error<1e-4,(phase,distortion,pair_error)
        row={'action':action,'phase':phase,'cuirass_edge_relative_error_max':distortion,'cuirass_landmark_distance_error_m':pair_error,'shoulder_contacts':{}}
        tree=BVHTree.FromPolygons(co.tolist(),tris[shoulder_mask].tolist(),all_triangles=True)
        for name in ('Male_Peasant_Arms','Hoplite_Guard_Undershirt','Byzantine_Fitted_Helmet',beard_variant.OBJECT):
            other,ot=b1.gk.world_mesh(bpy.data.objects[name])
            intersections=tree.overlap(BVHTree.FromPolygons(other.tolist(),ot.tolist(),all_triangles=True))
            touched=sorted({a for a,b in intersections});cs={}
            for a in touched:
                c=int(tri_components[shoulder_mask][a]);cs[c]=cs.get(c,0)+1
            row['shoulder_contacts'][name]={'pairs':len(intersections),'components':cs}
        report['samples'].append(row)
b1.apply_pose(ctx,saved)
assert beard_variant.protected_digest(protected)==manifest['protected_object_sha256']
with bpy.data.libraries.load(manifest['source'],link=False) as (src,dst):
    dst.objects=['Male_Peasant_Body','Byzantine_Fitted_Helmet']
original_body,original_helmet=dst.objects
assert np.array_equal(np.array([list(v.co) for v in body.data.vertices]),np.array([list(v.co) for v in original_body.data.vertices]))
assert [tuple(p.vertices) for p in body.data.polygons]==[tuple(p.vertices) for p in original_body.data.polygons]
assert np.array_equal(np.array([list(uv.uv) for uv in body.data.uv_layers.active.data]),np.array([list(uv.uv) for uv in original_body.data.uv_layers.active.data]))
for v,original in zip(body.data.vertices,original_body.data.vertices):
    assert [(g.group,g.weight) for g in v.groups if body.vertex_groups[g.group].name!='Guard_Restore_Original_Skirt']==[(g.group,g.weight) for g in original.groups]
helmet=bpy.data.objects['Byzantine_Fitted_Helmet']
changed=set(manifest['changes']['helmet_mail_changed_vertex_ids'])
for v,original in zip(helmet.data.vertices,original_helmet.data.vertices):
    if v.index not in changed:assert tuple(v.co)==tuple(original.co)
    else:assert v.co.x==original.co.x and v.co.y==original.co.y and 0<v.co.z-original.co.z<.040001
assert [tuple(p.vertices) for p in helmet.data.polygons]==[tuple(p.vertices) for p in original_helmet.data.polygons]
report['original_skirt_topology_uv_skinning_preserved']=True
report['helmet_crown_band_upper_mail_and_xy_preserved']=True
with bpy.data.libraries.load(str(HERE.parent/'source/guard_imported.blend'),link=False) as (src,dst):dst.objects=['Char']
donor=dst.objects[0];fid=obj.data.attributes['guard_source_face'].data;vid=obj.data.attributes['guard_source_vertex'].data
uv=obj.data.uv_layers.active.data;old_uv=donor.data.uv_layers.active.data
for face in obj.data.polygons:
    original=donor.data.polygons[fid[face.index].value-1]
    assert face.material_index==original.material_index
    original_uv={donor.data.loops[l].vertex_index:list(old_uv[l].uv) for l in original.loop_indices}
    assert {vid[i].value-1 for i in face.vertices}==set(original.vertices)
    for l in face.loop_indices:
        old_index=vid[obj.data.loops[l].vertex_index].value-1
        assert max(abs(a-b) for a,b in zip(uv[l].uv,original_uv[old_index]))<1e-6
report['donor_uvs_topology_and_material_slots_preserved']=True
(HERE/'audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## R2 audit 33 poses; rigid torso error',max(r['cuirass_edge_relative_error_max'] for r in report['samples']),flush=True)
print('## Shoulder contact maxima',{n:max(r['shoulder_contacts'][n]['pairs'] for r in report['samples']) for n in report['samples'][0]['shoulder_contacts']},flush=True)
