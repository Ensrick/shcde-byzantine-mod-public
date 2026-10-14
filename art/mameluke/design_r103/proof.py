from pathlib import Path
import sys,json,bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff_fit as f
sys.path.insert(0,str(H.parent/'design_r93'));import fit
f.O.mkdir(parents=True,exist_ok=True);out=f.O/'proof_d';assert not out.exists();out.mkdir()
bank={r['name']:r for r in json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text(encoding='utf-8'))['images']}
f.open_source();before=f.contacts();delta=f.apply(.004);after=f.contacts()
print('## cuff contacts source/candidate',before,after,flush=True)
cam=fit.setup_render(8);bpy.context.scene.render.threads_mode='FIXED';bpy.context.scene.render.threads=2;bpy.context.scene.cycles.use_denoising=True
shot=bank['grip_detail'];fit.old.gk.aim_camera(cam,shot['target'],shot['direction'],shot['ortho_m']);fit.old.gk.render_png(cam,out/'grip_detail.png',(900,900))
(H/'proof_d.json').write_text(json.dumps({'source':f.S['scene_sha256'],'source_contact':before,'candidate_contact':after,'delta':delta,'image':str(out/'grip_detail.png')},indent=2),encoding='utf-8')
print('## local proof saved',str(out/'grip_detail.png'),flush=True)
