"""Run the exact production initial fitting on a disposable cloak copy."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *
from cloth_rest_fit import initial_clearance
from common import GARMENTS
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'body_n/inspection_precloth.blend'),load_ui=False,use_scripts=False)
frame(1)
old=bpy.data.objects[GARMENTS[1]]
obj=old.copy()
obj.data=old.data.copy()
obj.name='R17 rest fit audition'
bpy.context.scene.collection.objects.link(obj)
inverse=obj.matrix_world.inverted()
for v in obj.data.vertices:
    p=obj.matrix_world@v.co
    w=smooth((-p.x-.60)/.55)*(1-smooth((p.z-2.9)/.50))
    v.co=inverse@(p+Vector((0,.42*w,0)))
result=initial_clearance(obj,fit)
dump(ROOT/'rest_fit_audition.json',result)
print('ACTUAL PRODUCTION REST FIT',json.dumps(result),flush=True)
