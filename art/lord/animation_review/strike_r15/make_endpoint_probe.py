from pathlib import Path
p=Path(__file__).resolve().parent
s=(p/'fit_arm_driven.py').read_text().replace("carry=json.loads", "data=json.loads((ROOT/'targets_shoulder.json').read_text())\ncarry=json.loads")
s=s.replace("previous=None;result=[]", """previous=None;result=[]
# Test a reachable chest-height follow-through instead of demanding a low
# ground-directed endpoint from this close two-handed grip.
source=data['frames'][0];row=data['frames'][-1];W0=np.array(source['weapon_world_matrix'])
a=np.radians(230);R=np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
W=W0.copy();W[:3,:3]=R@W0[:3,:3];W[:3,3]=np.array([.08,-.30,1.26])-W[:3,:3]@np.array([0,0,.70]);delta=W@np.linalg.inv(W0)
row['weapon_world_matrix']=W.tolist()
for s in 'lr':
 row['arms'][s]['desired_palm_world']=(delta@np.r_[source['arms'][s]['desired_palm_world'],1])[:3].tolist()
 c=row['arms'][s];b={k:np.array(v) for k,v in c['body_frame'].items()}
 n={'cal':c};code=base if s=='l' else re.sub(r'\\b(upperarm|lowerarm|hand)_l\\b',lambda m:m[1]+'_r',base);exec(compile(code,str(F),'exec'),n)
 record=prior[s]['controls'];v=np.radians([*record['shoulder'],record['flex']-n['setup']['neutral_flex_deg'],record['forearm'],record['wrist'][0],record['wrist'][2]])
 S=n['measurements'](v)['S'];axis=W[:3,2]/np.linalg.norm(W[:3,2]);front=b['forward'].copy();front[2]=0;front/=np.linalg.norm(front)
 forearm=front*.75-b['out']*.65;forearm-=axis*(forearm@axis);forearm/=np.linalg.norm(forearm)
 c['elbow_guide_rig']=inverse(np.array(c['desired_palm_world'])-forearm*.32).tolist()
""")
s=s.replace("for row in data['frames']:","for row in [data['frames'][0],data['frames'][-1]]:")
s=s.replace('30*(axis-intended)','240*(axis-intended)')
s=s.replace("100*(part['width']","300*(part['width']")
s=s.replace('450*phase','150*phase')
s=s.replace("parts.extend(150*phase*np.maximum", "b={k:np.array(v) for k,v in c['body_frame'].items()};U=ns[s]['unit'](part['E']-part['S']);out=(part['E']-part['S'])@b['out'];front=(part['E']-part['S'])@b['forward'];elevation=np.arccos(np.clip(U@(-b['up']),-1,1))\n   parts.extend([2000*max(0,elevation-np.radians(155)),2000*max(0,-.250-out),2000*max(0,out-.33),2000*max(0,-.07-front),2000*max(0,front-.35),2000*max(0,.07-front) if out<0 else 0])\n   parts.extend(500*phase*np.maximum")
s=s.replace("25*phase*(part['E']","120*phase*(part['E']")
s=s.replace('x,cost=fit(start)', 'x,cost=fit(start)\n  for proposed in [poseprior,seed,finish]:\n   alt,altcost=fit(proposed)\n   if altcost<cost:x,cost=alt,altcost')
s=s.replace('for proposed in [poseprior,seed,finish]:', 'rng=np.random.default_rng(1544)\n  starts=[poseprior,seed,finish]+[rng.uniform(lo*.7,hi*.7) for i in range(10)]\n  for proposed in starts:')
for a,b in [('fit.json','endpoint_fit.json'),('targets_fitted.json','endpoint_targets.json'),('fit_arm_driven_probe.json','endpoint_probe.json')]:s=s.replace("ROOT/'"+a+"'","ROOT/'"+b+"'")
(p/'endpoint_fit.py').write_text(s)
