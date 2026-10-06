"""Close-hanging forepart, a clasped ventral neck seam and plain hood copies."""
import hashlib
import json
import math
import sys
from pathlib import Path
import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE/'settings.json').read_text())
source, out = map(Path, sys.argv[sys.argv.index('--')+1:][:2])
style = sys.argv[sys.argv.index('--')+3]
expected = {'templar': '2ac168b00d4721db590f7bd7548db517816e2fddf8f65c912a210f12ed792eae',
            'jerusalem': '5d1bf26bcbeac7419605c5112c79df480cdbb0beaa9228ce8683ef65c0445eea'}
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)==expected[style]
out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
rig = bpy.data.objects['AnimalArmature']
horse = bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
old = bpy.data.objects['Crusader R4 | sewn neck and split forepart']
receipt = json.loads((source.parent/'build_receipt.json').read_text())
for o in scene.objects:
    if not o.hide_render:
        o.hide_viewport=False
        o.hide_set(False)
bpy.context.view_layer.update()

def copy_object(o, name):
    n=o.copy()
    n.data=o.data.copy()
    n.name=name
    scene.collection.objects.link(n)
    n.hide_render=n.hide_viewport=False
    n.hide_set(False)
    o.hide_render=o.hide_viewport=True
    return n

horse.data.calc_loop_triangles()
skin=[horse.matrix_world@v.co for v in horse.data.vertices]
triangles=[tuple(t.vertices) for t in horse.data.loop_triangles
           if min(skin[i].z for i in t.vertices)>.83 and max(skin[i].y for i in t.vertices)<.12]
tree=BVHTree.FromPolygons(skin,triangles,all_triangles=True)
group_names={g.index:g.name for g in horse.vertex_groups}

def surface_weights(p):
    q,n,j,d=tree.find_nearest(p)
    ids=triangles[j]
    a,b,c=(skin[i] for i in ids)
    v0,v1,v2=b-a,c-a,q-a
    d00,d01,d11=v0.dot(v0),v0.dot(v1),v1.dot(v1)
    den=d00*d11-d01*d01
    u=(d11*v2.dot(v0)-d01*v2.dot(v1))/den
    v=(d00*v2.dot(v1)-d01*v2.dot(v0))/den
    factors=np.maximum((1-u-v,u,v),0)
    factors/=sum(factors)
    result={}
    for i,f in zip(ids,factors):
        for g in horse.data.vertices[i].groups:
            name=group_names[g.group]
            if name in rig.pose.bones and not any(k in name for k in ('Leg','Shoulder','FF','IK','Pole')):
                result[name]=result.get(name,0)+float(f)*g.weight
    total=sum(result.values())
    return {n:w/total for n,w in result.items()} if total>.001 else {'Torso3':1}

def project(p):
    q,n,j,d=tree.find_nearest(p)
    if d<.12 and (p-q).dot(n)<CFG['surface_clearance_m'] and p.z>.82:
        return q+n*CFG['surface_clearance_m']
    return p

points=[v.co.copy() for v in old.data.vertices]
groups={g.index:g.name for g in old.vertex_groups}
weights=[{groups[g.group]:g.weight for g in v.groups} for v in old.data.vertices]
faces=[list(f.vertices) for f in old.data.polygons]
uvs=[{l.name:[tuple(l.data[i].uv) for i in f.loop_indices] for l in old.data.uv_layers}
     for f in old.data.polygons]
