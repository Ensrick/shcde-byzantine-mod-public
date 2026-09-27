"""Proof only: attach the downloaded gear to its own semantically skinned body."""
import bpy
import json
import sys
from pathlib import Path
from collections import Counter

from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path('art/horse').resolve()))
import horse_common as hc

OUT=Path(__file__).resolve().parent / '_work'
rig=bpy.data.objects['AnimalArmature']
body=bpy.data.objects['Probe_Naminoff_Body']
donor=bpy.data.objects['Horse']
donor.hide_render=True
body.hide_render=False

# Body mesh 0 has no tail. An isolated CC0 tail transplant was rejected in QA:
# its rest root misses the new rump and it whips into a broad, upright flap in
# canter. Leave tail absent in this proof and document it as a blocker.

def barycentric(p,a,b,c):
    ab,ac,ap=b-a,c-a,p-a
    d00,d01,d11=ab.dot(ab),ab.dot(ac),ac.dot(ac)
    d20,d21=ap.dot(ab),ap.dot(ac)
    den=d00*d11-d01*d01
    if abs(den)<1e-12:return (1,0,0)
    v=(d11*d20-d01*d21)/den
    w=(d00*d21-d01*d20)/den
    u=1-v-w
    raw=[max(0,x) for x in (u,v,w)]
    t=sum(raw)
    return [x/t for x in raw]

body.data.calc_loop_triangles()
faces=[tuple(t.vertices) for t in body.data.loop_triangles]
points=[v.co.copy() for v in body.data.vertices]
bvh=BVHTree.FromPolygons(points,faces,all_triangles=True)
id_to_name={g.index:g.name for g in body.vertex_groups}
bweights=[{id_to_name[w.group]:w.weight for w in v.groups} for v in body.data.vertices]

palette=[(.32,.18,.10,1),(.62,.64,.68,1),(.85,.70,.34,1),(.85,.70,.34,1),
         (.85,.70,.34,1),(.85,.70,.34,1),(.42,.24,.13,1),(.24,.16,.10,1)]
gear=[]
report=[]
for part_number in range(1,9):
    obj=bpy.data.objects[f'Horselowpoly.{part_number:03d}']
    obj.name=f'Probe_Naminoff_Gear_{part_number:02d}'
    # Bake Collada Y-up conversion before affine registration to the CC0 rig.
    obj.data.transform(obj.matrix_world)
    obj.matrix_world=Matrix.Identity(4)
    for v in obj.data.vertices:
        v.co.x=1.20*v.co.x
        v.co.y=1.17*v.co.y-.29
        v.co.z=1.12*v.co.z+.98
    obj.color=palette[part_number-1]
    obj.hide_render=False
    gear.append(obj)
    dists=[]
    region=Counter()
    for v in obj.data.vertices:
        hit,_,tri,dist=bvh.find_nearest(v.co)
        if tri is None:raise RuntimeError(f'No donor for {obj.name}:{v.index}')
        dists.append(dist)
        inds=faces[tri]
        wts=barycentric(hit,*(points[i] for i in inds))
        result={}
        for i,fraction in zip(inds,wts):
            for name,w in bweights[i].items():
                result[name]=result.get(name,0)+fraction*w
        s=sum(result.values())
        for name,w in result.items():
            if w/s>.001:
                vg=obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
                vg.add([v.index],w/s,'REPLACE')
        region[max(result,key=result.get)]+=1
    mod=obj.modifiers.new('CC0_Gait_Rig','ARMATURE')
    mod.object=rig
    dists.sort()
    report.append(dict(name=obj.name,verts=len(obj.data.vertices),
                       nearest_body_distance_median=round(dists[len(dists)//2],3),
                       nearest_body_distance_p95=round(dists[int(len(dists)*.95)],3),
                       dominant_bones=region.most_common(6)))

scene=bpy.context.scene
scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO'
scene.display.shading.color_type='OBJECT'
scene.display.shading.show_shadows=True
scene.display.shading.show_cavity=True
scene.display.shading.cavity_type='BOTH'
scene.render.resolution_x=650
scene.render.resolution_y=500
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
cam=bpy.data.objects['ProbeCam']
scene.camera=cam
cam.data.ortho_scale=3.3
at=Vector((0,-.25,1.0))
for action,frames in [('Horse_Idle_Phases',[1]),('Horse_Walk',[0,8,16]),('Horse_Canter',[0,8,16])]:
    hc.play(rig,bpy.data.actions[action])
    for frame in frames:
        scene.frame_set(frame)
        for view,offset in [('3q',(2.7,-4.3,1.8)),('side',(5,0,1.0))]:
            cam.location=at+Vector(offset)
            cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler()
            scene.render.filepath=str((OUT/f'complete_{action}_{frame:02d}_{view}.png').resolve())
            bpy.ops.render.render(write_still=True)

(OUT/'native_gear_metrics.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
bpy.ops.wm.save_as_mainfile(filepath=str((OUT/'complete_armored_probe.blend').resolve()))
print('COMPLETE_PROBE',len(gear),'gear meshes')
