"""Existing R8/R32/R36/R37/R41 palettes, not new generated textures."""
from pathlib import Path
import json
H=Path(__file__).resolve().parent
warm=json.loads((H.parent/'design_r8/manifest.json').read_text())['plate_palette_linear']
FINISHES={
 'warm':dict(label='Warm metal',low=warm[0][:3],high=warm[1][:3],mid=[.027,.023,.012]),
 'blue_grey':dict(label='Blue-grey',low=[.06,.08,.105],high=[.095,.125,.165],mid=[.075,.10,.135]),
 'ruddy':dict(label='Dark ruddy red',low=[.095*.78,.023*.78,.014*.78],high=[.155*.78,.04*.78,.025*.78],mid=[.12*.78,.03*.78,.019*.78]),
 'brass':dict(label='Muted brass',low=[.105,.09,.059],high=[.18,.156,.108],mid=[.14,.121,.081]),
 'charcoal':dict(label='Charcoal',low=[.012,.013,.014],high=[.026,.029,.033],mid=[.019,.021,.024])}
TRIMS={v['trim']:v['palette'] for v in json.loads((H.parent/'design_r41/manifest.json').read_text())['variants']}
DEFAULT='ruddy_gold'

def apply(registry,key):
 import bpy
 assert key in registry
 for item in registry[key]['bindings']:
  slot=bpy.data.objects[item['object']].material_slots[item['slot']]
  slot.link='OBJECT';slot.material=bpy.data.materials[item['material']]
 bpy.context.scene['Mameluke_R89_appearance']=key
 bpy.context.view_layer.update()