rows=receipt['body_ring_ids']
collar=rows[0]
body_ids=set(i for r in rows[1:] for i in r)
body_ids.update(b for a,b in receipt['split_pairs'])
old_split=dict(receipt['split_pairs'])
bone_names=set(rig.pose.bones.keys())
for r,row in enumerate(rows[1:],1):
    t=r/(len(rows)-1)
    s=min(1,t/CFG['shoulder_spread_fraction'])
    s=s*s*(3-2*s)
    for c,i in enumerate(row):
        a=math.tau*c/96
        drop=min(1,abs(math.sin(a/2))/.36)
        drop=drop*drop*(3-2*drop)
        transverse=math.sin(a)
        if math.cos(a)>0:
            transverse=math.copysign(min(1,abs(transverse)/.40),transverse)
        hem=Vector((CFG['hem_width_m']*transverse,
                    (CFG['seat_edge_y_m']+CFG['hem_front_y_m'])/2+
                    (CFG['seat_edge_y_m']-CFG['hem_front_y_m'])/2*math.cos(a),
                    CFG['seat_edge_height_m']*(1-drop)+CFG['hem_height_m']*drop))
        base=old.data.vertices[collar[c]].co
        # A shoulder-width upper transition followed by vertical curtains,
        # not the R4 neck-to-expanding-ellipse cone.
        p=Vector((base.x*(1-s)+hem.x*s,base.y*(1-s)+hem.y*s,base.z*(1-t)+hem.z*t))
        p.x+=.004*math.sin(a)*math.sin(6*a)*s
        p=project(p)
        if c==48:
            p.x=(CFG['lower_split_gap_m'] if r>6 else CFG['closed_seam_gap_m'])/2
        points[i]=p
        keep={n:w for n,w in weights[i].items() if n not in bone_names}
        keep.update(surface_weights(p) if p.z>1.14 else {'Torso3':1})
        weights[i]=keep
        if i in old_split:
            j=old_split[i]
            points[j]=p.copy()
            points[j].x=-CFG['lower_split_gap_m']/2
            weights[j]=weights[i].copy()

# Follow the existing ventral centreline, not an arbitrary global vertical.
adj=[set() for _ in points]
for f in faces:
    for a,b in zip(f,f[1:]+f[:1]):
        adj[a].add(b)
        adj[b].add(a)
neck_chain=[collar[48]]
while True:
    i=neck_chain[-1]
    choices=[j for j in adj[i] if j<receipt['retained_upper_neck_vertices']
             and abs(points[j].x)<1e-5 and points[j].z>points[i].z+.0001
             and points[j].y<points[i].y and points[j].y>-1.055]
    if not choices:
        break
    neck_chain.append(min(choices,key=lambda j:(points[j]-points[i]).length))
assert len(neck_chain)>20
closed_chain=list(reversed(neck_chain))+[r[48] for r in rows[1:7]]
duplicates={}
closed_pairs=[]
for i in closed_chain:
    p=points[i].copy()
    p.x=CFG['closed_seam_gap_m']/2
    points[i]=p
    p=p.copy()
    p.x=-CFG['closed_seam_gap_m']/2
    duplicates[i]=len(points)
    points.append(p)
    weights.append(weights[i].copy())
    closed_pairs.append((i,duplicates[i]))
for f in faces:
    if sum(points[i].x for i in f)<0:
        f[:]=[duplicates.get(i,i) for i in f]

def mesh(name, pts, fs, ws, material, uvdata=None, solid=.0025):
    data=bpy.data.meshes.new(name+' mesh')
    data.from_pydata(pts,[],fs)
    data.update()
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.parent=rig
    obj.matrix_parent_inverse=rig.matrix_world.inverted()
    data.materials.append(material)
    for i,w in enumerate(ws):
        for n,v in w.items():
            if v>1e-8:
                g=obj.vertex_groups.get(n) or obj.vertex_groups.new(name=n)
                g.add([i],v,'REPLACE')
    if uvdata:
        for label in old.data.uv_layers.keys():
            uv=data.uv_layers.new(name=label)
            for f,values in zip(data.polygons,uvdata):
                for j,value in zip(f.loop_indices,values[label]):
                    uv.data[j].uv=value
    for f in data.polygons:
        f.use_smooth=True
    bm=bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(data)
    bm.free()
    arm=obj.modifiers.new('Original horse LBS binding','ARMATURE')
    arm.object=rig
    arm.use_deform_preserve_volume=False
    if solid:
        s=obj.modifiers.new('Textile shell','SOLIDIFY')
        s.thickness=solid
        s.offset=0
    return obj

for f,values in zip(faces,uvs):
    if any(i in body_ids for i in f):
        values['Fabric UV']=[(points[i].x*2,(points[i].y+points[i].z)*2) for i in f]
        values['Emblem UV']=[(.5+(points[i].y+.52)/.43,.5+(points[i].z-.95)/.43) for i in f]
        values['Jerusalem quarter UV']=[(.5+(points[i].y+.52)/.72,.5+(points[i].z-.95)/1.2) for i in f]
