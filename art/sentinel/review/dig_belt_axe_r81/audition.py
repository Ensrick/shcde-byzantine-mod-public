"""Find a fixed stowed blade heading clearing actual unchanged digging gear."""
import bpy, hashlib, importlib.util, json, math, sys
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out'
sys.path.insert(0,str(H));from mount import hanging
case=json.loads((H/'case.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(ROOT/case['source']))
spec=importlib.util.spec_from_file_location('_r81_fit_contacts',ROOT/'art/hoplite/actions/dig_natural_arms_r38/inspect_motion_stow_reference.py')
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
axe=bpy.data.objects['Sentinel_Belt_Axe'];armor=bpy.data.objects['Byzantine_Quilted_Cuirass'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
data=json.loads((ROOT/'art/sentinel/review/belt_axe_rest_r61/anchor_r61.json').read_text());rel=Matrix(data['rel']);pivot=Vector((0,0,data['loop_z']))
anchors=json.loads((OUT/'alternate_anchors.json').read_text())
def pack(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
    p=[e.matrix_world@v.co for v in m.vertices];t=[tuple(v.vertices) for v in m.loop_triangles];e.to_mesh_clear()
    return p,t,BVHTree.FromPolygons(p,t,all_triangles=True,epsilon=0)
others=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.visible_get() and not o.hide_render and o!=axe and not o.name.startswith('R47_Dirt')]
fixtures=[]
for f in (1,65,109,129,173,193,225,257,289,337,385):
    bpy.context.scene.frame_set(f);p,_,_=pack(armor);a,b,c=[p[i] for i in data['anchor_triangle']]
    x=(b-a).normalized();n=(b-a).cross(c-a).normalized();y=n.cross(x)
    belt=Matrix.Translation((a+b+c)/3)@Matrix((x,y,n)).transposed().to_4x4()
    pelvis=(rig.matrix_world@rig.pose.bones['pelvis'].matrix).translation
    fixtures.append((f,p,pelvis,[(o.name,pack(o)) for o in others]))
local=[v.co.copy() for v in axe.data.vertices];axe.data.calc_loop_triangles();tri=[tuple(t.vertices) for t in axe.data.loop_triangles]
rows=[]
for anchor,lean,deg in ((anchor,12,deg) for anchor in anchors for deg in (0,-30,-90,180)):
    twist=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(deg),4,'Z')@Matrix.Translation(-pivot)
    phases=[]
    for f,p,pelvis,meshes in fixtures:
        a,b,c=[p[i] for i in anchor['anchor_triangle']];x=(b-a).normalized();n=(b-a).cross(c-a).normalized();y=n.cross(x)
        belt=Matrix.Translation((a+b+c)/3)@Matrix((x,y,n)).transposed().to_4x4()
        base=hanging(belt,Matrix(anchor['rel']),pivot,pelvis,lean)
        w=base@twist;p=[w@v for v in local];tree=BVHTree.FromPolygons(p,tri,all_triangles=True,epsilon=0);hits={}
        for name,(bp,bt,bvh) in meshes:
            n=sum(helper.c.triangle_pair_kind([p[k] for k in tri[i]],[bp[k] for k in bt[j]])=='crossing' for i,j in tree.overlap(bvh))
            if n:hits[name]=n
        phases.append({'frame':f,'crossings':hits})
    row={'anchor':anchor,'lean_deg':lean,'twist_deg':deg,'failed_phases':sum(bool(p['crossings']) for p in phases),'phases':phases};rows.append(row)
    print('R81_HEADING_FIT',anchor['belt_turn_deg'],lean,deg,row['failed_phases'],flush=True)
    if not row['failed_phases']:break
result={'rows':rows,'best':next((r for r in rows if not r['failed_phases']),None),'scope':'11 actual equipped key phases; final97-time saved contact test and complete pixel review still required.'}
(OUT/'alternate_belt_fit.json').write_text(json.dumps(result,indent=2)+'\n')
assert result['best'], 'No fixed heading clears equipped clip; revise axe-only mount'
