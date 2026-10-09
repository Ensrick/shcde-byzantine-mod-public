"""Only replace two donor-shaped borders in their 3D paint shaders."""
import importlib.util,json,hashlib
from pathlib import Path
import bpy
H=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r132_base',H.parent/'appearance_r127/adapter.py');base=importlib.util.module_from_spec(sp);sp.loader.exec_module(base)
TARGET=base.TARGET;CHI_SIZE=base.CHI_SIZE;CHI_CENTER_Z=base.CHI_CENTER_Z
original=base.original
projection=base.projection
def install(row):
 result=base.install(row);set_pattern(row);return {**result,'border_correction':'mesh-derived physical inset, original central symbols'}
def set_pattern(row):
 base.set_pattern(row)
 if row['key'] not in ['flower_border','crescent_star']:return
 mat=bpy.data.objects[TARGET].data.materials[1];nt=mat.node_tree;n=nt.nodes;l=nt.links
 field=n.get('R132_BorderFields') or n.new('ShaderNodeTexImage');field.name='R132_BorderFields'
 p=H/'data'/(row['key']+'_geometry_fields.png');expected=next(x for x in json.loads((H/'data_receipt.json').read_text())['patterns'] if x['key']==row['key'])
 assert hashlib.sha256(p.read_bytes()).hexdigest()==expected['data_sha256']
 field.image=bpy.data.images.load(str(p),check_existing=True);field.image.colorspace_settings.name='Non-Color';field.image.pack();field.extension='CLIP'
 l.new(n['R125_PaintOffset'].outputs[0],field.inputs['Vector'])
 split=n.get('R132_FieldChannels') or n.new('ShaderNodeSeparateColor');split.name='R132_FieldChannels';split.mode='RGB';l.new(field.outputs['Color'],split.inputs[0])
 keep=n.get('R132_OriginalSymbolAlpha') or n.new('ShaderNodeMath');keep.name='R132_OriginalSymbolAlpha';keep.operation='MULTIPLY';l.new(n['R125_ExistingPaint'].outputs['Alpha'],keep.inputs[0]);l.new(split.outputs['Red'],keep.inputs[1])
 alpha=n.get('R132_SymbolPlusBorder') or n.new('ShaderNodeMath');alpha.name='R132_SymbolPlusBorder';alpha.operation='MAXIMUM';l.new(keep.outputs[0],alpha.inputs[0]);l.new(split.outputs['Green'],alpha.inputs[1])
 color=n.get('R132_BorderColor') or n.new('ShaderNodeMixRGB');color.name='R132_BorderColor';color.blend_type='MIX';l.new(split.outputs['Green'],color.inputs[0]);l.new(n['R125_ExistingPaint'].outputs['Color'],color.inputs[1])
 color.inputs[2].default_value=(.84,.833,.715,1) if row['key']=='flower_border' else (.019,.023,.026,1)
 l.new(color.outputs[0],n['R125_PaintGrain'].inputs[2]);l.new(alpha.outputs[0],n['R125_PaintedLeather'].inputs[0]);l.new(alpha.outputs[0],n['R125_TeamRegion'].inputs[1])
 bpy.context.view_layer.update()
set_team=base.set_team
apply_mask=base.apply_mask
restore_mask=base.restore_mask
