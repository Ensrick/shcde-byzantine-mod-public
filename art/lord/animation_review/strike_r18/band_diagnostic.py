"""Diagnostic: compare global convex body bound with conservative clipped bands.

Bands contain every clipped actual armor triangle, with closed convex volumes.
This measures whether global concavity filling is causing false rejections.
"""
from pathlib import Path
p=Path(__file__).with_name('neutral_grasp.py')
exec(compile(p.read_text().split('records=[]\nfor phase')[0],str(p),'exec'))
sys.path.insert(0,str(Path(__file__).parent))
import torso_bands
def band_hulls(tv,tt):
 return torso_bands.build(tv,tt,(rig.matrix_world@rig.pose.bones['spine_03'].matrix).to_3x3().col[2])
rows=json.loads((Path('D:/CodexArtBackups/lord-attack-r18/carry_plane/probe.json')).read_text())['records'];report=[]
for row in rows:
 if row['phase'] not in (0,20,30,40,50,75,100):continue
 u=row['phase']/100;body_at(s5((u-.15)/.85));sockets['r'][2]=originalSockets['r'][2]-.06*s5(u/.4)
 for i,s in enumerate('lr'):models[s].apply(np.array(row['values'])[7*i:7*i+7])
 weapon.matrix_world=Matrix(row['weapon_world']);bpy.context.view_layer.update()
 tv,tt=gk.world_mesh(torso);bounds=band_hulls(tv,tt);av,_=gk.world_mesh(skin);obs=observe(weapon.matrix_world.copy());result={}
 for s in 'lr':
  result[s]={}
  for name in ('upper_arm','forearm','hand','bracer'):
   if name=='bracer':v,t=gk.world_mesh(bpy.data.objects['Lord_Varangian_Bracer_'+s.upper()])
   else:v,t=av,regions[s][name]
   tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True);ids=np.unique(t)
   overlaps=sum(len(tree.overlap(b[0])) for b in bounds);inside=any(np.any(np.all(v[ids]@n.T-o < -1e-5,axis=1)) for _,n,o in bounds)
   result[s][name]=dict(actual_pairs=obs[s]['regions'][name]['surface_pairs'],global_clear=obs[s]['regions'][name]['containment_clear'],bands_pairs=overlaps,bands_inside=inside)
 report.append(dict(phase=row['phase'],regions=result));print('## band diagnosis',row['phase'],json.dumps(result),flush=True)
(OUT/'bands.json').write_text(json.dumps(report,indent=2))


