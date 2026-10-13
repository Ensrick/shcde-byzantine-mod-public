"""Diagnostic: original hand geometry without its partial-wrist visibility mask."""
from pathlib import Path
import sys,json,bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r100'));import cuff_layers as c
s=json.loads((H.parent/'design_r100/scene_receipt.json').read_text(encoding='utf-8'));assert c.a.g.sha(s['scene'])==s['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=s['scene']);c.a.frame(1)
hand=bpy.data.objects[c.common.HAND];mask=next(q for q in hand.modifiers if q.type=='MASK');mask.show_viewport=False;mask.show_render=False;bpy.context.view_layer.update()
sys.path.insert(0,str(H.parent/'design_r93'));import fit
prior=json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text(encoding='utf-8'));shot=next(r for r in prior['images'] if r['name']=='grip_detail')
out=Path('C:/Users/danjo/Downloads/Mameluke_R101_Sleeve_Fit_Review/unmasked_probe');assert not out.exists();out.mkdir()
cam=fit.setup_render(8);bpy.context.scene.render.threads_mode='FIXED';bpy.context.scene.render.threads=2;bpy.context.scene.cycles.use_denoising=True
fit.old.gk.aim_camera(cam,shot['target'],shot['direction'],shot['ortho_m']);dest=out/'grip_detail.png';fit.old.gk.render_png(cam,dest,(900,900));print('## Original unmasked wrist diagnostic',flush=True)
(H/'unmasked_probe_receipt.json').write_text(json.dumps({'source_scene':s['scene'],'source_sha256':s['scene_sha256'],'diagnostic_only':'Whole hand visibility mask off for this render, source unchanged; not a final full-body candidate.','image':str(dest),'sha256':c.a.g.sha(dest)},indent=2),encoding='utf-8')
