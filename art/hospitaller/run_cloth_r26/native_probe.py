"""Short stationary native mantle test after explicit initial garment tailoring."""
import argparse
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from geometry import contacts
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import dump,fit,frame,sha
sys.path.insert(0,str(HERE.parent/'run_mantle_weight_r25'))
from clean_preflight import surface
from static_isolation import solver_properties

SOURCE_SHA='4b49381c1e6b20e2c89492d937c2466d3b4387af2979a26e9861b889ff1b2ce9'


def fixtures(cloth):
    result=[]
    for obstacle in cloth.collision_settings.collection.objects:
        if obstacle.name.startswith(('R24 | source-tracked closed','R23 | source-tracked closed heater')):
            continue
        result.append(obstacle)
    result.append(bpy.data.objects['R9 board | templar_heater'])
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--scene',type=Path,required=True)
    parser.add_argument('--profiles',type=Path,required=True)
    parser.add_argument('--profile-index',type=int,default=2)
    parser.add_argument('--frames',type=int,default=31)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--check-only',action='store_true')
    parser.add_argument('--fit-margin',action='store_true')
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
    profiles=np.load(args.profiles)
    world=profiles['world'][args.profile_index]
    assert world.shape==(len(obj.data.vertices),3)
    inverse=obj.matrix_world.inverted()
    obj.data.vertices.foreach_set('co',np.array([list(inverse@Vector(p)) for p in world],dtype=np.float32).ravel())
    obj.data.update()
    obj.data.calc_loop_triangles()
    triangles=[tuple(t.vertices) for t in obj.data.loop_triangles]
    pin=obj.vertex_groups[cloth.settings.vertex_group_mass].index
    hard={v.index for v in obj.data.vertices if any(g.group==pin and g.weight>.99 for g in v.groups)}
    targets=fixtures(cloth)
    snapshots={o.name:fit.evaluated(o) for o in targets}
    actual=[obj.matrix_world@v.co for v in obj.data.vertices]
    preflight={name:contacts(actual,triangles,hard,*mesh) for name,mesh in snapshots.items()}
    report=dict(source_sha256=SOURCE_SHA,profiles_sha256=sha(args.profiles),profile_index=args.profile_index,
                geometry=surface(obj),initial_contacts=preflight,
                scope='Fresh initial wardrobe profile; stationary native diagnostic, no output projection or complete-run acceptance')
    dump(args.out/'initial.json',report)
    print('R26 INITIAL FIT',[(name,len(r['shell_deficits']),r['free_crossings'],len(r['contained_free_vertices']))
                            for name,r in preflight.items() if not r['clear']],flush=True)
    if args.fit_margin:
        assert all(not r['free_crossings'] and not r['contained_free_vertices'] for r in preflight.values())
        start=[p.copy() for p in actual]
        history=[]
        for iteration in range(20):
            changes={}
            for r in preflight.values():
                for deficit in r['shell_deficits']:
                    delta=Vector(deficit['cloth_point'])-Vector(deficit['target_point'])
                    assert delta.length>1e-7
                    delta=delta.normalized()*min(.0065-deficit['gap'],.003)
                    for index in deficit['cloth_ids']:
                        if index not in hard:
                            if index not in changes or delta.length>changes[index].length:
                                changes[index]=delta
            if not changes:
                break
            for index,delta in changes.items():
                actual[index]+=delta
            maximum=max((p-q).length for p,q in zip(actual,start))
            assert maximum<.025,'Small pre-simulation clearance adjustment exceeded .025 guard'
            obj.data.vertices.foreach_set('co',np.array([list(inverse@p) for p in actual],dtype=np.float32).ravel())
            obj.data.update()
            obj.data.calc_loop_triangles()
            triangles=[tuple(t.vertices) for t in obj.data.loop_triangles]
            actual=[obj.matrix_world@v.co for v in obj.data.vertices]
            preflight={name:contacts(actual,triangles,hard,*mesh) for name,mesh in snapshots.items()}
            shape=surface(obj)
            assert shape['zero_edges']==shape['degenerate_triangles']==shape['disjoint_self_crossings']==0
            assert all(not r['free_crossings'] and not r['contained_free_vertices'] for r in preflight.values())
            history.append(dict(iteration=iteration,moved=len(changes),maximum_world_shift=maximum,
                                shell_pairs=sum(len(r['shell_deficits']) for r in preflight.values())))
            dump(args.out/'margin_fit.json',dict(initial_fit_only=True,postprojection=False,
                 guard=.025,history=history,contacts=preflight))
            print('R26 SMALL REST CLEARANCE',history[-1],flush=True)
        report['after_clearance']=preflight
        report['margin_fit_history']=history
        dump(args.out/'initial.json',report)
    if args.check_only:
        return
    assert all(r['clear'] for r in preflight.values()),'Initial contacts not clear; no simulation'
    assert report['geometry']['zero_edges']==report['geometry']['degenerate_triangles']==report['geometry']['disjoint_self_crossings']==0
    collection=bpy.data.collections.new('R26 | actual stationary equipped contacts')
    bpy.context.scene.collection.children.link(collection)
    for name,(points,faces) in snapshots.items():
        mesh=bpy.data.meshes.new('R26 actual '+name)
        mesh.from_pydata(points,[],faces)
        mesh.update()
        target=bpy.data.objects.new('R26 contact '+name,mesh)
        collection.objects.link(target)
        target.hide_render=True
        mod=target.modifiers.new('R26 actual cloth contact','COLLISION')
        target.collision.thickness_outer=.003
        target.collision.thickness_inner=.003
        target.collision.cloth_friction=.2
        target.collision.use_culling=False
        target.collision.use_normal=True
    cloth.collision_settings.collection=collection
    cloth.collision_settings.distance_min=.003
    rig=bpy.data.objects['Templar']
    before={b.name:fit.world(rig,b).copy() for b in rig.pose.bones}
    matrix=obj.matrix_world.copy()
    rig.animation_data.action=None
    rest=np.array([list(v.co) for v in obj.data.vertices])
    edges=np.array([list(e.vertices) for e in obj.data.edges])
    lengths=np.linalg.norm(rest[edges[:,1]]-rest[edges[:,0]],axis=1)
    with bpy.context.temp_override(object=obj,active_object=obj,point_cache=cloth.point_cache):
        bpy.ops.ptcache.free_bake()
    for mod in obj.modifiers:
        if mod.type!='CLOTH':
            mod.show_viewport=mod.show_render=False
    cloth.point_cache.frame_start=1
    cloth.point_cache.frame_end=args.frames
    cloth.show_viewport=cloth.show_render=True
    rows=[]
    tracks=[]
    start=time.monotonic()
    for phase in range(1,args.frames+1):
        frame(phase)
        evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        coords=np.array([list(v.co) for v in evaluated.data.vertices])
        assert coords.shape==rest.shape and np.isfinite(coords).all()
        tracks.append(coords)
        ratio=np.linalg.norm(coords[edges[:,1]]-coords[edges[:,0]],axis=1)/lengths
        assert max(float(np.abs(np.array(fit.world(rig,b))-np.array(before[b.name])).max()) for b in rig.pose.bones)<2e-6
        assert float(np.abs(np.array(matrix)-np.array(obj.matrix_world)).max())<2e-6
        row=dict(frame=phase,elapsed=time.monotonic()-start,max_edge_ratio=float(ratio.max()),
                 stretched_above_double=int((ratio>2.).sum()),minimum_edge_ratio=float(ratio.min()),
                 max_displacement=float(np.linalg.norm(coords-rest,axis=1).max()),
                 solver=solver_properties(evaluated.modifiers[cloth.name]))
        rows.append(row)
        dump(args.out/'probe.json',dict(initial=report,rows=rows,wind='Original active headwind retained'))
        print('R26 NATIVE',json.dumps(row),flush=True)
    np.savez_compressed(args.out/'samples.npz',mantle=np.array(tracks,dtype=np.float32),rest=rest,edges=edges,triangles=np.array(triangles))
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'inspection_native.blend'),compress=True)
    dump(args.out/'probe.json',dict(initial=report,rows=rows,candidate_sha256=sha(args.out/'inspection_native.blend'),
                                  wind='Original active headwind retained',full_run=False))


if __name__=='__main__':
    main()
