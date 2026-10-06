"""Isolated static mounted posture and equipment candidate; no runtime changes."""
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Matrix,Quaternion,Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE));sys.path.insert(1,str(HERE.parent/'cosmetics_r12'))
import fit
import appearance
import gear
settings=json.loads((HERE/'fit_settings.json').read_text())

source,out=[Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:][:2]]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)=='e1390a7c5b146c3efea04e566cd29f21e72379ea84b3d9ab7ad1971b3401e796'
out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport=False;obj.hide_set(False)
fit.update()
bank=json.loads(scene['r12_bank']);rig=bpy.data.objects['Templar']
body=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
receipt=dict(state='PROPOSED',source_sha256=sha(source),scope='Static mounted fit, not a gait or simulation')

# Save source grip/sole axes before fitting; finger bases and bone lengths stay fixed.
source_body,_=fit.evaluated(body)
old_bones={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
source_rest={b.name:b.bone.matrix_local.copy() for b in rig.pose.bones}
spine=rig.pose.bones['mixamorig:Spine']
axis=(fit.position(rig,spine,True)-fit.position(rig,spine)).normalized()
fit.set_rotation(rig,spine,axis.rotation_difference(Vector(settings['spine_heading_world']).normalized())@fit.world(rig,spine).to_quaternion())
receipt['limbs']={}
for side,values in settings['arms'].items():
    target=values['wrist_world_m'];guide=values['elbow_guide_world_m']
    receipt['limbs'][side+' arm']=fit.limb(rig,side,'arm',target,guide)

# Keep ankles at the existing stirrups, but relax the over-wide knee guides.
for side,sign in [('Left',1),('Right',-1)]:
    foot=rig.pose.bones['mixamorig:'+side+'Foot']
    q=fit.world(rig,foot).to_quaternion()
    ankle=settings['ankle_world_m'];knee=settings['knee_guide_world_m']
    receipt['limbs'][side+' leg']=fit.limb(rig,side,'leg',(sign*ankle[0],*ankle[1:]),
        (sign*knee[0],*knee[1:]),foot_q=q)

changed=[n for n,b in rig.pose.bones.items() if max(abs(a-c) for ra,rb in zip(old_bones[n],b.matrix_basis) for a,c in zip(ra,rb))>1e-6]
assert all('Hand' not in n or n.endswith('Hand') for n in changed)
assert all(b.bone.matrix_local==source_rest[b.name] and max(abs(s-1) for s in b.scale)<1e-6 for b in rig.pose.bones)
receipt['changed_pose_bones']=changed

# Larger round stud copies preserve their actual anchors and rig weights.
old_stud=bpy.data.objects[bank['ornaments'][0]]
stud=gear.copy_object(old_stud,'R14 | 40 mm round bridle junction fittings')
parts=gear.components(stud.data)
for ids in parts:
    center=sum((stud.data.vertices[i].co for i in ids),Vector())/len(ids)
    for i in ids:
        co=stud.data.vertices[i].co
        co.y=center.y+(co.y-center.y)*(settings['round_fitting_diameter_mm']/14)
        co.z=center.z+(co.z-center.z)*(settings['round_fitting_diameter_mm']/14)
bank['ornaments']=[stud.name]
receipt['round_fittings']=dict(diameter_m=.040,source_diameter_m=.014,studs=4,
                               projected_diameter_native_pixels=.040*57.37)

# Fit the actual cloth-only skirt vertices over thighs without moving the legs' skin.
new_body=gear.copy_object(body,'R14 | rider body with seated skirt fit')
_,_,body_ids=fit.body_regions(new_body)
for name,ids in body_ids.items():
    new_body.vertex_groups.new(name='R14 REGION '+name).add(sorted(ids),1,'REPLACE')
import bmesh
bm=bmesh.new();bm.from_mesh(new_body.data);bm.verts.ensure_lookup_table()
selected=body_ids['outer_skirt']|body_ids['mail_skirt']
edges={e for face in bm.faces if all(v.index in selected for v in face.verts) for e in face.edges}
bmesh.ops.subdivide_edges(bm,edges=list(edges),cuts=3,use_grid_fill=True)
bm.to_mesh(new_body.data);bm.free();new_body.data.update();fit.update()
points,triangles=fit.evaluated(new_body)
image=next(n.image for n in new_body.data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE' and n.image
           and 'cloth UV mask candidate' in n.image.name)
pixels=np.array(image.pixels[:]).reshape(image.size[1],image.size[0],4)
coverage={i:[] for i in range(len(new_body.data.vertices))}
for loop in new_body.data.loops:
    uv=new_body.data.uv_layers[0].data[loop.index].uv
    coverage[loop.vertex_index].append(float(pixels[min(image.size[1]-1,int((uv.y%1)*image.size[1])),
                                                   min(image.size[0]-1,int((uv.x%1)*image.size[0])),0]))
_,_,body_ids=fit.body_regions(new_body)
cloth_ids=body_ids['outer_skirt']|body_ids['mail_skirt']
assert cloth_ids
model_error=max((fit.skin_matrix(new_body,rig,v)@v.co-points[v.index]).length for v in new_body.data.vertices)
assert model_error<1e-5,model_error
targets=[p.copy() for p in points]
rest_points=[new_body.matrix_world@v.co for v in new_body.data.vertices]
rest_hip=rig.matrix_world@rig.data.bones['mixamorig:Hips'].head_local
fit.seated_skirt(targets,body_ids['mail_skirt'],0,rest_points,rest_hip)
fit.seated_skirt(targets,body_ids['outer_skirt'],.025,rest_points,rest_hip)
skirt_moves=[]
for i in sorted(cloth_ids):
    delta=(targets[i]-points[i]).length
    if delta>1e-6:
        new_body.data.vertices[i].co=fit.skin_matrix(new_body,rig,new_body.data.vertices[i]).inverted()@targets[i]
        skirt_moves.append((i,delta))
new_body.data.update();fit.update()
fitted_points,_=fit.evaluated(new_body)
residual=max((a-b).length for a,b in zip(fitted_points,targets))
assert residual<1e-5,residual
receipt['skirt']=dict(selected_vertices=len(cloth_ids),moved_vertices=len(skirt_moves),
                       maximum_world_move_m=max((d for i,d in skirt_moves),default=0),
                       inverse_LBS_source_error_m=model_error,target_residual_m=residual,changed_vertex_ids=[i for i,d in skirt_moves])

# The inherited UV cloth mask overlaps glove islands; preserve leather in every look.
guard=new_body.data.color_attributes.new(name='R14 gloves are not cloth',type='FLOAT_COLOR',domain='CORNER')
hands=body_ids['Right_hand']|body_ids['Left_hand']
for loop in new_body.data.loops:
    value=0 if loop.vertex_index in hands else 1
    guard.data[loop.index].color=(value,value,value,1)
guarded_materials={}
for key,slots in bank['patterns'].items():
    old_name=slots[body.name]['0']
    if old_name not in guarded_materials:
        material=bpy.data.materials[old_name].copy();material.name='R14 guarded gloves | '+key
        material.use_fake_user=True
        nodes,links=material.node_tree.nodes,material.node_tree.links
        cloth=next(n for n in nodes if n.type=='TEX_IMAGE' and n.image and 'cloth UV mask candidate' in n.image.name)
        destinations=[l.to_socket for l in list(cloth.outputs['Color'].links)]
        assert destinations
        attribute=nodes.new('ShaderNodeAttribute');attribute.attribute_name=guard.name
        multiply=nodes.new('ShaderNodeMath');multiply.operation='MULTIPLY';multiply.name='R14 exclude actual glove regions'
        links.new(cloth.outputs['Color'],multiply.inputs[0]);links.new(attribute.outputs['Fac'],multiply.inputs[1])
        for socket in destinations:
            links.new(multiply.outputs[0],socket)
        guarded_materials[old_name]=material.name
    slots[body.name]['0']=guarded_materials[old_name]
receipt['glove_mask_guard']=dict(vertices=len(hands),materials=len(guarded_materials),attribute=guard.name,
                                source_uvs_preserved=True,source_materials_unchanged=True)

# This is a local frozen garment fit, not a live cloth bake or global inflation.
garments={}
body_points,body_faces,body_ids=fit.body_regions(new_body)
for source_name,role in [(bank['copies']['Hospitaller R11 | shoulder mantle'],'shoulder mantle'),
                         (bank['copies']['Hospitaller R11 | back cape'],'back cape')]:
    old=bpy.data.objects[source_name]
    new,points=fit.freeze_copy(old,'R14 | fitted '+role)
    bm=bmesh.new();bm.from_mesh(new.data)
    bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='FIXED',ngon_method='EAR_CLIP')
    bm.to_mesh(new.data);bm.free();new.data.update();fit.update()
    moved=set()
    originals=[p.copy() for p in points]
    if role=='shoulder mantle':
        for p in points:
            side=max(0,min(1,(abs(p.x)-.16)/.14))
            low=max(0,min(1,(1.93-p.z)/.25))
            p.z+=.12*side*low
        for side in ('Right','Left'):
            for part in ('Arm','ForeArm'):
                b=rig.pose.bones['mixamorig:'+side+part]
                fit.soft_envelope(points,fit.position(rig,b),fit.position(rig,b,True),.19,.06)
    else:
        # Move the front edge of the back panel behind the sleeves and seated skirt.
        # A monotone depth mapping keeps the original shell layers separated.
        for p in points:
            minimum=.14 if p.z>=1.65 else .36 if p.z<=1.40 else .36-(p.z-1.40)*(.22/.25)
            if p.y<(minimum+.04)/.80:
                p.y=minimum+.20*(p.y+.20)
    _,garment_faces=fit.evaluated(new)
    corrections=[]
    for side in ('Right','Left'):
        direction=Vector(((-1 if side=='Right' else 1),0,0)) if role=='shoulder mantle' else Vector((0,1,0))
        corrections.append(fit.clear_surface(points,garment_faces,body_points,body_faces[side+'_arm'],direction))
    if role=='back cape':
        for region in ('outer_skirt','mail_skirt'):
            corrections.append(fit.clear_surface(points,garment_faces,body_points,body_faces[region],Vector((0,1,0)),iterations=30))
    for side in ('Right','Left'):
        direction=Vector(((-1 if side=='Right' else 1),0,0)) if role=='shoulder mantle' else Vector((0,1,0))
        corrections.append(fit.clear_surface(points,garment_faces,body_points,body_faces[side+'_arm'],direction,iterations=40))
    inverse=new.matrix_world.inverted()
    for i,p in enumerate(points):
        if (p-originals[i]).length>1e-6:
            new.data.vertices[i].co=inverse@p;moved.add(i)
    new.data.update();fit.update()
    garments[source_name]=new.name
    receipt[role]=dict(moved_vertices=len(moved),evaluated_vertices=len(points),
                       maximum_move_m=max(((p-q).length for p,q in zip(points,originals)),default=0),
                       scope='Local frozen arm-envelope drape; no new cloth simulation or motion claim',surface_corrections=corrections)

