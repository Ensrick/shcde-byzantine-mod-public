"""Bounded rest-length-constrained initial dressing, not an output correction."""
import argparse
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from geometry import contacts
from triangles import explicit
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import dump,fit,frame,sha
sys.path.insert(0,str(HERE.parent/'run_mantle_weight_r25'))
from clean_preflight import surface
from seam_fit import edge_hits


def relax(points,edges,lengths,fixed,goals,passes=60,planes=()):
    movable=np.ones(len(points))
    movable[list(fixed)]=0.
    a,b=edges.T
    total=movable[a]+movable[b]
    active=total>0
    for _ in range(passes):
        delta=points[b]-points[a]
        distance=np.linalg.norm(delta,axis=1)
        correction=delta*((distance-lengths)/np.maximum(distance,1e-12))[:,None]
        correction[active]/=total[active,None]
        correction[~active]=0.
        sums=np.zeros_like(points)
        counts=np.zeros(len(points))
        np.add.at(sums,a,correction*movable[a,None])
        np.add.at(sums,b,-correction*movable[b,None])
        np.add.at(counts,a,movable[a])
        np.add.at(counts,b,movable[b])
        points+=.8*sums/np.maximum(counts[:,None],1.)
        points[list(fixed)]=goals
        for ids,normal,origin in planes:
            deficit=.026-(points[ids]-origin)@normal
            points[ids]+=np.minimum(np.maximum(deficit,0.),.003)[:,None]*normal
        points[list(fixed)]=goals


