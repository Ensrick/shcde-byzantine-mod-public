"""Reproduce duplicate upper-sleeve crossings on both saved scenes."""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path.insert(0,str(repo/'art/tools'));import gear_kit as gk
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);candidate=Path(bpy.data.filepath);selection=json.loads(Path('C:/CodexArtBackups/lord-varangian/shoulder_r24/layers_v1/B_native_continuous_sleeves.json').read_text());source=Path(selection['source']);results={}
for label,path in [('source',source),('candidate',candidate)]:
 bpy.ops.wm.open_mainfile(filepath=str(path));rows=[]
 for f in range(240,361):
  bpy.context.scene.frame_set(f);bpy.context.view_layer.update();a,af=gk.world_mesh(bpy.data.objects['Male_Peasant_Body']);b,bf=gk.world_mesh(bpy.data.objects['Varangian_Armour_Torso'])
  pairs=BVHTree.FromPolygons(a,af,all_triangles=True).overlap(BVHTree.FromPolygons(b,bf,all_triangles=True)) if len(bf) else []
  # Actual left upper sleeve only: world +X, shoulder/upper arm level.
  left=[(i,j) for i,j in pairs if (a[af[i]].mean(0)[0]>.12 and a[af[i]].mean(0)[2]>1.1)]
  rows.append(dict(frame=f,all_duplicate_layer_pairs=len(pairs),left_shoulder_pairs=len(left)))
 results[label]=dict(scene=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),rows=rows,left_max=max(r['left_shoulder_pairs'] for r in rows))
 print('## R24 duplicate sleeve regression',label,results[label]['left_max'],flush=True)
assert results['source']['left_max']>0,'Must reproduce baseline left shoulder interpenetration'
assert results['candidate']['left_max']==0,'Redundant left shoulder crossings persist'
report=dict(status='PASS for duplicate visible sleeve layer crossings only',results=results,limits='Region gate matches this Lord and current walk, not universal anatomy. Does not establish arm/chest or complete cape clearance; inspect actual multi-angle pixels.')
(out/'regression.json').write_text(json.dumps(report,indent=2));print('## R24 left shoulder regression verified',flush=True)
