"""Fresh-reopen source-fist preservation and actual shaft-contact diagnostics."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);HERE=F.parent/'aligned';sys.path.insert(0,str(HERE))
import left_controls as lc,right_controls as rc
meta=json.loads((HERE/('manifest_probe.json' if MODE=='probe' else 'manifest.json')).read_text());cal=json.loads((HERE/'channel_calibration.json').read_text())
assert sha(bpy.data.filepath)==meta['candidate_sha256']
for n,h in meta['scripts_sha256'].items():assert sha(n)==h
p=meta['protected'];assert all(geo(bpy.data.objects[n])==h for n,h in p['meshes'].items())
assert {n:material_hash(bpy.data.materials[n]) for n in p['materials']}==p['materials']
assert all(acts()[n]==h for n,h in meta['original_actions'].items())
assert all(joints()[n]==h for n,h in p['joints'].items() if n not in meta['original_joint_exceptions'])
profiles={}
for s,module in [('l',lc),('r',rc)]:module.validate(rig,cal['arms'][s]['setup']);profiles[s]=module.profile(rig,cal['arms'][s]['setup'])
arms=bpy.data.objects['Male_Peasant_Arms'];assert not arms.modifiers['Lord R12 hide covered original hands'].show_render
co,_=gk.world_mesh(arms);assert len(co)==len(arms.data.vertices)
source=np.load(HERE/'native_neutral_fist_surfaces.npz');shape={}
for s,c in cal['arms'].items():
 delta=rig.matrix_world@rig.pose.bones['hand_'+s].matrix@Matrix(c['setup']['neutral_matrices']['hand_'+s]).inverted()@rig.matrix_world.inverted()
 expected=np.array([list(bindings.forward_height(delta@bindings.inverse_height(Vector(v)))) for v in source[s]])
 shape[s]=float(np.max(np.abs(co[meta['native_hands'][s]['vertices']]-expected)));assert shape[s]<2e-5
weapon=bpy.data.objects['Lord_Drawn_Spathion'];assert [list(r) for r in weapon.matrix_world]==meta['weapon_world_matrix']
names={g.index:g.name for g in arms.vertex_groups}
def grip_diagnostics():
 shaft=weapon.matrix_world.col[2].to_3d().normalized();tree=gk.world_bvh(weapon);out={}
 for s,c in cal['arms'].items():
  hand=rig.pose.bones['hand_'+s];point=bindings.forward_height(rig.matrix_world@hand.matrix@Vector(c['palm_hand_local_m']))
  target=weapon.matrix_world@Vector((0,0,c['shaft_grip_local_z']))
  axis=bindings.height_direction(point,rig.matrix_world.to_3x3()@hand.matrix.to_3x3()@Vector(c['palm_axes']['width_hand_local']))
  angle=math.degrees(axis.angle(shaft));angle=min(angle,180-angle)
  wrist=bindings.forward_height(rig.matrix_world@hand.head);v=wrist-target;radial=v-shaft*v.dot(shaft)
  digits={}
  for d in ['index','middle','ring','pinky','thumb']:
   ids=[v.index for v in arms.data.vertices if sum(g.weight for g in v.groups if names[g.group].startswith(d+'_') and names[g.group].endswith('_'+s))>.5]
   assert len(ids)>20;gaps=[]
   for i in ids:
    q=Vector(co[i]);hit=tree.find_nearest(q);assert hit[0] is not None;gaps.append((q-hit[0]).dot(hit[1]))
   digits[d]={'vertices':len(ids),'nearest_absolute_gap_m':min(abs(v) for v in gaps),
   'deepest_signed_distance_m':min(gaps),'p10_signed_distance_m':float(np.quantile(gaps,.1))}
  out[s]={'channel_to_shaft_deg':angle,'socket_error_m':(point-target).length,'wrist_axis_clearance_m':radial.length,'digits':digits}
 return out
def require_grip(d):
 for s,x in d.items():
  assert x['channel_to_shaft_deg']<5 and x['socket_error_m']<.002,(s,'wrong channel/shaft alignment',x)
  assert x['wrist_axis_clearance_m']>.040,(s,'haft through wrist',x)
  assert all(v['nearest_absolute_gap_m']<.008 for v in x['digits'].values()),(s,'shaft misses finger surface',x)
grips=grip_diagnostics();print('## Actual closed fist contact',json.dumps(grips),flush=True)
if MODE=='probe':
 (HERE/'actual_contact_probe.json').write_text(json.dumps({'status':'diagnostic only; no grip pass declared','shape':shape,'grips':grips,'profiles':profiles},indent=2))
 raise SystemExit(0)
require_grip(grips)
negative=[];saved=weapon.matrix_world.copy()
try:
 weapon.location.x+=.10;bpy.context.view_layer.update()
 try:require_grip(grip_diagnostics())
 except AssertionError:negative.append('displaced shaft rejected by actual hand/socket/contact checks')
 else:raise AssertionError('Displaced weapon passed grip checks')
finally:weapon.matrix_world=saved;bpy.context.view_layer.update()
# Original finger transforms, not just mesh coordinates, are immutable.
finger='index_01_l';saved_basis=rig.pose.bones[finger].matrix_basis.copy()
try:
 rig.pose.bones[finger].matrix_basis=saved_basis@Matrix.Rotation(.5,4,'X');bpy.context.view_layer.update()
 assert joints()[finger]!=p['joints'][finger];negative.append('finger-pose edit detected by immutable joint snapshot')
finally:rig.pose.bones[finger].matrix_basis=saved_basis;bpy.context.view_layer.update()
report={'candidate_sha256':meta['candidate_sha256'],'verification_script_sha256':sha(F),
 'preserved_meshes_uv_and_weights':len(p['meshes']),'preserved_material_graphs':len(p['materials']),
 'original_actions_preserved':len(meta['original_actions']),'native_fist_shape_error_m':shape,
 'profiles':profiles,'actual_grip_diagnostics':grips,'negative_cases':negative,
 'coverage':'static original-fist shape and bounded whole-arm alignment; not full animation validation',
 'author_review':'pending','saved_scenes':False,'game_installation':'none'}
(HERE/'verification.json').write_text(json.dumps(report,indent=2));print('## Fresh closed fist checks passed',meta['candidate_sha256'],flush=True)
