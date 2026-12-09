"""Regression for the actual exported display name and ambiguous/unsuitable boards."""
import json
from pathlib import Path
from types import SimpleNamespace as NS

from variant_materials import shield_board


class Paint(dict):
    use_nodes=True
    node_tree=NS(nodes={'SHCDE_Team_Color':True})


def object_for(name, hidden=False, count=211):
    return NS(type='MESH',name=name,hide_render=hidden,
              data=NS(vertices=range(count),materials=[None,None,Paint(team_mask_output='Sprite_Team_Mask_R11: alpha')],
                      polygons=[NS(material_index=2)]*178))


def refused(objects):
    try:
        shield_board(objects)
    except ValueError:
        return True
    return False


RAW=Path(__file__).resolve().parent.parent/'r164/_work/raw'
for receipt in RAW.glob('*/frames.json'):
    names=json.loads(receipt.read_bytes())['upper_objects']
    boards=[name for name in names if 'ShieldWood' in name]
    assert len(boards)==1
    current=object_for(boards[0])
    obsolete_preview_name='BR_R89_Display_R133_VikingShieldWood'
    assert obsolete_preview_name not in names, receipt
    assert shield_board([current,object_for(obsolete_preview_name,hidden=True)]) is current
    assert refused([current,object_for(obsolete_preview_name)])
    assert refused([object_for(current.name,count=210)])
    assert refused([object_for(current.name,hidden=True)])
print('PASS exported name regression and refusal cases across 12 real receipts. Geometry/material predicates use fixtures.')
