"""Bounded sequential native cloth feedback through exact frozen surfaces."""
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import intersect_ray_tri
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import dump,fit,frame,prior,sha
sys.path.insert(0,str(HERE))
from geometry import segment_gap,contacts,components,inside


def self_pairs(points,faces):
    tree=BVHTree.FromPolygons(points,faces,all_triangles=True)
    result=[]
    for a,b in tree.overlap(tree):
        if a>=b or set(faces[a]).intersection(faces[b]):
            continue
        triangles=([points[i] for i in faces[a]],[points[i] for i in faces[b]])
        crossed=False
        for edge,triangle in (triangles,triangles[::-1]):
            for p,q in zip(edge,edge[1:]+edge[:1]):
                delta=q-p
                if delta.length<1e-8:
                    continue
                hit=intersect_ray_tri(*triangle,delta.normalized(),p,True)
                if hit is not None and 1e-6<(hit-p).dot(delta.normalized())<delta.length-1e-6:
                    crossed=True
                    break
            if crossed:
                break
        if crossed:
            result.append([a,b])
    return result


def surface_defects(points,faces,targets,parts=None):
    triangles=np.array([[list(points[i]) for i in face] for face in faces])
    lengths=np.linalg.norm(triangles-np.roll(triangles,1,axis=1),axis=2)
    areas=np.linalg.norm(np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0]),axis=1)*.5
    contained={}
    ambiguous=[]
    positions=np.array(points)
    for obj in targets:
        count=0
        actual_parts=parts[obj.name] if parts is not None else components(*fit.evaluated(obj))
        for closed,tree,bounds in actual_parts:
            if not closed:
                continue
            low=np.array([bound[0] for bound in bounds])
            high=np.array([bound[1] for bound in bounds])
            selected=np.flatnonzero(np.all(positions>=low-1e-5,axis=1)&np.all(positions<=high+1e-5,axis=1))
            for index in selected:
                try:
                    count+=int(inside(tree,points[int(index)]))
                except AssertionError as exc:
                    ambiguous.append(dict(target=obj.name,vertex=int(index),point=list(points[int(index)]),reason=str(exc)))
        contained[obj.name]=count
    return dict(zero_edges=int((lengths<1e-7).sum()),degenerate_triangles=int((areas<1e-9).sum()),
                contained_vertices=contained,ambiguous_containment=ambiguous)


