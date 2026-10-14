"""Initial free-cloth containment and complete disjoint triangle shell checks."""
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from mathutils import geometry
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'run_mantle_weight_r25'))
from initial_fit import inside as legacy_inside
from static_isolation import fit


def bounds_disjoint(points,target_points,margin=0.):
    query=np.asarray(points,dtype=np.float64)
    target=np.asarray(target_points,dtype=np.float64)
    assert query.ndim==target.ndim==2 and query.shape[1]==target.shape[1]==3
    assert len(query) and len(target) and np.isfinite(query).all() and np.isfinite(target).all()
    assert np.isfinite(margin) and margin>=0.
    scale=max(1.,float(np.abs(query).max()),float(np.abs(target).max()))
    padding=margin+max(1e-5,64*np.finfo(np.float32).eps*scale)
    return bool(np.any(target.min(0)>query.max(0)+padding) or
                np.any(target.max(0)<query.min(0)-padding))


def winding_number(triangles,point):
    """Float64 signed solid-angle sum; libigl solid_angle's published formula."""
    v=np.asarray(triangles,dtype=np.float64)-np.asarray(point,dtype=np.float64)
    lengths=np.linalg.norm(v,axis=2)
    assert np.all(lengths>1e-12),'Closed-surface vertex boundary is uncertain'
    a,b,c=v[:,0],v[:,1],v[:,2]
    determinant=np.einsum('ij,ij->i',a,np.cross(b,c))
    denominator=lengths.prod(1)
    denominator+=np.einsum('ij,ij->i',b,c)*lengths[:,0]
    denominator+=np.einsum('ij,ij->i',c,a)*lengths[:,1]
    denominator+=np.einsum('ij,ij->i',a,b)*lengths[:,2]
    value=float(np.arctan2(determinant,denominator).sum()/(2*np.pi))
    assert np.isfinite(value),'Nonfinite closed-surface winding'
    return value


def boundary_distance(triangles,point):
    """Float64 point/triangle distance for near-boundary BVH candidates."""
    p=np.asarray(point,dtype=np.float64)
    edges=np.roll(triangles,-1,axis=1)-triangles
    lengths=np.einsum('tij,tij->ti',edges,edges)
    assert np.all(lengths>1e-28),'Closed-surface degenerate edge is uncertain'
    along=np.clip(np.einsum('tij,tij->ti',p-triangles,edges)/lengths,0.,1.)
    edge_delta=p-(triangles+along[:,:,None]*edges)
    squared=float(np.einsum('tij,tij->ti',edge_delta,edge_delta).min())
    normals=np.cross(edges[:,0],triangles[:,2]-triangles[:,0])
    norm2=np.einsum('ti,ti->t',normals,normals)
    assert np.all(norm2>1e-28),'Closed-surface degenerate triangle is uncertain'
    signed=np.einsum('ti,ti->t',p-triangles[:,0],normals)
    projected=p-(signed/norm2)[:,None]*normals
    sides=np.einsum('tij,tj->ti',np.cross(edges,projected[:,None,:]-triangles),normals)
    interior=np.all(sides>=0.,axis=1)
    if interior.any():
        squared=min(squared,float((signed[interior]**2/norm2[interior]).min()))
    return float(np.sqrt(squared))


def vertex_links_are_cycles(faces):
    links=defaultdict(lambda:defaultdict(set))
    for a,b,c in faces:
        for vertex,left,right in ((a,b,c),(b,c,a),(c,a,b)):
            links[vertex][left].add(right)
            links[vertex][right].add(left)
    for graph in links.values():
        if len(graph)<3 or any(len(neighbors)!=2 for neighbors in graph.values()):
            return False
        visited,stack=set(),[next(iter(graph))]
        while stack:
            node=stack.pop()
            if node not in visited:
                visited.add(node)
                stack.extend(graph[node]-visited)
        if len(visited)!=len(graph):
            return False
    return True


class ComponentTree:
    def __init__(self,tree,triangles,oriented,manifold=True):
        self.tree=tree
        self.triangles=triangles
        self.oriented=oriented
        self.manifold=manifold

    def __getattr__(self,name):
        return getattr(self.tree,name)


