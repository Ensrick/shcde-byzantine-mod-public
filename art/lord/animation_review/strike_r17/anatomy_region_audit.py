from pathlib import Path
p=Path(__file__).with_name('author.py')
exec(compile(p.read_text().split('for n in skinFields:staticSkin[n]=np.array(rig.pose.bones[n].matrix)\npredicted=')[0],str(p),'exec'))
for s in 'lr':
 b=rig.data.bones['upperarm_'+s];a=rig.data.bones['lowerarm_'+s].head_local-b.head_local
 raw=np.array([(rig.matrix_world.inverted()@skin.matrix_world@skin.data.vertices[int(i)].co-b.head_local).dot(a)/a.length_squared for i in guideIds])
 bind=(restPoints[:,:3]-np.array(b.head_local))@np.array(a)/a.length_squared
 ids=set(np.unique(regions[s]['upper_arm']))
 selected=[k for k,i in enumerate(guideIds) if i in ids]
 print('## Anatomical fraction',s,'raw range',float(raw[selected].min()),float(raw[selected].max()),'bind range',float(bind[selected].min()),float(bind[selected].max()),'bind below proximal exclusion',sum(bind[selected]<.3),flush=True)
 for vertex in [304,289,694]:
  if vertex in ids:
   k=list(guideIds).index(vertex);print('## Vertex fractions',vertex,s,float(raw[k]),float(bind[k]),flush=True)
