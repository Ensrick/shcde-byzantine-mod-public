"""Private gold-yellow painted stripe variants; no geometry or pose edits."""
import bpy, sys, json
from pathlib import Path
R=Path(__file__).resolve().parents[4]
OUT=R/'art/cataphract/review/shield_gold_r17'
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'))
import common as c
GOLD=(1.15,.78,.095,1)
SOURCES=[
 ('chevrons','front_split_r15/_work/cataphract_front_split_r15.blend','6be9c95d907cfb345426e8d5dbcfa906fafb5b927818bbb3b3864b98b08addba','Cataphract_White_Chevrons_R14'),
 ('diagonal','shield_stripes_r16/_work/cataphract_shield_stripes_r16.blend','a985138d17bbf38ed04f30d3fe52d5fded616f9078971b34e2568b16034544eb','Cataphract_White_Diagonal_Stripes_R16')]
OUT.mkdir(parents=True,exist_ok=True)
records=[]
for pattern,rel,sha,paint in SOURCES:
 source=R/'art/cataphract/review'/rel
 assert c.sha(source)==sha
 bpy.ops.wm.open_mainfile(filepath=str(source))
 protected={
  'meshes':{o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'},
  'states':{o.name:c.state(o) for o in bpy.context.scene.objects},
  'rigs':{o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'},
  'materials':{m.name:c.material_hash(m) for m in bpy.data.materials}}
 ob=bpy.data.objects[paint]
 assert not ob.hide_render and ob.parent==bpy.data.objects['Cataphract_Shield']
 assert len(ob.material_slots)==1
 old=ob.material_slots[0].material
 assert old.get('team_colour') is False
 # Private material override preserves the original mesh data/material list.
 mat=old.copy();mat.name='Cataphract_Golden_Yellow_'+pattern+'_R17'
 mat.node_tree.nodes['tint'].inputs[7].default_value=GOLD
 mat.diffuse_color=(.86,.57,.08,1)
 mat['pattern']='Golden-yellow painted '+pattern+' bands; original wear/normal maps retained'
 mat['team_colour']=False
 ob.material_slots[0].link='OBJECT';ob.material_slots[0].material=mat
 dest=OUT/('_work/cataphract_gold_'+pattern+'_r17.blend')
 dest.parent.mkdir(parents=True,exist_ok=True)
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 records.append({'pattern':pattern,'source':str(source.relative_to(R)),
  'source_sha256':sha,'scene':str(dest.relative_to(R)),'scene_sha256':c.sha(dest),
  'paint_object':paint,'source_material':old.name,'gold_material':mat.name,
  'gold_material_sha256':c.material_hash(mat),'tint_linear':list(GOLD),'protected':protected})
 print('## saved gold-yellow',pattern,c.sha(dest),flush=True)
(OUT/'manifest.json').write_text(json.dumps({'variants':records,'author_review':'pending',
 'installed':False,'scope':'Only private stripe material override. Painted yellow, not polished metal; team background unchanged.'},indent=2))
