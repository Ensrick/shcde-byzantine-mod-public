"""R139 failure correction candidate: darker source team regions only.

Use the verified R134 region-selection and material-preservation operation.
Do not reduce mask strength, recolor sprites, change light, or touch anatomy.
"""
import importlib.util
from pathlib import Path

GAIN = .55
NODE = 'R140_TeamRegionBrightness'


def apply():
    path = Path(__file__).resolve().parents[1] / 'team_review_r134/materials.py'
    spec = importlib.util.spec_from_file_location('_r140_region_operation', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.GAIN = GAIN
    module.NODE = NODE
    return module.apply()
