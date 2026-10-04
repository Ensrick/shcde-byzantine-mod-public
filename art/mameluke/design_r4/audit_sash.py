"""Saved-scene preservation and static sash contact comparisons."""
import bpy,json,hashlib,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
sys.path.insert(0,str(R/'art/tools'));import gear_kit as gk
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def geometry(o):
    d={'co':[v.co[:] for v in o.data.vertices],'faces':[list(p.vertices) for p in o.data.polygons],
       'uvs':{l.name:[x.uv[:] for x in l.data] for l in o.data.uv_layers},
       'weights':[[[g.group,g.weight] for g in v.groups] for v in o.data.vertices],
       'groups':[g.name for g in o.vertex_groups]}
    return hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
def rigstate(o):
    return {'rest':{b.name:list(map(list,b.matrix_local)) for b in o.data.bones},
            'pose':{b.name:list(map(list,b.matrix_basis)) for b in o.pose.bones}}
m=json.loads((HERE/'sash_manifest.json').read_text());src=HERE/'_source/baseline.blend'
assert sha(src)==m['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.view_layer.update()
geo={o.name:geometry(o) for o in bpy.context.scene.objects if o.type=='MESH'}
rigs={o.name:rigstate(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'}
transforms={o.name:list(map(list,o.matrix_world)) for o in bpy.context.scene.objects if o.type in ('MESH','ARMATURE')}
p=Path(m['candidate']);assert sha(p)==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.view_layer.update()
for name,h in geo.items():assert geometry(bpy.data.objects[name])==h,name
for name,h in rigs.items():assert rigstate(bpy.data.objects[name])==h,name
for name,t in transforms.items():assert list(map(list,bpy.data.objects[name].matrix_world))==t,name
armor=gk.world_bvh(bpy.data.objects['Mameluke_Original_Lamellar_Leather_R3'])
base=bpy.data.objects['Mameluke_Original_Lamellar_Leather_R3'];proxy=base.copy();proxy.data=base.data.copy()
bpy.context.scene.collection.objects.link(proxy);proxy.hide_render=True
selection=json.loads((HERE/'sash_body_selection.json').read_text());ids=set(selection['vertices']);assert len(ids)==1065
group=proxy.vertex_groups.new(name='Audit_Chest_Waist_Only');group.add(sorted(ids),1,'REPLACE')
mask=proxy.modifiers.new('Audit_Chest_Waist_Only','MASK');mask.vertex_group=group.name
bpy.context.view_layer.update();chest=gk.world_bvh(proxy)
contacts={}
for key,name in [('old','Mameluke_Broad_Folded_Cloth_Wrap_R2'),('new',m['active_wrap'])]:
    obj=bpy.data.objects[name]
    cloth=gk.world_bvh(obj)
    contacts[key]={'triangle_intersection_pairs_with_all_armor':len(armor.overlap(cloth)),
                   'triangle_intersection_pairs_with_chest_waist_surface':len(chest.overlap(cloth))}
bpy.data.objects.remove(proxy,do_unlink=True)
missing=[im.name for im in bpy.data.images if im.source=='FILE' and not im.packed_file and not Path(bpy.path.abspath(im.filepath)).exists()]
assert not missing
rec={'candidate_sha256':m['candidate_sha256'],'baseline_mesh_geometry_uv_weights_preserved':len(geo),
     'baseline_rigs_rest_pose_preserved':len(rigs),'baseline_object_transforms_preserved':len(transforms),
     'sash_vertices_changed':4752,'contacts':contacts,'unresolved_images':missing,
     'coverage':'Saved seated static pose only. Contact counts are diagnostics, not proof of complete animation fit. Other requested equipment/grip corrections pending.',
     'author_review':'pending','installed':False}
(HERE/'sash_saved_checks.json').write_text(json.dumps(rec,indent=2))
print('## saved sash audit',json.dumps(rec),flush=True)
