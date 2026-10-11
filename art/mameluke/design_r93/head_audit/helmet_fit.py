"""Bounded proportional shell fit and folded-wrap radial reseat helper.

This module has no import-time scene mutation and never opens/saves a scene.
The caller supplies its verified complete skull and current static carrier.
"""
import bpy,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

def anatomical_head_frame(rig):
    bone=rig.matrix_world@rig.pose.bones['Head'].matrix
    # Quaternius native Head +Y is UP; native -Z is anatomical +Y/back.
    F=Matrix((bone.to_3x3().col[0].normalized(),-bone.to_3x3().col[2].normalized(),bone.to_3x3().col[1].normalized())).transposed().to_4x4()
    F.translation=bone.translation
    assert abs(F.to_3x3().determinant()-1)<2e-6
    return F

def shell_component(helmet):
    parent=list(range(len(helmet.data.vertices)))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for e in helmet.data.edges:
        a,b=map(find,e.vertices)
        if a!=b:parent[b]=a
    ids=sorted(i for i in range(len(parent)) if find(i)==find(0));assert len(ids)==6177
    region=set(ids);index={old:i for i,old in enumerate(ids)}
    faces=[[index[i] for i in p.vertices] for p in helmet.data.polygons if set(p.vertices)<=region]
    assert len(faces)>5000
    return ids,faces

def apply_proportional_fit(rig,helmet,wrap,scale,rearward_m,vertical_m=0,side_m=0):
    """Apply ONCE against frozen input; caller owns source/hash/other-part guards.

    All existing helmet vertices, including nasal and mail, receive the same
    uniform head-local transform. Original mesh connectivity, UVs, material
    indices, weights and object transforms are untouched. Wrap vertices keep
    original angle, height and their radial outer-shell offsets, retaining the
    source folded surface instead of replacing it with a new smooth torus.
    """
    assert 1<=scale<=1.10 and abs(rearward_m)<=.015 and abs(vertical_m)<=.01 and abs(side_m)<=.005
    F=anatomical_head_frame(rig);Fi=F.inverted();ids,faces=shell_component(helmet)
    hw=helmet.matrix_world.copy();hi=hw.inverted();ww=wrap.matrix_world.copy();wi=ww.inverted()
    hc=np.array([Fi@hw@v.co for v in helmet.data.vertices]);wc=np.array([Fi@ww@v.co for v in wrap.data.vertices])
    oldtree=BVHTree.FromPolygons([Vector(hc[i]) for i in ids],faces)
    pivot=np.array([0,0,.14]);delta=np.array([side_m,rearward_m,vertical_m]);newhc=pivot+(hc-pivot)*scale+delta
    newtree=BVHTree.FromPolygons([Vector(newhc[i]) for i in ids],faces)
    mapped=np.empty_like(wc);offsets=[];misses=[]
    for i,q in enumerate(wc):
        radial=float(np.linalg.norm(q[:2]));assert radial>.02
        d=Vector((q[0]/radial,q[1]/radial,0));center=Vector((0,0,q[2]))
        a=oldtree.ray_cast(center+d*.35,-d,.35)[0];b=newtree.ray_cast(center+d*.35,-d,.35)[0]
        if a is None or b is None:misses.append(i);continue
        offset=float(radial-(a-center).dot(d));newr=float((b-center).dot(d))+offset
        offsets.append(offset);mapped[i]=[d.x*newr,d.y*newr,q[2]]
    assert not misses,('Refuse partial wrap reseat',len(misses),misses[:20])
    assert min(offsets)>.001,('Original wrap does not sit outside current shell',min(offsets))
    assert len(mapped)==52992
    for v,q in zip(helmet.data.vertices,newhc):v.co=hi@F@Vector(q)
    for v,q in zip(wrap.data.vertices,mapped):v.co=wi@F@Vector(q)
    helmet.data.update();wrap.data.update();bpy.context.view_layer.update()
    # Actual stored-coordinate round-trip and outside offsets after float32 save.
    actual_h=np.array([Fi@helmet.matrix_world@v.co for v in helmet.data.vertices]);actual_w=np.array([Fi@wrap.matrix_world@v.co for v in wrap.data.vertices])
    assert np.max(np.abs(actual_h-newhc))<2e-6
    assert np.max(np.abs(actual_w-mapped))<2e-6
    assert np.max(np.abs(actual_w[:,2]-wc[:,2]))<2e-6
    assert np.max(np.abs(actual_w[:,0]*wc[:,1]-actual_w[:,1]*wc[:,0]))<2e-6
    offset_errors=[]
    for q,offset in zip(actual_w,offsets):
        radial=float(np.linalg.norm(q[:2]));d=Vector((q[0]/radial,q[1]/radial,0));center=Vector((0,0,q[2]));hit=newtree.ray_cast(center+d*.35,-d,.35)[0]
        assert hit is not None
        offset_errors.append(abs(radial-float((hit-center).dot(d))-offset))
    assert max(offset_errors)<2e-6
    return dict(head_frame_world=list(map(list,F)),uniform_scale=scale,pivot_anatomical_m=[0,0,.14],translation_anatomical_m=delta.tolist(),shell_original_ids=ids,shell_face_count=len(faces),helmet_vertices=len(hc),wrap_vertices=len(wc),wrap_ray_misses=0,original_wrap_outer_offsets_range_m=[float(min(offsets)),float(max(offsets))],stored_head_local_max_error_m=float(np.max(np.abs(actual_h-newhc))),stored_wrap_max_error_m=float(np.max(np.abs(actual_w-mapped))),wrap_heights_angles_offsets_preserved=True,scope='Proportional whole-helmet plus folded-wrap radial reseat only. Full skull/eyes/nasal/mail/neck/cloth clearance and multi-angle review still caller obligations.')

