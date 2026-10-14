from pathlib import Path
import sys,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bank import *
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(a.R/'art/cataphract/review/shield_collision_r71'))
from contact_geometry import crossing_pairs
grip_geometry=load('r108_grip_geometry',H.parent/'design_r70/grip_contacts.py')
CTRL=['CAT_R1_ARM_R_Proximal','CAT_R1_ARM_R_Hinge','CAT_R1_ARM_R_Twist','CAT_R1_ARM_R_End']
FINGERS=lambda r:[b.name for b in r.pose.bones if any(t in b.name.lower() for t in ['thumb','index','middle','ring','pinky','finger'])]
CAP=json.loads((H/'capture_receipt.json').read_text())
def cached(kind):
    z=CAP[kind];assert a.g.sha(z['cache'])==z['cache_sha256']
    with np.load(z['cache']) as d:return {k:d[k] for k in d.files}
def binding_state():
    return {o.name:{'parent':o.parent.name if o.parent else None,'bone':o.parent_bone,'inverse':matrix(o.matrix_parent_inverse),'hidden':o.hide_render,'viewport':o.hide_viewport,'materials':[(s.link,s.material.name if s.material else None) for s in o.material_slots],'modifiers':[(m.name,m.type,m.show_render,m.show_viewport,getattr(m,'vertex_group',None),getattr(m,'invert_vertex_group',None),getattr(getattr(m,'object',None),'name',None)) for m in o.modifiers]} for o in bpy.context.scene.objects if o.type in ['MESH','CURVE','ARMATURE']}
def bone_mount(ob,bone,mount):
    r=bpy.data.objects[a.ACTOR]
    assert not ob.constraints,'Unexpected prop constraints require inspection'
    ob.animation_data_create();ob.animation_data.action=None
    ob.parent=r;ob.parent_type='BONE';ob.parent_bone=bone
    ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Identity(4);bpy.context.view_layer.update()
    # Measure Blender's actual bone-parent frame (including its tail offset),
    # rather than guessing which way this rig's bone-local axis points.
    native=ob.matrix_world.copy();desired=r.matrix_world@r.pose.bones[bone].matrix
    ob.matrix_parent_inverse=native.inverted()@desired;ob.matrix_basis=Matrix(mount);bpy.context.view_layer.update()
    assert a.err(desired.inverted()@ob.matrix_world,mount)<2e-5,('Calibrated native mount failed',ob.name)
def set_loadout(loadout,p):
    w=bpy.data.objects[a.SWORD];p=bpy.data.objects[LANCE]
    p.hide_render=loadout!='lance';p.hide_set(False)
    for m in w.modifiers:
        if m.type=='NODES':m.show_render=m.show_viewport=loadout=='lance'
    w.hide_render=False
    bpy.context.view_layer.update()
def activate(p):
    for n,name in p['actions'].items():
        ob=bpy.data.objects[n];ob.animation_data_create();ob.animation_data.action=bpy.data.actions[name] if name else None
        if name and hasattr(ob.animation_data,'action_slot') and len(ob.animation_data.action.slots):ob.animation_data.action_slot=ob.animation_data.action.slots[0]
    w=bpy.data.objects[a.SWORD];w.parent=None;w.parent_type='OBJECT';w.parent_bone=''
    bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=p['end'];a.frame(1)
    if p['loadout']=='lance':bone_mount(w,'pelvis',p['mounts'][a.SWORD])
    bone_mount(bpy.data.objects[LANCE],'hand_r',p['mounts'][LANCE])
    set_loadout(p['loadout'],p);a.frame(1)
def skin_mesh(ob):
    e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
    try:
        v=np.array([list(e.matrix_world@x.co) for x in m.vertices]);m.calc_loop_triangles();t=np.array([list(x.vertices) for x in m.loop_triangles],np.int32)
        return v,t
    finally:e.to_mesh_clear()
def intersections(v,t,q,u):
    pairs=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True))
    return crossing_pairs(v,t,q,u,pairs)
def cuff_scope(style):
    if style=='scale':
        delta=receipt('design_r101','real_wrist_mesh_delta.json')
        parts=delta.get('parts') or delta.get('layers')
        # Resolve the actual recorded raw coordinates rather than a posed crop.
        if parts is None:
            parts={n:v for n,v in delta.items() if isinstance(v,dict) and n in bpy.data.objects}
        assert parts,'Nonempty original fitted scale cuff scope required'
    else:parts=receipt('design_r103','mesh_delta_final.json')['parts']
    answer={}
    for n,row in parts.items():
        ids=set(row.get('changed_vertex_ids',row.get('selected_vertex_ids',[])))
        if not ids:continue
        ob=bpy.data.objects[n];faces={p.index for p in ob.data.polygons if any(i in ids for i in p.vertices)};assert faces
        answer[n]=faces
    assert answer
    return answer
