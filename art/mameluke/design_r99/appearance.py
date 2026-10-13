"""Apply the actual approved palette to motion-dependent garment copies too."""
from pathlib import Path
import json
H=Path(__file__).resolve().parent
def registry(kind):
 original=json.loads((H.parent/'design_r97/scene_receipt.json').read_text())['registry']
 mapping=json.loads((H/(kind+'_scene_receipt.json')).read_text())['display_mapping']
 source_roles={
  'Mameluke_R99_Walk_Rear':'Cataphract_R7_Hind_Quarter_Armor',
  'Mameluke_R99_Walk_Rear_Trim':'Cataphract_R10_Hind_Leather_Hem',
  'Mameluke_R99_Walk_Front':'Cataphract_R6_Front_Quarter_Armor',
  'Mameluke_R99_Walk_Front_Trim':'Cataphract_R15_Split_Front_Leather_Hem',
  'Mameluke_R99_Walk_Saddle_Underlap':'Mameluke_R56_Saddle_Rear_Coverage_Underlap',
 }
 assert set(mapping.values())==(set(source_roles) if kind=='walk' else set()),'Unresolved moving garment palette roles'
 for key,row in original.items():
  slots={(z['object'],z['slot']):z['material'] for z in row['bindings']}
  for new in mapping.values():row['bindings'].append({'object':new,'slot':0,'material':slots[(source_roles[new],0)]})
 return original
def apply(kind,key):
 import bpy
 reg=registry(kind);assert key in reg
 for row in reg[key]['bindings']:
  slot=bpy.data.objects[row['object']].material_slots[row['slot']]
  slot.link='OBJECT';slot.material=bpy.data.materials[row['material']]
 bpy.context.scene['Mameluke_R99_appearance']=key;bpy.context.view_layer.update()
 return len(reg[key]['bindings'])
