"""Short input diagnostic, never a rendered or promoted physics candidate."""
import sys
from pathlib import Path
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import fit, frame, prior, dump, sha
from collision_input import closed_body, closed_shield, fit_seed

source = Path(sys.argv[sys.argv.index('--source')+1])
out = Path(sys.argv[sys.argv.index('--out')+1])
bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
collection = bpy.data.collections.new('R23 | diagnostic body inputs')
bpy.context.scene.collection.children.link(collection)
proxies, receipt = closed_body(fit, frame, prior, 2, collection, dominant='--dominant-body' in sys.argv)
obstacles=proxies+[bpy.data.objects['R9 board | templar_heater']]
if '--closed-shield' in sys.argv:
    shield,shield_receipt=closed_shield(fit,frame,prior,2,collection)
    obstacles=proxies+[shield]
    receipt.append(shield_receipt)
if '--fit-no-neck' in sys.argv:
    obstacles=[o for o in obstacles if not o.name.endswith('mixamorig:Neck')]
if '--shoulder-margin' in sys.argv:
    margin=float(sys.argv[sys.argv.index('--shoulder-margin')+1])
    for o in proxies:
        if o.name.endswith(('mixamorig:RightArm','mixamorig:RightShoulder')):
            o.collision.thickness_outer=margin
seed = bpy.data.objects['R21 | native mantle'].copy()
seed.data = seed.data.copy()
bpy.context.scene.collection.objects.link(seed)
frame(1)
result = fit_seed(seed, obstacles, fit, out=out, protect_collar='--protect-collar' in sys.argv)
surface = fit.evaluated(seed)
points, faces = fit.evaluated(bpy.data.objects['Foot R1 | body'])
pairs = fit.crossings(*surface, points, faces)
mids = [sum((points[i] for i in faces[j]), Vector())/3 for _, j in pairs]
result['actual_body_contacts'] = len(pairs)
result['actual_right_shoulder_contacts'] = sum(p.x<-.35 and 3.3<p.z<3.85 for p in mids)
result['actual_shield_contacts'] = len(fit.crossings(*surface, *fit.evaluated(bpy.data.objects['R9 board | templar_heater'])))
result['actual_helmet_contacts'] = len(fit.crossings(*surface, *fit.evaluated(bpy.data.objects['Helmet'])))
dump(out, dict(source_sha256=sha(source), input_probe=result, proxies=receipt, candidate=False))
print(result, flush=True)
