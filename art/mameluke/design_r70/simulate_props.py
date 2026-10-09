"""Own native Bullet shield/saber release against actual Mameluke geometry."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;B=json.loads((H/'body_receipt.json').read_text());O=Path(B['scene']).parent
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(R/'art/tools'),str(H.parent/'design_r67')]
import gear_kit as gk,bulk_surface
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(B['scene'])==B['sha256'];bpy.ops.wm.open_mainfile(filepath=B['scene']);s=bpy.context.scene
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
shield=bpy.data.objects['Mameluke_Seljuk_Eagle_Shield_R28'];handle=bpy.data.objects['Mameluke_Original_Round_VikingShieldHandle_R16'];sabre=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10']
def frame(f):s.frame_set(f);bpy.context.view_layer.update()
frame(1)
board,faces=bulk_surface.surface(shield);hv,ht=bulk_surface.surface(handle);blade,bt=bulk_surface.surface(sabre)
centers={'shield':board[np.unique(faces)].mean(0),'sabre':blade[np.unique(bt)].mean(0)}
initial={'shield':shield.matrix_world.copy(),'handle':handle.matrix_world.copy(),'sabre':sabre.matrix_world.copy()}
pose0=np.array([rig.matrix_world@b.matrix for b in rig.pose.bones])
capture_mods=[(m,m.show_viewport) for o in s.objects if o.type=='MESH' for m in o.modifiers]
for m,enabled in capture_mods:m.show_viewport=False
bpy.context.view_layer.update();assert np.max(np.abs(pose0-np.array([rig.matrix_world@b.matrix for b in rig.pose.bones])))<2e-6
tracks={n:[] for n in initial};bones=[]
for f in range(1,194):
    frame(f)
    for key in tracks:tracks[key].append({'shield':shield,'handle':handle,'sabre':sabre}[key].matrix_world.copy())
    bones.append({b.name:(rig.matrix_world@b.matrix).copy() for b in rig.pose.bones})
for m,enabled in capture_mods:m.show_viewport=enabled
frame(1)
for o in list(s.objects):
    if o.rigid_body:
        bpy.context.view_layer.objects.active=o;bpy.ops.rigidbody.object_remove()
if s.rigidbody_world:bpy.ops.rigidbody.world_remove()
def mesh(name,q,t):
    me=bpy.data.meshes.new(name);me.from_pydata(np.asarray(q).tolist(),[],np.asarray(t).tolist());me.update()
    o=bpy.data.objects.new(name,me);s.collection.objects.link(o);o.hide_render=True;bpy.context.view_layer.update();return o
def rigid(o,kind,shape):
    bpy.ops.object.select_all(action='DESELECT');o.hide_set(False);o.select_set(True);bpy.context.view_layer.objects.active=o
    bpy.ops.rigidbody.object_add(type=kind);s.rigidbody_world.enabled=False;b=o.rigid_body
    b.collision_shape=shape;b.use_margin=True;b.collision_margin=.002;b.friction=.65;b.restitution=.005;return b
proxy=mesh('MAM_R70_Shield_Physics',board-centers['shield'],faces);proxy.matrix_world=Matrix.Translation(Vector(centers['shield']));proxy.rotation_mode='QUATERNION'
body=rigid(proxy,'ACTIVE','CONVEX_HULL');body.mass=4.0;body.linear_damping=.45;body.angular_damping=.5
# Keep the original hollow handle's openings: small compound cells rather than
# a single filled handle hull. Actual render geometry is separately checked.
body.collision_shape='COMPOUND';leaf=mesh('MAM_R70_Shield_Board_Hull',board-centers['shield'],faces)
leaf.parent=proxy;leaf.matrix_parent_inverse=Matrix.Identity(4);leaf.matrix_basis=Matrix.Identity(4);rigid(leaf,'ACTIVE','CONVEX_HULL')
groups={}
for tri in np.array(ht):
    q=hv[tri];key=tuple(np.floor(q.mean(0)/.035).astype(int));groups.setdefault(key,[]).extend(q.tolist())
for j,q in enumerate(groups.values()):
    q=np.unique(q,axis=0)
    if len(q)<4 or np.linalg.matrix_rank(q-q.mean(0),tol=1e-7)<3:q=np.concatenate([q+np.array([0,0,.001]),q-np.array([0,0,.001])])
    child=mesh('MAM_R70_Handle_Cell_'+str(j),q-centers['shield'],[]);child.parent=proxy;child.matrix_parent_inverse=Matrix.Identity(4);child.matrix_basis=Matrix.Identity(4);rigid(child,'ACTIVE','CONVEX_HULL')
weapon=mesh('MAM_R70_Sabre_Physics',blade-centers['sabre'],bt);weapon.matrix_world=Matrix.Translation(Vector(centers['sabre']));weapon.rotation_mode='QUATERNION'
wb=rigid(weapon,'ACTIVE','CONVEX_HULL');wb.mass=1.3;wb.linear_damping=.35;wb.angular_damping=.45
for key,ob in [('shield',proxy),('sabre',weapon)]:
    start=initial[key];center=Matrix.Translation(Vector(centers[key]))
    previous=None
    for f in range(1,15):
        ob.matrix_world=tracks[key][f-1]@start.inverted()@center
        if previous is not None and ob.rotation_quaternion.dot(previous)<0:ob.rotation_quaternion.negate()
        previous=ob.rotation_quaternion.copy()
        for prop in ['location','rotation_quaternion','scale']:ob.keyframe_insert(prop,frame=f)
    for f,value in [(1,True),(14,True),(15,False)]:ob.rigid_body.kinematic=value;ob.rigid_body.keyframe_insert('kinematic',frame=f)
    for fc in ob.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='CONSTANT' if 'kinematic' in fc.data_path else 'LINEAR'
ground=mesh('MAM_R70_Props_Floor',[[-12,-12,0],[12,-12,0],[12,12,0],[-12,12,0]],[[0,1,2,3]]);rigid(ground,'PASSIVE','MESH')
colliders=[]
for n in ['Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Mameluke_R70_Falling_Saddle_Underlap']:
    o=bpy.data.objects[n];rb=rigid(o,'PASSIVE','MESH');rb.kinematic=True;rb.mesh_source='FINAL';rb.use_deform=True;colliders.append(n)
# Recipient's larger helmet wrap and hip kit were absent from the donor kit.
# Use their actual visible native envelopes rather than borrowing Cataphract
# dimensions. This is simulation-only; the visible artwork remains unchanged.
for n in ['Mameluke_Lower_Helmet_R14','Mameluke_Folded_Helmet_Rim_Wrap_R24','CC0_Head_Only',
          'Mameluke_R38_BR_Riding_Quiver','Mameluke_R38_Curved_Leather_Bow_Case','Mameluke_R38_Matching_Sabre_Scabbard','Mameluke_R38_BR_Cavalry_Bow']:
    o=bpy.data.objects[n];rb=rigid(o,'PASSIVE','CONVEX_HULL');rb.kinematic=True;rb.mesh_source='FINAL';rb.use_deform=True;rb.collision_margin=.006;colliders.append(n)
# Recover weights through original MASKs with a temporary point identity
# attribute. This is simulation-only and is never saved into a native scene.
closed=[]
for n in ['Mameluke_Dark_Metal_Lamellar_R8','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Varangian_Gloved_Hands_R2','Mameluke_Fitted_Tapered_Sash_R4']:
    o=bpy.data.objects[n];attr=o.data.attributes.new('MAM_R70_Base_Vertex','INT','POINT');attr.data.foreach_set('value',np.arange(len(o.data.vertices),dtype=np.int32))
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh(preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get())
    me.calc_loop_triangles();q=np.array([ev.matrix_world@v.co for v in me.vertices]);ids=np.empty(len(me.vertices),dtype=np.int32)
    me.attributes['MAM_R70_Base_Vertex'].data.foreach_get('value',ids)
    used=np.unique(np.array([tuple(t.vertices) for t in me.loop_triangles]));me_groups={}
    for i in used:
        valid=[(o.vertex_groups[g.group].name,g.weight) for g in o.data.vertices[int(ids[i])].groups if o.vertex_groups[g.group].name in bones[0]]
        if valid:me_groups.setdefault(max(valid,key=lambda t:t[1])[0],[]).append(int(i))
    ev.to_mesh_clear();o.data.attributes.remove(attr)
    assert me_groups,(n,'empty visible collision selection')
    for bone,indices in me_groups.items():
        if len(indices)<4:continue
        m=bones[0][bone];inv=np.array(m.inverted());local=(np.column_stack([q[indices],np.ones(len(indices))])@inv.T)[:,:3]
        vectors=local-local.mean(0);local+=vectors/np.maximum(np.linalg.norm(vectors,axis=1)[:,None],1e-8)*.015
        o=mesh('MAM_R70_Closed_'+bone+'_'+n,local,[]);o.matrix_world=m;o.rotation_mode='QUATERNION';rigid(o,'PASSIVE','CONVEX_HULL').kinematic=True
        if '_Gloved_Hands_' in n:
            # These convex envelopes fill the curled grip, unlike the visible
            # mitten. Prevent artificial depenetration impulse during release;
            # restore hand contact once the props have left their grasp. Actual
            # board/blade/hand geometry is independently checked, not hidden.
            rb=o.rigid_body
            for when,active in [(1,False),(19,False),(20,True)]:
                rb.collision_collections[0]=active;rb.collision_collections[1]=not active
                for index in [0,1]:rb.keyframe_insert('collision_collections',index=index,frame=when)
        previous=None
        for f in range(1,194):
            o.matrix_world=bones[f-1][bone]
            if previous is not None and o.rotation_quaternion.dot(previous)<0:o.rotation_quaternion.negate()
            previous=o.rotation_quaternion.copy()
            for prop in ['location','rotation_quaternion','scale']:o.keyframe_insert(prop,frame=f)
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points:k.interpolation='CONSTANT' if 'collision_collections' in fc.data_path else 'LINEAR'
        closed.append({'name':o.name,'bone':bone,'vertices':len(indices),'envelope_m':.015})
print('## own closed-body colliders',len(closed),'shield grip cells',len(groups),flush=True)
required=set(colliders)|{o.name for o in s.objects if o.name.startswith('MAM_R70_')}
hidden_for_physics=[]
for o in s.objects:
    if o.type=='MESH' and o.name not in required:
        o.hide_viewport=True;hidden_for_physics.append(o.name)
world=s.rigidbody_world;world.substeps_per_frame=40;world.solver_iterations=100;world.point_cache.frame_start=1;world.point_cache.frame_end=233
s.frame_end=233;world.enabled=True;frame(1)
raw={'shield':[],'sabre':[]}
for f in range(1,234):
    frame(f)
    for key,ob in [('shield',proxy),('sabre',weapon)]:raw[key].append(np.array(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world))
    if f%24==1:print('## own Bullet shield/sabre release',f,flush=True)
np.savez_compressed(O/'props_native_raw_complete_kit.npz',**raw,shield_center=centers['shield'],sabre_center=centers['sabre'])
(H/'props_recipe.json').write_text(json.dumps({'source_body_sha256':B['sha256'],'raw':str(O/'props_native_raw_complete_kit.npz'),'raw_sha256':sha(O/'props_native_raw_complete_kit.npz'),
    'release':15,'kinematic_frames':[1,14],'solver':'Blender 4.4 native Bullet; gravity only, no wind/noise','substeps':40,'iterations':100,'raw_frames':233,
    'shield_mass_kg':4.0,'sabre_mass_kg':1.3,'centered_actual_geometry':True,'hollow_handle_compound_cells':len(groups),
    'closed_visible_body_colliders':closed,'mesh_colliders':colliders,'hand_envelope_collision_enabled_from':20,'status':'PROTOTYPE; actual surface/floor and complete saved motion review required','installed':False},indent=2),encoding='utf-8')
print('## own native release data saved',flush=True)
