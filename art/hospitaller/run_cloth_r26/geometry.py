"""Initial free-cloth containment and complete disjoint triangle shell checks."""
import sys
from pathlib import Path

import numpy as np
from mathutils import geometry
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'run_mantle_weight_r25'))
from initial_fit import components, inside
from static_isolation import fit


def closest_pair(a,b):
    pairs=[(p,geometry.closest_point_on_tri(p,*b)) for p in a]
    pairs += [(geometry.closest_point_on_tri(p,*a),p) for p in b]
    for i in range(3):
        p,q=a[i],a[(i+1)%3]
        da=q-p
        for j in range(3):
            r,s=b[j],b[(j+1)%3]
            db=s-r
            closest=geometry.intersect_line_line(p,q,r,s)
            if closest is None or da.length_squared<1e-14 or db.length_squared<1e-14:
                continue
            x,y=closest
            ta=(x-p).dot(da)/da.length_squared
            tb=(y-r).dot(db)/db.length_squared
            if 0<=ta<=1 and 0<=tb<=1:
                pairs.append((x,y))
    return min(pairs,key=lambda pair:(pair[0]-pair[1]).length_squared)


def separated_gap(a,b):
    p,q=closest_pair(a,b)
    return (p-q).length


def contacts(points,faces,hard,target_points,target_faces,margin=.006):
    pairs=fit.crossings(points,faces,target_points,target_faces)
    pairs=[(a,b) for a,b in pairs if not set(faces[a])<=hard]
    crossed=set(pairs)
    parts=components(target_points,target_faces)
    contained=[]
    for i,p in enumerate(points):
        if i in hard:
            continue
        if any(inside(tree,p) for closed,tree,bounds in parts if closed and
               all(low-1e-5<=p[axis]<=high+1e-5 for axis,(low,high) in enumerate(bounds))):
            contained.append(i)
    # BVH overlap with epsilon is not a complete proximity query. Expanded
    # triangle AABBs admit every pair that can have Euclidean gap < margin.
    target=np.array([[list(target_points[i]) for i in face] for face in target_faces])
    low,high=target.min(axis=1),target.max(axis=1)
    shell=[]
    for index,face in enumerate(faces):
        if set(face)<=hard:
            continue
        triangle=np.array([list(points[i]) for i in face])
        selected=np.flatnonzero(np.all(high>=triangle.min(0)-margin,axis=1)&
                                np.all(low<=triangle.max(0)+margin,axis=1))
        for other in selected:
            gap=0. if (index,int(other)) in crossed else separated_gap(
                [points[i] for i in face],[target_points[i] for i in target_faces[other]])
            if gap<margin-1e-5:
                p,q=closest_pair([points[i] for i in face],[target_points[i] for i in target_faces[other]])
                shell.append(dict(cloth_face=index,target_face=int(other),gap=gap,
                                  cloth_ids=list(face),cloth_point=list(p),target_point=list(q),
                                  hard_corners=len(set(face)&hard)))
    return dict(free_crossings=len(pairs),contained_free_vertices=contained,
                shell_deficits=shell,shell_margin=margin,complete_expanded_aabb_scan=True,
                closed_components=sum(closed for closed,_,_ in parts),
                open_components=sum(not closed for closed,_,_ in parts),
                clear=not pairs and not contained and not shell)

