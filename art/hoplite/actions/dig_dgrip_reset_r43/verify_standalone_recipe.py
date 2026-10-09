"""Reproduce the canonical pose with only output names changed; no active overwrite."""
import hashlib,json
from pathlib import Path
import bpy
H=Path(__file__).resolve().parent
def snapshot(p):
    bpy.ops.wm.open_mainfile(filepath=str(p));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
    return {'bones':{b.name:[list(r) for r in b.matrix_basis] for b in rig.pose.bones},
            'tool':[list(r) for r in bpy.data.objects['B3_Shovel'].matrix_world],
            'shield':[list(r) for r in bpy.data.objects['Byzantine_Left_Forearm_Shield'].matrix_world]}
before=snapshot(H/'out/fresh_end_grip_aj.blend')
code=(H/'build_pose.py').read_text().replace('fresh_end_grip_aj','standalone_recipe_reproduction')
exec(compile(code,str(H/'build_pose.py'),'exec'),{'__file__':str(H/'build_pose.py'),'__name__':'__main__'})
temporary=H/'out/standalone_recipe_reproduction.blend';after=snapshot(temporary)
def err(M,N):return max(abs(M[i][j]-N[i][j]) for i in range(4) for j in range(4))
maximum=max([err(before['bones'][n],after['bones'][n]) for n in before['bones']]+[err(before[k],after[k]) for k in ('tool','shield')])
assert maximum<2e-6,maximum
report={'schema':'hoplite_r43_recipe_reproduction/1','passed':True,'maximum_basis_or_prop_error':maximum,
    'scope':'Complete standalone recipe reproduces all native bone bases and tool/shield transforms. Output literal names changed only. No new acceptance.',
    'temporary_scene_sha256':hashlib.sha256(temporary.read_bytes()).hexdigest(),'temporary_scene_deleted_after_check':True}
(H/'out/recipe_reproduction_check.json').write_text(json.dumps(report,indent=2)+'\n')
assert temporary.resolve().is_relative_to(H.resolve());temporary.unlink()
print('STANDALONE_RECIPE_PASS',maximum)
