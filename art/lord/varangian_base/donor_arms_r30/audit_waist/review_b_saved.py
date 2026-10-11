"""Independent saved-v2 field/scope validation and actual v1 rejection. Read-only."""
import bpy,sys,hashlib,json
from pathlib import Path
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');own=Path(__file__).parent
sys.path[:0]=[str(repo/'art/lord/varangian_base/skirt_restore_r29')]
from protected_skirt import snapshot
from evidence import write_evidence
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
spec=json.loads((own/'B_FIELD_PROPOSAL.json').read_text());root=Path('C:/CodexArtBackups/lord-varangian/donor_arms_r30');receipt=json.loads((root/'waist_v2/waist.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert receipt['knots']==spec['field_knots']
assert sha(spec['source_native'])==spec['source_native_sha256']
assert sha(receipt['candidate'])==receipt['candidate_sha256']=='cc4067efa8b5d17d70bfd620a035316c02d0ff2569589b16dc86f2c798e59c4e'
assert sha(spec['native_v1_comparator'])==spec['native_v1_sha256']
original=json.loads(Path('C:/CodexArtBackups/lord-varangian/skirt_restore_r29/audit_attachment_v1/original_skirt_authority.json').read_text())['state']
names=['Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R14_Lamellar_Torso','Lord_R12_Articulated_Lamellar_Skirt']
bpy.ops.wm.open_mainfile(filepath=spec['source_native']);bpy.context.scene.frame_set(240);bpy.context.view_layer.update();old={n:snapshot(bpy.data.objects[n]) for n in names}
def smooth(a,b,z):
 t=float(np.clip((z-a)/(b-a),0,1));return t*t*(3-2*t)
def field(z):
 knots=spec['field_knots'];owners=spec['owners']
 if z<=knots[0][0]:return dict(zip(owners,knots[0][1]))
 if z>=knots[-1][0]:return dict(zip(owners,knots[-1][1]))
 for (a,x),(b,y) in zip(knots,knots[1:]):
  if a<=z<=b:
   t=smooth(a,b,z);return {n:(1-t)*u+t*v for n,u,v in zip(owners,x,y)}
def expected(n,i):
 z=old[n]['co'][i][2];w=old[n]['weights'][i]
 if 'Skirt' in n:return original['weights'][i]
 if 'Torso' in n:
  if z>=1.12:return w.copy()
  t=1-smooth(1.08,1.12,z);f=field(z);return {k:(1-t)*w.get(k,0)+t*f.get(k,0) for k in set(w)|set(f)}
 return field(z)
def inspect(candidate):
 bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.scene.frame_set(240);bpy.context.view_layer.update();report=dict(candidate=str(candidate),sha256=sha(candidate),meshes={},pass_field=True,pass_upper_protected=True,pass_full_original_skirt=True)
 for n in names:
  now=snapshot(bpy.data.objects[n]);rows=[];maximum=0.;failed=0;upper=0;upchanged=[];upper_numeric_error=0.;removed_memberships=[]
  for i,wi in enumerate(now['weights']):
   ex=expected(n,i);error=max(abs(wi.get(k,0)-ex.get(k,0)) for k in set(wi)|set(ex));maximum=max(maximum,error);failed+=int(error>2e-6)
   if 'Torso' in n and old[n]['co'][i][2]>=1.12:
    upper+=1
    upper_numeric_error=max(upper_numeric_error,error)
    if wi!=old[n]['weights'][i]:
     upchanged.append(i)
     removed_memberships.extend(dict(vertex=i,group=k,source_weight=v) for k,v in old[n]['weights'][i].items() if k not in wi)
  report['meshes'][n]=dict(max_expected_field_error=maximum,field_error_vertices=failed,upper_protected_vertices=upper,upper_exact_dictionary_changed_ids=upchanged,upper_numeric_error=upper_numeric_error,upper_removed_membership_count=len(removed_memberships),upper_max_removed_weight=max([m['source_weight'] for m in removed_memberships],default=0),raw_geometry_uv_materials_exact=all(now[k]==old[n][k] for k in ['co','faces','uv','materials']))
  if failed:report['pass_field']=False
  if upchanged:report['pass_upper_protected']=False
  if 'Skirt' in n:
   report['pass_full_original_skirt']=now['weights']==original['weights']
 return report
v1=inspect(spec['native_v1_comparator']);v2=inspect(receipt['candidate'])
write_evidence(out/'saved_field_review.json',dict(status='FAIL protected upper weight metadata; actual B field/fulloriginal skirt pass; visible Bv2 fold rejected separately',source=spec['source_native'],source_sha256=spec['source_native_sha256'],proposal_sha256=sha(own/'B_FIELD_PROPOSAL.json'),v1_RED=v1,v2=v2,limits='Exact current four waist meshes only: fixed-field skin, original upper torso region and all original skirt weights/coordinates/UV/materials. No full rig/action/hand/cape or natural visual fit certification. No model save.'))
assert not v1['pass_field'],'Actual rejected v1 unexpectedly matches B field'
assert v2['pass_field'],v2
assert v2['pass_full_original_skirt'],v2
assert v2['pass_upper_protected'],v2
assert all(v['raw_geometry_uv_materials_exact'] for v in v2['meshes'].values()),v2
print('## saved B field review PASS, actual v1 RED, original upper torso and full skirt exact',flush=True)
