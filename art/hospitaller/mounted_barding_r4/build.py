"""Connected forepart and neck: real collar seam, free split below the breast."""
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE/'settings.json').read_text())
args = sys.argv[sys.argv.index('--')+1:]
SOURCE, OUT = [Path(p).resolve() for p in args[:2]]
STYLE = args[2]
EXPECTED = {'jerusalem': '3f0dcd6bd26b7344866e787c5fa5414208c0e44a840f6a47e913b0cf3e18fca4',
            'templar': 'c47e1a00bff86b1419e2ca24ba6639b948f78618496855315f39f6973290c6fe'}
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(SOURCE) == EXPECTED[STYLE]
OUT.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene = bpy.context.scene
rig = bpy.data.objects['AnimalArmature']
horse = bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
neck = bpy.data.objects['Crusader R3 | full neck cloth drape']
old_front = bpy.data.objects['Mounted front cloth caparison']
scene.frame_set(scene.frame_current)
for o in scene.objects:
    if not o.hide_render:
        o.hide_set(False)
        o.hide_viewport = False
bpy.context.view_layer.update()

# Preserve the upper neck's skin bind and UVs. Only the discarded lower neck
# and front curtain are rebuilt, on a new object; originals remain checkpoints.
cut = CFG['neck_cut_ring']*CFG['neck_ring_columns']
raw = [neck.matrix_world@v.co for v in neck.data.vertices]
bone_names = {g.index:g.name for g in neck.vertex_groups if g.name in rig.pose.bones}
points, weights, faces, regions, uvs = [], [], [], [], []
old_map, weld = {}, {}
for i in range(cut,len(raw)):
    key = tuple(round(v,6) for v in raw[i])
    if key not in weld:
        weld[key] = len(points)
        points.append(raw[i].copy())
        weights.append({bone_names[g.group]:g.weight for g in neck.data.vertices[i].groups if g.group in bone_names})
        regions.append('retained upper neck')
    old_map[i] = weld[key]
for f in neck.data.polygons:
    if min(f.vertices)<cut:
        continue
    faces.append(tuple(old_map[i] for i in f.vertices))
    uvs.append({l.name:[list(l.data[i].uv) for i in f.loop_indices] for l in neck.data.uv_layers})
ring = [old_map[cut+c] for c in range(96)]
assert old_map[cut+96]==ring[0], 'Neck circumference seam must weld'
collar = ring.copy()

horse.data.calc_loop_triangles()
skin = [horse.matrix_world@v.co for v in horse.data.vertices]
# Use the horse body/neck surface, not the legs, to support the breast drape.
triangles = [tuple(t.vertices) for t in horse.data.loop_triangles if
             min(skin[i].z for i in t.vertices)>.83 and max(skin[i].y for i in t.vertices)<.12]
tree = BVHTree.FromPolygons(skin,triangles,all_triangles=True)
horse_group_names = {g.index:g.name for g in horse.vertex_groups}

def surface_weights(p):
    q,normal,index,distance = tree.find_nearest(p)
    ids = triangles[index]
    a,b,c = (skin[i] for i in ids)
    v0,v1,v2 = b-a,c-a,q-a
    d00,d01,d11 = v0.dot(v0),v0.dot(v1),v1.dot(v1)
    den = d00*d11-d01*d01
    u = (d11*v2.dot(v0)-d01*v2.dot(v1))/den
    v = (d00*v2.dot(v1)-d01*v2.dot(v0))/den
    factors = np.maximum((1-u-v,u,v),0)
    factors /= factors.sum()
    w = {}
    for i,factor in zip(ids,factors):
        for g in horse.data.vertices[i].groups:
            name = horse_group_names[g.group]
            if name in rig.pose.bones and not any(k in name for k in ('Leg','Shoulder','FF','IK','Pole')):
                w[name] = w.get(name,0)+float(factor)*g.weight
    total = sum(w.values())
    return {name:value/total for name,value in w.items()} if total>.001 else {'Torso3':1}

def project(p):
    q,n,_,d = tree.find_nearest(p)
    if d<.095 and (p-q).dot(n)<CFG['surface_clearance_m']:
        p = q+n*CFG['surface_clearance_m']
    return p

def add(p,w,label):
    points.append(p)
    weights.append(w)
    regions.append(label)
    return len(points)-1

def mapped_uv(ids,body=True):
    if not body:
        return
    return {'Fabric UV': [(points[i].x*2,(points[i].y+points[i].z)*2) for i in ids],
            'Emblem UV':[(.5+(points[i].y+.54)/.43,.5+(points[i].z-.95)/.43) for i in ids],
            'Jerusalem quarter UV':[(.5+(points[i].y+.54)/.81,.5+(points[i].z-.95)/1.2) for i in ids]}

