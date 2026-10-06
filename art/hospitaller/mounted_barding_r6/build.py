"""Tuck the forepart under the saddle; fit rear cloth to native rump sections."""
import hashlib
import json
import math
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

here=Path(__file__).resolve().parent
cfg=json.loads((here/'settings.json').read_text())
source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
style=sys.argv[sys.argv.index('--')+3]
expected={'templar':'740ea61d224d70ebdc7cb826a4a3eadbb9846a54935079fb51c2b96e12af2a63',
          'jerusalem':'337b7980049e87291e894ff746bca1f3c80f5da002bb0066734ad088b43063ac'}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)==expected[style]
out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene
horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
for o in scene.objects:
    if not o.hide_render:
        o.hide_set(False)
        o.hide_viewport=False
bpy.context.view_layer.update()
skin=[horse.matrix_world@v.co for v in horse.data.vertices]
adj=[set() for _ in skin]
for e in horse.data.edges:
    a,b=e.vertices
    adj[a].add(b)
    adj[b].add(a)
parts=[]
seen=set()
for i in range(len(skin)):
    if i in seen:
        continue
    stack=[i]
    seen.add(i)
    ids=set()
    while stack:
        j=stack.pop()
        ids.add(j)
        for k in adj[j]:
            if k not in seen:
                seen.add(k)
                stack.append(k)
    parts.append(ids)
torso=set().union(*(p for p in parts if len(p) in (987,365)))
assert len(torso)==1352
horse.data.calc_loop_triangles()
fs=[tuple(t.vertices) for t in horse.data.loop_triangles if set(t.vertices).issubset(torso)]
tree=BVHTree.FromPolygons(skin,fs,all_triangles=True)
# The human-authored horse has separate upper-leg/haunch islands. The torso-only
# fit in trial B let those visible muscles through the rear cloth.
envelope_faces=[tuple(t.vertices) for t in horse.data.loop_triangles
                if min(skin[i].z for i in t.vertices)>.85 and
                min(skin[i].y for i in t.vertices)>-.50]
rear_tree=BVHTree.FromPolygons(skin,envelope_faces,all_triangles=True)
full_tree=BVHTree.FromPolygons(skin,[tuple(t.vertices) for t in horse.data.loop_triangles],all_triangles=True)

def copy_object(name,new_name):
    old=bpy.data.objects[name]
    new=old.copy()
    new.data=old.data.copy()
    new.name=new_name
    scene.collection.objects.link(new)
    new.hide_render=new.hide_viewport=False
    new.hide_set(False)
    old.hide_render=old.hide_viewport=True
    return old,new

def body_width(y,z=1.10,envelope=None):
    envelope=envelope or tree
    values=[]
    # The rear barrel tapers upward into the tail root. One fixed-height ray
    # missed it in trial A; find the widest actual torso section instead.
    for height in np.linspace(.40,1.45,43):
        for sign in (-1,1):
            q,n,j,d=envelope.ray_cast((sign*.6,y,float(height)),(-sign,0,0),1)
            if q:
                values.append(abs(q.x))
    assert values, ('No torso side section',y,z)
    return max(values)

front_old,front=copy_object('Crusader R5 | close forepart and clasped neck',
                           'Crusader R6 | saddle-tucked forepart and clasped neck')
front_before=[v.co.copy() for v in front.data.vertices]
inverse=front.matrix_world.inverted()
for v in front.data.vertices:
    p=front.matrix_world@v.co
    t=max(0,min(1,(p.y-cfg['front_tuck_start_y_m'])/
                     (cfg['front_tuck_full_y_m']-cfg['front_tuck_start_y_m'])))
    t=t*t*(3-2*t)
    if not t:
        continue
    target=p.copy()
    if p.z>=.86:
        center=Vector((0,p.y,1.10))
        direction=Vector((p.x,0,p.z-1.10)).normalized()
        q,n,j,d=full_tree.ray_cast(center+direction,-direction,1.5)
        if q:
            target=q+direction*cfg['under_saddle_clearance_m']
    else:
        width=body_width(p.y,envelope=full_tree)+cfg['rear_side_clearance_m']
        target.x=math.copysign(min(abs(p.x),width),p.x)
    v.co=inverse@p.lerp(target,t)
front.data.update()
front['fit']='Horse-surface fitting with concealed under-pad relief; R5 throat and split protected'

# Forepart lining follows the hem's local displacement, not a second new scale.
mail_old,front_mail=copy_object('Crusader R5 | close split mail hem',
                              'Crusader R6 | saddle-tucked front split mail hem')
