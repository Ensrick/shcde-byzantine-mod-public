"""Inspect explicit initial mantle hem profiles against current worn hardware."""
import argparse
import heapq
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import dump, fit, frame, sha
sys.path.insert(0,str(HERE.parent/'run_mantle_weight_r25'))
from clean_preflight import surface

SOURCE_SHA='4b49381c1e6b20e2c89492d937c2466d3b4387af2979a26e9861b889ff1b2ce9'


def smooth(value):
    value=np.clip(value,0.,1.)
    return value*value*(3.-2.*value)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--scene',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--shield-hem',action='store_true')
    parser.add_argument('--shield-width',action='store_true')
    parser.add_argument('--shield-notch',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(args.scene)==SOURCE_SHA
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.scene),load_ui=False,use_scripts=False)
    for item in bpy.context.scene.objects:
        for mod in item.modifiers:
            if mod.type=='CLOTH':
                mod.show_viewport=mod.show_render=False
    frame(1)
    obj=bpy.data.objects['R23 | native mantle']
    cloth=next(mod for mod in obj.modifiers if mod.type=='CLOTH')
    obj.data.calc_loop_triangles()
    faces=[tuple(t.vertices) for t in obj.data.loop_triangles]
    group=obj.vertex_groups[cloth.settings.vertex_group_mass].index
    hard={v.index for v in obj.data.vertices if any(g.group==group and g.weight>.99 for g in v.groups)}
    original=np.array([list(obj.matrix_world@v.co) for v in obj.data.vertices])
    # The startup is the source relaxed pose, with -Y facing forward and Z up.
    # Shorten only the lower forward shoulder panels, keeping upper seam anchors.
    hem=smooth((3.50-original[:,2])/.70)*smooth((.15-original[:,1])/.55)
    hem[list(hard)]=0.
    targets=[]
    for obstacle in cloth.collision_settings.collection.objects:
        if obstacle.name.startswith(('R24 | source-tracked closed','R23 | source-tracked closed heater')):
            continue
        targets.append(obstacle)
    targets.append(bpy.data.objects['R9 board | templar_heater'])
    fixtures={o.name:fit.evaluated(o) for o in targets}
    report=dict(source_sha256=SOURCE_SHA,scope='Initial garment tailoring only; no simulation or output projection',
                protected_hard_vertices=len(hard),affected_vertices=int((hem>0).sum()),
                fixture_bounds={name:dict(min=np.array(points).min(axis=0).tolist(),max=np.array(points).max(axis=0).tolist())
                                for name,(points,_) in fixtures.items()},profiles=[])
    tracks=[]
    profiles=[(lift,0.,0.,0.) for lift in (0.,.15,.30,.45,.60)]
    if args.shield_hem:
        profiles=[(.30,lift,0.,0.) for lift in (0.,.15,.30,.45)]
    if args.shield_width:
        profiles=[(.30,0.,width,0.) for width in (0.,.05,.10,.15,.20)]
    if args.shield_notch:
        profiles=[(.30,0.,0.,lift) for lift in (0.,.04,.08,.12,.16)]
    # These are the receipted five cloth vertices crossing the actual Strap0 in
    # the .30 front-hem profile, not guessed anatomy or a per-frame projection.
    distance=np.full(len(original),np.inf)
    adjacency=[[] for _ in original]
    for edge in obj.data.edges:
        a,b=edge.vertices
        length=float(np.linalg.norm(original[a]-original[b]))
        adjacency[a].append((b,length))
        adjacency[b].append((a,length))
    pending=[]
    for index in (342,1023,1077,1080,1420):
        distance[index]=0.
        heapq.heappush(pending,(0.,index))
    while pending:
        value,index=heapq.heappop(pending)
        if value!=distance[index]:
            continue
        for neighbor,length in adjacency[index]:
            candidate=value+length
            if candidate<distance[neighbor]:
                distance[neighbor]=candidate
                heapq.heappush(pending,(candidate,neighbor))
    notch=1.-smooth(distance/.20)
    notch[list(hard)]=0.
    side=smooth((original[:,0]-.50)/.35)*smooth((3.70-original[:,2])/.65)
    side[list(hard)]=0.
    for lift,side_lift,width,notch_lift in profiles:
        coords=original.copy()
        coords[:,2]+=lift*hem+side_lift*side+notch_lift*notch
        coords[:,0]+=width*side
        points=[Vector(p) for p in coords]
        inverse=obj.matrix_world.inverted()
        obj.data.vertices.foreach_set('co',np.array([list(inverse@p) for p in points],dtype=np.float32).ravel())
        obj.data.update()
        obj.data.calc_loop_triangles()
        faces=[tuple(t.vertices) for t in obj.data.loop_triangles]
        contacts={name:dict(all=len(pairs),free=sum(not set(faces[a])<=hard for a,b in pairs),
                           cloth_ids=sorted({i for a,b in pairs for i in faces[a]}),
                           cloth_world_range=np.array([coords[i] for a,b in pairs for i in faces[a]]).reshape(-1,3).tolist()
                           if pairs else [])
                  for name,(vertices,triangles) in fixtures.items()
                  for pairs in [fit.crossings(points,faces,vertices,triangles)]}
        geometry=surface(obj)
        row=dict(lift=lift,shield_side_lift=side_lift,shield_side_width=width,
                 shield_notch_lift=notch_lift,notch_vertices=int((notch>0).sum()),
                 maximum_world_shift=float(np.linalg.norm(coords-original,axis=1).max()),
                 contacts=contacts,total_free_crossings=sum(v['free'] for v in contacts.values()),geometry=geometry)
        report['profiles'].append(row)
        tracks.append(coords)
        print('R26 HEM PROFILE',lift,side_lift,width,notch_lift,row['total_free_crossings'],geometry['disjoint_self_crossings'],flush=True)
        dump(args.out/'profiles.json',report)
    np.savez_compressed(args.out/'profiles.npz',world=np.array(tracks),original=original,hem=hem,hard=np.array(sorted(hard)))


if __name__=='__main__':
    main()
