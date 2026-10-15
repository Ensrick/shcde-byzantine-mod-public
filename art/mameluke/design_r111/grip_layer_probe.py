from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from mathutils.bvhtree import BVHTree
z=read('design_r111/scale_articulated_cuff_receipt.json');bpy.ops.wm.open_mainfile(filepath=z['scene']);p=json.loads(bpy.context.scene['Mameluke_R111_presets'])['scale_lance_medium'];activate(p)
rows=[]
for f in [86,91,96]:
    a.frame(f);weapon=bpy.data.objects[LANCE];v,t=old.skin_mesh(weapon);q,u=old.skin_mesh(bpy.data.objects[a.TORSO]);pairs=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True));points=old.grip_geometry.points(v,t,q,u,pairs)
    inv=np.array(weapon.matrix_world.inverted());local=points@inv[:3,:3].T+inv[:3,3]
    hand,tri=old.skin_mesh(bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']);tree=BVHTree.FromPolygons(hand.tolist(),tri.tolist(),all_triangles=True)
    nearest=[tree.find_nearest(Vector(point))[3] for point in points];inside=[]
    for point in points:
        parities=[]
        for direction in [Vector((1,.031,.017)).normalized(),Vector((.013,1,.029)).normalized(),Vector((.023,.019,1)).normalized()]:
            origin=Vector(point);hits=0
            for _ in range(30):
                hit=tree.ray_cast(origin,direction,3)
                if hit[0] is None:break
                hits+=1;origin=hit[0]+direction*.00005
            parities.append(hits%2)
        inside.append(sum(parities)>=2)
    row={'frame':f,'contact_points':len(points),'weapon_local_station_m':[float(local[:,2].min()),float(local[:,2].max())],'weapon_local_radius_m':[float(np.linalg.norm(local[:,:2],axis=1).min()),float(np.linalg.norm(local[:,:2],axis=1).max())],'nearest_original_glove_m':[min(nearest),max(nearest)],'inside_original_glove_majority':sum(inside),'all_inside_original_glove':all(inside),'inside_flags':inside};rows.append(row);print('## actual original inner-grip layer',row,flush=True)
write('scale_grip_layer_probe.json',rows)
