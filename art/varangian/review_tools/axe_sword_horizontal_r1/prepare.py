"""Claim a separate exact-source case and adapt only owned copies of the proven pipeline."""
import json,hashlib,sys
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_sword_horizontal_r1';P=R/'art/varangian/review_tools/axe_sword_overhead_r2';sys.path.insert(0,str(R/'art/varangian/review_tools/axe_overhead_r1'))
from safe_rows import commit
claim='2026-10-14 Sol CLAIM one-handed axe horizontal R1: author Do it after selecting actual approved sword R7 horizontal cut. Preserve R7 whole-body motion/timing, current original normal local hands and fitted shield; adapt existing axe attachment only. Owned review_tools/axe_sword_horizontal_r1 and review/axe_sword_horizontal_r1; Melee2/U-VAR-02 evidence rows. Complete three-view native preview; no sprites/export/install/runtime/game/desktop. Existing axe idle/overhead and sword approvals remain frozen.'
commit(R,{'whole':[(H/'prepare.py').relative_to(R).as_posix()],'rows':[{'path':'WORK_LOG.md','after':None,'text':claim}]},'art: claim exact sword horizontal replay for axe\n\nAgent: Sol (ChatGPT Codex)\n')
O.mkdir(exist_ok=False);sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
files=['art/varangian/review/sword_body_drive_r7/Varangian_Sword_Horizontal_Drive_R7.blend','art/varangian/review_tools/sword_body_drive_r7/manifest.json','art/varangian/review_tools/sword_body_drive_r7/README.md','art/varangian/review_tools/sword_body_drive_r7/reference_review.json','art/varangian/review/axe_combat_idle_r1/candidate_a.blend','art/varangian/review_tools/axe_combat_idle_r1/AUTHOR_APPROVAL_2026-10-13.json','art/varangian/review/axe_sword_overhead_r2/candidate.blend','art/varangian/review_tools/axe_sword_overhead_r2/AUTHOR_APPROVAL_2026-10-14.json','art/varangian/composite_review/render.py','art/varangian/review/danish_straight_legs_r5/sole_regions.json','art/varangian/review_tools/axe_overhead_r1/grip_proxy.py','art/varangian/review_tools/axe_overhead_r1/rigid_grip_b.py','art/varangian/review_tools/axe_overhead_r1/geometry.py','art/shared_humanoid/assets/UAL2_Standard.glb']
assert sha(R/files[0])=='f51f0acc1f0d2056d8bbe8658f958769a835fdfb226f5dd95a3a177d50ed1520'
sources={'action_authority':files[0],'appearance_authority':files[4],'author_request':'Do it, after selecting one-handed axe horizontal cut using actual approved sword R7 swing.','body_frames':[25,70],'fps':30,'human_provenance':'R7 README/reference_review: original Quaternius CC0 UAL2 Sword_Regular_A plus recovery, through Icon Bearer R82 and approved sword revisions. R7 is an approved checkpoint, not biomechanical ground truth.','space':'152GiB free at doctor; estimated derived review under0.15GiB in this owned ignored folder; no Downloads scratch.','files':{n:sha(R/n) for n in files},'pipeline_sources':{n:sha(P/n) for n in ['build.py','check2.py','render.py','package.py','encode.py','run_stage.py']}}
(H/'SOURCES.json').write_text(json.dumps(sources,indent=2)+'\n')
def base(n):return (P/n).read_text().replace('axe_sword_overhead_r2','axe_sword_horizontal_r1')
def replace(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
s=base('build.py').replace('sword_backswing_r4/Varangian_Sword_Backswing_R4.blend','sword_body_drive_r7/Varangian_Sword_Horizontal_Drive_R7.blend').replace('707b84f5308e1f185429ed7f2dfbbb414fd630c16aba7a010019fb3c0739a045','f51f0acc1f0d2056d8bbe8658f958769a835fdfb226f5dd95a3a177d50ed1520').replace('range(97)','range(91)').replace('[25,73]','[25,70]').replace('sc.frame_end=73','sc.frame_end=70').replace('Exact approved sword R4 replay','Exact approved sword R7 horizontal replay').replace("'sample_count':97","'sample_count':91")
a=s.index('# A constant axe-only roll');z=s.index('# Replay guard:')
fit='''# A constant weapon-only shaft roll aligns the cutting edge to the actual delivery.
cut0,cut1=41.47424265979264,45.74708892950251
rows=[]
for i in range(81):
 t=cut0+(cut1-cut0)*i/80;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();m=axe.matrix_world.copy();rows.append((m,m@Vector((0,0,.55))))
angles=[]
for i in range(1,len(rows)-1):
 m,point=rows[i];v=rows[i+1][1]-rows[i-1][1];axis=(m.to_3x3()@Vector((0,0,1))).normalized();perp=v-axis*v.dot(axis)
 if perp.length<1e-6:continue
 desired=m.to_3x3().inverted()@perp;angle=math.atan2(-desired.x,desired.y);angles.append((angle,perp.length))
assert angles
roll=math.atan2(sum(w*math.sin(a) for a,w in angles),sum(w*math.cos(a) for a,w in angles))
mounts[axe.name]=mounts[axe.name]@Matrix.Rotation(roll,4,'Z');sc.frame_set(25);bpy.context.view_layer.update();bone_mount(axe,'hand_r',mounts[axe.name])
# Measure the actual equipped axe head, face normal and cutting direction.
edge_rows=[]
for i in range(81):
 t=cut0+(cut1-cut0)*i/80;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();m=axe.matrix_world.copy();edge_rows.append((t,m,m@Vector((0,.20,.55))))
edge=[]
for i in range(1,len(edge_rows)-1):
 t,m,head=edge_rows[i];v=(edge_rows[i+1][2]-edge_rows[i-1][2])/(2*(cut1-cut0)/80/30);normal=(m.to_3x3()@Vector((1,0,0))).normalized();direction=(m.to_3x3()@Vector((0,1,0))).normalized();axis=(m.to_3x3()@Vector((0,0,1))).normalized();perp=v-axis*v.dot(axis)
 edge.append({'frame':t,'head_speed_m_s':v.length,'plane_velocity_fraction':abs(normal.dot(v.normalized())),'cutting_edge_velocity_dot':direction.dot(perp.normalized())})
(O/'edge_direction.json').write_text(json.dumps({'samples':edge,'axe_roll_only_deg':math.degrees(roll),'scope':'Actual evaluated axe head/normal/edge; rigid mount changes only, no wrist or body motion edit.'},indent=2))
'''
s=s[:a]+fit+s[z:]
# Use a fixed complete-action camera framing derived from all actual displayed meshes.
s=replace(s,'maximum=0;hand_error=0','maximum=0;hand_error=0;bounds={v:[1e9,-1e9,1e9,-1e9] for v in [\'game\',\'quarter\',\'side\']};view_specs=[(\'game\',45,30),(\'quarter\',45,12),(\'side\',90,10)]')
s=replace(s," for n,m in hands.items():hand_error=max(hand_error,err(rig.pose.bones[n].matrix_basis,m))",''' for n,m in hands.items():hand_error=max(hand_error,err(rig.pose.bones[n].matrix_basis,m))
 dg=bpy.context.evaluated_depsgraph_get();points=[]
 for ob in bpy.data.objects:
  if ob.type!='MESH' or ob.hide_render:continue
  ev=ob.evaluated_get(dg)
  if not ev.data.vertices:continue
  points.extend(ev.matrix_world@Vector(co) for co in ev.bound_box)
 for view,yaw,elev in view_specs:
  rz=Matrix.Rotation(math.radians(yaw),3,'Z');up=Vector((0,math.sin(math.radians(elev)),math.cos(math.radians(elev))))
  for point in points:
   q=rz@point;x=q.x;y=q.dot(up);v=bounds[view];v[0]=min(v[0],x);v[1]=max(v[1],x);v[2]=min(v[2],y);v[3]=max(v[3],y)
 framing={}
 for view,yaw,elev in view_specs:
  lo,hi,bottom,top=bounds[view];up=Vector((0,math.sin(math.radians(elev)),math.cos(math.radians(elev))));focus=Vector(((lo+hi)/2,0,0))+up*((bottom+top)/2);framing[view]={'focus':list(focus),'ortho_scale':max(2.9,top-bottom+.24,(hi-lo+.24)*480/420),'yaw':yaw,'elev':elev,'bounds_screen':[lo,hi,bottom,top]}
 scale=max(v['ortho_scale'] for v in framing.values())
 for v in framing.values():v['ortho_scale']=scale''')
s=replace(s,"'cloth':'Current fitted kinematic cloak", "'framing':framing,'cloth':'Current fitted kinematic cloak")
(H/'build.py').write_text(s)
s=base('check2.py');s=replace(s,"  rows.append(row)","  rows.append(row)\n  if len(rows)%10==0:print('NATIVE_REPLAY_AUDIT',len(rows),'/91',flush=True)");(H/'check.py').write_text(s)
s=base('render.py').replace('range(25,74)','range(25,71)').replace("'native_frames':49","'native_frames':46").replace('for f in [43,55]','for f in [41,46]')
s=replace(s,'sc.frame_set(f);camera(angle,elev);comp.shot(folder/f\'{f:03d}.png\')',"sc.frame_set(f);fr=b['framing'][view];camera(angle,elev,Vector(fr['focus']),fr['ortho_scale']);comp.shot(folder/f'{f:03d}.png')")
s=s.replace('sc.frame_set(f);camera(angle,elev);comp.shot(folder/f\'{view}_{f}.png\')',"sc.frame_set(f);fr=b['framing']['side' if view=='side' else 'quarter'];camera(angle,elev,Vector(fr['focus']),fr['ortho_scale']);comp.shot(folder/f'{view}_{f}.png')")
(H/'render.py').write_text(s)
s=base('package.py').replace('len(paths)==49','len(paths)==46').replace('range(0,49,12)','range(0,46,12)').replace('min(a+36,73)','min(a+36,70)').replace('/073','/070');(H/'package.py').write_text(s)
s=base('encode.py').replace("glob('*.png'))[:48]","glob('*.png'))").replace('len(files)==48','len(files)==46').replace('duration=96','duration=92').replace('frame_end=96','frame_end=92').replace('clip.frame_duration==96','clip.frame_duration==92').replace("'frames':96","'frames':92").replace("'seconds':3.2","'seconds':92/30").replace("'unique_native_frames':48","'unique_native_frames':46").replace("f'overhead_{view}.mp4'","f'horizontal_{view}.mp4'")
(H/'encode.py').write_text(s)
(H/'run_stage.py').write_text(base('run_stage.py'))
(H/'record_board.py').write_text(base('record_board.py').replace('exact sword overhead replay','exact sword horizontal replay'))
print('EXACT_HORIZONTAL_CASE_PREPARED',len(sources['files']),'frozen source inputs')
