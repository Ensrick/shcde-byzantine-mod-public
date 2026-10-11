"""Test the proportional fit helper against frozen R92, never save a scene."""
from pathlib import Path
import bpy,json,sys,numpy as np
H=Path(__file__).resolve().parent;P=H.parents[1];sys.path[:0]=[str(H),str(P/'design_r88'),str(P/'design_r74')]
import guard as g,idle as old,helmet_fit as hf
S=json.loads((P/'design_r92/scene_receipt.json').read_text());assert g.sha(S['scene'])==S['scene_sha256'];assert not (H/'fit_helper_test.json').exists()
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
protected={o.name:g.geo(o) for o in s.objects if o.type=='MESH' and o.name not in ['Mameluke_Lower_Helmet_R14','Mameluke_Folded_Helmet_Rim_Wrap_R24']}
rig=bpy.data.objects[s['Mameluke_R92_actor_rig']];helmet=bpy.data.objects['Mameluke_Lower_Helmet_R14'];wrap=bpy.data.objects['Mameluke_Folded_Helmet_Rim_Wrap_R24'];head=bpy.data.objects['CC0_Head_Only'];mask=head.modifiers['Hide_scalp_covered_by_helmet_R26'];mask.show_viewport=mask.show_render=False;bpy.context.view_layer.update()
applied=hf.pure_uniform_kit(rig,helmet,wrap,1.075,.009);audit=hf.shell_head_audit(rig,helmet,head,bpy.data.objects['CC0_Eyes']);assert audit['full_head_shell_triangle_pairs']==0 and audit['eyes_shell_triangle_pairs']==0
nasal=json.loads((P/'design_r13/probe.json').read_text())['selected_vertices'];kit=hf.kit_clearance_audit(rig,helmet,wrap,head,bpy.data.objects['CC0_Eyes'],nasal)
assert kit['nasal_head_triangle_pairs']==0 and kit['nasal_eyes_triangle_pairs']==0
assert kit['folded_wrap_head_triangle_pairs']==0 and kit['folded_wrap_eyes_triangle_pairs']==0
assert min(q['nearest_min_m'] for q in audit['regions'].values())>=.001
assert min(q['radial_min_m'] for q in audit['regions'].values())>=.001
for n,d in protected.items():assert g.geo(bpy.data.objects[n])==d,n
cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,8);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=1;s.cycles.device='CPU';cam=old.gk.ensure_camera('R93 proportional whole helmet helper proof');O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r93/head_audit');rows=[]
for name,d in [('fit1075_front',(0,1,-.06)),('fit1075_back',(0,-1,-.06)),('fit1075_side',(1,0,-.06))]:
 old.gk.aim_camera(cam,(0,-.315,2.21),d,.54);q=O/(name+'.png');assert not q.exists();old.gk.render_png(cam,q,(480,480));rows.append(dict(name=name,path=str(q),sha256=g.sha(q)));print('## R93 fitted whole shell helper proof',name,flush=True)
assert g.sha(S['scene'])==S['scene_sha256']
(H/'fit_helper_test.json').write_text(json.dumps(dict(source=S['scene'],source_sha256=S['scene_sha256'],helper_fit=applied,current_shell_audit=audit,complete_kit_audit=kit,protected_other_geometry=len(protected),renders=rows,scope='In-memory R92 shell/wrap audition only, scalp restored. R92 rejected stretched neck remains visibly present. No native save, integration, or motion validation.',installed=False),indent=2));print('## R93 helper native test passes',json.dumps(audit),flush=True);print('## R93 whole kit contacts',json.dumps({k:v for k,v in kit.items() if not k.endswith('ids')}),flush=True)