def freeze_carrier(obj,bank,label,fixtures,out):
    source_keys=obj.data.shape_keys
    carrier=obj.copy()
    carrier.data=obj.data.copy()
    carrier.name='R26 | immutable '+label+' actual surface'
    bpy.context.scene.collection.objects.link(carrier)
    if carrier.data.shape_keys is not None:
        assert carrier.data.shape_keys!=source_keys
        carrier.shape_key_clear()
        assert obj.data.shape_keys==source_keys
    for mod in list(carrier.modifiers):
        if mod.type in ('CLOTH','COLLISION'):
            carrier.modifiers.remove(mod)
        else:
            mod.show_viewport=mod.show_render=mod.type!='SMOOTH'
    for at,coords in enumerate([np.array([list(v.co) for v in carrier.data.vertices]),*bank]):
        key=carrier.shape_key_add(name='Basis' if at==0 else f'Native {at:04d}')
        key.data.foreach_set('co',np.asarray(coords,dtype=np.float32).ravel())
    keys=carrier.data.shape_keys
    for phase,key in enumerate(keys.key_blocks[1:],1):
        for at,value in ((phase-1,0.),(phase,1.),(phase+1,0.)):
            key.value=value
            key.keyframe_insert(data_path='value',frame=at)
    action=keys.animation_data.action
    action.name='R26 | immutable '+label+' native clock'
    for curve in prior.ac.channelbag(action,keys.animation_data.action_slot).fcurves:
        curve.extrapolation='CONSTANT'
        for key in curve.keyframe_points:
            key.interpolation='LINEAR'
    carrier.hide_render=True
    carrier.hide_viewport=False
    carrier.hide_set(False)
    flags=[(m.show_viewport,m.show_render) for m in obj.modifiers]
    for mod in obj.modifiers:
        mod.show_viewport=mod.show_render=mod.type not in ('SMOOTH','COLLISION')
    cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
    rows=[]
    maximum=0.
    for phase in range(1,482):
        frame(phase)
        assert cloth.point_cache.is_baked,'Reference must remain baked during carrier verification'
        reference=fit.evaluated(obj)
        actual=fit.evaluated(carrier)
        assert actual[1]==reference[1],(label,phase,'Full evaluated triangle mismatch')
        error=float(np.abs(np.array(actual[0])-np.array(reference[0])).max())
        maximum=max(maximum,error)
        assert error<2e-6,(label,phase,error)
        crossed=self_pairs(*actual)
        target_geometry={o.name:fit.evaluated(o) for o in fixtures}
        body_gear={name:len(fit.crossings(*actual,*surface)) for name,surface in target_geometry.items()}
        parts={name:components(*surface) for name,surface in target_geometry.items()}
        defects=surface_defects(*actual,fixtures,parts=parts)
        row=dict(phase=phase,self_pairs=len(crossed),body_gear=body_gear,**defects)
        rows.append(row)
        if crossed or any(body_gear.values()) or defects['zero_edges'] or defects['degenerate_triangles'] or any(defects['contained_vertices'].values()) or defects['ambiguous_containment']:
            dump(out,dict(label=label,status='FAIL invalid actual carrier',maximum_world_error=maximum,
                          rows=rows,self_examples=crossed[:20],no_output_projection=True))
            raise AssertionError((label,phase,'Invalid actual garment cannot become a collider',row))
        if phase%30==0:
            print('R26 EXACT CARRIER',label,phase,maximum,flush=True)
    for mod,flags0 in zip(obj.modifiers,flags):
        mod.show_viewport,mod.show_render=flags0
    collision=carrier.modifiers.new('R26 | actual full surface collision last','COLLISION')
    carrier.collision.use=True
    # The mantle must leave room for the next cloak pass's .020 contact radius
    # as well as its own positive render shell. Actual goal/contact gates follow.
    padding=.025 if label.startswith('cloak_') else .003
    carrier.collision.thickness_outer=carrier.collision.thickness_inner=padding
    carrier.collision.cloth_friction=.2
    carrier.collision.use_normal=False
    carrier.collision.use_culling=False
    dump(out,dict(label=label,status='PASS exact valid carrier',frames=481,
                  maximum_world_error=maximum,triangles_rechecked_each_pose=True,
                  collision_outer=padding,
                  topology='Exact base and original full render modifiers, not frame1 tessellation',rows=rows,
                  boundary='Sequential frozen integer native surfaces; no simultaneous coupling or native half-step claim'))
    return carrier


