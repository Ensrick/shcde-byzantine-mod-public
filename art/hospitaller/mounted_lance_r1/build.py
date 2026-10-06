"""Private static mounted fitting. No action, atlas or game files are replaced."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
import looks

HERE=Path(__file__).resolve().parent
CFG=json.loads((HERE/"settings.json").read_text())
args=sys.argv[sys.argv.index("--")+1:]
KNIGHT,HORSE,GRIP_SOURCE,PALETTE,OUT=[Path(p).resolve() for p in args[:5]]
OUT.mkdir(parents=True,exist_ok=False)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs={"knight":sha(KNIGHT),"horse":sha(HORSE),"grip_source":sha(GRIP_SOURCE),"palette":sha(PALETTE)}
report={"state":"PROPOSED","coverage":"One static mounted fitting, no riding/cloth simulation or deployment", "inputs":inputs}


def update():
    bpy.context.view_layer.update()


def world(bone):
    return rig.matrix_world@bone.matrix


def head(bone):
    return rig.matrix_world@bone.head


def tail(bone):
    return rig.matrix_world@bone.tail


def freeze(obj):
    if obj.animation_data:
        obj.animation_data_clear()
    for c in obj.constraints:
        c.mute=True


def parent_keep(obj,parent,bone=""):
    matrix=obj.matrix_world.copy()
    obj.parent=parent;obj.parent_type="BONE" if bone else "OBJECT";obj.parent_bone=bone
    obj.matrix_world=matrix
    update()


def set_rotation(bone,q):
    parent=(rig.matrix_world@bone.parent.matrix).to_quaternion()
    rest=(bone.parent.bone.matrix_local.inverted()@bone.bone.matrix_local).to_quaternion()
    bone.rotation_mode="QUATERNION";bone.rotation_quaternion=(parent@rest).inverted()@q
    update()


def circle(a,c,l1,l2,guide):
    d=c-a;length=d.length
    assert abs(l1-l2)+1e-5<length<l1+l2-1e-5,(length,l1,l2)
    axis=d.normalized();along=(l1*l1-l2*l2+length*length)/(2*length)
    center=a+axis*along;radius=math.sqrt(max(0,l1*l1-along*along))
    pole=guide-center;pole-=axis*pole.dot(axis)
    assert pole.length>.0001
    return center+pole.normalized()*radius


def limb(side,kind,target,guide,distal_q):
    names=("Arm","ForeArm","Hand") if kind=="arm" else ("UpLeg","Leg","Foot")
    u,l,h=[rig.pose.bones["mixamorig:"+side+n] for n in names]
    upper=tail(u)-head(u);lower=tail(l)-head(l)
    hinge=upper.normalized().cross(lower.normalized()).normalized()
    calibration=Matrix((hinge,upper.normalized(),hinge.cross(upper.normalized())))@world(u).to_3x3()
    fore_hand=world(h).to_quaternion().inverted()@world(l).to_quaternion()
    elbow=circle(head(u),target,upper.length,lower.length,guide)
    up=(elbow-head(u)).normalized();lo=(target-elbow).normalized();normal=up.cross(lo).normalized()
    q=(Matrix((normal,up,normal.cross(up))).transposed()@calibration).to_quaternion()
    set_rotation(u,q)
    q=distal_q@fore_hand;q=(q@Vector((0,1,0))).rotation_difference(lo)@q
    set_rotation(l,q);set_rotation(h,distal_q)
    error=(head(h)-target).length
    assert error<1e-5,error
    return {"wrist_or_ankle_error_m":error,"joint_connection_error_m":max((tail(u)-head(l)).length,(tail(l)-head(h)).length),
            "elbow_or_knee":list(head(l)),"distal_bend_degrees":math.degrees((tail(l)-head(l)).angle(tail(h)-head(h)))}


def material(name,color,metal=0,rough=.6):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    s=mat.node_tree.nodes.get("Principled BSDF");s.inputs["Base Color"].default_value=(*color,1)
    s.inputs["Metallic"].default_value=metal;s.inputs["Roughness"].default_value=rough
    return mat


def mesh(name,vertices,faces,mat,uvs=None):
    data=bpy.data.meshes.new(name);data.from_pydata(vertices,[],faces);data.update()
    obj=bpy.data.objects.new(name,data);bpy.context.scene.collection.objects.link(obj);data.materials.append(mat)
    for p in data.polygons:p.use_smooth=True
    if uvs:
        for label,values in uvs.items():
            layer=data.uv_layers.new(name=label)
            for p in data.polygons:
                for li in p.loop_indices:layer.data[li].uv=values[data.loops[li].vertex_index]
    return obj


def cylinder(name,a,b,radius,mat,vertices=16,radius_end=None):
    a,b=Vector(a),Vector(b);axis=(b-a).normalized()
    x=axis.cross(Vector((0,1,0)))
    if x.length<.01:x=axis.cross(Vector((1,0,0)))
    x.normalize();y=axis.cross(x)
    points=[]
    for center,r in ((a,radius),(b,radius if radius_end is None else radius_end)):
        points.extend(center+r*(x*math.cos(i*math.tau/vertices)+y*math.sin(i*math.tau/vertices)) for i in range(vertices))
    faces=[tuple(range(vertices-1,-1,-1)),tuple(range(vertices,vertices*2))]
    faces.extend((i,(i+1)%vertices,(i+1)%vertices+vertices,i+vertices) for i in range(vertices))
    return mesh(name,points,faces,mat)


def quarter_uv(obj,waist):
    layer=obj.data.uv_layers.get("Jerusalem quarter UV") or obj.data.uv_layers.new(name="Jerusalem quarter UV")
    for loop in obj.data.loops:
        p=obj.data.vertices[loop.vertex_index].co
        layer.data[loop.index].uv=(.5+p.x/4,.5+(p.z-waist)/4)


# The original posed asset, not a wrist-tail guess, supplies the shield binding.
bpy.ops.wm.open_mainfile(filepath=str(GRIP_SOURCE))
for obj in bpy.context.scene.objects:
    for modifier in obj.modifiers:
        if modifier.type in {"CLOTH","COLLISION"}:modifier.show_render=modifier.show_viewport=False
bpy.context.scene.frame_set(1);update()
donor=bpy.data.objects["Templar"]
left_source=donor.matrix_world@donor.pose.bones["mixamorig:LeftHand"].matrix
shield_mount=left_source.inverted()@bpy.data.objects["Shield"].matrix_world
left_knuckles=[donor.matrix_world@donor.pose.bones["mixamorig:LeftHand"+n+"1"].head for n in ("Index","Middle","Pinky")]
left_palm=(donor.matrix_world@donor.pose.bones["mixamorig:LeftHand"].head).lerp(sum(left_knuckles,Vector())/3,.75)
shield_scale_pivot=bpy.data.objects["Shield"].matrix_world.inverted()@left_palm
finger_basis={b.name:b.matrix_basis.copy() for b in donor.pose.bones if "Hand" in b.name and not b.name.endswith("Hand")}
report["shield_binding"]="Original posed Shield frame relative to LeftHand; original hand/finger shapes retained"

bpy.ops.wm.open_mainfile(filepath=str(KNIGHT))
scene=bpy.context.scene;scene.frame_set(241);update();rig=bpy.data.objects["Templar"]
protected={o.name:(len(o.data.vertices),len(o.data.polygons)) for o in scene.objects if o.type=="MESH"}
source_fingers={b.name:[list(row) for row in b.matrix_basis] for b in rig.pose.bones if b.name in finger_basis}
for obj in list(scene.objects):
    freeze(obj)
    if obj.type=="MESH" and obj.data.shape_keys:obj.data.shape_keys.animation_data_clear()
    for m in obj.modifiers:
        if m.type in {"CLOTH","COLLISION"}:m.show_render=m.show_viewport=False
for b in rig.pose.bones:
    for c in b.constraints:c.mute=True
for name,basis in finger_basis.items():
    if name in rig.pose.bones:rig.pose.bones[name].matrix_basis=basis

cloth_objects=[bpy.data.objects[n] for n in ("Body","Hospitaller shoulder mantle | baked display","Hospitaller back cape | baked display")]
for obj in cloth_objects:
    quarter_uv(obj,CFG["quartering_waist"])
    looks.textile_gate(obj)
base_materials={o.name:o.data.materials[0] for o in cloth_objects}
for obj in scene.objects:
    if obj.type=="LIGHT" or "Sword" in obj.name or "ground" in obj.name.lower():obj.hide_render=True

# A single uniform frame scales the rider to the shared metre-space horse.
old=rig.matrix_world.copy();rig.parent=None;rig.matrix_world=old
root=bpy.data.objects.new("Mounted rider fitting root",None);scene.collection.objects.link(root)
parent_keep(rig,root)
root.scale=(CFG["rider_scale"],)*3;update()
root.location=Vector(CFG["seat"])-head(rig.pose.bones["mixamorig:Hips"]);update()
report["rider_scale"]=CFG["rider_scale"];report["seat"]=list(head(rig.pose.bones["mixamorig:Hips"]))
report["limbs"]={}
for side in ("Left","Right"):
    foot=rig.pose.bones["mixamorig:"+side+"Foot"]
    q=world(foot).to_quaternion();d=(tail(foot)-head(foot)).normalized()
    q=d.rotation_difference(Vector((0,-.88,-.47)).normalized())@q
    report["limbs"][side+" leg"]=limb(side,"leg",Vector(CFG["ankles"][side]),Vector(CFG["knees"][side]),q)

axis=Vector(CFG["lance_axis"]).normalized()
hand_y=Vector((0,-axis.z,axis.y));hand_z=axis.cross(hand_y)
right_q=Matrix((axis,hand_y,hand_z)).transposed().to_quaternion()
right_q=right_q@Vector((.9875,.1412,.0697)).normalized().rotation_difference(Vector((1,0,0)))
left_q=Quaternion((0,0,1),math.radians(40))@shield_mount.to_quaternion().inverted()
for side,q in (("Right",right_q),("Left",left_q)):
    report["limbs"][side+" arm"]=limb(side,"arm",Vector(CFG["wrists"][side]),Vector(CFG["elbows"][side]),q)

# Append only the registered horse and original tack; no Byzantine rider/armor.
horse_names=["AnimalArmature","Kenchoo_Body_CC0_Gaits_PROOF","Kenchoo_Sphere","Kenchoo_Sphere.001"]+["Naminoff_Gear_%02d"%n for n in range(1,8)]
with bpy.data.libraries.load(str(HORSE),link=False) as (src,dst):dst.objects=horse_names
for obj in dst.objects:
    if obj and obj.name not in scene.objects:scene.collection.objects.link(obj)
horse=bpy.data.objects["AnimalArmature"]
for obj in dst.objects:
    if obj:freeze(obj)
horse.parent=None;horse.matrix_world=Matrix.Identity(4)
for b in horse.pose.bones:
    for c in b.constraints:c.mute=True
    b.matrix_basis=Matrix.Identity(4)
horse.hide_render=True;update()
report["horse_body"]="Kenchoo body and Naminoff tack from the shared registered horse; textured Bay; original meshes/UVs"

# Keep the fitted original sheath, but shorten the visible mounted carry to the
# existing one-hand source mesh; the long on-foot sheath is never edited.
bpy.data.objects["Scabbard"].hide_render=True
short=bpy.data.objects["Hospitaller sheath | one-handed short"]
short.hide_render=False
short.matrix_world=Matrix.LocRotScale(Vector((.25,.06,1.46)),Quaternion((1,0,0),math.radians(22)),Vector((.4,.4,.4)))
parent_keep(short,rig,"mixamorig:Hips")

shield=bpy.data.objects["Shield"];shield.data=shield.data.copy();shield.hide_render=False
shield.hide_viewport=False;shield.hide_set(False)
shield_scale=Matrix.Diagonal((CFG["shield_relative_scale"],1.0,CFG["shield_relative_scale"],1.0))
shield.matrix_world=world(rig.pose.bones["mixamorig:LeftHand"])@shield_mount@Matrix.Translation(shield_scale_pivot)@shield_scale@Matrix.Translation(-shield_scale_pivot)
parent_keep(shield,rig,"mixamorig:LeftHand")
shield_front=[]
for p in shield.data.polygons:
    if p.normal.y<-.45 and p.center.y<-.035:shield_front.append(p.index)
report["shield_front_faces"]=len(shield_front);assert shield_front
for label in ("Fabric UV","Emblem UV","Jerusalem quarter UV"):
    uv=shield.data.uv_layers.get(label) or shield.data.uv_layers.new(name=label)
    for loop in shield.data.loops:
        p=shield.data.vertices[loop.vertex_index].co
        if label=="Emblem UV":value=(.5+p.x/1.30,.5+(p.z+.75)/1.30)
        else:value=(.5+p.x/1.8,.5+(p.z+.75)/3.5)
        uv.data[loop.index].uv=value

right=rig.pose.bones["mixamorig:RightHand"]
palm=world(right)@Vector((.0764,.2582,.0716))
wood=material("Lance ash wood",(.24,.12,.045),rough=.65)
steel=material("Lance forged steel",(.28,.30,.32),metal=.85,rough=.3)
butt=palm-axis*CFG["lance_grip_from_butt"];tip=butt+axis*CFG["lance_length"]
lance=cylinder("Mounted lance shaft",butt,tip-axis*.17,.019,wood,radius_end=.009)
parent_keep(lance,rig,"mixamorig:RightHand")
lance_head=cylinder("Mounted lance steel leaf",tip-axis*.19,tip,.034,steel,vertices=4,radius_end=.001)
parent_keep(lance_head,rig,"mixamorig:RightHand")
report["lance"]={"length_m":CFG["lance_length"],"palm":list(palm),"axis":list(axis),
                 "socket":"Original source shaft direction (.9875,.1412,.0697) and grip (.0764,.2582,.0716) in RightHand"}


def panel(name,span,mail=False):
    vertices=[];faces=[];fabric_uv=[];emblem_uv=[];quarter=[]
    rows,cols=48,56
    for j in range(rows+1):
        y=span[0]+(span[1]-span[0])*j/rows
        front="front" in name
        ztop=float(np.interp(y,[-.94,-.75,-.5,-.13,.13,.40,.80],[1.61,1.58,1.48,1.42,1.43,1.43,1.36]))
        width=float(np.interp(y,[-.94,-.75,-.5,-.13,.13,.4,.8],[.17,.24,.31,.33,.33,.33,.25]))
        edge=abs(2*j/rows-1)
        hem=CFG["cloth_hem"]-(CFG["mail_hem"] if mail else 0)+.035*math.cos((y-span[0])*12)+.07*edge**4
        for i in range(cols+1):
            t=-1+2*i/cols;s=abs(t);sign=-1 if t<0 else 1
            if s<.52:
                angle=s/.52*math.pi/2;x=sign*width*math.sin(angle);z=ztop-.20*(1-math.cos(angle))
            else:
                f=(s-.52)/.48
                x=sign*(width+.040*f+.017*math.sin(y*30+f*.7)*f)
                z=(ztop-.20)*(1-f)+hem*f
            if mail:x-=sign*.005;z-=.008
            vertices.append((x,y,z));fabric_uv.append(((t+1)/2,(y+1.0)/2))
            cy=CFG["front_cross_y"] if front else CFG["rear_cross_y"]
            # An independent surface UV for each side keeps the four emblems square.
            emblem_uv.append((.5+(y-cy)/CFG["barding_cross_size"],.5+(z-.95)/CFG["barding_cross_size"]))
            quarter.append((.5+(y-cy)/(span[1]-span[0]),.5+(z-.95)/1.2))
            if i and j:
                a=j*(cols+1)+i;faces.append((a-cols-2,a-cols-1,a,a-1))
    obj=mesh(name,vertices,faces,material(name+" temporary",(.5,.5,.5)),
             {"Fabric UV":fabric_uv,"Emblem UV":emblem_uv,"Jerusalem quarter UV":quarter})
    solid=obj.modifiers.new("Textile thickness","SOLIDIFY");solid.thickness=.0025 if not mail else .004
    # Bone parenting is sufficient for this static review. Native flexible
    # simulation and complete gait binding are explicitly not claimed.
    parent_keep(obj,horse,"Torso3" if "front" in name else "Back")
    return obj


panels=[panel("Mounted front cloth caparison",CFG["front_panel"]),panel("Mounted rear cloth caparison",CFG["rear_panel"])]
mail=[panel("Mounted front mail trapper",CFG["front_panel"],True),panel("Mounted rear mail trapper",CFG["rear_panel"],True)]
for obj in mail:obj.data.materials[0]=looks.fabric(obj.name,"templar",(.8,.1,.2),mail=True)

# Freeze the accepted cape at this static pose and lay its lower drape over the
# horse, leaving shoulder anchors fixed. This is a review fit, not new physics.
cape=bpy.data.objects["Hospitaller back cape | baked display"]
ev=cape.evaluated_get(bpy.context.evaluated_depsgraph_get());data=bpy.data.meshes.new_from_object(ev)
cape.data=data
for m in list(cape.modifiers):cape.modifiers.remove(m)
inverse=cape.matrix_world.inverted();changed=0
cape_top=max((cape.matrix_world@v.co).z for v in data.vertices)
cape_bottom=min((cape.matrix_world@v.co).z for v in data.vertices)
for v in data.vertices:
    p=cape.matrix_world@v.co
    f=max(0,min(1,(cape_top-p.z)/(cape_top-cape_bottom)))
    side=min(1,abs(p.x)/.63)
    p.y+=.34*f
    p.z=cape_top-(.35+.38*side**1.3)*f
    v.co=inverse@p;changed+=int(f>.001)
quarter_uv(cape,1.55)
report["static_cape_fitted_vertices"]=changed

flag_base=tip-axis*.50
flag_points=[flag_base,flag_base+axis*.28,flag_base+axis*.25+Vector((0,.42,-.06)),flag_base+axis*.12+Vector((0,.30,-.05)),flag_base+Vector((0,.42,-.08))]
flag=mesh("Mounted lance swallowtail pennon",flag_points,[(0,1,2,3,4)],wood,
          {"Fabric UV":[(0,0),(0,1),(1,1),(.7,.5),(1,0)],"Emblem UV":[(0,0),(0,1),(1,1),(.7,.5),(1,0)],"Jerusalem quarter UV":[(0,0),(0,1),(1,1),(.7,.5),(1,0)]})
parent_keep(flag,rig,"mixamorig:RightHand")

glyphs={"templar":next(i for i in bpy.data.images if "recovered print" in i.name),
        "hospitaller":bpy.data.images.get("Cross_of_the_Knights_Hospitaller.svg.webp"),
        "jerusalem":looks.glyph("jerusalem")}
assert all(glyphs.values())
palette=json.loads(PALETTE.read_text())
report["palette_schema"]=list(palette) if isinstance(palette,dict) else "list"
native={int(row["index"]):tuple(row["rgb"]) for row in palette["colours"]}
RGB={"red":native[1],"blue":native[2],"black":native[6]}


def apply_style(style,team):
    rgb=RGB[team]
    for obj in cloth_objects:
        obj.data.materials[0]=looks.rider_material(base_materials[obj.name],style,rgb,glyphs[style],obj.data.uv_layers[0].name)
    cloth=looks.fabric("Mounted cloth "+style+" "+team,style,rgb,glyphs[style])
    for obj in panels+[flag]:obj.data.materials[0]=cloth
    if len(shield.data.materials)==1:shield.data.materials.append(cloth)
    else:shield.data.materials[1]=cloth
    for idx in shield_front:shield.data.polygons[idx].material_index=1
    update()


scene.render.engine="CYCLES";prefs=bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type="CUDA";prefs.get_devices()
for device in prefs.devices:device.use=device.type=="CUDA"
scene.cycles.device="GPU";scene.cycles.samples=96;scene.cycles.use_denoising=False;scene.cycles.filter_width=.75
scene.render.film_transparent=True;scene.render.use_compositing=False;scene.render.use_sequencer=False
scene.render.resolution_x=scene.render.resolution_y=640;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGBA"
scene.view_settings.view_transform="Standard";scene.view_settings.look="None";scene.view_settings.exposure=0;scene.view_settings.gamma=1
scene.view_settings.use_curve_mapping=False
scene.world=bpy.data.worlds.new("Mounted sprite world");scene.world.use_nodes=True
background=scene.world.node_tree.nodes.get("Background");background.inputs["Color"].default_value=(.3,.3,.3,1);background.inputs["Strength"].default_value=.4
for name,offset,energy,size in (("key",(-4.6,-2.6,4.8),380,1.6),("fill",(-.4,-5,1.4),220,4)):
    light=bpy.data.lights.new("Mounted sprite "+name,"AREA");light.energy=energy;light.shape="DISK";light.size=size
    obj=bpy.data.objects.new(light.name,light);scene.collection.objects.link(obj)
    target=Vector((0,0,1.2));obj.location=target+Vector(offset);obj.rotation_euler=(target-obj.location).to_track_quat("-Z","Y").to_euler()
camera=bpy.data.objects.new("Mounted production camera",bpy.data.cameras.new("Mounted production camera"));scene.collection.objects.link(camera);scene.camera=camera
camera.data.type="ORTHO";camera.data.clip_end=60


def render(filename,angle,close=False):
    target=Vector((0,-.25,1.85 if not close else 1.3))
    direction=Vector((math.sin(angle),-math.cos(angle),1/math.sqrt(3))).normalized()
    camera.location=target+direction*15;camera.rotation_euler=(-direction).to_track_quat("-Z","Y").to_euler()
    camera.data.ortho_scale=4.5 if not close else 2.85
    scene.render.filepath=str(OUT/(filename+".png"));bpy.ops.render.render(write_still=True)


views=(("front",0),("left",math.pi/2),("rear",math.pi),("right",-math.pi/2),("quarter",.72),("opposite",-.72))
for style,team in (("templar","red"),("hospitaller","red"),("jerusalem","blue")):
    apply_style(style,team)
    for label,angle in views:render(style+"_"+team+"_"+label,angle)
    render(style+"_"+team+"_close",.72,True)
    scene["mounted_review_scope"]="Static appearance only; not gait, native cloth, atlas or in-game acceptance"
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(style+"_"+team+"_mounted.blend")))

report["geometry_counts_preserved"]={name:(len(bpy.data.objects[name].data.vertices),len(bpy.data.objects[name].data.polygons))==counts for name,counts in protected.items() if name!=cape.name}
assert all(report["geometry_counts_preserved"].values())
report["input_hashes_unchanged"]={key:sha(path)==inputs[key] for key,path in (("knight",KNIGHT),("horse",HORSE),("grip_source",GRIP_SOURCE),("palette",PALETTE))}
assert all(report["input_hashes_unchanged"].values())
report["finger_basis_preserved_from_original_pose"]=all(np.max(np.abs(np.array(rig.pose.bones[n].matrix_basis)-np.array(m)))<1e-5 for n,m in finger_basis.items() if n in rig.pose.bones)
assert report["finger_basis_preserved_from_original_pose"]
report["author_review"]="pending"
(OUT/"receipt.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print("MOUNTED_STATIC_REVIEW_COMPLETE",json.dumps(report["limbs"]),flush=True)
