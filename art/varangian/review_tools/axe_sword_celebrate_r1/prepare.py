"""New owned celebration case; exact approved action, current original normal fists."""
import json,hashlib,sys,ast
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_sword_celebrate_r1';P=R/'art/varangian/review_tools/axe_sword_horizontal_r1';sys.path.insert(0,str(R/'art/varangian/review_tools/axe_overhead_r1'))
from safe_rows import commit
claim='2026-10-14 Sol CLAIM one-handed axe celebration R1: author Do it after selecting actual approved sword celebration R2. Reuse complete raise/three shakes/recovery and timing; retain current normal local hands, fitted forearm shield/hardware, original axe and outfit. Owned review_tools/axe_sword_celebrate_r1 and review/axe_sword_celebrate_r1; Celebrate/U-VAR-02 pending evidence only. Full native three-view review, no sprite/export/install/runtime/game/desktop. Existing sword9/9 and axe3/9 approvals remain frozen.'
commit(R,{'whole':[(H/'prepare.py').relative_to(R).as_posix()],'rows':[{'path':'WORK_LOG.md','after':None,'text':claim}]},'art: claim Varangian axe celebration source replay\n\nAgent: Sol (ChatGPT Codex)\n')
O.mkdir(exist_ok=False);sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
files=['art/varangian/review/sword_celebrate_r2/Varangian_Sword_Celebration_R2.blend','art/varangian/review_tools/sword_celebrate_r2/manifest.json','art/varangian/review_tools/sword_celebrate_r2/README.md','art/varangian/review_tools/sword_celebrate_r2/case.json','art/varangian/review/axe_combat_idle_r1/candidate_a.blend','art/varangian/review_tools/axe_combat_idle_r1/AUTHOR_APPROVAL_2026-10-13.json','art/varangian/review_tools/axe_sword_horizontal_r1/AUTHOR_APPROVAL_2026-10-14.json','art/varangian/composite_review/render.py','art/varangian/review/danish_straight_legs_r5/sole_regions.json','art/varangian/review_tools/axe_overhead_r1/grip_proxy.py','art/varangian/review_tools/axe_overhead_r1/rigid_grip_b.py','art/varangian/review_tools/axe_overhead_r1/geometry.py','art/reference_workflow/sources/kaykit_adventurers_1_0/Knight.glb']
assert sha(R/files[0])=='b6607a30f6e1029298858e12600e955cef676a7bf02cf83ff34796471479f29d'
sources={'action_authority':files[0],'appearance_authority':files[4],'author_request':'Do it, after selecting celebration using actual approved sword R2: raise and shake axe and shield.','frames':[25,155],'fps':30,'human_provenance':'Sword R2 notes cite original CC0 Kay Lousberg Cheer,18 original samples inspected for that source round. This pass reuses the exact approved checkpoint; no fresh human audition or biomechanical certification claimed.','space':'125.67GiB free at doctor; owned derived review estimate under0.25GiB. Compact320x384 native full-motion frames plus480x576 proofs; no Downloads scratch.','files':{n:sha(R/n) for n in files},'pipeline_sources':{n:sha(P/n) for n in ['build.py','check.py','render.py','package.py','encode.py','run_stage.py']}}
(H/'SOURCES.json').write_text(json.dumps(sources,indent=2)+'\n')
def base(n):return (P/n).read_text().replace('axe_sword_horizontal_r1','axe_sword_celebrate_r1')
def replace(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
s=base('build.py').replace('sword_body_drive_r7/Varangian_Sword_Horizontal_Drive_R7.blend','sword_celebrate_r2/Varangian_Sword_Celebration_R2.blend').replace('f51f0acc1f0d2056d8bbe8658f958769a835fdfb226f5dd95a3a177d50ed1520','b6607a30f6e1029298858e12600e955cef676a7bf02cf83ff34796471479f29d').replace('range(91)','range(261)').replace('[25,70]','[25,155]').replace('sc.frame_end=70','sc.frame_end=155').replace('Exact approved sword R7 horizontal replay','Exact approved sword R2 celebration replay').replace("'sample_count':91","'sample_count':261").replace('*480/420','*384/320')
a=s.index('# A constant weapon-only shaft roll');z=s.index('# Replay guard:');s=s[:a]+"# Celebration retains the approved idle axe mounting; no strike edge fit or wrist edit.\nroll=0.\n"+s[z:]
s=replace(s,"maximum=0;hand_error=0;bounds=","maximum=0;hand_error=0;gesture=[];bounds=")
s=replace(s," for n,m in hands.items():hand_error=max(hand_error,err(rig.pose.bones[n].matrix_basis,m))",''' for n,m in hands.items():hand_error=max(hand_error,err(rig.pose.bones[n].matrix_basis,m))
 g={'frame':t,'hands':{},'elbow_flex_deg':{}}
 for side in 'lr':
  shoulder,elbow,wrist=[rig.matrix_world@rig.pose.bones[n+'_'+side].head for n in ['upperarm','lowerarm','hand']];g['hands'][side]=list(wrist);g['elbow_flex_deg'][side]=math.degrees((elbow-shoulder).angle(wrist-elbow))
 g['axe_head']=list(axe.matrix_world@Vector((0,.20,.55)));gesture.append(g)
 if len(gesture)%30==0:print('CELEBRATION_REPLAY',len(gesture),'/261',flush=True)''')
s=replace(s,"(O/'build_receipt.json').write_text", "(O/'gesture_observations.json').write_text(json.dumps({'candidate_sha256':sha(C),'source_sha256':sha(D),'samples':gesture,'scope':'Actual native wrist rise/elbow flex/axe-head observations; authored source kinematics, not physical dynamics.'},indent=2))\n(O/'build_receipt.json').write_text")
(H/'build.py').write_text(s)
s=base('check.py').replace("'/91'","'/261'")
s=replace(s,"row['empty_legacy_display_meshes']=[n for n,tr in surfaces.items() if tr is None]", "row['shield_surface_crossings']={n:len(tree(board).overlap(tr)) for n,tr in surfaces.items() if tr is not None and n not in [board.name,'Male_Peasant_Arms']};row['empty_legacy_display_meshes']=[n for n,tr in surfaces.items() if tr is None]")
# Cache the shield tree once per integer frame instead of recreating it per body surface.
s=s.replace("row['shield_surface_crossings']={n:len(tree(board).overlap(tr))", "st=tree(board);row['shield_surface_crossings']={n:len(st.overlap(tr))")
(H/'check.py').write_text(s)
s=base('render.py').replace('comp.setup_camera(420,4)','comp.setup_camera(320,4)').replace('resolution_x=420','resolution_x=320').replace('resolution_y=480','resolution_y=384').replace('range(25,71)','range(25,156)').replace("'native_frames':46","'native_frames':131").replace('[420,480]','[320,384]').replace('for f in [41,46]','for f in [57,69,93]').replace('*480/420','*576/480')
s=replace(s,"folder=O/'proof';folder.mkdir(exist_ok=False)","folder=O/'proof';folder.mkdir(exist_ok=False);sc.render.resolution_x=480;sc.render.resolution_y=576")
(H/'render.py').write_text(s)
s=base('encode.py').replace('len(files)==46','len(files)==131').replace('duration=92','duration=262').replace('frame_end=92','frame_end=262').replace('clip.frame_duration==92','clip.frame_duration==262').replace("'frames':92","'frames':262").replace("'seconds':92/30","'seconds':262/30").replace("'unique_native_frames':46","'unique_native_frames':131").replace('resolution_x=420','resolution_x=320').replace('resolution_y=480','resolution_y=384').replace('(420,480)','(320,384)').replace("f'horizontal_{view}.mp4'","f'celebrate_{view}.mp4'")
(H/'encode.py').write_text(s)
s=base('run_stage.py').replace('creationflags=subprocess.CREATE_NO_WINDOW','creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS');(H/'run_stage.py').write_text(s)
(H/'record_board.py').write_text(base('record_board.py').replace('exact sword horizontal replay','axe celebration source replay'))
for p in H.glob('*.py'):ast.parse(p.read_text(),filename=str(p))
print('CELEBRATION_CASE_PREPARED',len(files),'source inputs; full131-frame action')