def shell_head_audit(rig,helmet,head,eyes):
    scalp=head.modifiers.get('Hide_scalp_covered_by_helmet_R26')
    assert scalp is None or (not scalp.show_viewport and not scalp.show_render),'Restore original scalp before auditing helmet fit'
    F=anatomical_head_frame(rig);Fi=F.inverted();ids,faces=shell_component(helmet)
    shell=[Fi@helmet.matrix_world@helmet.data.vertices[i].co for i in ids];tree=BVHTree.FromPolygons(shell,faces)
    def actual(o):
        ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
        try:return [Fi@ev.matrix_world@v.co for v in me.vertices],[list(p.vertices) for p in me.polygons]
        finally:ev.to_mesh_clear()
    co,polys=actual(head);ec,ep=actual(eyes);used=sorted({i for p in polys for i in p})
    headtree=BVHTree.FromPolygons(co,polys);eyetree=BVHTree.FromPolygons(ec,ep)
    regions={'rear':[i for i in used if co[i].y>.025 and co[i].z>.085],'left':[i for i in used if co[i].x>.055 and co[i].z>.085],'right':[i for i in used if co[i].x<-.055 and co[i].z>.085],'forehead':[i for i in used if co[i].y<-.055 and co[i].z>.095],'crown':[i for i in used if co[i].z>.145]}
    assert all(len(v)>10 for v in regions.values())
    result={}
    for n,selection in regions.items():
        nearest=[];margins=[];misses=[]
        for i in selection:
            p=co[i];nearest.append(float(tree.find_nearest(p)[3]));r=float(np.hypot(p.x,p.y));d=Vector((p.x/r,p.y/r,0));c=Vector((0,0,p.z));hit=tree.ray_cast(c+d*.35,-d,.35)[0]
            if hit is None:misses.append(i)
            else:margins.append(float((hit-c).dot(d)-r))
        assert margins,('No actual radial shell coverage',n)
        result[n]=dict(original_ids=selection,count=len(selection),nearest_min_m=min(nearest),radial_min_m=min(margins),radial_miss_ids=misses)
    return dict(full_head_shell_triangle_pairs=len(tree.overlap(headtree)),eyes_shell_triangle_pairs=len(tree.overlap(eyetree)),regions=result,coverage='Actual current equipped static shell/full head/eyes with all production head modifiers. Ray misses recorded as openings; not proof of closed-shell containment. Must restore original scalp before calling.')