def check_goals(obj,carrier,label,out):
    cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
    group=obj.vertex_groups[cloth.settings.vertex_group_mass].index
    positive={v.index for v in obj.data.vertices for g in v.groups if g.group==group and g.weight>0}
    hard={v.index for v in obj.data.vertices for g in v.groups if g.group==group and g.weight>=.999}
    assert positive and hard
    edges=[tuple(e.vertices) for e in obj.data.edges if set(e.vertices)<=positive]
    obj.data.calc_loop_triangles()
    goal_faces=[tuple(t.vertices) for t in obj.data.loop_triangles if set(t.vertices)<=positive]
    assert edges
    flags=[(m.show_viewport,m.show_render) for m in obj.modifiers]
    for mod in obj.modifiers:
        mod.show_viewport=mod.show_render=False
    minimum=float('inf')
    crossed=[]
    deficits=[]
    edge_deficits=[]
    face_deficits=[]
    conflicting_ids=set()
    margin=cloth.collision_settings.distance_min+carrier.collision.thickness_outer
    for phase in range(1,482):
        frame(phase)
        points,_=fit.evaluated(obj)
        target=fit.evaluated(carrier)
        tree=BVHTree.FromPolygons(*target,all_triangles=True)
        triangles=np.array([[list(target[0][i]) for i in face] for face in target[1]])
        low,high=triangles.min(1),triangles.max(1)
        for index in positive:
            hit=tree.find_nearest(points[index])
            assert hit[0] is not None
            gap=hit[3]
            minimum=min(minimum,gap)
            if gap<margin-1e-5:
                deficits.append(dict(phase=phase,vertex=index,hard=index in hard,gap=gap))
                conflicting_ids.add(index)
        for a,b in edges:
            delta=points[b]-points[a]
            if delta.length<1e-8:
                continue
            hit=tree.ray_cast(points[a],delta.normalized(),delta.length)
            if hit[0] is not None and 1e-6<hit[3]<delta.length-1e-6:
                crossed.append(dict(phase=phase,edge=[a,b]))
                conflicting_ids.update((a,b))
            segment=np.array([list(points[a]),list(points[b])])
            selected=np.flatnonzero(np.all(high>=segment.min(0)-margin,axis=1)&
                                    np.all(low<=segment.max(0)+margin,axis=1))
            gap=min((segment_gap(points[a],points[b],[target[0][i] for i in target[1][other]])
                     for other in selected),default=margin)
            if gap<margin-1e-5:
                edge_deficits.append(dict(phase=phase,edge=[a,b],gap=gap))
                conflicting_ids.update((a,b))
        if goal_faces:
            checked=contacts(points,goal_faces,set(range(len(points)))-positive,*target,margin=margin)
            if not checked['clear']:
                conflicting_ids.update(checked['contained_free_vertices'])
                for contact in checked['shell_deficits']:
                    conflicting_ids.update(contact['cloth_ids'])
                face_deficits.append(dict(phase=phase,free_crossings=checked['free_crossings'],
                     contained_vertices=len(checked['contained_free_vertices']),
                     shell_deficits=len(checked['shell_deficits']),examples=checked['shell_deficits'][:3]))
        if phase%60==0:
            print('R26 CARRIER GOALS',label,phase,minimum,len(deficits),len(crossed),flush=True)
    for mod,flags0 in zip(obj.modifiers,flags):
        mod.show_viewport,mod.show_render=flags0
    report=dict(label=label,phases=481,positive_vertices=len(positive),hard_vertices=len(hard),
                positive_edges=len(edges),minimum_vertex_gap=minimum,required_vertex_gap=margin,
                vertex_deficits=len(deficits),vertex_examples=deficits[:100],edge_crossings=len(crossed),
                edge_examples=crossed[:100],edge_shell_deficits=len(edge_deficits),edge_shell_examples=edge_deficits[:100],
                positive_triangles=len(goal_faces),goal_face_deficits=len(face_deficits),goal_face_examples=face_deficits[:30],
                conflicting_positive_ids=sorted(conflicting_ids),
                status='PASS' if not deficits and not crossed and not edge_deficits and not face_deficits else 'FAIL',
                limits='Integer input targets only; half-frame clearance not certified')
    dump(out,report)
    assert not deficits and not crossed and not edge_deficits and not face_deficits,(label,'Infeasible fixed/soft garment input targets',report)


