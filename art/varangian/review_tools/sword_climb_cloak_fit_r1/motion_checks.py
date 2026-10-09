"""Reopen source and candidate: exact original actions, all 65 bones and mounts."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Matrix
r=json.loads((OUT/'manifest.json').read_text());assert sha(SOURCE)==SOURCE_SHA and sha(OUT/r['candidate'])==r['candidate_sha256']
names=['Varangian_Core_sword_shield_Weapon','Varangian climbing sword leather scabbard','Varangian climbing scabbard belt suspension','Varangian_Core_sword_shield_Shield']
def capture(path):
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
 curves={a.name:[(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in a.fcurves] for a in bpy.data.actions}
 matrices=[]
 for f in range(145):
  sc.frame_set(f);bpy.context.view_layer.update();row={b.name:[list(x) for x in b.matrix] for b in rig.pose.bones}
  row.update({n:[list(x) for x in bpy.data.objects[n].matrix_world] for n in names});matrices.append(row)
 return curves,matrices
a,ap=capture(SOURCE);b,bp=capture(OUT/r['candidate'])
for n,c in a.items():assert b[n]==c,('Protected action curves changed',n)
error=max(abs(v-w) for ar,br in zip(ap,bp) for n in ar for x,y in zip(ar[n],br[n]) for v,w in zip(x,y))
assert error<2e-6,error
record('motion_checks.json',dict(candidate_sha256=r['candidate_sha256'],original_actions_preserved=len(a),all65_bones_and4_mounts_checked_frames=[0,144],maximum_matrix_difference=error,passed=True,limits='Source preservation measurement; unchanged motion still requires complete visual review.'))
print('PROTECTED_MOTION_PRESERVED',error,flush=True)