def pure_uniform_kit(rig,helmet,wrap,scale,rearward_m,vertical_m=0,side_m=0):
    """Coherent complete-kit transform; source folds and all relative gaps scale.

    Explicitly changes cloth height/fullness proportionally. This is the chosen
    alternative to a radial reseat, whose old-shell seam rays fail on R92.
    No coordinates are skipped. No scene is saved; caller preserves baseline.
    """
    assert 1<=scale<=1.10 and abs(rearward_m)<=.015 and abs(vertical_m)<=.01 and abs(side_m)<=.005
    F=anatomical_head_frame(rig);Fi=F.inverted();pivot=np.array([0,0,.14]);delta=np.array([side_m,rearward_m,vertical_m]);rows=[]
    for o in [helmet,wrap]:
        W=o.matrix_world.copy();Wi=W.inverted();before=np.array([Fi@W@v.co for v in o.data.vertices]);expected=pivot+(before-pivot)*scale+delta
        for v,q in zip(o.data.vertices,expected):v.co=Wi@F@Vector(q)
        o.data.update();bpy.context.view_layer.update();actual=np.array([Fi@o.matrix_world@v.co for v in o.data.vertices]);error=float(np.max(np.abs(actual-expected)));assert error<2e-6
        rows.append(dict(object=o.name,vertices=len(before),head_local_round_trip_error_m=error,source_bounds_anatomical_m=[before.min(0).tolist(),before.max(0).tolist()],candidate_bounds_anatomical_m=[actual.min(0).tolist(),actual.max(0).tolist()]))
    return dict(method='pure_uniform_kit',head_frame_world=list(map(list,F)),uniform_scale=scale,pivot_anatomical_m=[0,0,.14],translation_anatomical_m=delta.tolist(),objects=rows,fold_geometry_and_relative_helmet_wrap_shape_uniformly_preserved=True,scope='Entire existing helmet including nasal/mail and entire existing folded wrap; source topology, UVs, weights, object transforms and shaders untouched. All visible fit/clearance remains caller responsibility.')

def kit_clearance_audit(rig,helmet,wrap,head,eyes,nasal_original_ids):
    scalp=head.modifiers.get('Hide_scalp_covered_by_helmet_R26')
    assert scalp is None or (not scalp.show_viewport and not scalp.show_render),'Restore original scalp before auditing helmet fit'
    F=anatomical_head_frame(rig);Fi=F.inverted()
    def evaluated(o):
        ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
        try:return [Fi@ev.matrix_world@v.co for v in me.vertices],[list(p.vertices) for p in me.polygons]
        finally:ev.to_mesh_clear()
    headco,hp=evaluated(head);eyeco,ep=evaluated(eyes);headtree=BVHTree.FromPolygons(headco,hp);eyetree=BVHTree.FromPolygons(eyeco,ep)
    hc=[Fi@helmet.matrix_world@v.co for v in helmet.data.vertices];allfaces=[list(p.vertices) for p in helmet.data.polygons]
    actual_hc,actual_hf=evaluated(helmet);assert actual_hf==allfaces and len(actual_hc)==len(hc)
    evaluated_helmet_raw_max_error=float(np.max(np.abs(np.array(actual_hc)-np.array(hc))));assert evaluated_helmet_raw_max_error<2e-6,'Native helmet modifier changes geometry; audit actual output before region fitting'
    fulltree=BVHTree.FromPolygons(actual_hc,actual_hf)
    nasal=set(nasal_original_ids);nf=[p for p in allfaces if set(p)<=nasal];assert nf and 10<len(nasal)<6177;ntree=BVHTree.FromPolygons(hc,nf)
    wc,wp=evaluated(wrap);wtree=BVHTree.FromPolygons(wc,wp)
    source_head_used=sorted({i for p in hp for i in p});nose_targets=[i for i in source_head_used if headco[i].y<-.06 and .01<headco[i].z<.145]
    assert len(nose_targets)>20
    nearest=[float(ntree.find_nearest(headco[i])[3]) for i in nose_targets]
    return dict(full_helmet_vertices=len(hc),full_helmet_polygons=len(allfaces),native_evaluated_helmet_geometry_max_error_m=evaluated_helmet_raw_max_error,full_helmet_head_triangle_pairs=len(fulltree.overlap(headtree)),full_helmet_eyes_triangle_pairs=len(fulltree.overlap(eyetree)),nasal_original_ids=sorted(nasal),nasal_polygons=len(nf),nasal_head_triangle_pairs=len(ntree.overlap(headtree)),nasal_eyes_triangle_pairs=len(ntree.overlap(eyetree)),nose_face_region_count=len(nose_targets),nose_face_region_original_ids=nose_targets,nasal_nearest_nose_face_region_m=min(nearest),folded_wrap_head_triangle_pairs=len(wtree.overlap(headtree)),folded_wrap_eyes_triangle_pairs=len(wtree.overlap(eyetree)),coverage='Actual current static full original head with restored scalp; entire native helmet including all disconnected components, original R13 nasal region, and complete wrap. Contact counts alone do not establish natural seating or acceptable mail drape; multi-angle visual review required.')
