"""Overlay additions on the immutable approved R5 body, prop and cloth curves."""
import bpy,sys,math,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils import Vector,Matrix
assert ACTION in ('melee','arrow') and sha(DEATH)==DEATH_SHA
bpy.ops.wm.open_mainfile(filepath=str(DEATH),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height']
turn.rotation_euler.z=0
def fingerprint():
    rows=[]
    for a in bpy.data.actions:
        rows.append((a.name,[(f.data_path,f.array_index,[(tuple(p.co),tuple(p.handle_left),tuple(p.handle_right),p.interpolation) for p in f.keyframe_points]) for f in a.fcurves]))
    return hashlib.sha256(json.dumps(sorted(rows),sort_keys=True).encode()).hexdigest()
before=fingerprint()
def material(n,c):
    m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*c,1);bs.inputs['Roughness'].default_value=.55
    return m
def visibility(o,start):
    for f,v in [(0,0),(start-1,0),(start,1)]:o.scale=(v,v,v);o.keyframe_insert('scale',frame=f)
    for fc in o.animation_data.action.fcurves:
        for p in fc.keyframe_points:p.interpolation='CONSTANT'
if ACTION=='melee':
    sc.frame_set(100);bpy.context.view_layer.update()
    chest=rig.matrix_world@rig.pose.bones['spine_03'].head
    evaluated_head=bpy.data.objects['CC0_Head_Only'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    head=sum((evaluated_head.matrix_world@Vector(v) for v in evaluated_head.bound_box),Vector())/8
    center=chest.lerp(head,.55);center.z=.0015
    blood=material('Overnight melee dark blood',(.16,.008,.005));random.seed(7)
    def pool(n,center,rx,ry,start,full):
        verts=[tuple(center)]+[tuple(center+Vector((math.cos(i*math.tau/28)*rx*random.uniform(.86,1.06),math.sin(i*math.tau/28)*ry*random.uniform(.86,1.06),0))) for i in range(28)]
        mesh=bpy.data.meshes.new(n);mesh.from_pydata(verts,[],[(0,i+1,(i+1)%28+1) for i in range(28)])
        # Scale about the pool's center, not the scene origin.
        for v in mesh.vertices:v.co-=center
        o=bpy.data.objects.new(n,mesh);sc.collection.objects.link(o);o.parent=turn;o.matrix_parent_inverse=turn.matrix_world.inverted();o.location=center;o.data.materials.append(blood)
        for f,v in [(0,0),(start-1,0),(start,.05),(full,1),(162,1)]:o.scale=(v,v,v);o.keyframe_insert('scale',frame=f)
        for fc in o.animation_data.action.fcurves:
            for p in fc.keyframe_points:p.interpolation='LINEAR'
        return o
    added=[pool('Overnight melee blood pool',center,.48,.34,45,90).name]
    for i,(x,y,r) in enumerate([( .42,.18,.05),(-.36,.30,.04),(.12,-.44,.035),(-.2,-.38,.03)]):added.append(pool(f'Overnight melee drop {i}',center+Vector((x,y,.0001)),r,r,39,42).name)
    # Original action identities and complete original keyframes stay byte-equivalent.
    original_names={a.name for a in bpy.data.actions if not a.name.startswith('Overnight melee')}
else:
    wood=material('Overnight arrow wood',(.3,.17,.075));feather=material('Overnight arrow feather',(.6,.57,.5))
    bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=.0045,depth=.34)
    arrow=bpy.context.object;arrow.name='Overnight arrow shaft';arrow.data.materials.append(wood)
    for v in arrow.data.vertices:v.co.z+=.105
    verts=[];faces=[]
    for a in range(3):
        u=Vector((math.cos(a*math.tau/3),math.sin(a*math.tau/3),0));base=len(verts)
        verts.extend([tuple(Vector((0,0,z))+u*r) for z,r in [( .17,.004),( .25,.004),( .24,.021),( .18,.021)]])
        faces.append(tuple(range(base,base+4)))
    m=bpy.data.meshes.new('Overnight arrow fletching');m.from_pydata(verts,[],faces);m.materials.append(feather)
    wing=bpy.data.objects.new('Overnight arrow fletching',m);sc.collection.objects.link(wing);wing.parent=arrow
    # Oblique arrow entry avoids a long forward shaft levering against the floor.
    sc.frame_set(2);bpy.context.view_layer.update();bone=rig.pose.bones['spine_03'];torso=bpy.data.objects['Varangian_Armour_Torso']
    dg=bpy.context.evaluated_depsgraph_get();e=torso.evaluated_get(dg);inv=e.matrix_world.inverted()
    from mathutils.bvhtree import BVHTree
    from array import array
    def surfaces(f):
        sc.frame_set(f);dg=bpy.context.evaluated_depsgraph_get();result=[]
        for o in sc.objects:
            if o.type!='MESH' or o.hide_render or o==arrow or o==wing or o.name in ('Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Body','Ground') or 'blood' in o.name.lower():continue
            ev=o.evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles()
            co=[ev.matrix_world@v.co for v in me.vertices];tri=[tuple(t.vertices) for t in me.loop_triangles]
            if tri:result.append((o.name,BVHTree.FromPolygons(co,tri,all_triangles=True)))
            ev.to_mesh_clear()
        return result
    candidates=[]
    for dx in (-.08,0,.08):
        for side in (-1,1):
            for tilt in (.35,.75):
                sc.frame_set(2);bpy.context.view_layer.update();e=torso.evaluated_get(bpy.context.evaluated_depsgraph_get());inv=e.matrix_world.inverted()
                inside=rig.matrix_world@(bone.head+Vector((dx,0,.02)));axis=Vector((side,-.45,tilt)).normalized()
                hit,loc,normal,index=e.ray_cast(inv@inside,(inv.to_3x3()@axis).normalized())
                if not hit:continue
                point=e.matrix_world@loc;world=Matrix.Translation(point)@axis.to_track_quat('Z','Y').to_matrix().to_4x4()
                # Use Blender's bone-parent transform computed by a temporary parent probe.
                arrow.parent=rig;arrow.parent_type='BONE';arrow.parent_bone='spine_03';arrow.matrix_parent_inverse=Matrix.Identity(4);arrow.matrix_world=world;bpy.context.view_layer.update()
                candidates.append(arrow.matrix_basis.copy())
    assert candidates,'No torso ray-cast entry candidates'
    scores=[dict(hits=0,floor=0,min_z=100) for _ in candidates]
    for f in sorted(set(range(2,163,12))|{24,25,26,30,45,60,162}):
        banks=surfaces(f)
        for i,basis in enumerate(candidates):
            arrow.matrix_basis=basis;bpy.context.view_layer.update();mw=arrow.matrix_world
            # Exposed centerline excluding intended torso embedding.
            a=mw@Vector((0,0,.008));b=mw@Vector((0,0,.27));vec=b-a
            scores[i]['min_z']=min(scores[i]['min_z'],a.z,b.z)
            scores[i]['floor']+=int(min(a.z,b.z)<-.003)
            for n,bvh in banks:
                if bvh.ray_cast(a,vec.normalized(),vec.length)[0] is not None:scores[i]['hits']+=1
        print('ARROW_SEARCH',f,flush=True)
    winner=min(range(len(candidates)),key=lambda i:(scores[i]['floor'],scores[i]['hits'],-scores[i]['min_z']))
    arrow.matrix_basis=candidates[winner];visibility(arrow,2);added=[arrow.name,wing.name]
    record('arrow_search.json',dict(candidates=scores,winner=winner,coverage='Coarse frame centerline obstruction/floor search; full actual arrow-surface test still required',selected_basis=[list(r) for r in candidates[winner]]))
    original_names={a.name for a in bpy.data.actions if not a.name.startswith('Overnight arrow')}
# Check all original action curves, including body, release, shield and frozen cloth.
added_actions=[a for a in bpy.data.actions if a.name not in original_names]
for a in added_actions:a.name='OVERLAY '+a.name
rows=[]
for a in bpy.data.actions:
    if a.name.startswith('OVERLAY '):continue
    rows.append((a.name,[(f.data_path,f.array_index,[(tuple(p.co),tuple(p.handle_left),tuple(p.handle_right),p.interpolation) for p in f.keyframe_points]) for f in a.fcurves]))
after=hashlib.sha256(json.dumps(sorted(rows),sort_keys=True).encode()).hexdigest()
assert before==after,'Approved R5 motion curves changed'
record('preservation.json',dict(original_action_fingerprint=before,unchanged=True,added_objects=added,coverage='All original action curves/keyframes; no claim of new physics solve or new original cloth solve'))
finish(DEATH,DEATH_SHA,162,'Approved R5 force-driven/guided fall and frozen native cloth unchanged; added '+('ground blood overlay' if ACTION=='melee' else 'oblique embedded arrow visible from frame2'),dict(original_motion_preserved=True))
