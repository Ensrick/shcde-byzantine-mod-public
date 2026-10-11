"""Reopen candidate, prove scoped preservation and full actual native motion."""
import sys,json,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import native_guard as nc
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
root=Path('C:/CodexArtBackups/lord-varangian/boot_gold_r34')
plan=json.loads((nc.OWN/'PLAN.json').read_text());build=json.loads((root/'candidate/build.json').read_text());base=root/'baseline'
receipt=json.loads((base/'receipt.json').read_text());assert nc.sha(nc.OWN/'native_guard.py')==receipt['native_guard_sha256'],'Frozen source helper changed'
assert nc.sha(nc.OWN/'PLAN.json')==build['plan_sha256'];assert nc.sha(base/'receipt.json')==build['baseline_receipt_sha256']
assert nc.sha(base/'state.json')==receipt['state_sha256'] and nc.sha(base/'motion.json')==receipt['motion_sha256']
assert nc.sha(nc.SOURCE)==nc.SOURCE_SHA and nc.sha(nc.bpy.data.filepath)==build['candidate_sha256']
old=json.loads((base/'state.json').read_text());current=nc.state();static=nc.protect(old,current,plan)
negative=[]
for field,name,part in [('meshes','Male_Peasant_Legs','co'),('meshes','Lord_R32_Elbow_Underlay_l','weights'),('materials','Lord_R33_Purple_Trousers',None),('bindings','Lord_Mace','parent_bone')]:
    trial=copy.deepcopy(current)
    if part:trial['signature'][field][name][part]='INTENTIONAL DAMAGING CHANGE'
    else:trial['signature'][field][name]='INTENTIONAL SOURCE SHADER CHANGE'
    try:nc.protect(old,trial,plan)
    except AssertionError:negative.append({'field':field,'object':name,'part':part,'result':'REJECTED'})
    else:raise AssertionError('Damaging field passed')
# A real native coordinate mutation also cannot hide behind material exceptions.
v=nc.bpy.data.objects['Male_Peasant_Legs'].data.vertices[0];co=v.co.copy()
try:
    v.co.x+=.01
    trial=copy.deepcopy(current);trial['signature']=nc.signature()
    try:nc.protect(old,trial,plan)
    except AssertionError:negative.append({'native_probe':'pants vertex moved 10mm','result':'REJECTED'})
    else:raise AssertionError('Native pants movement passed')
finally:v.co=co
assert nc.digest(nc.signature())==nc.digest(current['signature']),'Negative native coordinate probe not restored exactly'
actual=nc.motion();expected=json.loads((base/'motion.json').read_text())
for key in ['frames','phase_sha256','evaluated_counts','all_rigs']:assert actual[key]==expected[key],('Actual geometry/normals/rig motion drift',key)
assert nc.digest(nc.state())==nc.digest(current)
nc.write(out/'motion.json',actual)
nc.write(out/'audit.json',{'status':'PASS','native_sha256':build['candidate_sha256'],'source_sha256':nc.SOURCE_SHA,'baseline_receipt_sha256':nc.sha(base/'receipt.json'),'static':static,'motion':{'phases':241,'all_visible_surfaces':len(actual['evaluated_counts']),'all_rigs':len(actual['all_rigs']),'world_positions_normals_topology_pose_weapon':'BIT EXACT against R33 source at all241 phases','evaluated_counts':actual['evaluated_counts'],'constant_assignments':True},'negative_probes':negative,'native_saves':0,'limits':'Current full carry walk only; no microscopic collision certification, other-action/material export or game acceptance. Existing source geometry/surface contacts unchanged.'})
print('## R34 fresh saved exact model and full241-phase motion PASS',flush=True)
