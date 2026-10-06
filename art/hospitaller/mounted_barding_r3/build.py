"""New Crusader textile hood from the horse skin, never Cataphract armor."""
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path
from collections import Counter

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE/"settings.json").read_text())
SOURCE, OUT, WHITE_SOURCE = [Path(p).resolve() for p in sys.argv[sys.argv.index("--")+1:][:3]]
OUT.mkdir(parents=True, exist_ok=False)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(SOURCE) == "9ddf0a21869498414168cce62557494e7ee3650d8b18eb1153e4593a10384474"
assert sha(WHITE_SOURCE) == "2569075d08d69f3edacd1924148c6cf084e24b26b8273fba66e7de67b9b68aeb"
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene = bpy.context.scene
scene.frame_set(scene.frame_current)
bpy.context.view_layer.update()
source_sha = sha(SOURCE)
white_sha = sha(WHITE_SOURCE)


def fingerprint():
    result = {}
    for obj in scene.objects:
        if obj.type == "MESH":
            co = np.array([v.co[:] for v in obj.data.vertices], dtype=np.float32)
            loops = np.array([l.vertex_index for l in obj.data.loops], dtype=np.int32)
            result[obj.name] = hashlib.sha256(co.tobytes()+loops.tobytes()).hexdigest()
    return result


protected = fingerprint()
poses = {o.name: {b.name: np.array(b.matrix) for b in o.pose.bones}
         for o in scene.objects if o.type == "ARMATURE"}
horse = bpy.data.objects["Kenchoo_Body_CC0_Gaits_PROOF"]
rig = bpy.data.objects["AnimalArmature"]
head = rig.matrix_world @ rig.pose.bones["Head"].matrix
head_inverse = head.inverted()
coords = [horse.matrix_world @ v.co for v in horse.data.vertices]
groups = {g.index: g.name for g in horse.vertex_groups}


def components():
    adjacent = [set() for _ in coords]
    for edge in horse.data.edges:
        a,b = edge.vertices
        adjacent[a].add(b)
        adjacent[b].add(a)
    seen, result = set(), []
    for i in range(len(coords)):
        if i in seen:
            continue
        stack, ids = [i], []
        seen.add(i)
        while stack:
            k = stack.pop()
            ids.append(k)
            for n in adjacent[k]:
                if n not in seen:
                    seen.add(n)
                    stack.append(n)
        result.append(ids)
    return result


parts = components()
component_rows = []
for ids in parts:
    p = np.array([coords[i] for i in ids])
    component_rows.append({"vertices": len(ids), "min": p.min(0).tolist(), "max": p.max(0).tolist()})
head_ids = set(next(ids for ids in parts if len(ids)==1624))
neck_ids = set(next(ids for ids in parts if len(ids)==413))
torso_ids = {i for ids in parts if len(ids) in (987,365) for i in ids}
assert min(coords[i].y for i in head_ids) < -1.3
assert max(coords[i].z for i in neck_ids) > 1.7
assert len(torso_ids) == 1352
horse.data.calc_loop_triangles()
all_triangles = [tuple(t.vertices) for t in horse.data.loop_triangles]
triangles = {}
triangles["head"] = [t for t in all_triangles if set(t).issubset(head_ids)]
# Ear triangles are excluded from fitting, so no nearest-surface jump onto ears.
triangles["head"] = [t for t in triangles["head"] if not
    ((q:=head_inverse@(sum((coords[i] for i in t),Vector())/3)).z>.14 and q.y<.055 and abs(q.x)>.025)]
triangles["neck"] = [t for t in all_triangles if set(t).issubset(head_ids|neck_ids|torso_ids)]
trees = {name: BVHTree.FromPolygons(coords, faces, all_triangles=True) for name,faces in triangles.items()}


