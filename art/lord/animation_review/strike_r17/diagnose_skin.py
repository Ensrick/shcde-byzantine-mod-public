from pathlib import Path
import json
p=Path(__file__).with_name('author.py')
exec(compile(p.read_text().split("for n in skinFields:staticSkin[n]=np.array(rig.pose.bones[n].matrix)\npredicted=")[0],str(p),'exec'))
for n in skinFields:staticSkin[n]=np.array(rig.pose.bones[n].matrix)
hands=current(base)[0]
print('## surface guide sizes',len(guideIds),len(hull(gk.world_mesh(torso)[0])[1]),flush=True)
print('## modifiers',[(m.name,m.type,{a:getattr(m,a,None) for a in ('use_deform_preserve_volume','use_vertex_groups','use_bone_envelopes','vertex_group','show_viewport')}) for m in skin.modifiers],flush=True)
for s in 'lr':
 for orig,key in [('upperarm_'+s,'UpperDriver'),('lowerarm_'+s,'LowerDriver'),('hand_'+s,'HandDriver'),(cal[s]['setup']['names']['TwistSkin'],'TwistDriver')]:
  print('## bone error',orig,float(np.max(np.abs(hands[s][3][key]-np.array(rig.pose.bones[orig].matrix)))),flush=True)
pred=skin_guide(hands);actual=gk.world_mesh(skin)[0][guideIds];diff=np.linalg.norm(pred-actual,axis=1);order=np.argsort(diff)[-10:]
print('## skin errors',[(int(guideIds[i]),float(diff[i]),pred[i].tolist(),actual[i].tolist(),[(skin.vertex_groups[w.group].name,w.weight) for w in skin.data.vertices[int(guideIds[i])].groups]) for i in order],flush=True)
print('## stature',bindings.FLOOR,bindings.NECK,bindings.DELTA,flush=True)
for m in skin.modifiers:
 if m.type=='NODES':print('## node inputs',m.name,str(list(m.items())),m.node_group.name,flush=True)
print('## transforms',skin.matrix_world,rig.matrix_world,flush=True)
