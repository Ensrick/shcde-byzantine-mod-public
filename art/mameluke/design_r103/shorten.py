"""Reposition the original lamellar cuff lip on the restored original wrist."""
from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff_fit as f
from fit_cuff import skin_world_matrix

def apply(end=.006):
 ob=bpy.data.objects[f.CUFF];z=np.load(H/'inventory.npz');world=z['bracer_world'];raw=z['bracer_raw'];t,rad=f.c.inside(world);names={g.index:g.name for g in ob.vertex_groups}
 ids={int(raw[i]):int(i) for i in np.unique(z['bracer_tri']) if -.09<t[i]<.055 and rad[i]<.095 and f.c.common.weights(ob.data.vertices[int(raw[i])],names,f.RIGHT_GROUPS)>.8}
 assert len(ids)==544;tip=max(t[i] for i in ids.values());w,d=f.c.axis();orig=np.array([v.co[:] for v in ob.data.vertices],np.float32)
 reconstruction=0
 for rawid,i in ids.items():
  desired=world[i]+d*((-.09+(t[i]+.09)*(end+.09)/(tip+.09))-t[i]);skin=skin_world_matrix(ob,ob.data.vertices[rawid]);err=float(np.max(np.abs((skin@np.r_[orig[rawid],1])[:3]-world[i])));assert err<2e-6;reconstruction=max(reconstruction,err)
  ob.data.vertices[rawid].co=(np.linalg.inv(skin)@np.r_[desired,1])[:3]
 ob.data.update();bpy.context.view_layer.update();final=np.array([v.co[:] for v in ob.data.vertices],np.float32);changed=np.flatnonzero(np.any(final!=orig,axis=1));assert set(changed)<=set(ids)
 return {'operation':'Move original distal lamellar bracer lip toward wrist, compressing its last90mm axial region; radial profile, native hand visibility, skinning, geometry topology and all other model parts unchanged. Restored R101 wrist retained; do not apply this to pre-R101 masked hand.','object':ob.name,'ramp_start_m':-.09,'old_tip_m':float(tip),'new_tip_m':end,'selected_vertices':len(ids),'changed_vertex_ids':changed.tolist(),'original_positions':orig[changed].tolist(),'final_positions':final[changed].tolist(),'skin_reconstruction_error_m':reconstruction}

if __name__=='__main__':
 sys.path.insert(0,str(H.parent/'design_r93'));import fit
 f.open_source();before=f.contacts();delta=apply();after=f.contacts();print('## cuff pullback contacts',before,after,flush=True)
 out=f.O/'proof_pullback';assert not out.exists();out.mkdir(parents=True)
 bank={r['name']:r for r in json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text())['images']}
 cam=fit.setup_render(8);bpy.context.scene.render.threads_mode='FIXED';bpy.context.scene.render.threads=2;bpy.context.scene.cycles.use_denoising=True;shot=bank['grip_detail'];fit.old.gk.aim_camera(cam,shot['target'],shot['direction'],shot['ortho_m']);fit.old.gk.render_png(cam,out/'grip_detail.png',(900,900))
 (H/'proof_pullback.json').write_text(json.dumps({'source':f.S['scene_sha256'],'delta':delta,'before':before,'after':after,'image':str(out/'grip_detail.png')},indent=2),encoding='utf-8');print('## original lamellar cuff pullback proof saved',flush=True)
