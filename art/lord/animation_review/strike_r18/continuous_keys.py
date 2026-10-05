"""Prevent quaternion sign crossings in ONLY the three new Lord actions."""
from pathlib import Path
setup=Path(__file__).with_name('author.py')
exec(compile(setup.read_text().split('rows=[]\nfor phase')[0],str(setup),'exec'))
ROOT=Path('D:/CodexArtBackups/lord-attack-r18/complete_diagonal');meta=json.loads((ROOT/'authoring_report.json').read_text());assert sha(meta['candidate'])==meta['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=meta['candidate']);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];guard.rig=rig;bpy.context.scene.frame_set(0);guard.structural();fixes=[]
for name in (meta['saved_action'],'Lord_R18_Complete_Mace','Lord_R18_Rigid_Cape_Transport_NOT_Cloth_Sim'):
 action=bpy.data.actions[name];groups={}
 for fc in ac.channelbag(action).fcurves:
  if fc.data_path.endswith('rotation_quaternion'):groups.setdefault(fc.data_path,{})[fc.array_index]=fc
 for path,curves in groups.items():
  assert set(curves)==set(range(4));count=len(curves[0].keyframe_points);previous=None
  for i in range(count):
   values=[curves[j].keyframe_points[i].co.y for j in range(4)]
   if previous is not None and sum(a*b for a,b in zip(previous,values))<0:
    values=[-v for v in values]
    for j,v in enumerate(values):curves[j].keyframe_points[i].co.y=v
    fixes.append(dict(action=name,path=path,frame=float(curves[0].keyframe_points[i].co.x)))
   previous=values
  for fc in curves.values():fc.update()
guard.structural()
new=ROOT/'Lord_R18_Continuous_Attack_REVIEW.blend';bpy.context.scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(new),compress=True)
meta['pre_continuity_candidate_sha256']=meta['candidate_sha256'];meta['candidate_sha256']=sha(new);meta['candidate']=str(new);meta['quaternion_hemisphere_fixes']=fixes
(ROOT/'authoring_report.json').write_text(json.dumps(meta,indent=2));print('## quaternion hemisphere fixes',len(fixes),'candidate',new,flush=True)

