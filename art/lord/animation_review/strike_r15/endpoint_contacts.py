"""Fail-fast actual endpoint geometry and entry preservation, before curve fitting."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;sys.path.insert(0,str(ROOT.parent/'fists_r8/aligned'));sys.path.insert(0,str(ROOT))
import left_controls as lc,right_controls as rc,controls
from mathutils.bvhtree import BVHTree
data=json.loads((ROOT/'endpoint_targets.json').read_text());fit=json.loads((ROOT/'endpoint_fit.json').read_text())['frames'][-1];target=data['frames'][-1]
scene.frame_set(0);bpy.context.view_layer.update();source=np.load(ROOT/'source_surfaces.npz')
entry={n:float(np.max(np.abs(gk.world_mesh(bpy.data.objects[n])[0]-source[n]))) for n in ['Male_Peasant_Arms','Male_Peasant_Legs','Lord_R12_Articulated_Lamellar_Skirt','Lord_R14_Lamellar_Torso']}
scene.frame_set(44);bpy.context.view_layer.update();profiles={}
for s,module in [('l',lc),('r',rc)]:
 controls.configure(module,rig,target['arms'][s]['setup'],apply=True,attack_wrist=True)
 try:
  module.set_pose(rig,target['arms'][s]['setup'],**fit['arms'][s]['controls'])
  profiles[s]=module.profile(rig,target['arms'][s]['setup'])
 except AssertionError as e:profiles[s]={'error':str(e)}
bpy.data.objects['Lord_Drawn_Spathion'].matrix_world=Matrix(target['weapon_world_matrix']);bpy.context.view_layer.update()
mesh=bpy.data.objects['Male_Peasant_Arms'];av,at=gk.world_mesh(mesh);tree=gk.world_bvh(bpy.data.objects['Lord_R14_Lamellar_Torso']);contacts={}
for s in 'lr':
 groups={g.index for g in mesh.vertex_groups if g.name in ['lowerarm_'+s,'hand_'+s,'LORD_R7_TwistSkin' if s=='l' else 'LORD_R8_R_TwistSkin']}
 region=np.array([sum(w.weight for w in v.groups if w.group in groups)>.6 for v in mesh.data.vertices]);subset=at[np.all(region[at],axis=1)];assert len(subset)>20
 contacts[s]=len(BVHTree.FromPolygons(av.tolist(),subset.tolist(),all_triangles=True).overlap(tree))
report={'body_scene_sha256':sha(bpy.data.filepath),'fit_sha256':sha(ROOT/'endpoint_fit.json'),'entry_surface_error_m':entry,'forearm_torso_pairs':contacts,'profiles':profiles,'endpoint_only':True,'author_review':'pending'}
(ROOT/'endpoint_geometry.json').write_text(json.dumps(report,indent=2));print('## Endpoint geometry',json.dumps(report),flush=True)
assert max(entry.values())<.0001,('Accepted entry changed',entry)
assert not any(contacts.values()),('Forearm enters chest',contacts)
assert all('error' not in r for r in profiles.values()),('Limb profile fails',profiles)
assert max(r['channel_error_deg'] for r in fit['arms'].values())<6,'Endpoint grip rotation fails'
