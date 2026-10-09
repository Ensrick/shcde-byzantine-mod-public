"""Restore the author-preferred R125 top-row layout, with R126 boss removal."""
import importlib.util,json
from pathlib import Path
H=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('vanguard_appearance_r126',H.parent/'appearance_r126/adapter.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
original=previous.original;TARGET=previous.TARGET;MOD=previous.MOD
CHI_SIZE=previous.CHI_SIZE;CHI_CENTER_Z=previous.CHI_CENTER_Z
geometry=json.loads((H.parent/'appearance_r125/motif_geometry.json').read_text())
def projection(row):
    donor=next(r for r in geometry if r['key']==row['key'])
    width=donor['bounds'][0][1]-donor['bounds'][0][0]
    height=donor['bounds'][1][1]-donor['bounds'][1][0]
    factor=1.163746745/height
    return {'donor_width':width,'donor_height':height,'uniform_metres_factor':factor,'physical_width':width*factor,'physical_height':height*factor,'x_uv_factor':.521019608/(width*factor)}
def install(row):
    result=previous.install(row);set_pattern(row)
    return {**result,'cross_layout':'Exact R125 top-row artwork; uniform physical projection, not R126 smaller raised redraw'}
def set_pattern(row):
    previous.set_pattern(row)
    if row['key'] in ['cross_bs_gold','four_discs_gold']:
        p=projection(row);nodes=previous.bpy.data.objects[TARGET].data.materials[1].node_tree.nodes
        factor=p['x_uv_factor']
        # Same vertical placement/size as preferred earlier top row. Only
        # correct the donor/current aspect difference (about0.8%) uniformly.
        nodes['R125_PaintScale'].inputs[1].default_value=(-factor,1,1)
        nodes['R125_PaintOffset'].inputs[1].default_value=(.5+.5*factor,0,0)
    previous.bpy.context.view_layer.update()
set_team=previous.set_team
apply_mask=previous.apply_mask
restore_mask=previous.restore_mask
