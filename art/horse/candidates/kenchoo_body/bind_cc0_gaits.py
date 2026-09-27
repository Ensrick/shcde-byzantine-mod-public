"""Private geometry proof: transfer Kenchoo's own skin weights to the CC0 gait rig.

Run headlessly on art/horse/Horse_Gaits.blend after extract_source.py.
No production art or installed game assets are written.
"""
import bpy
import json
import math
from collections import Counter
from pathlib import Path
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent
OUT=HERE/'_work'
SOURCE=OUT/'source'/'source'/'horse.glb'

bpy.ops.import_scene.gltf(filepath=str(SOURCE))
src_rig=bpy.data.objects['Horse-rig']
src_rig.data.pose_position='REST'
rig=bpy.data.objects['AnimalArmature']
rig.data.pose_position='REST'
bpy.context.scene.frame_set(0)
body=bpy.data.objects['Object_2']
body.name='Kenchoo_Body_CC0_Gaits_PROOF'
original_matrix=[list(row) for row in body.matrix_world]

# Keep all GLB topology, UVs, vertex colours, and materials. Bake only its
# imported scene transform. Map its existing anatomical weights rather than
# calculating a new nearest-neighbour skin across close-together legs.
body.data.transform(body.matrix_world)
body.parent=None
body.matrix_world=Matrix.Identity(4)
for mod in list(body.modifiers):
    if mod.type=='ARMATURE':body.modifiers.remove(mod)

mapping={
 'Root':'Body',
 'spine.005':'Torso', 'spine.004':'Back',
 # The Kenchoo tail is shorter and hangs lower than the Quaternius tail.
 # Even Tail1-3 flings it sideways on canter. A rigid rest silhouette is safer
 # for this gait feasibility proof; independent tail follow-through is future work.
 'spine.003':'Back','spine.002':'Back','spine.001':'Back',
 'spine':'Back','spine_end':'Back',
 'spine.006':'Torso2','spine.007':'Torso3',
 'spine.008':'Neck1','spine.009':'Neck2','spine.010':'Neck3',
 'scull':'Head','ear.L':'Ear1.L','ear.R':'Ear1.R',
 'ear.L_end':'Ear4.L','ear.R_end':'Ear4.R',
}
for side in ('L','R'):
    mapping.update({
      f'front_shoulder.{side}':f'FrontShoulder.{side}',
      f'front_thigh.{side}':f'FrontUpperLeg.{side}',
      # Source has an extra foreleg segment: its shin ends at z~0.46, the
      # CC0 rig's upper leg ends there. Mapping it to CC0 lower leg tears the
      # original mesh around the source's z~0.79 joint.
      f'front_shin.{side}':f'FrontUpperLeg.{side}',
      f'front_foot.{side}':f'FrontLowerLeg.{side}',
      f'front_toe.{side}':f'FF.{side}',
      f'shoulder.{side}':f'BackShoulder.{side}',
      f'thigh.{side}':f'BackLeg.{side}',
      f'shin.{side}':f'BackUpperLeg.{side}',
      f'foot.{side}':f'BackLowerLeg.{side}',
      f'toe.{side}':f'FFB.{side}',
    })

old={g.index:g.name for g in body.vertex_groups}
unmapped=set(old.values())-set(mapping)
if unmapped:raise RuntimeError(f'Unmapped Kenchoo skin groups: {sorted(unmapped)}')
missing={n for n in mapping.values() if n not in rig.data.bones}
if missing:raise RuntimeError(f'Missing CC0 bone targets: {sorted(missing)}')
weights=[]
for v in body.data.vertices:
    by_name={}
    for w in v.groups:
        name=mapping[old[w.group]]
        by_name[name]=by_name.get(name,0.0)+w.weight
    # The source toe/hoof transition starts roughly 0.19 m above the ground,
    # while CC0's hoof bone pivots near 0.06 m. Fade upper source toe weights
    # into the CC0 lower-leg bone rather than stretching adjacent hoof edges.
    if v.co.z>0.06:
        fade=max(0.0,min(1.0,(v.co.z-0.06)/0.12))
        fade=fade*fade*(3-2*fade)
        for side in ('L','R'):
            for hoof,lower in ((f'FF.{side}',f'FrontLowerLeg.{side}'),
                               (f'FFB.{side}',f'BackLowerLeg.{side}')):
                moved=by_name.get(hoof,0.0)*fade
                if moved:
                    by_name[hoof]-=moved
                    by_name[lower]=by_name.get(lower,0.0)+moved
    weights.append(by_name)