def fit(center, direction, region):
    direction.normalize()
    hit = trees[region].ray_cast(center+direction*1.5, -direction)
    assert hit[0] is not None, (region, list(center), list(direction))
    ids = triangles[region][hit[2]]
    a,b,c = (coords[i] for i in ids)
    v0,v1,v2 = b-a,c-a,hit[0]-a
    d00,d01,d11 = v0.dot(v0),v0.dot(v1),v1.dot(v1)
    den = d00*d11-d01*d01
    assert abs(den)>1e-16
    u = (d11*v2.dot(v0)-d01*v2.dot(v1))/den
    v = (d00*v2.dot(v1)-d01*v2.dot(v0))/den
    bary = np.maximum((1-u-v,u,v),0)
    bary /= bary.sum()
    weights = {}
    for index, factor in zip(ids,bary):
        for g in horse.data.vertices[index].groups:
            name = groups[g.group]
            if name in rig.pose.bones:
                weights[name] = weights.get(name,0)+float(factor)*g.weight
    total = sum(weights.values())
    assert total>.99
    gap = CFG[region+"_gap_m"]
    return hit[0]+direction*gap, {name:w/total for name,w in weights.items()}


def head_span(y):
    low,high = CFG["head_ear_transition_m"]
    t = min(1,max(0,(y-low)/(high-low)))
    t = t*t*(3-2*t)
    a,b = CFG["head_angle_range_rad"]
    return a+(b-a)*t


def textile():
    donor = bpy.data.objects["Mounted front cloth caparison"].data.materials[0]
    mat = donor.copy()
    mat.name = "Crusader R3 | deep quartered head and neck textile"
    # The existing quartered cloth shader and weave normal are retained. Print
    # UVs sit outside the image, leaving the requested four flank emblems alone.
    return mat


cloth = textile()
new_objects = []
selections = {}


def mesh(name, points, faces, weights, region):
    used = sorted({i for f in faces for i in f})
    remap = {old:i for i,old in enumerate(used)}
    data = bpy.data.meshes.new(name+" mesh")
    data.from_pydata([points[i] for i in used], [], [tuple(remap[i] for i in f) for f in faces])
    data.update()
    obj = bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.parent = rig
    obj.matrix_parent_inverse = rig.matrix_world.inverted()
    obj.matrix_world = Matrix.Identity(4)
    data.materials.append(cloth)
    uv = {label:data.uv_layers.new(name=label) for label in ("Fabric UV","Emblem UV","Jerusalem quarter UV")}
    for face in data.polygons:
        face.use_smooth = True
        for li in face.loop_indices:
            p = data.vertices[data.loops[li].vertex_index].co
            uv["Fabric UV"].data[li].uv = (p.x*2,(p.y+p.z)*2)
            uv["Emblem UV"].data[li].uv = (-2,-2)
            uv["Jerusalem quarter UV"].data[li].uv = (.5+p.x/2,.5+(p.z-CFG["quarter_boundary_height_m"])/2)
    for index,old in enumerate(used):
        for bone,w in weights[old].items():
            group = obj.vertex_groups.get(bone) or obj.vertex_groups.new(name=bone)
            group.add([index],w,"REPLACE")
    arm = obj.modifiers.new("Horse source triangle-interpolated weights","ARMATURE")
    arm.object = rig
    arm.use_deform_preserve_volume = next(m for m in horse.modifiers if m.type=="ARMATURE").use_deform_preserve_volume
    thick = obj.modifiers.new("Soft textile thickness","SOLIDIFY")
    thick.thickness = CFG["cloth_thickness_m"]
    thick.offset = 0
    obj["region"] = region
    obj["provenance"] = "Own fitted cloth from original Kenchoo skin; no Cataphract armor mesh or material"
    new_objects.append(obj)
    return obj,remap


rows,cols = CFG["head_rows"],CFG["head_columns"]
points,weights,params = [],[],[]
for y in np.linspace(*CFG["head_axial_range_m"], rows):
    for angle in np.linspace(-head_span(y),head_span(y),cols):
        p,w = fit(head@Vector((0,float(y),0)), head.to_3x3()@Vector((math.sin(angle),0,math.cos(angle))), "head")
        points.append(p)
        weights.append(w)
        params.append((float(y),float(angle)))
