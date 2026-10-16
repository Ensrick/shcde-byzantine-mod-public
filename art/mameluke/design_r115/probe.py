exec((__import__('pathlib').Path(__file__).parent/'inspect.py').read_text().split("case='scale_stationary'")[0])
reports=[]
for case in ['scale_stationary','scale_riding']:
 style,mode=case.split('_');n=json.loads((c.H/(case+'_native.json')).read_text());x,base=c.load(style,mode,n['scene']);shield=next(o for o in x['copies'] if 'Seljuk_Eagle_Shield' in o.name)
 for aim in range(1,8):
  data,br,_=c.action(base,mode,aim);fit=next(r for r in json.loads((c.H/(case+'_fit.json')).read_text()) if r['aim']==aim);i=list(data['indices']).index(55);c.apply(x,data,br,i,'lance',c.np.array(fit['offset_world_m']));q,tr=c.surface(shield);center=q.mean(0);vals,axes=c.np.linalg.eigh(c.np.cov(q.T));normal=axes[:,0];spine=c.np.array(x['rig'].matrix_world@x['rig'].pose.bones['spine_03'].matrix)[:3,3]
  if normal@(center-spine)<0:normal=-normal
  axes[:,0]=normal;local=(q-center)@axes;s,st=c.surface(x['support'][0]);r=(s.reshape(150,6,3).mean(1)-center)@axes;range2=c.np.max(c.np.abs(local[:,1:]),axis=0);rho=c.np.linalg.norm(r[:,1:]/range2,axis=1);mask=(rho<1.05)&(r[:,0]>local[:,0].min()-.012)
  reports.append({'case':case,'aim':aim,'shield_modifiers':[m.type for m in shield.modifiers],'shield_center':center.tolist(),'spine':spine.tolist(),'axes':axes.tolist(),'shield_limits':c.np.array([local.min(0),local.max(0)]).tolist(),'affected_rings':c.np.flatnonzero(mask).tolist(),'rings':r.tolist()})
  c.np.savez_compressed(O/f'probe_{case}_{aim}.npz',shield=q,shield_tri=tr,sling=s,sling_tri=st,axes=axes,center=center,local=local)
(O/'probe.json').write_text(json.dumps(reports,indent=2))
print('## inspected fourteen shield/strap arrangements',flush=True)
