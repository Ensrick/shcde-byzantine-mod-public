"""Reopened endpoint evidence; explicitly not entry/motion certification."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;sys.path.insert(0,str(ROOT.parent/'fists_r8/aligned'))
import left_controls as lc,right_controls as rc
from mathutils.bvhtree import BVHTree
data=json.loads((ROOT/'targets_shoulder.json').read_text());protected=data['protected'];ac.play(rig,bpy.data.actions['Lord_R15_Analytic_Free_Grip_Endpoint_ONLY']);scene.frame_set(44);bpy.context.view_layer.update()
skin=bpy.data.objects['Male_Peasant_Arms'];av,at=gk.world_mesh(skin);armor=gk.world_bvh(bpy.data.objects['Lord_R14_Lamellar_Torso']);W=bpy.data.objects['Lord_Drawn_Spathion'].matrix_world;sourceW=Matrix(data['frames'][0]['weapon_world_matrix']);arms={}
for s,module in [('l',lc),('r',rc)]:
 c=data['frames'][0]['arms'][s];groups={g.index for g in skin.vertex_groups if g.name in ['lowerarm_'+s,'hand_'+s,'LORD_R7_TwistSkin' if s=='l' else 'LORD_R8_R_TwistSkin']}
 mask=np.array([sum(w.weight for w in v.groups if w.group in groups)>.6 for v in skin.data.vertices]);tri=at[np.all(mask[at],axis=1)];assert len(tri)>20
 palm=bindings.forward_height(rig.matrix_world@rig.pose.bones['hand_'+s].matrix@Vector(c['palm_hand_local_m']));socket=sourceW.inverted()@Vector(c['desired_palm_world'])
 width=bindings.height_direction(palm,rig.matrix_world.to_3x3()@rig.pose.bones['hand_'+s].matrix.to_3x3()@Vector(c['palm_axes']['width_hand_local']));angle=math.degrees(width.angle(W.col[2].to_3d().normalized()))
 arms[s]={'forearm_triangles':len(tri),'forearm_torso_pairs':len(BVHTree.FromPolygons(av.tolist(),tri.tolist(),all_triangles=True).overlap(armor)),'bracer_torso_pairs':len(gk.world_bvh(bpy.data.objects['Lord_Varangian_Bracer_'+s.upper()]).overlap(armor)),'glove_torso_pairs':len(gk.world_bvh(bpy.data.objects['Lord_Nordwar_Glove_'+s.upper()]).overlap(armor)),'palm_error_mm':(palm-W@socket).length*1000,'shaft_channel_deg':min(angle,180-angle),'profiles':module.measure(rig,c['setup'])}
j=joints();fingers=[n for n in protected['joints'] if any(n.startswith(d+'_') for d in ['thumb','index','middle','ring','pinky'])];assert len(fingers)==40 and all(j[n]==protected['joints'][n] for n in fingers)
assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert all(material_hash(bpy.data.materials[n])==h for n,h in protected['materials'].items())
assert all(acts()[n]==h for n,h in protected['actions'].items())
report={'scene_sha256':sha(bpy.data.filepath),'script_sha256':sha(F),'frame':44,'scope':'saved endpoint only; entry and intermediate movement are NOT verified','arms':arms,'source_meshes':len(protected['meshes']),'source_materials':len(protected['materials']),'source_actions':len(protected['actions']),'source_fingers':len(fingers),'author_review':'pending'}
(ROOT/'analytic_endpoint_audit.json').write_text(json.dumps(report,indent=2));print('## Saved analytic endpoint audit',json.dumps(report),flush=True)
