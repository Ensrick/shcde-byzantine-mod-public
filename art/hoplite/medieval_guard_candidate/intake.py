"""Prove donor selection and measure target rest anatomy before fitting."""
import sys,json,math
from pathlib import Path
import bpy,bmesh
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path[:0]=[str(HERE),str(HERE.parent/'actions'),str(HERE.parent/'sprites'),str(HERE.parent/'gear')]
import b1_common as b1
import b2_common as b2
import b3_common
import render_sprites as rs
import materials

rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
report={'rig_world':list(map(list,rig.matrix_world)),
        'bones':{b.name:{'head':list(b.head_local),'tail':list(b.tail_local)} for b in rig.data.bones},'objects':[]}
for obj in list(bpy.data.objects):
    if obj.type!='MESH':continue
    rows=[]
    for index,mat in enumerate(obj.data.materials):
        ids={i for p in obj.data.polygons if p.material_index==index for i in p.vertices}
        if not ids:continue
        pts=[obj.data.vertices[i].co for i in ids]
        rows.append({'index':index,'material':mat.name if mat else None,'vertices':len(ids),
                     'bbox':[[min(p[a] for p in pts) for a in range(3)],[max(p[a] for p in pts) for a in range(3)]]})
    report['objects'].append({'name':obj.name,'hidden':obj.hide_render,'materials':rows,'groups':[g.name for g in obj.vertex_groups],
                              'modifiers':[(m.name,m.type) for m in obj.modifiers]})
(HERE/'target_probe.json').write_text(json.dumps(report,indent=2),encoding='utf-8')

with bpy.data.libraries.load(str(HERE/'source/guard_imported.blend'),link=False) as (src,dst):dst.objects=['Char']
donor=dst.objects[0];bpy.context.scene.collection.objects.link(donor)
bpy.context.view_layer.update()
materials.apply(donor)
probe=json.loads((HERE/'donor_probe.json').read_text(encoding='utf-8'))['objects'][0]
components={c['id']:c for c in probe['components']}
selected=[p.index for p in donor.data.polygons if p.material_index in (3,5) or p.index in set(components[1]['face_ids'])]
assert len(selected)==7484+60360+468
part=donor.copy();part.data=donor.data.copy();part.name='Guard_Selected_Torso';bpy.context.scene.collection.objects.link(part)
bm=bmesh.new();bm.from_mesh(part.data);bm.faces.ensure_lookup_table()
chosen=set(selected);bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.index not in chosen],context='FACES')
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
bm.to_mesh(part.data);bm.free()
part.data.transform(part.matrix_basis);part.matrix_world=Matrix.Identity(4)
part.data.transform(Matrix.Diagonal((.34,.34,.34,1)))
donor.data.transform(donor.matrix_basis);donor.matrix_world=Matrix.Identity(4)
donor.data.transform(Matrix.Diagonal((.34,.34,.34,1)))
for obj in list(bpy.data.objects):
    if obj.type=='MESH':obj.hide_render=obj not in (donor,part)
cfg=json.loads((HERE.parent/'sprites/candidates/sleeve_match/sprite_config.candidate.json').read_text(encoding='utf-8'))
rs.setup_render(cfg,16)
scene=bpy.context.scene;scene.render.resolution_x=640;scene.render.resolution_y=800;scene.render.resolution_percentage=100
cam=bpy.data.objects.new('Guard_Intake_Camera',bpy.data.cameras.new('Guard_Intake_Camera'))
scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=2.05
out=HERE/'selection_proof';out.mkdir(exist_ok=True)
for name,obj,az in [('source_front',donor,0),('selected_front',part,0),('selected_side',part,90),('selected_back',part,180)]:
    donor.hide_render=obj!=donor;part.hide_render=obj!=part
    target=Vector((0,0,.9));a=math.radians(az)
    cam.location=target+Vector((3*math.sin(a),-3*math.cos(a),.15))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
(HERE/'selection.json').write_text(json.dumps({'source_faces':selected,'retained_face_count':len(selected),'retained_vertex_count':len(part.data.vertices),'regions':['torso and belt: material 5','shoulder armor: material 3','lower mail skirt: component 1, material 1'],'excluded':['source skin/head','helmet','vambraces','boots','upper-arm mail','hood']},indent=2),encoding='utf-8')
print('## Selection',len(selected),'faces',len(part.data.vertices),'vertices; target anatomy measured',flush=True)
