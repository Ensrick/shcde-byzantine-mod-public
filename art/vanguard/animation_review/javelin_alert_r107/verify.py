"""Reopen baseline/candidate; exact pose preservation and actual shaft grip checks."""
import bpy,json,hashlib,sys,gc,math,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
m=json.loads((HERE/'manifest.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def curves(action):
    result={}
    for c in ac.channelbag(action).fcurves:
        vals=[]
        for attr in ('co','handle_left','handle_right'):
            arr=np.empty(len(c.keyframe_points)*2,dtype=np.float32);c.keyframe_points.foreach_get(attr,arr);vals.append(arr.tobytes())
        result[c.data_path,c.array_index]=(c.extrapolation,vals,[(p.interpolation,p.easing,p.handle_left_type,p.handle_right_type) for p in c.keyframe_points])
    return result
def geom(o):
    d={'v':[list(v.co) for v in o.data.vertices],'f':[list(p.vertices) for p in o.data.polygons],'m':[p.material_index for p in o.data.polygons],'slots':[x.name for x in o.data.materials],'uv':[[list(d.uv) for d in layer.data] for layer in o.data.uv_layers],'weights':[[(g.group,round(g.weight,7)) for g in v.groups] for v in o.data.vertices]}
    return hashlib.sha256(json.dumps(d,separators=(',',':')).encode()).hexdigest()
assert sha(m['baseline_scene'])==m['baseline_sha256'];bpy.ops.wm.open_mainfile(filepath=m['baseline_scene']);rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[m['baseline_action']]);source_curves=curves(rig.animation_data.action);poses={}
for i in range(313):
    f=1+i*.5;bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();poses[f]={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
reference=json.loads((AR/'sprint_guard_r92/manifest.json').read_text());assert all(geom(bpy.data.objects[n])==s for n,s in reference['geometry'].items())
source_mounts={n:{'bone':o.parent_bone,'relative':(rig.matrix_world@rig.pose.bones[o.parent_bone].matrix).inverted()@o.matrix_world} for n in m['mounts'] for o in [bpy.data.objects[n]]}
bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();assert sha(m['hold_source_scene'])==m['hold_source_sha256'];bpy.ops.wm.open_mainfile(filepath=m['hold_source_scene']);holdrig=bpy.data.objects[m['rig']];ac.play(holdrig,bpy.data.actions[m['hold_source_action']]);bpy.context.scene.frame_set(m['hold_source_frame']);bpy.context.view_layer.update();chain={n:holdrig.pose.bones[n].matrix_basis.copy() for n in m['allowed_local_pose_bones']}
source_mounts['Vanguard_Javelin_Throw']['relative']=(holdrig.matrix_world@holdrig.pose.bones['hand_r'].matrix).inverted()@bpy.data.objects['Vanguard_Javelin_Throw'].matrix_world
bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();assert sha(m['scene'])==m['sha256'];bpy.ops.wm.open_mainfile(filepath=m['scene']);rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[m['action']]);scene=bpy.context.scene;candidate_curves=curves(rig.animation_data.action);assert all(candidate_curves.get(k)==v for k,v in source_curves.items() if k[0] not in m['allowed_changed_paths'])
assert all(geom(bpy.data.objects[n])==s for n,s in reference['geometry'].items())
def tree(o,exclude_hands=False):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();mesh.calc_loop_triangles();vv=[ev.matrix_world@v.co for v in mesh.vertices];ids=set()
    if exclude_hands:
        groups={g.index for g in o.vertex_groups if g.name.startswith(('hand_','index_','middle_','ring_','pinky_','thumb_'))};ids={v.index for v in mesh.vertices if sum(g.weight for g in v.groups if g.group in groups)>.7}
    tt=[list(t.vertices) for t in mesh.loop_triangles if not any(v in ids for v in t.vertices)];ev.to_mesh_clear();assert tt;return BVHTree.FromPolygons(vv,tt,all_triangles=True)
targets=['Male_Peasant_Feet','Male_Peasant_Legs','Male_Peasant_Arms','Vanguard_War_Helmet','Vanguard_Fantasy_Scale_Torso_Skirt_R17','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R','Vanguard_Leather_Scale_Arms_R24_L','Vanguard_Leather_Scale_Arms_R24_R','Vanguard_Belt_Scabbard','Vanguard_Sword_Sheathed'];targets=[n for n in targets if not bpy.data.objects[n].hide_render]
exceptions={'Male_Peasant_Arms','Byzantine_Padded_Sleeve_L','Vanguard_Leather_Scale_Arms_R24_L'};spares=list(m['palm_fit']['changes']);rows=[];maxpose=maxrot=maxmount=maxshaft=0.;minfloor=1e9;maxpalm=0.
for i in range(313):
    f=1+i*.5;scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();ps=rig.pose.bones
    for n,want in poses[f].items():
        want=chain.get(n,want);maxpose=max(maxpose,max(abs(a-b) for ra,rb in zip(ps[n].matrix_basis,want) for a,b in zip(ra,rb)))
    body={n:tree(bpy.data.objects[n],n=='Male_Peasant_Arms') for n in targets};props={};hits={}
    hand=rig.matrix_world@ps['hand_l'].matrix;inv=hand.inverted();palm=Vector(m['palm_fit']['diagnostic_palm_proxy'])
    for n,e in m['mounts'].items():
        o=bpy.data.objects[n];assert o.parent_bone==source_mounts[n]['bone']==e['bone'];actual=(rig.matrix_world@ps[e['bone']].matrix).inverted()@o.matrix_world;want=Matrix(e['relative']);maxmount=max(maxmount,max(abs(a-b) for ra,rb in zip(actual,want) for a,b in zip(ra,rb)));baseline=source_mounts[n]['relative']
        maxrot=max(maxrot,max(abs(actual[r][c]-baseline[r][c]) for r in range(3) for c in range(3)))
        if n not in spares:maxmount=max(maxmount,max(abs(a-b) for ra,rb in zip(actual,baseline) for a,b in zip(ra,rb)))
        else:
            ids={v for p in o.data.polygons if p.material_index==2 for v in p.vertices};assert len(ids)==80 and o.data.materials[2].name=='Vanguard_Shield_Leather'
            coords=[o.data.vertices[v].co for v in ids];center=sum(coords,Vector())/len(coords);point=Vector((center.x,center.y,0));declared=m['palm_fit']['changes'][n];assert (point-Vector(declared['mesh_axis_point'])).length<1e-6
            line=actual@point;axis=actual.to_3x3().col[2].normalized();target=Vector(declared['target_in_original_hand']);maxshaft=max(maxshaft,((line-target)-axis*(line-target).dot(axis)).length);maxpalm=max(maxpalm,((line-palm)-axis*(line-palm).dot(axis)).length)
        props[n]=tree(o);minfloor=min(minfloor,min((o.matrix_world@v.co).z for v in o.data.vertices))
    for n,pt in props.items():
        for b,bt in body.items():
            if n=='Vanguard_Kite_Shield' and b in exceptions:continue
            overlap=pt.overlap(bt)
            if overlap:hits[n+'/'+b]=len(overlap)
    ns=list(props)
    for j,n in enumerate(ns):
        for other in ns[j+1:]:
            overlap=props[n].overlap(props[other])
            if overlap:hits[n+'/'+other]=len(overlap)
    rows.append({'frame':f,'hits':hits})
    if i%78==0:print('## R107 saved checks',f,'hit frames',sum(bool(r['hits']) for r in rows),flush=True)
result={'sha256':m['sha256'],'samples':313,'protected_mesh_count':len(reference['geometry']),'protected_source_action_curves_exact':True,'approved_source_ready_chain_bones':list(chain),'maximum_source_protected_body_and_ready_chain_error':maxpose,'maximum_mount_rotation_scale_error':maxrot,'maximum_protected_or_declared_mount_error':maxmount,'maximum_actual_shaft_to_target_error_m':maxshaft,'maximum_actual_shaft_to_diagnostic_palm_proxy_m':maxpalm,'minimum_equipment_floor_m':minfloor,'rows':rows,'scope':'Exact R105 protected body/action/fingers; five right carry-chain bases and actual held weapon frame from reopened R85 source frame17, original 79 mesh/UV/weights/material slots; original left assembly and declared source right weapon mount preserved. Actual grip-section axes, not object-origin lines. Sampled surface intersections exclude grasping hand/finger triangles and intentional shield-arm attachment; not containment, continuous collision, perfect grasp or universal anatomy. Author review and native export remain pending.'}
(HERE/'saved_checks.json').write_text(json.dumps(result,indent=2)+'\n');assert maxpose<2e-5 and maxrot<2e-5 and maxmount<2e-5 and maxshaft<1e-5 and maxpalm<.0171 and minfloor>.02
assert not any(r['hits'] for r in rows),[r for r in rows if r['hits']][:3]
print('## R107 saved candidate checks passed',flush=True)
