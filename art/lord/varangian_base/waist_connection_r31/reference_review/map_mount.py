"""Read-only current source-index header/proximity map, not a skin recipe."""
import bpy, hashlib, json, sys
from pathlib import Path
from collections import defaultdict
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

ROOT=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
SOURCE=Path('C:/CodexArtBackups/lord-varangian/donor_arms_r30/combined_v1/Lord_R30_Shared_Waist.blend')
SHA='160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08'
OUT=Path(sys.argv[-1]);OUT.mkdir(parents=True,exist_ok=False)
assert Path(bpy.data.filepath).resolve()==SOURCE.resolve()
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==SHA
ref=json.loads((Path('C:/CodexArtBackups/lord-varangian/waist_connection_r31/reference_review/inspection_v1/reference.json')).read_text())
data=ref['sources']['r30']['objects']['Lord_R12_Articulated_Lamellar_Skirt']
obj=bpy.data.objects[data['name']];mesh=obj.data;mesh.calc_loop_triangles()
q=np.array([v.co[:] for v in mesh.vertices]);assert q.tolist()==data['raw']
uv=mesh.uv_layers.active.data
donor=ref['sources']['original_donor']['objects']['Side_skirt1_low']
donor_uv=donor['uv_layers'][0]['data']
component_by_id={i:ci for ci,c in enumerate(data['components']) for i in c['ids']}
panel_components=[8,33];uv_by_id={};source_uv_by_id={}
panels={}
for ci in panel_components:
    selected=[t for t in mesh.loop_triangles if component_by_id[t.vertices[0]]==ci]
    triangles=[tuple(t.vertices) for t in selected]
    uvtris=[tuple(tuple(uv[li].uv) for li in t.loops) for t in selected]
    original_uvtris=[tuple(tuple(donor_uv[li]) for li in t.loops) for t in selected]
    for t,u,source_u in zip(triangles,uvtris,original_uvtris):
        for i,v,sv in zip(t,u,source_u):
            if i in uv_by_id: assert np.max(abs(np.array(uv_by_id[i])-np.array(v)))<1e-7
            uv_by_id[i]=v
            source_uv_by_id[i]=sv
    ids=data['components'][ci]['ids']
    side=1 if q[ids,0].mean()>0 else -1
    panels[side]=dict(component=ci,triangles=triangles,uv=uvtris,original_uv=original_uvtris,bvh=BVHTree.FromPolygons([Vector(v) for v in q],triangles,all_triangles=True))

V0=.9117306;V1=.991397
def alpha(v):return float(np.clip((v-V0)/(V1-V0),0,1))
rows=[]
for ci,c in enumerate(data['components']):
    ids=c['ids'];side=1 if q[ids,0].mean()>0 else -1;panel=panels[side]
    for i in ids:
        p=Vector(q[i]);near,normal,ti,distance=panel['bvh'].find_nearest(p)
        vertices=panel['triangles'][ti]
        triangle=q[list(vertices)]
        # Compute in float64. mathutils float32 barycentrics exceeded the
        # independent sum-to-one guard on thin source triangles in v2.
        basis=np.column_stack((triangle[1]-triangle[0],triangle[2]-triangle[0]))
        solution=np.linalg.lstsq(basis,np.array(near)-triangle[0],rcond=None)[0]
        coord=np.array([1-float(solution.sum()),float(solution[0]),float(solution[1])])
        tex=np.array(panel['uv'][ti]).T@coord
        original_tex=np.array(panel['original_uv'][ti]).T@coord
        own_uv=uv_by_id.get(i)
        native_reprojection_uv_error=None
        if own_uv is not None:
            assert distance<1e-6
            # Source plate IDs are authoritative. A spatial nearest triangle
            # need not resolve a coincident boundary's UV island unambiguously.
            # Preserve the reprojection discrepancy, do not rewrite native UVs.
            native_reprojection_uv_error=float(np.max(abs(np.array(own_uv)-tex)))
            tex=np.array(own_uv)
            original_tex=np.array(source_uv_by_id[i])
        rows.append(dict(id=i,component=ci,plate_component=panel['component'],source_triangle=list(vertices),barycentric=coord.tolist(),raw_position=q[i].tolist(),nearest=list(near),raw_normal=list(normal),surface_distance_m=float(distance),signed_normal_offset_m=float((p-near).dot(normal)),plate_uv=tex.tolist(),original_plate_uv=original_tex.tolist(),header_alpha=alpha(tex[1]),inside_original_uv_header=bool(tex[1]>=V0-1e-6),protected_lower=bool(q[i,2]<=.80),mapping='native plate UV' if own_uv is not None else 'same-side native plate triangle proximity',native_reprojection_uv_error=native_reprojection_uv_error))
rows.sort(key=lambda r:r['id'])
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
mods=[]
for m in obj.modifiers:
    if m.type=='ARMATURE':mods.append(dict(name=m.name,preserve_volume=m.use_deform_preserve_volume,vertex_group=m.vertex_group,use_vertex_groups=m.use_vertex_groups,use_bone_envelopes=m.use_bone_envelopes))
summary=dict(status='REFERENCE PARAMETERIZATION ONLY; NO WEIGHTS, COORDINATES OR NATIVE FILE CHANGED',source=str(SOURCE),source_sha256=SHA,original_donor_sha256=ref['sources']['original_donor']['sha256'],topology_proof=ref['comparisons']['skirt_index_correspondence'],bounds=dict(header_uv_v=[V0,V1],protected_lower_z_max=.80),panels=[dict(component=p['component'],triangles=len(p['triangles'])) for p in panels.values()],bone_segments={n:rig.data.bones[n].bbone_segments for n in ['pelvis','spine_01','spine_02']},armature_modifiers=mods,vertices=len(rows),direct_plate_vertices=sum(r['mapping']=='native plate UV' for r in rows),protected_lower_vertices=sum(r['protected_lower'] for r in rows),projected_trim_header_vertices=sum(r['mapping']!='native plate UV' and r['inside_original_uv_header'] for r in rows),max_trim_projection_m=max(r['surface_distance_m'] for r in rows if r['mapping']!='native plate UV'),mean_trim_projection_m=float(np.mean([r['surface_distance_m'] for r in rows if r['mapping']!='native plate UV'])),native_uv_reprojection_max=max(r['native_reprojection_uv_error'] or 0 for r in rows),limits='Normal/proximity values come from current raw bind mesh, not an evaluated moving collision test. Original trim UV islands are different from plate islands, so their raw UV v is deliberately not used as a seam parameter. Native plate UVs are resolved by exact source ID; spatial reprojection ambiguity is separately reported. This map supplies no replacement endpoint weights or lower-panel authorization.',rows=rows)
(OUT/'mount_map.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==SHA
print('## mount map',json.dumps({k:v for k,v in summary.items() if k not in ['rows','limits','topology_proof']}),flush=True)
