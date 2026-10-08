"""Production review using the same anatomical cameras as the v4 direction sheet."""
import json
import sys
from pathlib import Path
import bpy

H = Path(__file__).resolve().parent
R34 = H.parent / 'dig_reset_r34'
sys.path.insert(0, str(R34))
sys.dont_write_bytecode = True
import render_static

receipt = json.loads((R34 / 'out/author_four_directions_r1/full_equipped/direction_receipt.json').read_bytes())
for name, direction in receipt['camera_directions'].items():
    render_static.VIEW_OFFSETS[name] = tuple(component * 4 for component in direction)
front, left = receipt['camera_directions']['front'], receipt['camera_directions']['left']
from mathutils import Vector
render_static.VIEW_OFFSETS['front34'] = tuple((Vector(front) - Vector(left)).normalized() * 4)
render_static.main()