# Replace the heater board with a larger, lower, rigid forearm-supported plate.
old_shield=bpy.data.objects[bank['shields']['heater']]
shield=gear.copy_object(old_shield,'R14 | enlarged forearm-supported heater')
board_ids=set(max(gear.components(shield.data),key=len))
assert len(board_ids)==60
original_board=[v.co.copy() for v in shield.data.vertices]
for i in board_ids:
    co=shield.data.vertices[i].co
    co.x*=settings['heater']['scale_from_source']
    co.z=.25+(co.z-.25)*settings['heater']['scale_from_source']
left_fore=rig.pose.bones['mixamorig:LeftForeArm']
arm_axis=(fit.position(rig,left_fore,True)-fit.position(rig,left_fore)).normalized()
width=(-Vector((arm_axis.x,arm_axis.y,0))).normalized()
up=Vector((0,0,1));normal=width.cross(up).normalized()
mid=fit.position(rig,left_fore).lerp(fit.position(rig,left_fore,True),.5)
center=mid+normal*settings['heater']['normal_distance_from_forearm_m']+Vector((0,0,-settings['heater']['lower_from_forearm_m']))
scale=.312
local_center=Vector((0,-.18,-.55))
rotation=Matrix((width,-normal,up)).transposed().to_quaternion()
shield.matrix_world=Matrix.LocRotScale(center-rotation@(local_center*scale),rotation,Vector((scale,scale,scale)))
fit.parent_keep(shield,rig,'mixamorig:LeftForeArm')
# Remove only the old two grips: they were not forearm straps and floated on this frame.
import bmesh
bm=bmesh.new();bm.from_mesh(shield.data);bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm,geom=[bm.verts[i] for i in range(28)],context='VERTS')
bm.to_mesh(shield.data);bm.free()
shield.data.update();fit.update()
mantle=bpy.data.objects[garments[bank['copies']['Hospitaller R11 | shoulder mantle']]]
# Find the smallest board clearance in this coupled arm pose, not a long preset standoff.
obstacles=[fit.evaluated(o) for o in (new_body,mantle,bpy.data.objects[next(n for n in garments.values() if 'back cape' in n)])]
clearance_steps=0
while True:
    sp,sf=fit.evaluated(shield)
    counts=[len(fit.crossings(sp,sf,p,f)) for p,f in obstacles]
    if not any(counts):
        break
    assert clearance_steps<30,'Shield needs excessive stand-off: revise arm pose instead'
    shield.matrix_world.translation+=normal*.002
    fit.update();clearance_steps+=1