def components(points,faces):
    # Keep the established (closed, tree, bounds) API while retaining each
    # component's actual triangles for a ray-step-independent volume query.
    adjacent=defaultdict(set)
    for face in faces:
        assert len(face)==3
        for a,b in zip(face,face[1:]+face[:1]):
            adjacent[a].add(b)
            adjacent[b].add(a)
    pending=set(adjacent)
    result=[]
    positions=np.asarray(points,dtype=np.float64)
    while pending:
        ids,stack=set(),[min(pending)]
        while stack:
            index=stack.pop()
            if index not in ids:
                ids.add(index)
                stack.extend(adjacent[index]-ids)
        pending-=ids
        selected=[face for face in faces if face[0] in ids]
        edges=defaultdict(list)
        for face in selected:
            for a,b in zip(face,face[1:]+face[:1]):
                edges[tuple(sorted((a,b)))].append((a,b))
        closed=all(len(items)==2 for items in edges.values())
        oriented=closed and all(items[0]==items[1][::-1] for items in edges.values())
        bounds=[(positions[list(ids),axis].min(),positions[list(ids),axis].max()) for axis in range(3)]
        tree=BVHTree.FromPolygons(points,selected,all_triangles=True)
        result.append((closed,ComponentTree(tree,positions[np.asarray(selected)],oriented,
                                           closed and vertex_links_are_cycles(selected)),bounds))
    return result


def inside(tree,point):
    if not isinstance(tree,ComponentTree):
        return legacy_inside(tree,point)
    assert tree.oriented,'Closed component has inconsistent triangle orientation'
    assert tree.manifold,'Closed component has a nonmanifold vertex link'
    nearest=tree.find_nearest(point)[3]
    assert nearest is not None,'Closed-surface nearest query failed'
    # Float32 BVH distance can cross the 1e-6 policy threshold at asset scale.
    # Recompute nearby distances from the stored actual triangles in float64.
    scale=max(1.,float(np.abs(tree.triangles).max()),float(np.abs(point).max()))
    if nearest<=1e-6+64*np.finfo(np.float32).eps*scale:
        nearest=boundary_distance(tree.triangles,point)
    assert nearest>1e-6,'Closed-surface boundary is uncertain'
    value=abs(winding_number(tree.triangles,point))
    if value<1e-5:
        return False
    if abs(value-1.)<1e-5:
        return True
    raise AssertionError(f'Nonunit closed-surface winding is uncertain: {value:.9g}')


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


def segment_gap(p,q,triangle):
    direction=q-p
    assert direction.length_squared>1e-14
    hit=geometry.intersect_ray_tri(*triangle,direction.normalized(),p,True)
    if hit is not None and 0<=(hit-p).dot(direction.normalized())<=direction.length:
        return 0.
    pairs=[(v,geometry.closest_point_on_tri(v,*triangle)) for v in (p,q)]
    for v in triangle:
        t=max(0.,min(1.,(v-p).dot(direction)/direction.length_squared))
        pairs.append((p+t*direction,v))
    for r,s in zip(triangle,triangle[1:]+triangle[:1]):
        edge=s-r
        closest=geometry.intersect_line_line(p,q,r,s)
        if closest is None or edge.length_squared<1e-14:
            continue
        x,y=closest
        if 0<=(x-p).dot(direction)/direction.length_squared<=1 and 0<=(y-r).dot(edge)/edge.length_squared<=1:
            pairs.append((x,y))
    return min((x-y).length for x,y in pairs)


def self_clearance(points,faces,hard,margin):
    target=np.array([[list(points[i]) for i in face] for face in faces])
    low,high=target.min(1),target.max(1)
    deficits=[]
    for at,face in enumerate(faces):
        ids=set(face)
        selected=np.flatnonzero(np.all(high>=low[at]-margin,axis=1)&
                                np.all(low<=high[at]+margin,axis=1))
        for other in selected:
            if other<=at or ids.intersection(faces[other]):
                continue
            if ids<=hard and set(faces[other])<=hard:
                continue
            gap=separated_gap([points[i] for i in face],[points[i] for i in faces[other]])
            if gap<margin-1e-5:
                deficits.append(dict(faces=[at,int(other)],gap=gap))
    return dict(margin=margin,deficits=deficits,clear=not deficits,
                boundary='Matches native neighbor/shared-vertex and both-hard exclusions; no sewing edges exist here.')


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