body_rings = [ring]
split_pairs = []
for r in range(1,CFG['body_rows']+1):
    t = r/CFG['body_rows']
    ids = []
    for c in range(96):
        a = math.tau*c/96
        base = points[ring[c]]
        k = min(1,abs(math.sin(a/2))/.36)
        drop = k*k*(3-2*k)
        transverse = math.sin(a)
        if math.cos(a)>0:
            transverse = math.copysign(min(1,abs(transverse)/.40),transverse)
        hem = Vector((CFG['hem_width_m']*transverse,
                      (CFG['seat_edge_y_m']+CFG['hem_front_y_m'])/2+
                      (CFG['seat_edge_y_m']-CFG['hem_front_y_m'])/2*math.cos(a),
                      CFG['seat_edge_height_m']*(1-drop)+CFG['hem_height_m']*drop))
        p = base.lerp(hem,t)
        p.x += .008*math.sin(a)*math.sin(6*a+1.5*t)*t*t
        p = project(p)
        if c==48 and r>CFG['split_start_row']:
            p.x = CFG['split_width_m']/2
        # The free cloth is driven by the torso, never the underlying leg.
        blend = max(0,1-t*5)
        w = {n:v*blend for n,v in weights[ring[c]].items()}
        w['Torso3'] = w.get('Torso3',0)+(1-blend)
        if p.z>1.14:
            w = surface_weights(p)
        ids.append(add(p,w,'forepart'))
    if r>CFG['split_start_row']:
        p = points[ids[48]].copy()
        p.x = -CFG['split_width_m']/2
        duplicate = add(p,weights[ids[48]].copy(),'free right breast edge')
        split_pairs.append((ids[48],duplicate))
    else:
        duplicate = ids[48]
    previous = body_rings[-1]
    previous_dup = split_pairs[-2][1] if r>CFG['split_start_row']+1 else previous[48]
    for c in range(96):
        d = (c+1)%96
        top_c,top_d,bottom_c,bottom_d = previous[c],previous[d],ids[c],ids[d]
        if c==48:
            top_c,bottom_c = previous_dup,duplicate
        # Winding is checked and recalculated on the private derived garment.
        f = (top_c,bottom_c,bottom_d,top_d)
        faces.append(f)
        uvs.append(mapped_uv(f))
    body_rings.append(ids)

def make(name,pts,fs,ws,uvdata,mat,thickness):
    data = bpy.data.meshes.new(name+' mesh')
    data.from_pydata(pts,[],fs)
    data.update()
    obj = bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.parent = rig
    obj.matrix_parent_inverse = rig.matrix_world.inverted()
    obj.matrix_world = Matrix.Identity(4)
    data.materials.append(mat)
    for label in ('Fabric UV','Emblem UV','Jerusalem quarter UV'):
        layer = data.uv_layers.new(name=label)
        for f,values in zip(data.polygons,uvdata):
            for li,uv in zip(f.loop_indices,values[label]):
                layer.data[li].uv = uv
    for i,w in enumerate(ws):
        for name,v in w.items():
            if v>1e-8:
                g = obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
                g.add([i],v,'REPLACE')
    for f in data.polygons:
        f.use_smooth = True
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(data)
    bm.free()
    arm = obj.modifiers.new('Horse anatomical cloth targets','ARMATURE')
    arm.object = rig
    arm.use_deform_preserve_volume = next(m.use_deform_preserve_volume for m in horse.modifiers if m.type=='ARMATURE')
    solid = obj.modifiers.new('Textile shell','SOLIDIFY')
    solid.thickness = thickness
    solid.offset = 0
    return obj

obj = make('Crusader R4 | sewn neck and split forepart',points,faces,weights,uvs,
           old_front.data.materials[0],CFG['cloth_thickness_m'])
for name,ids in [('R4 neck-to-body shared seam',collar),
                 ('R4 free breast lips',[i for pair in split_pairs for i in pair]),
                 ('R4 forepart hem',body_rings[-1])]:
    group = obj.vertex_groups.new(name=name)
    group.add(ids,1,'REPLACE')
pin = obj.vertex_groups.new(name='R4 cloth attachment')
for i,p in enumerate(points):
    if regions[i]=='retained upper neck':
        w = 1.0
    else:
        w = max(0,min(1,(p.z-1.14)/.20))
    if w:
        pin.add([i],w,'REPLACE')
obj['construction'] = 'Single welded neck/forepart; lower front has duplicated boundary, no cross-split springs'
obj['source_checkpoint'] = 'R3 retained hidden, unchanged'
obj['cloth_status'] = 'Static construction; isolated native gallop bake is separate evidence'

# Preserve implied mail only as a narrow, equally split lower lining. Do not
# leave the former continuous front layer bridging the new opening.
mail_ids = sorted({i for ring in body_rings[-4:] for i in ring if points[i].z<.70}|
                  {b for a,b in split_pairs[-4:]})
