import bpy,sys,json
from pathlib import Path
R=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(R/'art/cataphract/candidates/rear_trim_r7')]
import common as c
from load import append_variant,tint_variant
rec=json.loads((HERE/'catalog.json').read_text());checks=[]
for v in rec['entries']:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 carrier=bpy.data.objects.new('Cataphract_Shield',bpy.data.meshes.new('TestCarrier'));bpy.context.scene.collection.objects.link(carrier)
 objects=append_variant(v['key'],carrier)
 assert len(bpy.data.objects)==4,len(bpy.data.objects)
 for ob in [objects['board'],objects['paint']]:
  assert c.mesh_hash(ob)==v['meshes'][ob.name]
  assert ob.parent==objects['anchor'] and not ob.hide_render
  assert all(s.link=='DATA' and s.material==ob.data.materials[i] for i,s in enumerate(ob.material_slots))
 assert not any(m.get('team_colour') for m in objects['paint'].data.materials)
 assert any(m.get('team_colour') for m in objects['board'].data.materials)
 if v['shape']=='almond_kite':assert objects['paint'].data.has_custom_normals
 for n,h in v['materials'].items():assert c.material_hash(bpy.data.materials[n])==h,n
 assert all(n.object==objects['anchor'] for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes if n.type=='TEX_COORD' and n.object is not None)
 tint_variant(objects,None)
 for ob in [objects['board'],objects['paint']]:
  for slot in ob.material_slots:
   if slot.material.get('team_colour'):assert tuple(slot.material.node_tree.nodes['tint'].inputs[7].default_value)==(1,1,1,1)
 # Verify loaded datablock roles also work when Blender suffixes duplicate names.
 second=bpy.data.objects.new('SecondCarrier',bpy.data.meshes.new('SecondCarrier'));bpy.context.scene.collection.objects.link(second)
 again=append_variant(v['key'],second);assert again['anchor'].parent==second and again['board'].parent==again['anchor']
 assert again['anchor']!=objects['anchor']
 checks.append({'key':v['key'],'objects_first_instance':4,'mesh_and_material_hashes_match':True,'only_shield_dependencies':True,'neutral_team_tint_checked':True,'native_team_mask_material_slots_checked':True,'duplicate_name_attachment_checked':True})
 print('## package verified',v['key'],flush=True)
(HERE/'package_checks.json').write_text(json.dumps({'entries':checks,'coverage':'Library isolation, source geometry/material identity, parent attachment and neutral team shading. Not complete animation, atlas routing or game verification.'},indent=2))
