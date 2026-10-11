"""Belt pivot follows the skin; the free haft hangs downward, slightly outward."""
import math
from mathutils import Matrix, Vector
LEAN_DEG=12.0
def hanging(belt, rel, pivot, pelvis, lean_deg=LEAN_DEG):
    w=belt@rel;point=w@pivot
    outward=Vector((point.x-pelvis.x,point.y-pelvis.y,0)).normalized()
    target=Vector((0,0,math.cos(math.radians(lean_deg))))-outward*math.sin(math.radians(lean_deg))
    haft=(w.to_3x3()@Vector((0,0,1))).normalized()
    q=haft.rotation_difference(target)
    return Matrix.Translation(point)@q.to_matrix().to_4x4()@Matrix.Translation(-point)@w