obj=mesh('Crusader R5 | close forepart and clasped neck',points,faces,weights,old.data.materials[0],uvs)
old.hide_render=old.hide_viewport=True
obj['construction']='Close-hanging breast drape; 2 mm clasped ventral neck seam, 12 mm free lower split'
obj['motion_status']='Static fit only; native cloth/binding of clasped lips must be reviewed before motion export'
for name,ids in (('R5 clasped ventral lips',[i for pair in closed_pairs for i in pair]),
                 ('R5 free lower breast lips',[i for pair in receipt['split_pairs'] for i in pair]),
                 ('R5 reshaped forepart',sorted(body_ids))):
    g=obj.vertex_groups.new(name=name)
    g.add(ids,1,'REPLACE')

# Derive the lining from the new hem; the old wider lining stays hidden.
mail_ids=sorted({i for row in rows[-4:] for i in row if points[i].z<.70}|
                {b for a,b in receipt['split_pairs'][-4:]})
remap={i:j for j,i in enumerate(mail_ids)}
mail_points=[]
for i in mail_ids:
    p=points[i].copy()
    p.x-=math.copysign(.007,p.x) if abs(p.x)>.02 else 0
    p.y+=.007 if p.y<-.75 else 0
    p.z-=.05
    mail_points.append(p)
mail_faces=[tuple(remap[i] for i in f) for f in faces if all(i in remap for i in f)]
mail_uvs=[uv for f,uv in zip(faces,uvs) if all(i in remap for i in f)]
old_mail=bpy.data.objects['Crusader R4 | split implied mail hem']
mail=mesh('Crusader R5 | close split mail hem',mail_points,mail_faces,[weights[i] for i in mail_ids],
          old_mail.data.materials[0],mail_uvs,.004)
old_mail.hide_render=old_mail.hide_viewport=True

hood=copy_object(bpy.data.objects['Crusader R3 | poll brow cheek cloth hood'],
                 'Crusader R5 | plain head cloth hood')
hood.data.materials[0]=hood.data.materials[0].copy()
hood.data.materials[0].name='Crusader R5 | head cloth without emblem | '+style
for d in hood.data.uv_layers['Emblem UV'].data:
    d.uv=(-2,-2)
hood['head_emblem']='Removed on this copy; flank and rider print materials unchanged'

# Narrow seam piping follows both lips; original neck coordinates elsewhere
# and the original hood eye openings are retained.
trim_pts,trim_fs,trim_ws=[],[],[]
for side in (1,-1):
    first=len(trim_pts)
    for a,b in closed_pairs:
        i=a if side>0 else b
        p=points[i]
        q,n,j,d=tree.find_nearest(p)
        if n.y>0:
            n=-n
        for x in (0,.0045):
            trim_pts.append(p+Vector((side*x,0,0))+n*.0018)
            trim_ws.append({k:v for k,v in weights[i].items() if k in bone_names})
    for k in range(len(closed_pairs)-1):
        i=first+2*k
        trim_fs.append((i,i+1,i+3,i+2))
plain=hood.data.materials[0].copy()
plain.name='Crusader R5 | turned seam binding | '+style
for n in plain.node_tree.nodes:
    if n.type=='MIX_RGB' and n.inputs[0].is_linked:
        for link in list(n.inputs[0].links):
            plain.node_tree.links.remove(link)
        n.inputs[0].default_value=0
trim=mesh('Crusader R5 | neck seam turned lips',trim_pts,trim_fs,trim_ws,plain,solid=.001)

