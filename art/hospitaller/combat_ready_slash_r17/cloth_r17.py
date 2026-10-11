"""Scoped native-cloth adapter; existing frozen quiet garments stay protected."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
source = HERE.parent/'quiet_idle_cloth_r14/cloth.py'
code = source.read_text()
before = "scene.frame_set(1)\n    for obj in scene.objects:"
after = """scene.frame_set(1)
    approved = {role:bpy.data.objects['R12 | frozen native '+role].data.materials[0]
        for role in ('mantle','cloak')}
    for role in ('mantle','cloak'):
        bpy.data.objects['R12 | frozen native '+role].hide_render = True
    for obj in scene.objects:"""
assert code.count(before) == 1
code = code.replace(before,after)
before = "for role, name in zip(('mantle','cloak'), GARMENTS):\n        old ="
after = "for role, name in zip(('mantle','cloak'), GARMENTS):\n        scene.frame_set(1)\n        old ="
assert code.count(before)==1
code=code.replace(before,after)
before = "attachment = obj.constraints.new('CHILD_OF')"
after = """initial_fit = initial_clearance(obj,fit,colliders)
        attachment = obj.constraints.new('CHILD_OF')"""
assert code.count(before) == 1
code = code.replace(before,after)
changes={
    "cloth.point_cache.use_disk_cache = True": "cloth.point_cache.use_disk_cache = False",
    "weight = (.45+.22*level) if role == 'mantle' else (.35+.30*level)":
        "weight = (.06+.12*level) if role == 'mantle' else (.04+.10*level)",
    "point.z >= seam-.20": "point.z >= seam-.05",
    "weight = max(weight, min(.7, old_weight))": "weight = max(weight, min(.18, old_weight))",
    "cloth.settings.quality, cloth.settings.pin_stiffness = 10, 3":
        "cloth.settings.quality, cloth.settings.pin_stiffness = 12, 3",
    "c.collision_quality, c.distance_min, c.self_distance_min = 8, .012, .01":
        "c.collision_quality, c.distance_min, c.self_distance_min = 12, .02, .01",
    "rest_edge_offset_max=max(shifts,default=0)":
        "initial_rest_clearance=initial_fit, simulation_mesh=simulation_mesh, rest_edge_offset_max=max(shifts,default=0)",
}
for before,after in changes.items():
    assert code.count(before)==1,before
    code=code.replace(before,after)
before = "obj.data = old.data.copy()\n        obj.name ="
after = "obj.data = old.data.copy()\n        obj.data.materials[0] = approved[role]\n        obj.name ="
assert code.count(before) == 1
code = code.replace(before,after)
before = "inverse = obj.matrix_world.inverted()"
after = "simulation_mesh = prepare_simulation_mesh(obj)\n        inverse = obj.matrix_world.inverted()"
assert code.count(before)==1
code=code.replace(before,after)
before="p.add_argument('--edge-offset', type=float, default=.42)"
after=before+"\n    p.add_argument('--setup-only', action='store_true')"
assert code.count(before)==1
code=code.replace(before,after)
before="print('NATIVE BAKE START', role, len(obj.data.vertices), r['end'], flush=True)"
after="""if a.setup_only:
            assert scene.frame_current==1
            records.append(dict(role=role,object=obj.name,initial_rest_clearance=initial_fit,
                simulation_mesh=simulation_mesh,setup_frame=scene.frame_current))
            continue
        """+before
assert code.count(before)==1
code=code.replace(before,after)
before="np.savez_compressed(a.out/'native_cloth.npz', **arrays)"
after="""if a.setup_only:
        (a.out/'setup.json').write_text(json.dumps(dict(source_sha256=sha(a.source),
            garments=records,scope='Setup preflight only; no cloth simulation or freeze.'),indent=2)+'\\n')
        print('NATIVE SETUP PREFLIGHT COMPLETE',records,flush=True)
        return
    """+before
assert code.count(before)==1
code=code.replace(before,after)
code = code.replace("'R12 | native '","'R17 | native '").replace("'R12 | frozen native '","'R17 | frozen native '")
# The lookup above refers to protected old garments, not the new display bank.
code = code.replace("bpy.data.objects['R17 | frozen native '+role]", "bpy.data.objects['R12 | frozen native '+role]")
namespace = dict(__file__=str(source),__name__='r17_native_cloth')
sys.path.insert(0,str(HERE))
from cloth_rest_fit import initial_clearance
from simulation_mesh import prepare_simulation_mesh
namespace['initial_clearance']=initial_clearance
namespace['prepare_simulation_mesh']=prepare_simulation_mesh
exec(compile(code,str(source),'exec'),namespace)
namespace['main']()
