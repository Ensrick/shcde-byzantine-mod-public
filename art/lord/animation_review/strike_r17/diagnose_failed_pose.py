from pathlib import Path
import json
p=Path(__file__).with_name('author.py')
exec(compile(p.read_text().split('for n in skinFields:staticSkin[n]=np.array(rig.pose.bones[n].matrix)\npredicted=')[0],str(p),'exec'))
r=json.loads((ROOT/'authoring_report.json').read_text());row=r['samples'][-1];prior=json.loads((ROOT/'body_prior.json').read_text())
def s5(t):
 t=max(0,min(1,t));return t*t*t*(10+t*(-15+6*t))
t=s5(min(1,row['descent_phase']*1.4));f=8+36*t;i=min(int(f),43);u=f-i
for n in prior['names']:
 A=Matrix(prior['rows'][i]['body'][n]);B=Matrix(prior['rows'][i+1]['body'][n]);rig.pose.bones[n].matrix_basis=Matrix.LocRotScale(A.translation.lerp(B.translation,u),A.to_quaternion().slerp(B.to_quaternion(),u),A.to_scale().lerp(B.to_scale(),u))
bpy.context.view_layer.update();protract(r['entry']['degrees']+(35-r['entry']['degrees'])*s5(3*t))
for s,m in models.items():
 m.refresh();k=0 if s=='l' else 7;m.apply(row['values'][k:k+7])
bpy.context.view_layer.update();weapon.matrix_world=Matrix(row['weapon_world']);hands=current(np.array(row['values']))[0]
for n in skinFields:staticSkin[n]=np.array(rig.pose.bones[n].matrix)
pred=skin_guide(hands);actual=gk.world_mesh(skin)[0][guideIds];err=np.linalg.norm(pred-actual,axis=1)
_,N,O=hull(gk.world_mesh(torso)[0]);signed=np.max(np.einsum('ij,kj->ik',pred,N)-O,axis=1)
print('## Failed pose predictor error mm',float(err.max()*1000),'min clearance mm',float(signed.min()*1000),flush=True)
print('## Worst predicted surface',[(int(guideIds[k]),float(signed[k]*1000),float(err[k]*1000)) for k in np.argsort(signed)[:10]],flush=True)
for s in 'lr':
 for orig,key in [('upperarm_'+s,'UpperDriver'),('lowerarm_'+s,'LowerDriver'),('hand_'+s,'HandDriver')]:
  print('## Actual native bone error',orig,float(np.max(np.abs(hands[s][3][key]-np.array(rig.pose.bones[orig].matrix)))),flush=True)
if 'preview' in sys.argv:
 sys.path.insert(0,str(ART/'hoplite/sprites'))
 import render_sprites as rs
 cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
 cam=gk.ensure_camera('R17 failed path diagnosis');cam.location=(0,-6,1.7);cam.rotation_euler=(Vector((0,0,1.3))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.1
 gk.render_png(cam,ROOT/'failed_path_front.png',(480,640))
if 'fit' in sys.argv:
 v=np.array(row['values']);Q=Matrix(row['weapon_world']).to_3x3()
 vv,W,cost=solve(hands['r'][0],np.array(Q.col[2]),v,v,step=4.5)
 obs=observe(W)
 try:guard.structural();equipped_observation(obs);status='PASS'
 except MotionRejected as e:status=str(e)
 print('## Refit failed pose',status,'cost',cost,json.dumps(obs),flush=True)