remap = {old:new for new,old in enumerate(mail_ids)}
mail_points = []
for i in mail_ids:
    p = points[i].copy()
    p.x -= math.copysign(.007,p.x) if abs(p.x)>.02 else 0
    p.y += .007 if p.y<-.85 else 0
    p.z -= CFG['mail_hem_extension_m']
    mail_points.append(p)
mf,mu = [],[]
for f,uv in zip(faces,uvs):
    if all(i in remap for i in f):
        mf.append(tuple(remap[i] for i in f))
        mu.append(uv)
mail = make('Crusader R4 | split implied mail hem',mail_points,mf,[weights[i] for i in mail_ids],
            mu,bpy.data.objects['Mounted front mail trapper'].data.materials[0],.004)
for name in (neck.name,old_front.name,'Mounted front mail trapper'):
    bpy.data.objects[name].hide_render = True
    bpy.data.objects[name].hide_viewport = True

# The replacement breast cloth occupies space formerly crossed by the tack.
# Fit a private derived strap copy, keeping the original R3 mesh untouched.
bpy.context.view_layer.update()
ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
ev_mesh = ev.to_mesh()
ev_mesh.calc_loop_triangles()
garment_tree = BVHTree.FromPolygons([ev.matrix_world@v.co for v in ev_mesh.vertices],
                                  [tuple(t.vertices) for t in ev_mesh.loop_triangles],all_triangles=True)
ev.to_mesh_clear()
original_tack = bpy.data.objects['Crusader R3 | cloth-cleared bridle 02']
tack = original_tack.copy()
tack.data = original_tack.data.copy()
tack.name = 'Crusader R4 | forepart-cleared straps'
scene.collection.objects.link(tack)
tack.hide_viewport = False
tack.hide_set(False)
inverse = tack.matrix_world.inverted()
moved,max_tack_delta = 0,0
for vertex in tack.data.vertices:
    p = tack.matrix_world@vertex.co
    initial = p.copy()
    if p.y>-.13 or p.z<.85:
        continue
    for _ in range(4):
        q,n,_,distance = garment_tree.find_nearest(p)
        if distance>.08:
            break
        outward = q-Vector((0,-.62,1.22))
        if n.dot(outward)<0:
            n = -n
        signed = (p-q).dot(n)
        if signed>=.018:
            break
        p += n*(.018-signed)
    delta = (p-initial).length
    if delta>1e-6:
        vertex.co = inverse@p
        moved += 1
        max_tack_delta = max(max_tack_delta,delta)
original_tack.hide_render = True
original_tack.hide_viewport = True
tack['purpose'] = 'Derived strap clearance for changed forepart, original R3 mesh retained'

# Disabled native cloth is explicit, never an accidental live render dependency.
cloth = obj.modifiers.new('R4 native cloth - bake before motion review','CLOTH')
cloth.show_viewport = cloth.show_render = False
bpy.context.view_layer.objects.active = obj
bpy.ops.object.modifier_move_up(modifier=cloth.name)
cloth.settings.vertex_group_mass = pin.name
cloth.settings.quality = 12
cloth.settings.mass = .15
cloth.settings.tension_stiffness = 25
cloth.settings.compression_stiffness = 25
cloth.settings.shear_stiffness = 15
cloth.settings.bending_stiffness = .35
cloth.settings.air_damping = 8
cloth.settings.pin_stiffness = 10
cloth.settings.tension_damping = 10
cloth.settings.compression_damping = 10
cloth.settings.shear_damping = 10
cloth.settings.bending_damping = 2
cloth.collision_settings.use_collision = True
cloth.collision_settings.distance_min = .012
cloth.collision_settings.collision_quality = 8
cloth.collision_settings.use_self_collision = True
cloth.collision_settings.self_distance_min = .006
cloth.show_viewport = cloth.show_render = False
bpy.context.view_layer.update()
scene.render.image_settings.file_format = 'PNG'
scene.render.film_transparent = True
path = OUT/(STYLE+'_neckline_split_r4.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(path))
assert sha(SOURCE)==EXPECTED[STYLE]
(OUT/'build_receipt.json').write_text(json.dumps({'state':'PROPOSED','style':STYLE,
    'source_sha256':sha(SOURCE),'candidate_sha256':sha(path),'settings':CFG,
    'new_object':obj.name,'vertices':len(points),'faces':len(faces),
    'shared_collar_vertices':len(collar),'split_pairs':split_pairs,
    'body_ring_ids':body_rings,'retained_upper_neck_vertices':sum(x=='retained upper neck' for x in regions),
    'new_mail_vertices':len(mail_points),
    'derived_tack_fit':{'moved_vertices':moved,'maximum_delta_m':max_tack_delta},
    'coverage':'New connected static construction, no live cloth enabled, no sprite export/install'},indent=2))
print('R4 BUILT',STYLE,len(points),len(faces),flush=True)