def solve(objects,out,cycles,bootstrap=None,resume_mantle=None):
    assert set(objects)=={'mantle','cloak'} and 1<=cycles<=2
    rig=bpy.data.objects['Templar']
    fixtures={role:[o for o in next(m for m in obj.modifiers if m.type=='CLOTH').collision_settings.collection.objects
                    if o not in objects.values() and not o.name.startswith('R26 | immutable ')] for role,obj in objects.items()}
    assert all(len(items)==17 for items in fixtures.values())
    latest={}
    carriers={}
    progress=[]
    bones=None
    sequence=[('cloak',0)]
    if bootstrap:
        assert (bootstrap/'bootstrap.json').exists()
        import json
        receipt=json.loads((bootstrap/'bootstrap.json').read_text())
        assert receipt['status'].startswith('PASS')
        bank_path=bootstrap/'cloak_0_native.npz'
        assert sha(bank_path)==receipt['bank_sha256']
        bank=np.load(bank_path)['local']
        assert bank.shape==(481,len(objects['cloak'].data.vertices),3)
        latest['cloak']=bank[240:]
        carriers['cloak']=bpy.data.objects['R26 | immutable cloak_0 actual surface']
        assert not any(m.type=='CLOTH' for m in carriers['cloak'].modifiers)
        assert carriers['cloak'].collision.use and not carriers['cloak'].collision.use_culling and not carriers['cloak'].collision.use_normal
        assert abs(carriers['cloak'].collision.thickness_outer-.025)<1e-7
        bones=np.load(bootstrap/'bootstrap_bones.npz')['world'][240:]
        progress.append(dict(role='cloak',cycle=0,baked=True,reused_exact_bank=True,
                             bank_sha256=sha(bank_path),bootstrap_receipt_sha256=sha(bootstrap/'bootstrap.json')))
        sequence=[]
    if resume_mantle:
        assert bootstrap and cycles==1
        import json
        receipt=json.loads((resume_mantle/'resume.json').read_text())
        assert receipt['status'].startswith('PASS')
        bank_path=resume_mantle/'mantle_0_native.npz'
        assert sha(bank_path)==receipt['bank_sha256']
        bank=np.load(bank_path)['local']
        assert bank.shape==(481,len(objects['mantle'].data.vertices),3)
        carrier=bpy.data.objects['R26 | immutable mantle_0 actual surface']
        assert not any(m.type=='CLOTH' for m in carrier.modifiers)
        assert carrier.collision.use and not carrier.collision.use_normal and not carrier.collision.use_culling
        assert abs(carrier.collision.thickness_outer-.003)<1e-7
        carriers['mantle']=carrier
        latest['mantle']=bank[240:]
        progress.append(dict(role='mantle',cycle=0,baked=True,reused_exact_bank=True,
            bank_sha256=sha(bank_path),resume_receipt_sha256=sha(resume_mantle/'resume.json')))
    for cycle in range(cycles):
        if not (resume_mantle and cycle==0):
            sequence.append(('mantle',cycle))
        sequence.append(('cloak',cycle+1))
    for role,cycle in sequence:
        label=f'{role}_{cycle}'
        obj=objects[role]
        cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
        for other in objects.values():
            for mod in other.modifiers:
                mod.show_viewport=mod.show_render=False
        opposite='cloak' if role=='mantle' else 'mantle'
        collection=bpy.data.collections.new('R26 | feedback '+label+' contacts')
        bpy.context.scene.collection.children.link(collection)
        targets=list(fixtures[role])
        if role=='cloak' and cycle==0:
            for index,fixture in enumerate(targets):
                check_goals(obj,fixture,label+' body/gear '+fixture.name,
                            out/(label+f'_fixture_{index:02d}_goals.json'))
        if opposite in carriers:
            check_goals(obj,carriers[opposite],label,out/(label+'_goals.json'))
            targets.append(carriers[opposite])
        for fixture in targets:
            collection.objects.link(fixture)
        cloth.collision_settings.collection=collection
        cloth.show_viewport=cloth.show_render=True
        cloth.point_cache.use_disk_cache=False
        started=time.monotonic()
        def handler(s,*_):
            if s.frame_current%60==0:
                print('R26 FEEDBACK BAKE',label,s.frame_current,round(time.monotonic()-started,1),flush=True)
        bpy.app.handlers.frame_change_post.append(handler)
        try:
            with bpy.context.temp_override(object=obj,active_object=obj,point_cache=cloth.point_cache):
                bpy.ops.ptcache.free_bake()
                bpy.ops.ptcache.bake(bake=True)
        finally:
            bpy.app.handlers.frame_change_post.remove(handler)
        assert cloth.point_cache.is_baked
        bank=[]
        bone_bank=[]
        for phase in range(1,482):
            frame(phase)
            evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            coords=np.array([list(v.co) for v in evaluated.data.vertices],dtype=np.float32)
            assert coords.shape==(len(obj.data.vertices),3) and np.isfinite(coords).all() and np.abs(coords).max()<12
            bank.append(coords)
            bone_bank.append(np.array([np.array(fit.world(rig,b)) for b in rig.pose.bones]))
        bank=np.array(bank)
        latest[role]=bank[240:]
        bones=np.array(bone_bank)[240:]
        np.savez_compressed(out/(label+'_native.npz'),local=bank)
        progress.append(dict(role=role,cycle=cycle,baked=True,seconds=time.monotonic()-started,
                             bank_sha256=sha(out/(label+'_native.npz'))))
        dump(out/'feedback_progress.json',progress)
        # A failed gate leaves an actual complete native scene for diagnosis.
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(out/(label+'_inspection.blend')),compress=True)
        carriers[role]=freeze_carrier(obj,bank,label,targets,out/(label+'_carrier.json'))
    return latest,list(bones),progress
