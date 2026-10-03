"""Inspect real Varangian limb/glove meshes before fitting them to the rider."""
import bpy,json,sys,hashlib,os
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[3]
OUT=R/'art/cataphract/review/varangian_limbs_r2';OUT.mkdir(parents=True,exist_ok=True)
donor=R/'art/varangian/composite_review/gold_trim_candidate/helmet_bright_r2/varangian_gold_trim_helmet_r2_rest_still.blend'
def shader(m):
 return {'name':m.name,'team':bool(m.get('team_colour')),'nodes':[{ 'name':n.name,'type':n.type,
 'image':getattr(n,'image',None).name if getattr(n,'image',None) else None,
 'inputs':{s.name:((list(s.default_value) if hasattr(s.default_value,'__len__') else s.default_value)) for s in n.inputs if hasattr(s,'default_value')}} for n in m.node_tree.nodes]}
report={'pid':os.getpid(),'source':bpy.data.filepath,'donor':str(donor),'donor_sha256':hashlib.sha256(donor.read_bytes()).hexdigest()}
report['mace']={'materials':[shader(m) for m in bpy.data.objects['Cataphract_Mace'].data.materials]}
with bpy.data.libraries.load(str(donor),link=False) as (src,dst):
 report['donor_mesh_names']=[n for n in src.objects if 'Armour' in n or 'Peasant' in n]
 dst.objects=['Varangian_Armour_BG','Male_Peasant_Arms']
report['loaded']=[]
for ob in dst.objects:
 bpy.context.scene.collection.objects.link(ob)
 rig=ob.parent
 groups={g.index:g.name for g in ob.vertex_groups}
 report['loaded'].append({'name':ob.name,'vertices':len(ob.data.vertices),'faces':len(ob.data.polygons),
  'basis':list(map(list,ob.matrix_basis)),'parent_inverse':list(map(list,ob.matrix_parent_inverse)),
  'parent_basis':list(map(list,rig.matrix_basis)),
  'modifiers':[{'name':m.name,'type':m.type,'render':m.show_render,'vertex_group':getattr(m,'vertex_group',None)} for m in ob.modifiers],
  'materials':[shader(slot.material) for slot in ob.material_slots],
  'groups':{n:sum(any(groups[g.group]==n and g.weight>.25 for g in v.groups) for v in ob.data.vertices) for n in groups.values()},
  'bounds':[min(v.co[i] for v in ob.data.vertices) for i in range(3)]+[max(v.co[i] for v in ob.data.vertices) for i in range(3)],
  'original_skin_geometry_matches':len(ob.data.vertices)==len(bpy.data.objects['Male_Peasant_Arms'].data.vertices) and all((a.co-b.co).length<1e-7 for a,b in zip(ob.data.vertices,bpy.data.objects['Male_Peasant_Arms'].data.vertices))})
(OUT/'asset_probe.json').write_text(json.dumps(report,indent=2))
print('## limb inventory',[(o['name'],o['vertices'],o['faces']) for o in report['loaded']],flush=True)
