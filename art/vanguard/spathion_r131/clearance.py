"""Reproduce static hilt/outfit surface intersections and the small fitting sweep."""
import bpy,json,math,sys,argparse,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
ap=argparse.ArgumentParser();ap.add_argument('--inputs',type=Path,required=True);ap.add_argument('--out',type=Path,required=True)
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);row=next(x for x in json.loads(a.inputs.read_text()) if x['kit']=='rest_javelin')
p=Path(row['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));root=bpy.data.objects['SPATHION_SHEATHED__mouth_grip_origin'];baseline=root.matrix_world.copy();mouth=baseline@Vector((0,0,.096));dg=bpy.context.evaluated_depsgraph_get()
names=['Vanguard_Fantasy_Scale_Torso_Skirt_R17','Vanguard_Leather_Scale_Arms_R24_L','Vanguard_Closed_Brown_Torso_Lining_R60']
def tree(o):
    e=o.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles()
    t=BVHTree.FromPolygons([e.matrix_world@v.co for v in m.vertices],[list(f.vertices) for f in m.loop_triangles],all_triangles=True)
    e.to_mesh_clear();return t
body={n:tree(bpy.data.objects[n]) for n in names}
parts=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith('Sheathed_') and any(t in o.name for t in ['quillon','finial','rounded_grip','Pommel_rivet'])]
assert len(parts)==10
rows=[]
for shift,angle in [(0,0),(.02,5),(.03,7),(.04,8),(.045,8)]:
    root.matrix_world=Matrix.Translation(Vector((shift,0,0)))@Matrix.Translation(mouth)@Matrix.Rotation(math.radians(angle),4,'Y')@Matrix.Translation(-mouth)@baseline;bpy.context.view_layer.update()
    hits={}
    for ob in parts:
        b=tree(ob)
        for n,t in body.items():
            count=len(b.overlap(t))
            if count:hits[ob.name+' vs '+n]=count
    rows.append(dict(outward_m=shift,tilt_degrees=angle,overlapping_triangle_pairs=sum(hits.values()),hits=hits))
assert rows[0]['overlapping_triangle_pairs']>0 and rows[2]['overlapping_triangle_pairs']==0
root.matrix_world=baseline;bpy.context.view_layer.update()
assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256']
a.out.write_text(json.dumps(rows,indent=2)+'\n')
print('R131 STATIC HILT CLEARANCE: baseline intersections, selected candidate zero; specified surfaces/rest pose only',flush=True)
