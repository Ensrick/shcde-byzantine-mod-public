"""Prepare both native garments with faithful source contacts and valid startup."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from geometry import contacts
from triangles import explicit
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import dump,fit,frame,sha
sys.path.insert(0,str(HERE.parent/'run_mantle_weight_r25'))
from clean_preflight import surface


def small_clearance(obj,hard,fixtures,margin,out):
    obj.data.calc_loop_triangles()
    faces=[tuple(t.vertices) for t in obj.data.loop_triangles]
    original=[obj.matrix_world@v.co for v in obj.data.vertices]
    points=[p.copy() for p in original]
    inverse=obj.matrix_world.inverted()
    records=[]
    for iteration in range(20):
        obj.data.calc_loop_triangles()
        faces=[tuple(t.vertices) for t in obj.data.loop_triangles]
        results={name:contacts(points,faces,hard,*mesh,margin=margin) for name,mesh in fixtures.items()}
        dump(out,dict(initial_fit_only=True,postprojection=False,guard=.025,history=records,contacts=results))
        assert all(not r['free_crossings'] and not r['contained_free_vertices'] for r in results.values()),'Initial garment intersects equipped surface; no simulation'
        changes={}
        for record in results.values():
            for item in record['shell_deficits']:
                delta=Vector(item['cloth_point'])-Vector(item['target_point'])
                assert delta.length>1e-7
                delta=delta.normalized()*min(margin+.0005-item['gap'],.003)
                for index in item['cloth_ids']:
                    if index not in hard and (index not in changes or delta.length>changes[index].length):
                        changes[index]=delta
        if not changes:
            return dict(contacts=results,history=records,maximum_world_shift=max((p-q).length for p,q in zip(points,original)))
        for index,delta in changes.items():
            points[index]+=delta
        maximum=max((p-q).length for p,q in zip(points,original))
        assert maximum<.025,'Initial clearance exceeds unchanged .025 small-fit guard'
        obj.data.vertices.foreach_set('co',np.array([list(inverse@p) for p in points],dtype=np.float32).ravel())
        obj.data.update()
        points=[obj.matrix_world@v.co for v in obj.data.vertices]
        shape=surface(obj)
        assert shape['zero_edges']==shape['degenerate_triangles']==shape['disjoint_self_crossings']==0
        records.append(dict(iteration=iteration,moved=len(changes),maximum_world_shift=maximum,
                            shell_pairs=sum(len(r['shell_deficits']) for r in results.values())))
        print('R26 INITIAL CLEARANCE',obj.name,records[-1],flush=True)
    raise AssertionError('Small initial clearance did not converge')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--inputs',type=Path,required=True)
    parser.add_argument('--mantle-rest',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--cloak-seed',choices=('stored','clean_chart'),default='clean_chart')
    parser.add_argument('--unfold-cloak',action='store_true')
    parser.add_argument('--cloak-spread',type=float,default=0.)
    parser.add_argument('--roles',nargs='+',choices=('mantle','cloak'),default=['mantle','cloak'])
    parser.add_argument('--mantle-distance',type=float,default=.003)
    parser.add_argument('--quality',type=int,default=16)
    parser.add_argument('--mantle-thickness-offset',type=float,default=-1.)
    parser.add_argument('--triangulate-mantle',action='store_true')
    parser.add_argument('--mantle-thickness',type=float,default=.012)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert 0.<=args.cloak_spread<=.45
    assert .003<=args.mantle_distance<=.025 and 16<=args.quality<=32
    assert -1.<=args.mantle_thickness_offset<=1.
    assert .003<=args.mantle_thickness<=.012
    input_receipt=json.loads(args.inputs.with_name('inputs.json').read_text())
    assert input_receipt['passed'] and input_receipt['samples']==961
    assert sha(args.inputs)==input_receipt['candidate_sha256']
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.inputs),load_ui=False,use_scripts=False)
    for item in bpy.context.scene.objects:
        for mod in item.modifiers:
            if mod.type=='CLOTH':
                mod.show_viewport=mod.show_render=False
    frame(1)
    collection=bpy.data.collections['R26 | actual equipped native contacts']
    fixture_geometry={o.name:fit.evaluated(o) for o in collection.objects}
    report=dict(input_scene_sha256=sha(args.inputs),input_receipt_sha256=sha(args.inputs.with_name('inputs.json')),
                mantle_rest_sha256=sha(args.mantle_rest),cloak_seed=args.cloak_seed,
                garments=[],status='PREPARING; no acceptance',source_inputs=collection.name)
    prepared={}
    for role,source_name in (('mantle','R23 | native mantle'),('cloak','R21 | native cloak')):
        if role not in args.roles:
            continue
        source=bpy.data.objects[source_name]
        obj=source.copy()
        obj.data=source.data.copy()
        obj.name='R26 | native '+role
        bpy.context.scene.collection.objects.link(obj)
        obj.hide_render=False
        obj.hide_viewport=False
        obj.hide_set(False)
        assert obj.data.shape_keys is None
        cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
        for mod in obj.modifiers:
            mod.show_viewport=mod.show_render=False
        if role=='mantle':
            rest=np.load(args.mantle_rest)['rest']
            assert rest.shape==(len(obj.data.vertices),3)
            obj.data.vertices.foreach_set('co',np.asarray(rest,dtype=np.float32).ravel())
            for mod in obj.modifiers:
                if mod.type=='SOLIDIFY':
                    mod.offset=args.mantle_thickness_offset
                    mod.thickness=args.mantle_thickness
        elif args.cloak_seed=='clean_chart':
            chart=bpy.data.objects['R12 | native cloak']
            assert [tuple(p.vertices) for p in chart.data.polygons]==[tuple(p.vertices) for p in obj.data.polygons]
            mapping=obj.matrix_world.inverted()@chart.matrix_world
            obj.data.vertices.foreach_set('co',np.array([list(mapping@v.co) for v in chart.data.vertices],dtype=np.float32).ravel())
        unfold=None
        if role=='cloak' and args.unfold_cloak:
            assert len(obj.data.vertices)==33*41
            assert tuple(obj.data.polygons[0].vertices)==(0,1,42,41)
            before=np.array([list(v.co) for v in obj.data.vertices])
            coords=before.reshape(33,41,3).copy()
            for row in (1,2):
                coords[row]=(1.-row/3.)*coords[0]+(row/3.)*coords[3]
            obj.data.vertices.foreach_set('co',np.asarray(coords,dtype=np.float32).ravel())
            unfold=dict(operation='Straighten two folded upper chart rows between unchanged neckline row0 and row3',
                        altered_vertex_ids=list(range(41,123)),protected_neckline_ids=list(range(41)),
                        maximum_local_shift=float(np.linalg.norm(coords.reshape(-1,3)-before,axis=1).max()))
        spread=None
        if role=='cloak' and args.cloak_spread:
            before=np.array([list(obj.matrix_world@v.co) for v in obj.data.vertices])
            level=np.clip((before[:,2].max()-before[:,2])/.60,0.,1.)
            weight=level*level*(3.-2.*level)
            weight[:41]=0.
            coords=before.copy()
            coords[:,1]+=args.cloak_spread*weight
            inverse=obj.matrix_world.inverted()
            obj.data.vertices.foreach_set('co',np.array([list(inverse@Vector(p)) for p in coords],dtype=np.float32).ravel())
            spread=dict(operation='Initial rearward dressing allowance; -Y front, +Y back; neckline row0 fixed',
                        allowance=args.cloak_spread,maximum_world_shift=float(np.linalg.norm(coords-before,axis=1).max()))
        obj.data.update()
        topology=explicit(obj) if role=='mantle' and args.triangulate_mantle else None
        pin=obj.vertex_groups[cloth.settings.vertex_group_mass].index
        hard={v.index for v in obj.data.vertices if any(g.group==pin and g.weight>.99 for g in v.groups)}
        old=cloth.collision_settings.vertex_group_object_collisions
        group=obj.vertex_groups.new(name='R26 | fully hard seam exclusion')
        group.add(sorted(hard),1.,'REPLACE')
        cloth.collision_settings.vertex_group_object_collisions=group.name
        cloth.collision_settings.collection=collection
        cloth.collision_settings.distance_min=args.mantle_distance if role=='mantle' else .012
        cloth.settings.quality=args.quality
        cloth.point_cache.frame_start=1
        cloth.point_cache.frame_end=481
        initial=surface(obj)
        entry=dict(role=role,object=obj.name,vertices=len(obj.data.vertices),hard_pins=len(hard),
                   collision_exclusion_before=old,collision_exclusion_after=group.name,
                   native_distance=cloth.collision_settings.distance_min,initial_geometry=initial,
                   thickness_offset=args.mantle_thickness_offset if role=='mantle' else None,
                   rendered_thickness=args.mantle_thickness if role=='mantle' else None,
                   explicit_triangles=topology,
                   upper_chart_unfold=unfold,
                   rearward_dressing_allowance=spread,
                   saved_post_modifiers=[dict(name=m.name,type=m.type) for m in source.modifiers if m.type!='CLOTH'])
        report['garments'].append(entry)
        dump(args.out/'prepare.json',report)
        assert initial['zero_edges']==initial['degenerate_triangles']==initial['disjoint_self_crossings']==0,'Invalid raw starting garment'
        entry['initial_fit']=small_clearance(obj,hard,fixture_geometry,
            cloth.collision_settings.distance_min+.003,args.out/(role+'_initial_fit.json'))
        entry['initial_local']=[list(v.co) for v in obj.data.vertices]
        prepared[role]=obj
        dump(args.out/'prepare.json',report)
        print('R26 PREPARED',role,entry['hard_pins'],entry['initial_fit']['maximum_world_shift'],flush=True)
    if {'mantle','cloak'}<=set(prepared):
        mantle=prepared['mantle']
        layer=mantle.modifiers.new('R26 | native mantle layer contact','COLLISION')
        mantle.collision.thickness_outer=.003
        mantle.collision.thickness_inner=.003
        mantle.collision.cloth_friction=.2
        mantle.collision.use_culling=False
        mantle.collision.use_normal=True
        cape_contacts=bpy.data.collections.new('R26 | cloak equipped and native mantle contacts')
        bpy.context.scene.collection.children.link(cape_contacts)
        for target in collection.objects:
            cape_contacts.objects.link(target)
        cape_contacts.objects.link(mantle)
        cloak=prepared['cloak']
        cloth=next(m for m in cloak.modifiers if m.type=='CLOTH')
        cloth.collision_settings.collection=cape_contacts
        pin=cloak.vertex_groups[cloth.settings.vertex_group_mass].index
        hard={v.index for v in cloak.data.vertices if any(g.group==pin and g.weight>.99 for g in v.groups)}
        cloak_entry=next(g for g in report['garments'] if g['role']=='cloak')
        cloak_entry['initial_layer_fit']=small_clearance(cloak,hard,{mantle.name:fit.evaluated(mantle)},
                                                       .015,args.out/'cloak_layer_initial_fit.json')
        cloak_entry['initial_local']=[list(v.co) for v in cloak.data.vertices]
    for obj in prepared.values():
        cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
        cloth.show_viewport=cloth.show_render=True
    frame(1)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'inspection_native.blend'),compress=True)
    report.update(status='PREPARED; full native bake and rendered appearance pending',
                  candidate_sha256=sha(args.out/'inspection_native.blend'),start=1,end=241,fps=30,capture_start=241,capture_end=481,
                  original_action='Foot R23 | sprint head raised only')
    dump(args.out/'prepare.json',report)


if __name__=='__main__':
    main()
