"""Recenter original lamellar opening on actual native wrist; keep its shape."""
from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff_fit as f
from fit_cuff import skin_world_matrix
sys.path.insert(0,str(H.parent/'design_r101'));from glove_profile import section,hull

def apply():
 data=json.loads((H/'intake.json').read_text());z=np.load(H/'inventory.npz');b=np.array(data['basis']);w,d=f.c.axis();ob=bpy.data.objects[f.CUFF]
 openings=[p for p in data['bracer']['components'] if p['count']>20 and p['t'][0]>-.02 and p['t'][1]<.06 and p['radial'][1]<.08];assert len(openings)==1
 p=(z['bracer_weldworld'][openings[0]['vertices']]-w)@b;old=(p[:,1:].min(0)+p[:,1:].max(0))/2
 hand,tri=f.local(bpy.data.objects[f.c.common.HAND]);points=section(hand,tri,w,d,.006);assert len(points)>20
 profile=hull(((points-w)@b)[:,1:]);target=(profile.min(0)+profile.max(0))/2;offset=target-old
 world=z['bracer_world'];raw=z['bracer_raw'];t,rad=f.c.inside(world);names={g.index:g.name for g in ob.vertex_groups}
 ids={int(raw[i]):int(i) for i in np.unique(z['bracer_tri']) if -.09<t[i]<.055 and rad[i]<.095 and f.c.common.weights(ob.data.vertices[int(raw[i])],names,f.RIGHT_GROUPS)>.8};assert len(ids)==544
 tip=max(t[i] for i in ids.values());orig=np.array([v.co[:] for v in ob.data.vertices],np.float32);reconstruction=0
 for rawid,i in ids.items():
  fade=float(np.clip((t[i]+.09)/.07,0,1));fade=fade*fade*(3-2*fade)
  new_t=-.09+(t[i]+.09)*(.096)/(tip+.09)
  desired=world[i]+b@np.r_[new_t-t[i],offset*fade]
  skin=skin_world_matrix(ob,ob.data.vertices[rawid]);err=float(np.max(np.abs((skin@np.r_[orig[rawid],1])[:3]-world[i])));assert err<2e-6;reconstruction=max(reconstruction,err)
  ob.data.vertices[rawid].co=(np.linalg.inv(skin)@np.r_[desired,1])[:3]
 ob.data.update();bpy.context.view_layer.update();final=np.array([v.co[:] for v in ob.data.vertices],np.float32);changed=np.flatnonzero(np.any(final!=orig,axis=1));assert set(changed)<=set(ids)
 return {'operation':'Fit actual original lamellar opening to native wrist center and end at6mm, retaining existing plated radial shape and proximal bracer. No new geometry, mask, hand or joint edits.','object':ob.name,'source_opening_component':openings[0],'source_opening_center':old.tolist(),'actual_hand_center':target.tolist(),'radial_center_offset_m':offset.tolist(),'hand_section_points':len(points),'ramp_start_m':-.09,'old_tip_m':float(tip),'new_tip_m':.006,'selected_vertices':len(ids),'changed_vertex_ids':changed.tolist(),'original_positions':orig[changed].tolist(),'final_positions':final[changed].tolist(),'skin_reconstruction_error_m':reconstruction}

if __name__=='__main__':
 sys.path.insert(0,str(H.parent/'design_r93'));import fit
 f.open_source();before=f.contacts();delta=apply();after=f.contacts();print('## actual center fit',delta['radial_center_offset_m'],before,after,flush=True)
 out=f.O/'proof_centered';assert not out.exists();out.mkdir(parents=True)
 bank={r['name']:r for r in json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text())['images']}
 cam=fit.setup_render(8);bpy.context.scene.render.threads_mode='FIXED';bpy.context.scene.render.threads=2;bpy.context.scene.cycles.use_denoising=True;shot=bank['grip_detail'];fit.old.gk.aim_camera(cam,shot['target'],shot['direction'],shot['ortho_m']);fit.old.gk.render_png(cam,out/'grip_detail.png',(900,900))
 (H/'proof_centered.json').write_text(json.dumps({'source':f.S['scene_sha256'],'delta':delta,'before':before,'after':after,'image':str(out/'grip_detail.png')},indent=2),encoding='utf-8');print('## centered original lamellar cuff proof saved',flush=True)