faces,eye_edges = [],[]
for r in range(rows-1):
    for c in range(cols-1):
        ids = (r*cols+c,r*cols+c+1,(r+1)*cols+c+1,(r+1)*cols+c)
        eye = [((params[i][0]-CFG["eye_axial_center_m"])/CFG["eye_axial_radius_m"])**2+
               ((abs(params[i][1])-CFG["eye_angle_center_rad"])/CFG["eye_angle_radius_rad"])**2 for i in ids]
        if min(eye)<1:
            eye_edges.extend(ids)
        else:
            faces.append(ids)
# Put the eye boundary on a smooth anatomical ellipse; a face-only mask makes
# a visible staircase even when the high-density cloth itself is smooth.
edge_counts = Counter(tuple(sorted((a,b))) for f in faces for a,b in zip(f,f[1:]+f[:1]))
boundary = {i for edge,count in edge_counts.items() if count==1 for i in edge}
for i in boundary:
    y,angle = params[i]
    ey = (y-CFG["eye_axial_center_m"])/CFG["eye_axial_radius_m"]
    ea = (abs(angle)-CFG["eye_angle_center_rad"])/CFG["eye_angle_radius_rad"]
    radius = math.hypot(ey,ea)
    if .85<radius<1.35:
        y = CFG["eye_axial_center_m"]+ey/radius*1.08*CFG["eye_axial_radius_m"]
        a = CFG["eye_angle_center_rad"]+ea/radius*1.08*CFG["eye_angle_radius_rad"]
        angle = math.copysign(a,angle)
        points[i],weights[i] = fit(head@Vector((0,y,0)),head.to_3x3()@Vector((math.sin(angle),0,math.cos(angle))),"head")
        params[i] = (y,angle)
hood,remap = mesh("Crusader R3 | poll brow cheek cloth hood", points, faces, weights, "horse poll, forehead and cheeks")
for label,ids in (("Poll between ear roots",[i for i,(y,a) in enumerate(params) if y<.04 and abs(a)<.5]),
                  ("Cloth cheeks",[i for i,(y,a) in enumerate(params) if .05<y<.28 and abs(a)>1.8]),
                  ("Eye aperture boundary",sorted(set(eye_edges)))):
    chosen = [remap[i] for i in ids if i in remap]
    assert len(chosen)>10
    vg = hood.vertex_groups.new(name=label)
    vg.add(chosen,1,"REPLACE")
    selections[label] = len(chosen)

centers = np.array([list(rig.matrix_world@rig.pose.bones[n].head) for n in ("Neck1","Neck2","Neck3","Head")])
distances = np.r_[0,np.cumsum(np.linalg.norm(np.diff(centers,axis=0),axis=1))]
rows,cols = CFG["neck_rows"],CFG["neck_columns"]
points,weights = [],[]
for t in np.linspace(*CFG["neck_length_fraction"], rows):
    d = t*distances[-1]
    center = Vector([float(np.interp(d,distances,centers[:,k])) for k in range(3)])
    i = min(max(0,int(np.searchsorted(distances,d,side="right"))-1),len(centers)-2)
    axis = Vector(centers[i+1]-centers[i]).normalized()
    side = Vector((1,0,0))
    back = axis.cross(side).normalized()
    for angle in np.linspace(0,math.tau,cols):
        p,w = fit(center,side*math.sin(angle)+back*math.cos(angle),"neck")
        points.append(p)
        weights.append(w)
faces = []
for r in range(rows-1):
    for c in range(cols-1):
        ids = (r*cols+c,(r+1)*cols+c,(r+1)*cols+c+1,r*cols+c+1)
        raw = [head_inverse@points[i] for i in ids]
        # Give face coverage to the hood; keep the neck behind its seam so it
        # cannot run under the eye opening or forward around the muzzle.
        if any(p.y>.30 and points[i].z>1.30 for i,p in zip(ids,raw)):
            continue
        if all(CFG["head_axial_range_m"][0]<p.y<CFG["head_axial_range_m"][1]
               and abs(math.atan2(p.x,p.z))<head_span(p.y) for p in raw):
            continue
        faces.append(ids)
