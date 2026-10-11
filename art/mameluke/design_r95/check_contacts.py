"""Actual static shield triangle crossings, baseline and new rigid attitude."""
from pathlib import Path
import bpy,json,sys,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H.parent/'design_r93')]
import fit
from contact_geometry import crossing_pairs

results={}
for rev in [94,95]:
 s=json.loads((H.parent/f'design_r{rev}/scene_receipt.json').read_text())
 assert fit.g.sha(s['scene'])==s['scene_sha256']
 bpy.ops.wm.open_mainfile(filepath=s['scene']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 shield=bpy.data.objects['Mameluke_Seljuk_Eagle_Shield_R28']
 av,at=fit.old.gk.world_mesh(shield);ab=BVHTree.FromPolygons(av,at,all_triangles=True)
 low,high=av.min(0),av.max(0);checks=[]
 for o in bpy.context.scene.objects:
  if o.type!='MESH' or o.hide_render or o==shield:continue
  if o.name=='Mameluke_Original_Round_VikingShieldHandle_R16':continue
  bv,bt=fit.old.gk.world_mesh(o)
  if not len(bt) or np.any(bv.min(0)>high) or np.any(bv.max(0)<low):continue
  pairs=ab.overlap(BVHTree.FromPolygons(bv,bt,all_triangles=True))
  hits=crossing_pairs(av,at,bv,bt,pairs)
  checks.append(dict(object=o.name,crossing_triangle_pairs=hits))
 results['r'+str(rev)]=checks
baseline={r['object']:r['crossing_triangle_pairs'] for r in results['r94']}
regressions=[r for r in results['r95'] if r['crossing_triangle_pairs']>baseline.get(r['object'],0)]
path=H/'shield_contact_check.json';assert not path.exists()
path.write_text(json.dumps(dict(results=results,new_crossing_regressions=regressions,
  scope='Static triangle segment intersections on visible nearby surfaces. Retained intended grip handle excluded. No containment/full-motion contact verdict.'),indent=2))
assert not regressions, 'New rigid shield attitude crosses protected visible surfaces; preserved check report'
print('## R95 static shield crossing regression gate passed',flush=True)