old_front_tree=BVHTree.FromPolygons([front_old.matrix_world@v.co for v in front_old.data.vertices],
                                  [tuple(f.vertices) for f in front_old.data.polygons])
for v in front_mail.data.vertices:
    p=front_mail.matrix_world@v.co
    q,n,j,d=old_front_tree.find_nearest(p)
    ids=list(front_old.data.polygons[j].vertices)
    nearest=min(ids,key=lambda i:(front_old.matrix_world@front_before[i]-p).length)
    # Both objects are in the metre-world frame; only the linear transform acts
    # on a displacement vector (translation must not be applied).
    delta=front.matrix_world.to_3x3()@(front.data.vertices[nearest].co-front_before[nearest])
    v.co=front_mail.matrix_world.inverted()@(p+delta)
front_mail.data.update()

rear_old,rear=copy_object('Mounted rear cloth caparison','Crusader R6 | rump-fitted rear cloth')
rear_mail_old,rear_mail=copy_object('Mounted rear mail trapper','Crusader R6 | rump-fitted rear mail')
rows,cols=cfg['rear_rows'],cfg['rear_columns']
assert len(rear.data.vertices)==(rows+1)*(cols+1)
profiles=[]
misses=0
for r in range(rows+1):
    y=cfg['rear_start_y_m']+(cfg['rear_end_y_m']-cfg['rear_start_y_m'])*r/rows
    width=body_width(y,envelope=full_tree)
    back_top=rear_tree.ray_cast((0,y,2),(0,0,-1),1.3)[0]
    assert back_top is not None
    row=[]
    for c in range(cols+1):
        t=-1+2*c/cols
        s=abs(t)
        sign=-1 if t<0 else 1
        base=Vector((0,y,max(cfg['rear_arc_base_z_m'],back_top.z-.15)))
        angle=min(1,s/cfg['rear_arc_side_fraction'])*math.pi/2
        direction=Vector((sign*math.sin(angle),0,math.cos(angle)))
        q,n,j,d=rear_tree.ray_cast(base+direction,-direction,1.5)
        if q is None:
            q,n,j,d=rear_tree.find_nearest(base+direction*.18)
            misses+=1
        if n.dot(direction)<0:
            n=-n
        clearance=cfg['under_saddle_clearance_m'] if y<.22 else cfg['rear_skin_clearance_m']
        top=q+n*clearance
        # A tight rump arc, then a vertical gravity-hanging curtain. The taper
        # follows the horse; no uniform shrink of the crosses or saddle.
        if s<=cfg['rear_arc_side_fraction']:
            p=top
        else:
            f=(s-cfg['rear_arc_side_fraction'])/(1-cfg['rear_arc_side_fraction'])
            old_hem=rear_old.matrix_world@rear_old.data.vertices[r*(cols+1)+(0 if sign<0 else cols)].co
            target=Vector((sign*(width+cfg['rear_side_clearance_m']+
                                  .004*math.sin(y*24+f*.7)*f),y,old_hem.z))
            p=top.lerp(target,f)
            spread=min(1,f/.15)
            spread=spread*spread*(3-2*spread)
            p.x=top.x*(1-spread)+target.x*spread
        row.append(p)
        i=r*(cols+1)+c
        rear.data.vertices[i].co=rear.matrix_world.inverted()@p
        lining=p.copy()
        if s<=cfg['rear_arc_side_fraction']:
            lining=q+n*.005
        else:
            lining.x-=sign*.006
            lining.z-=.055*f
        rear_mail.data.vertices[i].co=rear_mail.matrix_world.inverted()@lining
    profiles.append({'y':y,'native_width_m':width,'cloth_top_z_m':row[cols//2].z,
                     'side_x_m':abs(row[0].x),'side_hem_z_m':row[0].z})
rear.data.update()
rear_mail.data.update()
import bmesh
bm=bmesh.new()
bm.from_mesh(rear_mail.data)
covered=[v for v in bm.verts if (rear_mail.matrix_world@v.co).z>.80]
bmesh.ops.delete(bm,geom=covered,context='VERTS')
bm.to_mesh(rear_mail.data)
bm.free()
for obj in (rear,rear_mail):
    for loop in obj.data.loops:
        p=obj.matrix_world@obj.data.vertices[loop.vertex_index].co
        obj.data.uv_layers['Emblem UV'].data[loop.index].uv=(.5+(p.y-.325)/.43,.5+(p.z-.95)/.43)
        obj.data.uv_layers['Jerusalem quarter UV'].data[loop.index].uv=(.5+(p.y-.325)/.49,.5+(p.z-.95)/1.2)
rear['fit']='Torso and haunch envelope; 49 rump sections, closer arc and vertical side hang'
rear['motion_status']='Rest fitting only; original static bone parent preserved, not a cloth bake'
# The donor saddle intersects its own horse. A capped nearest-normal projection
# did not repair this; fit a derived underside against the actual radial layers.
blanket=bpy.data.objects['Naminoff_Gear_01']
blanket.data.calc_loop_triangles()
blanket_tree=BVHTree.FromPolygons([blanket.matrix_world@v.co for v in blanket.data.vertices],
                                [tuple(t.vertices) for t in blanket.data.loop_triangles],all_triangles=True)
saddle=bpy.data.objects['Naminoff_Gear_07']
saddle.data.calc_loop_triangles()
saddle_tree=BVHTree.FromPolygons([saddle.matrix_world@v.co for v in saddle.data.vertices],
                               [tuple(t.vertices) for t in saddle.data.loop_triangles],all_triangles=True)
def beneath_pad(p,include_saddle=False):
    if p.y<-.415 or p.y>.22 or p.z<.87:
        return False
    center=Vector((0,p.y,1.10))
    direction=(p-center).normalized()
    for gear_tree in ((blanket_tree,saddle_tree) if include_saddle else (blanket_tree,)):
        q,n,j,d=gear_tree.ray_cast(center+direction,-direction,1.5)
        if q is not None and (q-p).dot(direction)>-.002:
            return True
    return False

relief={}
for obj in (front,rear):
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    if obj==front:
        covered=[f for f in bm.faces if all((obj.matrix_world@v.co).y>-.18 and
                    (obj.matrix_world@v.co).z>.94 for v in f.verts)]
    else:
        covered=[f for f in bm.faces if beneath_pad(obj.matrix_world@f.calc_center_median(),True) or
                 sum(beneath_pad(obj.matrix_world@v.co,True) for v in f.verts)>=2]
    relief[obj.name]=len(covered)
    # Preserve vertex indices, weights and UVs, including unused checkpoint
    # vertices. The discrete cutout is hidden by gear; no live boolean is used.
    bmesh.ops.delete(bm,geom=covered,context='FACES_ONLY')
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
saddle=bpy.data.objects['Naminoff_Gear_07']
_,saddle=copy_object(saddle.name,'Crusader R6 | layered saddle underside')
front.data.calc_loop_triangles()
front_tree=BVHTree.FromPolygons([front.matrix_world@v.co for v in front.data.vertices],
                              [tuple(t.vertices) for t in front.data.loop_triangles],all_triangles=True)
saddle_deltas=[]
for v in saddle.data.vertices:
    p=saddle.matrix_world@v.co
    start=p.copy()
    if -.43<p.y<.23 and p.z>.90:
        center=Vector((0,p.y,1.10))
        direction=(p-center).normalized()
        for envelope in (full_tree,front_tree):
            q,n,j,d=envelope.ray_cast(center+direction,-direction,1.5)
            if q and (q-p).dot(direction)>-.018:
                p=q+direction*.018
        v.co=saddle.matrix_world.inverted()@p
    saddle_deltas.append((p-start).length)
saddle.data.update()
bpy.context.view_layer.update()
path=out/(style+'_saddle_rear_fit_r6.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(path))
delta=[(v.co-p).length for v,p in zip(front.data.vertices,front_before)]
(out/'build_receipt.json').write_text(json.dumps({'state':'PROPOSED','style':style,
    'source_sha256':sha(source),'candidate_sha256':sha(path),'settings':cfg,
    'torso_vertices':len(torso),'forepart_changed_vertices':sum(d>1e-7 for d in delta),
    'forepart_maximum_displacement_m':max(delta),'rear_vertices':len(rear.data.vertices),
    'rear_profiles':profiles,'rear_arc_ray_misses':misses,
    'concealed_face_relief':relief,'saddle_transform_unchanged':True,
    'saddle_underside_fit':{'moved_vertices':sum(d>1e-7 for d in saddle_deltas),
                          'maximum_displacement_m':max(saddle_deltas)},
    'visible_saddle':saddle.name,
    'new_objects':[front.name,front_mail.name,rear.name,rear_mail.name],
    'coverage':'Static saddle layering and rump fitting only; original checkpoints/closures protected, derived underside fit, no cloth bake/atlas/install'},indent=2))
assert sha(source)==expected[style]
print('R6 BUILT',style,len(torso),max(delta),misses,flush=True)