neck,remap = mesh("Crusader R3 | full neck cloth drape",points,faces,weights,"horse neck and throat")
selections["Neck coverage vertices"] = len(neck.data.vertices)


def evaluated_tree(obj):
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    me.calc_loop_triangles()
    result = BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],
                                 [tuple(t.vertices) for t in me.loop_triangles],all_triangles=True)
    ev.to_mesh_clear()
    return result


# Fit derived head straps to the new cloth. Keep the original meshes hidden as
# checkpoints; nose/mouth anchors and distant reins are outside this operation.
bpy.context.view_layer.update()
cloth_trees = [evaluated_tree(obj) for obj in (hood,neck)]
skin_tree = evaluated_tree(horse)
bridle_fit = {}
for number in range(2,7):
    original = bpy.data.objects["Naminoff_Gear_%02d"%number]
    obj = original.copy()
    obj.data = original.data.copy()
    obj.name = "Crusader R3 | cloth-cleared bridle %02d"%number
    scene.collection.objects.link(obj)
    inverse = obj.matrix_world.inverted()
    moved,max_delta = 0,0
    for vertex in obj.data.vertices:
        p = obj.matrix_world@vertex.co
        initial = p.copy()
        if (head_inverse@p).y > CFG["head_axial_range_m"][1]+.015:
            continue
        for _ in range(3):
            near = [t.find_nearest(p) for t in cloth_trees]
            hit = min((h for h in near if h[0] is not None),key=lambda h:h[3])
            if hit[3]>CFG["bridle_fit_search_m"]:
                break
            q = hit[0]
            skin = skin_tree.find_nearest(q)[0]
            normal = (q-skin).normalized()
            signed = (p-q).dot(normal)
            if signed >= CFG["bridle_outer_clearance_m"]:
                break
            p += normal*(CFG["bridle_outer_clearance_m"]-signed)
        delta = (p-initial).length
        if delta>.00001:
            vertex.co = inverse@p
            moved += 1
            max_delta = max(max_delta,delta)
    if moved:
        original.hide_render = True
        obj.hide_render = False
        obj.hide_viewport = False
        new_objects.append(obj)
        bridle_fit[original.name] = {"derived":obj.name,"moved_vertices":moved,"maximum_shift_m":max_delta}
    else:
        obj.hide_render = True
bpy.context.view_layer.update()

prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "CUDA"
prefs.get_devices()
for device in prefs.devices:
    device.use = device.type == "CUDA"
scene.cycles.device = "GPU"
scene.cycles.samples = 96
scene.render.resolution_x = 1000
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100


def render(name, angle, target, scale, elevation=30, size=(1000,900)):
    target = Vector(target)
    direction = Vector((math.sin(angle),-math.cos(angle),math.tan(math.radians(elevation)))).normalized()
    scene.camera.location = target+direction*16
    scene.camera.rotation_euler = (-direction).to_track_quat("-Z","Y").to_euler()
    scene.camera.data.ortho_scale = scale
    scene.render.resolution_x,scene.render.resolution_y = size
    scene.render.filepath = str(OUT/(name+".png"))
    bpy.ops.render.render(write_still=True)


for label,angle in (("left",math.pi/2),("right",-math.pi/2)):
    render("close_"+label,angle,(0,-.12,1.42),3.3,elevation=8,size=(1200,1100))
    render("head_"+label,angle,(0,-.95,1.58),1.42,elevation=8)
render("head_front",0,(0,-.95,1.57),1.45,elevation=20)
render("full_quarter",.72,(0,-.25,1.85),4.5)
render("full_opposite",-.72,(0,-.25,1.85),4.5)
render("full_rear",math.pi,(0,-.25,1.85),4.5)