brass=bpy.data.materials.new('Crusader R5 | aged brass neck clasps')
brass.use_nodes=True
bsdf=brass.node_tree.nodes.get('Principled BSDF')
bsdf.inputs['Base Color'].default_value=(.32,.19,.065,1)
bsdf.inputs['Metallic'].default_value=.8
bsdf.inputs['Roughness'].default_value=.36
cp,cf,cw=[],[],[]
centers=[]
seam_points=[(points[a]+points[b])/2 for a,b in closed_pairs]
lengths=np.r_[0,np.cumsum([(b-a).length for a,b in zip(seam_points,seam_points[1:])])]
for distance in np.linspace(lengths[-1]*.08,lengths[-1]*.92,CFG['clasp_count']):
    k=min(len(lengths)-2,max(0,int(np.searchsorted(lengths,distance)-1)))
    t=(distance-lengths[k])/(lengths[k+1]-lengths[k])
    p=seam_points[k].lerp(seam_points[k+1],float(t))
    tangent=(seam_points[k+1]-seam_points[k]).normalized()
    normal=Vector((1,0,0)).cross(tangent).normalized()
    if normal.y>0:
        normal=-normal
    p+=normal*.007
    w={n:weights[closed_pairs[k][0]].get(n,0)*(1-t)+weights[closed_pairs[k+1][0]].get(n,0)*t for n in bone_names}
    i=len(cp)
    for z in (-1,1):
        for y,x in ((-1,-1),(-1,1),(1,1),(1,-1)):
            cp.append(p+Vector((x*CFG['clasp_width_m']/2,0,0))+
                      tangent*y*CFG['clasp_length_m']/2+normal*z*CFG['clasp_thickness_m']/2)
            cw.append(w)
    cf.extend(tuple(i+j for j in face) for face in ((0,3,2,1),(4,5,6,7),(0,1,5,4),
                                                   (1,2,6,5),(2,3,7,6),(3,0,4,7)))
    centers.append(list(p))
clasps=mesh('Crusader R5 | five ventral neck clasps',cp,cf,cw,brass,solid=0)
bevel=clasps.modifiers.new('Soft clasp edges','BEVEL')
bevel.width=.001
bevel.segments=2

# Keep the bridle, reins, girth and rear tack unchanged. Mask just the three
# connected breast-band islands that the changed cloth covers/cuts through.
# Trials B/C (vertex inflation and local surface transport) pinched these bands.
tack=copy_object(bpy.data.objects['Crusader R4 | forepart-cleared straps'],
                 'Crusader R5 | retained neck and breast tack')
from collections import defaultdict
tp=[tack.matrix_world@v.co for v in tack.data.vertices]
by_key=defaultdict(list)
for i,p in enumerate(tp):
    by_key[tuple(round(v,5) for v in p)].append(i)
adj=[set() for _ in tp]
for ids in by_key.values():
    for i in ids:
        adj[i].update(ids)
for edge in tack.data.edges:
    a,b=edge.vertices
    adj[a].add(b)
    adj[b].add(a)
seen=set()
remove=[]
for i in range(len(tp)):
    if i in seen:
        continue
    stack=[i]
    seen.add(i)
    ids=[]
    while stack:
        j=stack.pop()
        ids.append(j)
        for k in adj[j]:
            if k not in seen:
                seen.add(k)
                stack.append(k)
    p=np.array([tp[j][:] for j in ids])
    if len(ids) in (124,312,40) and p[:,1].max()<-.30 and p[:,1].min()>-.95 and p[:,2].min()>1:
        remove.extend(ids)
assert len(remove)==476, 'Three anatomically identified breast-band islands only'
bm=bmesh.new()
bm.from_mesh(tack.data)
bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm,geom=[bm.verts[i] for i in remove],context='VERTS')
bm.to_mesh(tack.data)
bm.free()
tack['purpose']='Retained source bridle/reins/girth; three breast-band islands covered by barding are masked on this copy only'
scene.render.film_transparent=True
bpy.context.view_layer.update()
path=out/(style+'_close_clasped_barding_r5.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(path))
assert sha(source)==expected[style]
(out/'build_receipt.json').write_text(json.dumps({'state':'PROPOSED','style':style,
    'source_sha256':sha(source),'candidate_sha256':sha(path),'settings':CFG,
    'new_object':obj.name,'vertices':len(points),'faces':len(faces),'body_ring_ids':rows,
    'lower_split_pairs':receipt['split_pairs'],'closed_seam_pairs':closed_pairs,
    'clasp_centers':centers,'clasp_count':len(centers),
    'selection_counts':{'reshaped_body':len(body_ids),'neck_seam':len(neck_chain),
                        'plain_head':len(hood.data.vertices),'hem_lining':len(mail_points)},
    'tack_fit':{'covered_source_breast_vertices_masked':len(remove),
                'retained_tack_vertex_displacement_m':0,'added_circumferential_bands':0},
    'coverage':'Static garment fitting and clasp geometry only; no new animation, sprite export or installation'},indent=2))
print('R5 BUILT',style,len(points),len(faces),len(neck_chain),len(centers),flush=True)