receipt['shield_clearance_fit']=dict(additional_normal_offset_m=clearance_steps*.002,triangle_pairs=counts)
receipt['shield']=dict(width_m=1.64*1.24*scale,height_m=2.53*1.24*scale,
                       source_width_m=1.64*scale,source_height_m=2.53*scale,
                       parent_bone='mixamorig:LeftForeArm',board_vertices=len(shield.data.vertices),
                       board_normal=list(normal),board_center=list(center))
leather=bpy.data.materials.new('R14 | shield enarmes leather');leather.use_nodes=True
sh=leather.node_tree.nodes.get('Principled BSDF');sh.inputs['Base Color'].default_value=(.045,.022,.009,1)
sh.inputs['Roughness'].default_value=.8
strap_objects=[]
board_tree=fit.tree(*fit.evaluated(shield))
for fraction in (.30,):
    anchor=fit.position(rig,left_fore).lerp(fit.position(rig,left_fore,True),fraction)
    radial=normal
    tangent=arm_axis.cross(radial).normalized()
    # An open U-shaped enarme continues to the actual wooden back, not a floating ring.
    # Arc goes around the body's side; endpoints are ray-calibrated on the board.
    path=[anchor+.086*(tangent*math.cos(n*math.pi/24)-radial*math.sin(n*math.pi/24)) for n in range(25)]
    hits=[]
    for index in (0,-1):
        hit=board_tree.ray_cast(path[index],normal,1)[0]
        assert hit is not None,'Forearm strap misses shield back'
        hits.append(hit)
    path=[hits[0]]+path+[hits[1]]
    pts=[]
    for p in path:
        pts.extend([p-arm_axis*.014,p+arm_axis*.014])
    faces=[(i*2,i*2+1,i*2+3,i*2+2) for i in range(len(path)-1)]
    strap=fit.mesh_object('R14 | heater forearm enarme '+str(fraction),pts,faces,[leather])
    fit.parent_keep(strap,rig,'mixamorig:LeftForeArm');strap_objects.append(strap.name)
