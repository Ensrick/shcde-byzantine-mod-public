"""Fit the actual opening as a coherent rim, plus its original cloth underlayer."""
from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff_fit as f
from fit_cuff import skin_world_matrix
sys.path.insert(0,str(H.parent/'design_r101'));from glove_profile import section,hull
COAT='Mameluke_R102_Lamellar_Mameluke_Dark_Metal_Lamellar_R8'

def apply():
 data=json.loads((H/'intake.json').read_text());z=np.load(H/'inventory.npz');b=np.array(data['basis']);w,d=f.c.axis();ob=bpy.data.objects[f.CUFF]
 openings=[p for p in data['bracer']['components'] if p['count']>20 and p['t'][0]>-.02 and p['t'][1]<.06 and p['radial'][1]<.08];assert len(openings)==1
 ring=openings[0]['vertices'];points=z['bracer_weldworld'];local=(points-w)@b;old=(local[ring,1:].min(0)+local[ring,1:].max(0))/2;oldhalf=np.ptp(local[ring,1:],axis=0)/2
 hand,tri=f.local(bpy.data.objects[f.c.common.HAND]);hp=section(hand,tri,w,d,.006);assert len(hp)>20;profile=hull(((hp-w)@b)[:,1:]);center=(profile.min(0)+profile.max(0))/2;half=np.ptp(profile,axis=0)/2+.006;scale=half/oldhalf
 adj={int(i):set(v) for i,v in data['bracer']['weld_adjacency'].items()};main=set(ring);queue=list(ring)
 while queue:
  i=queue.pop()
  for j in adj[i]-main:main.add(j);queue.append(j)
 radial=np.linalg.norm(local[:,1:],axis=1)
 targets={i:w+b@np.r_[.006,center+(local[i,1:]-old)*scale]-points[i] for i in ring}
 free=[i for i in sorted(main) if local[i,0]>-.110 and radial[i]<.095 and i not in targets];lookup={i:k for k,i in enumerate(free)}
 assert free and len(main)>len(ring);matrix=np.zeros((len(free),len(free)));rhs=np.zeros((len(free),3))
 for i,k in lookup.items():
  for j in adj[i]:
   weight=1/max(np.linalg.norm(points[i]-points[j]),.001);matrix[k,k]+=weight
   if j in lookup:matrix[k,lookup[j]]-=weight
   elif j in targets:rhs[k]+=weight*targets[j]
 solved=np.linalg.solve(matrix,rhs);deltas=dict(targets);deltas.update({i:solved[k] for i,k in lookup.items()});assert all(np.isfinite(v).all() for v in deltas.values())
 # Independent studs/plates follow the same smooth measured cuff field.
 known=np.array(sorted(deltas));field=np.array([deltas[i] for i in known]);rawsets=data['bracer']['weld_rawsets']
 original=np.array([v.co[:] for v in ob.data.vertices],np.float32);names={g.index:g.name for g in ob.vertex_groups};moved={}
 for i in range(len(points)):
  if not(-.110<local[i,0]<.055 and radial[i]<.095):continue
  if not all(f.c.common.weights(ob.data.vertices[j],names,f.RIGHT_GROUPS)>.8 for j in rawsets[i]):continue
  if i in deltas:delta=deltas[i]
  elif i not in main:
   distances=np.linalg.norm(points[known]-points[i],axis=1);nearest=np.argsort(distances)[:4];weight=1/np.maximum(distances[nearest],.001)**2;delta=np.average(field[nearest],axis=0,weights=weight)
  else:continue
  for rawid in rawsets[i]:
   skin=skin_world_matrix(ob,ob.data.vertices[rawid]);assert np.max(np.abs((skin@np.r_[original[rawid],1])[:3]-points[i]))<2e-6
   ob.data.vertices[rawid].co=(np.linalg.inv(skin)@np.r_[points[i]+delta,1])[:3];moved[rawid]=delta
 ob.data.update();bpy.context.view_layer.update();final=np.array([v.co[:] for v in ob.data.vertices],np.float32)
 parts={ob.name:{'changed_vertex_ids':sorted(moved),'original_positions':original[sorted(moved)].tolist(),'final_positions':final[sorted(moved)].tolist()}}
 # Original coat has two belt masks. Read its raw native skinned surface with
 # those masks temporarily disabled, then restore their exact state.
 coat=bpy.data.objects[COAT];state=[(m,m.show_viewport) for m in coat.modifiers]
 for m,_ in state:
  if m.type!='ARMATURE':m.show_viewport=False
 bpy.context.view_layer.update();cv,ct=f.mesh(coat);assert len(cv)==len(coat.data.vertices)
 for m,visible in state:m.show_viewport=visible
 bpy.context.view_layer.update();t,rad=f.c.inside(cv);mapping={g.index:g.name for g in coat.vertex_groups}
 ids=[q.index for q in coat.data.vertices if -.09<t[q.index]<.08 and rad[q.index]<.095 and f.c.common.weights(q,mapping,f.RIGHT_GROUPS|{'hand_r'})>.8];assert len(ids)>30
 tip=max(t[ids]);edge=[i for i in ids if t[i]>tip-.015];assert len(edge)>3
 xy=((cv[edge]-w)@b)[:,1:];innercenter=(xy.min(0)+xy.max(0))/2;innerhalf=np.ptp(xy,axis=0)/2;innerscale=(np.ptp(profile,axis=0)/2+.003)/innerhalf;assert np.isfinite(innerscale).all() and all(innerhalf>.010)
 orig=np.array([v.co[:] for v in coat.data.vertices],np.float32)
 for i in ids:
  fade=float(np.clip((t[i]+.09)/.07,0,1));fade=fade*fade*(3-2*fade);newt=-.09+(t[i]+.09)*(.082)/(tip+.09);localxy=((cv[i]-w)@b)[1:]
  radial_delta=(center+(localxy-innercenter)*innerscale-localxy)*fade
  desired=cv[i]+b@np.r_[newt-t[i],radial_delta];skin=skin_world_matrix(coat,coat.data.vertices[i]);assert np.max(np.abs((skin@np.r_[orig[i],1])[:3]-cv[i]))<2e-6;coat.data.vertices[i].co=(np.linalg.inv(skin)@np.r_[desired,1])[:3]
 coat.data.update();bpy.context.view_layer.update();fin=np.array([v.co[:] for v in coat.data.vertices],np.float32);changed=np.flatnonzero(np.any(fin!=orig,axis=1));assert set(changed)<=set(ids)
 parts[coat.name]={'changed_vertex_ids':changed.tolist(),'original_positions':orig[changed].tolist(),'final_positions':fin[changed].tolist()}
 return {'operation':'Fit original lamellar plated opening as a coherent rim at actual wrist plane/center; harmonic fade to protected proximal bracer, independent details follow same field. Original cloth cuff aligns underneath, belt masks restored exactly. No added/hidden mesh, hand/mask/finger/joint/material change.','source_ring':openings[0],'main_connected_vertices':len(main),'harmonic_free_vertices':len(free),'cuff_station_m':.006,'cloth_station_m':-.008,'outer_profile_clearance_m':.006,'inner_profile_clearance_m':.003,'cloth_selected_vertices':len(ids),'inner_center':innercenter.tolist(),'inner_radial_scale':innerscale.tolist(),'actual_hand_center':center.tolist(),'original_opening_center':old.tolist(),'radial_profile_scale':scale.tolist(),'parts':parts}

if __name__=='__main__':
 sys.path.insert(0,str(H.parent/'design_r93'));import fit
 f.open_source();before=f.contacts();delta=apply();after=f.contacts();print('## coherent rim fit',before,after,flush=True)
 out=f.O/'proof_join_layers';assert not out.exists();out.mkdir(parents=True)
 bank={r['name']:r for r in json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text())['images']};cam=fit.setup_render(8);bpy.context.scene.render.threads_mode='FIXED';bpy.context.scene.render.threads=2;bpy.context.scene.cycles.use_denoising=True;shot=bank['grip_detail'];fit.old.gk.aim_camera(cam,shot['target'],shot['direction'],shot['ortho_m']);fit.old.gk.render_png(cam,out/'grip_detail.png',(900,900))
 (H/'proof_join_layers.json').write_text(json.dumps({'source':f.S['scene_sha256'],'delta':delta,'before':before,'after':after,'image':str(out/'grip_detail.png')},indent=2),encoding='utf-8');print('## coherent original lamellar cuff proof saved',flush=True)