def collar_and_registration(original,rig,radius=.50):
    lengths=np.linalg.norm(np.diff(original[:41],axis=0),axis=1)
    angles=np.r_[0.,np.cumsum(2.*np.arcsin(lengths/(2.*radius)))]
    angles-=angles[-1]/2.
    neck=rig.matrix_world@rig.pose.bones['mixamorig:Neck'].head
    left=rig.matrix_world@rig.pose.bones['mixamorig:LeftShoulder'].tail
    right=rig.matrix_world@rig.pose.bones['mixamorig:RightShoulder'].tail
    across=np.array(left-right)
    across[2]=0.
    across/=np.linalg.norm(across)
    rear=np.array([-across[1],across[0],0.])
    centre=np.array(neck)+.02*rear
    goals=centre+radius*np.sin(angles)[:,None]*across+radius*np.cos(angles)[:,None]*rear
    a=original[:41]-original[:41].mean(0)
    b=goals-goals.mean(0)
    u,s,v=np.linalg.svd(a.T@b)
    rotation=u@v
    if np.linalg.det(rotation)<0:
        u[:,-1]*=-1
        rotation=u@v
    translation=goals.mean(0)-original[:41].mean(0)@rotation
    registered=original@rotation+translation
    turn=float(np.arccos(np.clip((np.trace(rotation)-1.)/2.,-1.,1.)))
    receipt=dict(operation='Rigid dressing registration and rest-edge-length collar arc at actual Neck bone',
                 radius=radius,centre=centre.tolist(),rotation=rotation.tolist(),translation=translation.tolist(),
                 rigid_turn_degrees=float(np.degrees(turn)),
                 maximum_rigid_world_shift=float(np.linalg.norm(registered-original,axis=1).max()),
                 maximum_registered_seam_shift=float(np.linalg.norm(registered[:41]-goals,axis=1).max()))
    assert np.allclose(np.linalg.norm(np.diff(goals,axis=0),axis=1),lengths,atol=1e-7)
    return goals,registered,receipt


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--inputs',type=Path,required=True)
    parser.add_argument('--reference',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--collar',choices=('legacy','rest_arc'),default='legacy')
    parser.add_argument('--active-contacts',action='store_true')
    parser.add_argument('--collar-radius',type=float,default=.50)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert .50<=args.collar_radius<=.675
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.inputs),load_ui=False,use_scripts=False)
    for item in bpy.context.scene.objects:
        for mod in item.modifiers:
            if mod.type=='CLOTH':
                mod.show_viewport=mod.show_render=False
    frame(1)
    raw=bpy.data.objects['Hospitaller back cape']
    source=bpy.data.objects['R21 | native cloak']
    assert [tuple(p.vertices) for p in raw.data.polygons]==[tuple(p.vertices) for p in source.data.polygons]
    obj=source.copy()
    obj.data=source.data.copy()
    obj.name='R26 | local initial cloak'
    bpy.context.scene.collection.objects.link(obj)
    obj.hide_render=obj.hide_viewport=False
    obj.hide_set(False)
    for mod in obj.modifiers:
        mod.show_viewport=mod.show_render=False
    original=np.array([list(raw.matrix_world@v.co) for v in raw.data.vertices])
    assert original.shape==(1353,3)
    points=original.copy()
    registration=None
    if args.collar=='rest_arc':
        goals,original,registration=collar_and_registration(original,bpy.data.objects['Templar'],args.collar_radius)
        points=original.copy()
    inverse=obj.matrix_world.inverted()
    obj.data.vertices.foreach_set('co',np.array([list(inverse@Vector(p)) for p in points],dtype=np.float32).ravel())
    obj.data.update()
    topology=explicit(obj)
    faces=[tuple(p.vertices) for p in obj.data.polygons]
    edges=np.array([tuple(e.vertices) for e in obj.data.edges])
    lengths=np.linalg.norm(original[edges[:,1]]-original[edges[:,0]],axis=1)
    fixed=set(range(41))
    if args.collar=='legacy':
        goals=np.load(args.reference)['r16_visible_reference'][:41]
    points[:41]=goals
    sewn=np.all(edges<41,axis=1)
    if args.collar=='legacy':
        lengths[sewn]=np.linalg.norm(points[edges[sewn,1]]-points[edges[sewn,0]],axis=1)
    collection=bpy.data.collections['R26 | actual equipped native contacts']
    fixtures={o.name:fit.evaluated(o) for o in collection.objects}
    normals={name:np.array([list((v[f[1]]-v[f[0]]).cross(v[f[2]]-v[f[0]]).normalized()) for f in fs])
             for name,(v,fs) in fixtures.items()}
    history=[]
    report=dict(input_scene_sha256=sha(args.inputs),reference_sha256=sha(args.reference),topology=topology,
                source_pattern=raw.name,fixed_fitted_neckline_ids=sorted(fixed),initial_fit_only=True,
                collar_recipe=args.collar,registration=registration,active_contact_constraints=args.active_contacts,
                postprojection=False,maximum_initial_shift=.50,maximum_rest_edge_ratio=1.20,
                minimum_rest_edge_ratio=.80,source_sewn_edge_rest_override_ids=np.flatnonzero(sewn).tolist() if args.collar=='legacy' else [],
                limits='Actual facet-normal fitting forces are not a containment proof on open body components',history=history)
    if args.collar=='rest_arc':
        initial_seam={name:edge_hits(goals,BVHTree.FromPolygons(*mesh,all_triangles=True)) for name,mesh in fixtures.items()}
        report['initial_actual_seam_crossings']=initial_seam
        dump(args.out/'fit.json',report)
        print('R26 REST COLLAR',registration,initial_seam,flush=True)
        assert not any(initial_seam.values()),'New sewn collar intersects actual fixture; no garment fit or bake'
    relax(points,edges,lengths,fixed,goals,passes=300)
    for iteration in range(161):
        actual=[Vector(p) for p in points]
        pairs={name:fit.crossings(actual,faces,*mesh) for name,mesh in fixtures.items()}
        sums=np.zeros_like(points)
        counts=np.zeros(len(points))
        planes=[]
        for name,rows in pairs.items():
            vertices,target_faces=fixtures[name]
            if args.active_contacts:
                tree=BVHTree.FromPolygons(vertices,target_faces,all_triangles=True)
                for cloth_face in sorted({a for a,b in rows}):
                    ids=np.array(faces[cloth_face])
                    eligible=ids[ids>=41]
                    assert len(eligible)
                    centre=Vector(points[ids].mean(0))
                    pos,normal,face,distance=tree.find_nearest(centre)
                    planes.append((eligible,np.array(normal),np.array(pos)))
                continue
            for cloth_face,target_face in rows:
                ids=np.array(faces[cloth_face])
                eligible=ids[ids>=41]
                assert len(eligible),'Fitted neckline itself crosses a target; fixed seam cannot be repaired by moving free fabric'
                normal=normals[name][target_face]
                origin=np.array(vertices[target_faces[target_face][0]])
                signed=(points[ids]-origin)@normal
                correction=normal*min(max(.026-signed.min(),.001),.015)
                sums[eligible]+=correction
                counts[eligible]+=1
        maximum=float(np.linalg.norm(points-original,axis=1).max())
        ratio=np.linalg.norm(points[edges[:,1]]-points[edges[:,0]],axis=1)/lengths
        row=dict(iteration=iteration,crossings=sum(map(len,pairs.values())),maximum_world_shift=maximum,
                 minimum_edge_ratio=float(ratio.min()),maximum_edge_ratio=float(ratio.max()),
                 targets={name:len(p) for name,p in pairs.items() if p})
        history.append(row)
        if iteration%10==0 or not row['crossings']:
            dump(args.out/'fit.json',report)
            np.savez_compressed(args.out/'initial_fit.npz',original_world=original,fitted_world=points,
                                source_rest_lengths=lengths,edges=edges,triangles=np.array(faces),fixed=np.array(sorted(fixed)))
            print('R26 LOCAL INITIAL FIT',row,flush=True)
        assert maximum<=.50,'Local initial dressing exceeds unchanged .50 shift bound; no bake'
        if not row['crossings']:
            break
        points+=sums/np.maximum(counts[:,None],1.)
        relax(points,edges,lengths,fixed,goals,planes=planes)
    assert history[-1]['crossings']==0,'Rest-length-constrained dressing did not resolve actual contacts'
    assert .80<=ratio.min() and ratio.max()<=1.20,'Initial fitting deforms rest dimensions too far; no bake'
    obj.data.vertices.foreach_set('co',np.array([list(inverse@Vector(p)) for p in points],dtype=np.float32).ravel())
    obj.data.update()
    shape=surface(obj)
    checks={name:contacts([Vector(p) for p in points],faces,set(),*mesh,margin=.023) for name,mesh in fixtures.items()}
    report.update(geometry=shape,initial_contacts=checks,status='CHECKED; no physics/appearance acceptance')
    dump(args.out/'fit.json',report)
    assert shape['zero_edges']==shape['degenerate_triangles']==shape['disjoint_self_crossings']==0
    assert all(r['clear'] for r in checks.values()),'Initial local fit still violates shell; no simulation'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'inspection_initial.blend'),compress=True)
    report['candidate_sha256']=sha(args.out/'inspection_initial.blend')
    dump(args.out/'fit.json',report)


if __name__=='__main__':
    main()