def cuff_contacts(scope):
    hand=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];rig=bpy.data.objects[a.ACTOR]
    group={'hand_r'}|{b.name for b in rig.pose.bones['hand_r'].children_recursive};names={g.index:g.name for g in hand.vertex_groups}
    kept={v.index for v in hand.data.vertices if sum(w.weight for w in v.groups if names[w.group] in group)>.65}
    original_hand_faces={p.index for p in hand.data.polygons if all(i in kept for i in p.vertices)};assert len(original_hand_faces)>100
    att=hand.data.attributes.new('R108_HAND_FACE','INT','FACE');att.data.foreach_set('value',np.arange(len(hand.data.polygons),dtype=np.int32));hand.data.update();bpy.context.view_layer.update()
    e=hand.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
    try:
        q=np.array([list(e.matrix_world@x.co) for x in me.vertices]);ids=np.empty(len(me.polygons),np.int32);me.attributes['R108_HAND_FACE'].data.foreach_get('value',ids);me.calc_loop_triangles()
        u=np.array([list(p.vertices) for p in me.loop_triangles],np.int32)
        exposed=np.array([list(p.vertices) for p in me.loop_triangles if int(ids[p.polygon_index]) in original_hand_faces],np.int32);assert len(exposed)>100
    finally:e.to_mesh_clear();hand.data.attributes.remove(att);hand.data.update();bpy.context.view_layer.update()
    rows={}
    for n,ids in scope.items():
        ob=bpy.data.objects[n];raw=ob.data;att=raw.attributes.new('R108_SCOPE_FACE','INT','FACE');att.data.foreach_set('value',np.arange(len(raw.polygons),dtype=np.int32));raw.update();bpy.context.view_layer.update()
        e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
        try:
            v=np.array([list(e.matrix_world@x.co) for x in m.vertices]);face=np.empty(len(m.polygons),np.int32);m.attributes['R108_SCOPE_FACE'].data.foreach_get('value',face);m.calc_loop_triangles()
            t=np.array([list(x.vertices) for x in m.loop_triangles if int(face[x.polygon_index]) in ids],np.int32);assert len(t)>20
            rows[n]={'triangles':len(t),'full_hand_triangles':len(u),'original_right_hand_triangles':len(exposed),'crossings':intersections(v,t,q,u),'exposed_hand_crossings':intersections(v,t,q,exposed)}
        finally:e.to_mesh_clear();raw.attributes.remove(att);raw.update()
    bpy.context.view_layer.update();return rows

def weapon_contacts(loadout):
    weapon=bpy.data.objects[LANCE if loadout=='lance' else a.SWORD]
    v,t=skin_mesh(weapon);lo=v.min(0);hi=v.max(0);tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
    blockers={};grip={};tested={}
    for ob in bpy.context.scene.objects:
        if ob.type not in ['MESH','CURVE'] or ob.hide_render or ob==weapon:continue
        e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        bound=np.array([list(e.matrix_world@Vector(c)) for c in e.bound_box])
        if np.any(bound.max(0)<lo) or np.any(bound.min(0)>hi):continue
        q,u=skin_mesh(ob)
        if not len(u):continue
        tested[ob.name]=len(u)
        pairs=tree.overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True))
        count=crossing_pairs(v,t,q,u,pairs)
        if count:
            if ob.name=='Cataphract_Varangian_Gloved_Hands_R2':
                p=grip_geometry.points(v,t,q,u,pairs)
                assert len(p),'Crossing classification must contain actual contact points'
                inv=np.array(weapon.matrix_world.inverted());local=p@inv[:3,:3].T+inv[:3,3]
                if loadout=='lance':
                    valid=bool(((abs(local[:,2]-1.3333333333333333)<.080)&(np.linalg.norm(local[:,:2],axis=1)<.050)).all())
                else:
                    center=np.array(receipt('design_r2','manifest.json')['sabre_grip_local'])
                    valid=bool((np.linalg.norm(local-center,axis=1)<.065).all())
                if valid:grip[ob.name]=count
                else:blockers[ob.name]={'crossings':count,'weapon_local_bounds':[local.min(0).tolist(),local.max(0).tolist()]}
            else:blockers[ob.name]=count
    return {'tested_actual_mesh_triangles':tested,'unintended_crossings':blockers,'intentional_original_palm_grip_crossings':grip,'weapon_floor_m':float(lo[2])}
