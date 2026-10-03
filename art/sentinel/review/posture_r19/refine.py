"""Refine real-mesh clearance and coherent whole-chain drawing between endpoints."""
import importlib.util,json,math
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r19_validation',HERE/'validate.py')
v=importlib.util.module_from_spec(sp);sp.loader.exec_module(v);c=v.c
sen=c.setup();sel=c.regions(sen);permissions=v.seam_permissions(sen)
fs=c.frames(sen);data=json.loads((HERE/'frames.json').read_text());prm=data['grip'];receipt=[]
def score(pose,side):
    sen.apply(pose);r=v.check(sen,sel,permissions,(side,))[0][side]
    return sum(r['surface_pairs'].values())+sum(r['contained_points'].values()),r
def set_pose(f,pose,rep):
    f['pose']=pose;f['basis']=pose.basis();f['rep']={**f['rep'],'refinement':rep}
    f['bow']=pose.m['hand_l']@sen.bow_in_hand(prm['roll'])
    point=(pose.m['hand_r']@sen.sock_r).translation
    f.update(sen.props(pose,f['spec'],f['bow'],point,prm,0))

# Do not independently fix the draw fist and switch its elbow to the other side
# of the body. Carry both arm segment directions from the clear draw6 to draw8.
a,b=fs[5]['pose'],fs[7]['pose'];f=fs[6];best=None
for t in (.733333,.65,.8,.9,.55):
    pc=f['pose'].clone()
    u=a.axis('upperarm_r',1).lerp(b.axis('upperarm_r',1),t).normalized()
    w=a.axis('lowerarm_r',1).lerp(b.axis('lowerarm_r',1),t).normalized()
    target=pc.head('upperarm_r')+u*pc.length['upperarm_r']+w*pc.length['lowerarm_r']
    c.br.hinge_limb(pc,'upperarm_r','lowerarm_r',target,u,sen.signs['upperarm_r'])
    roll=-60+(30*t)
    pc.rotate('lowerarm_r',c.Quaternion(pc.axis('lowerarm_r',1),math.radians(roll)))
    pc.set('hand_r',pc.m['lowerarm_r']@pc.rel['hand_r']@sen.grip['r']['straight'].to_matrix().to_4x4())
    n,r=score(pc,'r');receipt.append({'phase':'draw7','whole_chain_t':t,'roll':roll,'contacts':n})
    if best is None or n<best[0]:best=(n,pc,{'whole_chain_t':t,'forearm_roll':roll,'actual_contacts':r})
    if n==0:break
assert best[0]==0,('coherent draw7',receipt)
set_pose(f,best[1],best[2])

# The real-mesh check, not the proxy, chooses any residual fitted posture.
for index in (0,1,2,3,4):
    f=fs[index]
    for side in 'lr':
        n,original=score(f['pose'],side)
        if n==0:continue
        target=(f['pose'].m['hand_'+side]@(sen.sock_l if side=='l' else sen.sock_r)).translation
        old=f['rep'][side];old_sw=old.get('swivel',0);old_sw=old_sw if isinstance(old_sw,(int,float)) else 0
        old_roll=old.get('forearm_roll',old.get('bow_angles',('',0))[1] if side=='l' else 0)
        best=None;tries=[]
        params=sorted([(sw,roll) for sw in range(-180,180,5) for roll in range(-60,61,15)],
            key=lambda x:min(abs(x[0]-old_sw),360-abs(x[0]-old_sw))+abs(x[1]-old_roll))
        for sw,roll in params:
            pc,r=c.natural_arm(sen,f['pose'],side,target,sw,roll)
            if r['short_mm']>1 or r['socket_error_mm']>1 or r['elbow_deg']>145:continue
            n,contacts=score(pc,side);tries.append({'swivel':sw,'roll':roll,'contacts':n})
            if best is None or n<best[0]:best=(n,pc,{**r,'swivel':sw,'roll':roll,'actual_contacts':contacts})
            if n==0:break
        receipt.append({'phase':f'{f["block"]}_{f["phase"]}','side':side,'initial_contacts':original,'trials':tries})
        assert best and best[0]==0,(index,side,tries)
        set_pose(f,best[1],best[2])

sen.arrow_pass,rest=sen.arrow_rest(fs[7]['pose'],fs[7]['bow'])
for f in fs:
    point=(f['pose'].m['hand_r']@sen.sock_r).translation
    f.update(sen.props(f['pose'],f['spec'],f['bow'],point,prm,0))
fs[-1]['pose']=fs[0]['pose'].clone();fs[-1]['basis']=fs[0]['basis'];fs[-1]['rep']=fs[0]['rep']
for k in ('bow','arrow','nock'):fs[-1][k]=fs[0][k]
for f in fs:f.pop('pose')
c.json_write('refinement.json',receipt)
c.json_write('frames.json',{**data,'frames':fs,'arrow_rest':rest})
print('## refinement complete',[(r['phase'],len(r.get('trials',[]))) for r in receipt],flush=True)