# A separate hand-local grip crosses the curled palm, with return legs reaching the board.
hand=rig.pose.bones['mixamorig:LeftHand']
knuckles=[fit.position(rig,rig.pose.bones['mixamorig:LeftHand'+n+'1']) for n in ('Index','Middle','Pinky')]
palm=fit.position(rig,hand).lerp(sum(knuckles,Vector())/3,.75)
channel=(knuckles[-1]-knuckles[0]).normalized()
ends=[palm-channel*.047,palm+channel*.047]
mounts=[board_tree.ray_cast(p,normal,1)[0] for p in ends]
assert all(p is not None for p in mounts),'Palm grip misses shield back'
handle=fit.tube('R14 | heater palm grip',ends,normal,channel.cross(normal).normalized(),[.013,.013],leather,24)
fit.parent_keep(handle,rig,'mixamorig:LeftHand');strap_objects.append(handle.name)
for n,(a,b) in enumerate(zip(ends,mounts)):
    direction=(b-a).normalized();x=direction.cross(Vector((0,0,1))).normalized();y=direction.cross(x).normalized()
    support=fit.tube('R14 | heater grip return '+str(n),[a,b],x,y,[.009,.009],leather,16)
    fit.parent_keep(support,rig,'mixamorig:LeftForeArm');strap_objects.append(support.name)
receipt['shield']['palm_grip_world']=list(palm)
receipt['shield']['straps']=strap_objects

replacements={body.name:new_body.name,**garments}
for pattern,slots in bank['patterns'].items():
    for old,new in replacements.items():
        if old in slots:
            slots[new]=slots.pop(old)
bank['copies']={old:replacements.get(new,new) for old,new in bank['copies'].items()}
bank['shields']['heater']=shield.name
scene['r12_bank']=json.dumps(bank)
scene['r14_replacements']=json.dumps(replacements)
scene['r14_straps']=json.dumps(strap_objects)
scene['r14_skirt_cloth_ids']=json.dumps(sorted(cloth_ids))
scene['r14_hidden_checkpoints']=json.dumps([body.name,*garments,old_stud.name,old_shield.name])
frames={}
for name,obj,bone in [('left_forearm_heater_board',shield,'mixamorig:LeftForeArm'),
                      ('left_palm_heater_grip',handle,'mixamorig:LeftHand')]:
    frame=fit.world(rig,rig.pose.bones[bone]).inverted()@obj.matrix_world
    frames[name]=dict(body_bone=bone,object=obj.name,object_frame_in_bone=[list(r) for r in frame])
scene['r14_attachment_frames']=json.dumps(frames)
receipt['attachment_frames']=frames
receipt['settings_sha256']=sha(HERE/'fit_settings.json')
appearance.select(scene,'hospitaller','white_on_team','heater','gold',True)
candidate=out/'crusader_mounted_fit_r14.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
receipt['candidate_sha256']=sha(candidate)
(out/'build_receipt.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps({k:v for k,v in receipt.items() if k!='skirt'}),flush=True)