# A labelled cutaway reveals existing tack without changing the saved loadout.
hidden=[]
for obj in scene.objects:
    if obj.type=="MESH" and (obj.name in {"Body","Helmet","Shield"} or "Hospitaller" in obj.name):
        if not obj.hide_render:
            hidden.append(obj)
            obj.hide_render=True
for label,angle in (("left",math.pi/2),("right",-math.pi/2)):
    render("saddle_cutaway_"+label,angle,(0,-.05,1.3),1.75,elevation=18)
for obj in hidden:
    obj.hide_render=False

bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"jerusalem_head_neck_barding_r3.blend"))

# The same fitted geometry can be viewed in the author's new reference scheme.
# Append the original white materials, preserving original cross placement/UVs.
root = HERE.parents[2]
spec = importlib.util.spec_from_file_location("r1_looks",root/"art/hospitaller/mounted_lance_r1/looks.py")
looks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(looks)
names = ["Hospitaller Body trial texture","Hospitaller tabard cloth mantle","Hospitaller tabard cloth cape"]
with bpy.data.libraries.load(str(WHITE_SOURCE),link=False) as (available,appended):
    appended.materials = names
emblem = next(n.image for n in appended.materials[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image and "recovered print" in n.image.name)
linear = lambda v: v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
deep_red = tuple(linear(v*CFG["neutral_dye_encoded_rgb"]) for v in CFG["native_red_encoded_rgb"])
for name,donor in zip(("Body","Hospitaller shoulder mantle | baked display","Hospitaller back cape | baked display"),appended.materials):
    obj = bpy.data.objects[name]
    obj.data.materials[0] = looks.rider_material(donor,"templar",tuple(v/.8 for v in deep_red),emblem,obj.data.uv_layers[0].name)
templar = looks.fabric("Crusader R3 | white textile and deep native red Templar cross","templar",deep_red,emblem)
old_kit = bpy.data.objects["Mounted front cloth caparison"].data.materials[0]
for obj in scene.objects:
    if obj.type=="MESH":
        for slot in obj.material_slots:
            if slot.material in {old_kit,cloth}:
                slot.material = templar
head_uv = hood.data.uv_layers["Emblem UV"]
for loop in hood.data.loops:
    p = head_inverse@hood.data.vertices[loop.vertex_index].co
    head_uv.data[loop.index].uv = (.5+p.x/.135,.5+(p.y-.245)/.135)
for label,angle in (("left",math.pi/2),("right",-math.pi/2)):
    render("templar_close_"+label,angle,(0,-.12,1.42),3.3,elevation=8,size=(1200,1100))
    render("templar_head_"+label,angle,(0,-.95,1.58),1.42,elevation=8)
render("templar_head_front",0,(0,-.95,1.57),1.45,elevation=20)
render("templar_full_quarter",.72,(0,-.25,1.85),4.5)
render("templar_full_opposite",-.72,(0,-.25,1.85),4.5)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"templar_head_neck_barding_r3.blend"))

after = fingerprint()
assert all(after[n]==v for n,v in protected.items())
delta = max(float(np.max(np.abs(b-np.array(bpy.data.objects[n].pose.bones[bone].matrix))))
            for n,bb in poses.items() for bone,b in bb.items())
assert delta == 0
assert sha(SOURCE) == source_sha
assert sha(WHITE_SOURCE) == white_sha
(OUT/"build_receipt.json").write_text(json.dumps({"state":"PROPOSED", "source_sha256":source_sha,
    "white_source_sha256":sha(WHITE_SOURCE),
    "bridle_fit":bridle_fit,
    "protected_meshes":len(protected),"mesh_coordinates_indices_exact":True,"pose_matrix_max_delta":delta,
    "new_objects":[o.name for o in new_objects],"selections":selections,"horse_components":component_rows,
    "settings":CFG,"scope":"One static fitted pose; no cloth physics, gait test, atlas or installation"},indent=2),encoding="utf-8")