body.vertex_groups.clear()
for name in sorted(set(mapping.values())):
    body.vertex_groups.new(name=name)
for i,ws in enumerate(weights):
    total=sum(ws.values())
    if total:
        for name,w in ws.items():
            if w>.0001:
                body.vertex_groups[name].add([i],w/total,'REPLACE')
mod=body.modifiers.new('CC0_Gait_Rig','ARMATURE')
mod.object=rig

# Source eye pieces are rigid; apply the same Head bone skin so they cannot
# remain behind during animation. The giant Icosphere is import scenery.
eyes=[]
for old_name in ('Sphere','Sphere.001'):
    obj=bpy.data.objects[old_name]
    obj.data.transform(obj.matrix_world)
    obj.parent=None
    obj.matrix_world=Matrix.Identity(4)
    for m in list(obj.modifiers):
        if m.type=='ARMATURE':obj.modifiers.remove(m)
    obj.vertex_groups.clear()
    g=obj.vertex_groups.new(name='Head')
    g.add(list(range(len(obj.data.vertices))),1.0,'REPLACE')
    arm=obj.modifiers.new('CC0_Gait_Rig','ARMATURE')
    arm.object=rig
    obj.name='Kenchoo_'+old_name
    eyes.append(obj)
bpy.data.objects['Icosphere'].hide_render=True
src_rig.hide_render=True
bpy.data.objects['Horse'].hide_render=True
rig.data.pose_position='POSE'

# Record unambiguous distal hoof subsets based on the author's actual weights.
hoof_groups={'FL':'FF.L','FR':'FF.R','HL':'FFB.L','HR':'FFB.R'}
hoof_ids={k:[] for k in hoof_groups}
for i,ws in enumerate(weights):
    if not ws:continue
    top=max(ws,key=ws.get)
    for k,g in hoof_groups.items():
        if top==g:hoof_ids[k].append(i)
if not all(hoof_ids.values()):
    raise RuntimeError(f'No original toe-weight hoof geometry: { {k:len(v) for k,v in hoof_ids.items()} }')

def points():
    dg=bpy.context.evaluated_depsgraph_get()
    ev=body.evaluated_get(dg)
    mesh=ev.to_mesh()
    pts=[ev.matrix_world @ v.co for v in mesh.vertices]
    ev.to_mesh_clear()
    return pts

def play(name):
    rig.animation_data_create().action=bpy.data.actions[name]

report={'source':str(SOURCE),'source_body_vertices':len(body.data.vertices),
        'source_matrix':original_matrix,'mapped_groups':mapping,
        'hoof_vertex_counts':{k:len(v) for k,v in hoof_ids.items()},
        'gaits':{}}
for action,first in [('Horse_Idle',0),('Horse_Walk',0),('Horse_Canter',0),('Horse_Gallop',0)]:
    play(action)
    samples=[]
    for f in range(first,first+33):
        bpy.context.scene.frame_set(f)
        pts=points()
        hooves={k:{'min_z':round(min(pts[i].z for i in ids),4),
                   'center_xyz':[round(sum(pts[i][j] for i in ids)/len(ids),4) for j in range(3)]}
                for k,ids in hoof_ids.items()}
        samples.append({'frame':f,'hooves':hooves,
                        'bbox_z':[round(min(p.z for p in pts),4),round(max(p.z for p in pts),4)]})
    report['gaits'][action]={'samples':samples,
        'lowest_hoof_z':round(min(samples[f]['hooves'][k]['min_z'] for f in range(32) for k in hoof_ids),4),
        'max_end_to_start_hoof_delta':round(max(
          math.dist(samples[0]['hooves'][k]['center_xyz'],samples[32]['hooves'][k]['center_xyz'])
          for k in hoof_ids),5)}
(OUT/'bind_metrics.json').write_text(json.dumps(report,indent=2),encoding='utf-8')

# The imported GLB images are already embedded. The upstream CC0 .blend has an
# unrelated broken optional Texture.png path; a global pack_all would fail on
# that existing image and does not improve this isolated candidate.
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'kenchoo_body_cc0_gaits_PROOF.blend'))
print('PROOF_SAVE',str(OUT/'kenchoo_body_cc0_gaits_PROOF.blend'))
print('GAIT_SUMMARY',[(n,r['lowest_hoof_z'],r['max_end_to_start_hoof_delta']) for n,r in report['gaits'].items()])
