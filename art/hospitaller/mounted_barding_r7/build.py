"""Extend the existing rear edge into two connected, tail-parted cloth panels."""
import hashlib
import json
import math
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

here=Path(__file__).resolve().parent
cfg=json.loads((here/'settings.json').read_text())
source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
style=sys.argv[sys.argv.index('--')+3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
expected={'templar':'57b73006ae07314cbb164ba958f742c866d7ab9304c1e82be2c6ad86e6c02820',
          'jerusalem':'a0e70afacc610c7e66c6c4d52338168750260990e4a190268d713534851e3878'}
assert sha(source)==expected[style]
out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene
for o in scene.objects:
    if not o.hide_render:
        o.hide_viewport=False
        o.hide_set(False)
bpy.context.view_layer.update()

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

horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
horse.data.calc_loop_triangles()
skin=[horse.matrix_world@v.co for v in horse.data.vertices]
tree=BVHTree.FromPolygons(skin,[tuple(t.vertices) for t in horse.data.loop_triangles],all_triangles=True)
old,rear=copy_object('Crusader R6 | rump-fitted rear cloth','Crusader R7 | wrapped tail-parted rear cloth')
mail_old,mail=copy_object('Crusader R6 | rump-fitted rear mail','Crusader R7 | wrapped rear mail hem')
original_count=len(rear.data.vertices)
assert original_count==2793
attach=list(range(48*57,49*57))
used=set(i for f in rear.data.polygons for i in f.vertices)
assert set(attach)<=used
base=[rear.matrix_world@rear.data.vertices[i].co for i in attach]
bm=bmesh.new()
bm.from_mesh(rear.data)
bm.verts.ensure_lookup_table()
uvs={l.name:bm.loops.layers.uv[l.name] for l in rear.data.uv_layers}
original_uv={}
for f in bm.faces:
    for l in f.loops:
        if l.vert.index in attach:
            original_uv[l.vert.index]={name:l[layer].uv.copy() for name,layer in uvs.items()}
inverse=rear.matrix_world.inverted()
rows=cfg['wrap_rows']
cols=cfg['half_columns']
center_rows={}
seam_pairs=[]
new_faces=[]
hem_lines=[]
rear_ray_hits=0

def aperture(z):
    t=max(0,min(1,(cfg['tail_opening_apex_z_m']-z)/
                  (cfg['tail_opening_apex_z_m']-cfg['tail_opening_side_z_m'])))
    return cfg['tail_opening_half_width_m']*math.sqrt(max(0,1-(1-t)**2))

for sign in (-1,1):
    bm.verts.ensure_lookup_table()
    indices=attach[:cols+1] if sign<0 else list(reversed(attach[cols:]))
    points=[rear.matrix_world@rear.data.vertices[i].co for i in indices]
    previous=[bm.verts[i] for i in indices]
    side_hem=points[0]
    for r in range(1,rows+1):
        t=r/rows
        current=[]
        for c,start in enumerate(points):
            u=c/cols
            hem_z=side_hem.z*(1-u)+cfg['inner_hem_z_m']*u
            z=start.z*(1-t)+hem_z*t
            inner=aperture(z)
            target_x=sign*(abs(side_hem.x)*(1-u)+inner*u)
            x=start.x*(1-t)+target_x*t
            if c==cols:
                x=sign*inner if inner else base[cols].x*(1-t)
            target_y=side_hem.y+(cfg['rear_wrap_maximum_y_m']-side_hem.y)*math.sin(u*math.pi/2)
            y=start.y*(1-t)+target_y*t
            p=Vector((x,y,z))
            q,n,j,d=tree.ray_cast((x,1.4,z),(0,-1,0),2)
            if q:
                low=max(0,min(1,(.80-z)/.20))
                low=low*low*(3-2*low)
                clearance=cfg['rear_clearance_m']*(1-low)+cfg['lower_clearance_m']*low
                p.y=max(p.y,q.y+clearance)
                rear_ray_hits+=1
            p.y+=cfg['fold_depth_m']*math.sin(4*math.pi*u)**2*t*max(0,1-z/1.4)
            if c==0:
                v=previous[0]
                p=start.copy()
            elif c==cols and sign>0 and not inner:
                v=center_rows[r]
                p=rear.matrix_world@v.co
            else:
                v=bm.verts.new(inverse@p)
                if c==cols and not inner:
                    center_rows[r]=v
            current.append(v)
        for c in range(cols):
            vs=[previous[c],previous[c+1],current[c+1],current[c]]
            unique=[]
            for v in vs:
                if v not in unique:
                    unique.append(v)
            if len(unique)<3:
                continue
            if sign>0:
                unique.reverse()
            f=bm.faces.new(unique)
            new_faces.append(f)
            for l in f.loops:
                p=rear.matrix_world@l.vert.co
                for name,layer in uvs.items():
                    if name=='Emblem UV':
                        l[layer].uv=(-2,-2)
                    elif name=='Jerusalem quarter UV':
                        l[layer].uv=(.5+(p.y-.325)/.49,.5+(p.z-.95)/1.2)
                    else:
                        nearest=min(range(len(points)),key=lambda k:(points[k]-p).length)
                        ref=original_uv[indices[nearest]][name]
                        l[layer].uv=(ref.x+(p.y-points[nearest].y)*1.8,
                                     ref.y+(p.z-points[nearest].z)*1.8)
            f.smooth=True
        if sign<0:
            seam_pairs.append([current[-1],None])
        else:
            seam_pairs[r-1][1]=current[-1]
        previous=current
    hem_lines.append([rear.matrix_world@v.co for v in current])

bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
bm.verts.index_update()
seam_ids=[[a.index,b.index] for a,b in seam_pairs]
wrap_ids=sorted({v.index for f in new_faces for v in f.verts})
bm.to_mesh(rear.data)
bm.free()
rear.data.update()
group=rear.vertex_groups.new(name='R7 connected back wrap')
group.add(wrap_ids,1,'REPLACE')
rear['region']='Connected cloth back; closed above tail, free centre parting to hem'
rear['motion_status']='Static fitting; original Back-bone parent retained, no cloth bake'

# Extend only the lower mail layer; the original side hem remains a checkpoint
# in the derived copy. New strips sit behind the cloth and continue below it.
mb=bmesh.new()
mb.from_mesh(mail.data)
layers={l.name:mb.loops.layers.uv[l.name] for l in mail.data.uv_layers}
mi=mail.matrix_world.inverted()
mail_new_faces=[]
for points in hem_lines:
    grid=[]
    for r in range(5):
        row=[]
        for c,p in enumerate(points):
            q=p.copy()
            q.y-=.007
            sign=-1 if p.x<0 else 1
            # Side junction needs an inward X tuck as well as an inward Y tuck;
            # retain the tail aperture at the centre end of the hem.
            q.x-=sign*.004*(1-c/cols)
            q.z+=.012-(.012+cfg['mail_drop_m'])*r/4
            row.append(mb.verts.new(mi@q))
        grid.append(row)
    for r in range(4):
        for c in range(cols):
            vs=[grid[r][c],grid[r][c+1],grid[r+1][c+1],grid[r+1][c]]
            f=mb.faces.new(vs)
            mail_new_faces.append(f)
            for l in f.loops:
                p=mail.matrix_world@l.vert.co
                for name,layer in layers.items():
                    l[layer].uv=(-2,-2) if name=='Emblem UV' else (p.x*3,p.z*3)
            f.smooth=True
bmesh.ops.recalc_face_normals(mb,faces=list(mb.faces))
mb.to_mesh(mail.data)
mb.free()
mail.data.update()
bpy.context.view_layer.update()
path=out/(style+'_rear_wrap_r7.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(path))
receipt={'state':'PROPOSED','style':style,'source_sha256':sha(source),'candidate_sha256':sha(path),
         'settings':cfg,'new_objects':[rear.name,mail.name],'original_rear_vertices':original_count,
         'attachment_indices':attach,'wrap_region_indices':wrap_ids,'new_cloth_faces':len(new_faces),
         'new_mail_faces':len(mail_new_faces),'tail_lip_pairs':seam_ids,'rear_ray_hits':rear_ray_hits,
         'coverage':'Static connected rear wrap only; R6 front and saddle preserved, no gait bake/export/install'}
(out/'build_receipt.json').write_text(json.dumps(receipt,indent=2))
assert sha(source)==expected[style]
print('R7 BUILT',style,len(new_faces),len(seam_ids),flush=True)
