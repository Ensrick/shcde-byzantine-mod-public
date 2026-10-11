"""Calibrate alternate belt anchor candidates from the original mesh and mount."""
import bpy,json,math
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out'
case=json.loads((H/'case.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(ROOT/case['source']))
armor=bpy.data.objects['Byzantine_Quilted_Cuirass'];data=json.loads((ROOT/'art/sentinel/review/belt_axe_rest_r61/anchor_r61.json').read_text())
coords=[v.co.copy() for v in armor.data.vertices]
def frame(tri):
    a,b,c=[coords[i] for i in tri];x=(b-a).normalized();n=(b-a).cross(c-a).normalized();y=n.cross(x)
    return Matrix.Translation((a+b+c)/3)@Matrix((x,y,n)).transposed().to_4x4()
base=frame(data['anchor_triangle']);w0=base@Matrix(data['rel']);armor.data.calc_loop_triangles();rows=[]
for deg in (-30,30,-60,60,-90,90,120,150,180):
    turn=Matrix.Rotation(math.radians(deg),4,'Z');target=turn@base.translation
    tri=min((tuple(t.vertices) for t in armor.data.loop_triangles),key=lambda t:(frame(t).translation-target).length)
    F=frame(tri);M=turn@w0;M.translation+=F.translation-target
    r={'belt_turn_deg':deg,'anchor_triangle':tri,'anchor_rest_object_space':[list(coords[i]) for i in tri],
       'rel':[list(row) for row in F.inverted()@M],'loop_z':data['loop_z'],'cuirass_vertex_count':len(coords)}
    rows.append(r)
(OUT/'alternate_anchors.json').write_text(json.dumps(rows,indent=2)+'\n')
print('R81_ALTERNATE_ANCHORS',[(r['belt_turn_deg'],r['anchor_triangle']) for r in rows],flush=True)
