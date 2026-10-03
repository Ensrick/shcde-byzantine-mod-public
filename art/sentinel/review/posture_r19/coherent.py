"""Whole-arm loading/draw with separate bounded forearm roll and natural wrists."""
import importlib.util,json,math
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r19_validation',HERE/'validate.py')
v=importlib.util.module_from_spec(sp);sp.loader.exec_module(v);c=v.c
sen=c.setup();sel=c.regions(sen);perm=v.seam_permissions(sen)
fs=c.frames(sen);data=json.loads((HERE/'frames.json').read_text());prm=data['grip'];receipt=[]
def check(p,side):
    sen.apply(p);r=v.check(sen,sel,perm,(side,))[0][side]
    return sum(r['surface_pairs'].values())+sum(r['contained_points'].values())
def twist(p,side):
    natural=p.m['lowerarm_'+side]@p.rel['hand_'+side]@sen.grip[side]['straight'].to_matrix().to_4x4()
    q=natural.to_quaternion().inverted()@p.m['hand_'+side].to_quaternion()
    if q.w<0:q=-q
    axis=natural.to_3x3().inverted()@p.axis('lowerarm_'+side,1)
    return math.degrees(2*math.atan2(Vector((q.x,q.y,q.z)).dot(axis),q.w))
def blend(body,a,b,side,t,rolla,rollb,arc=0):
    pc=body.clone();front=sen.chest_front(pc);upper='upperarm_'+side;lower='lowerarm_'+side
    for n in (upper,lower,'hand_'+side):pc.set(n,pc.m[pc.parent[n]]@pc.rel[n])
    u=(a.axis(upper,1).lerp(b.axis(upper,1),t)+front*(arc*math.sin(math.pi*t))).normalized()
    w=(a.axis(lower,1).lerp(b.axis(lower,1),t)+front*(arc*math.sin(math.pi*t))).normalized()
    target=pc.head(upper)+u*pc.length[upper]+w*pc.length[lower]
    reach=min(pc.length[upper]+pc.length[lower]-.002,math.sqrt(pc.length[upper]**2+pc.length[lower]**2+2*pc.length[upper]*pc.length[lower]*math.cos(math.radians(15))))
    delta=target-pc.head(upper)
    if delta.length>reach:target=pc.head(upper)+delta.normalized()*reach
    minimum=math.sqrt(pc.length[upper]**2+pc.length[lower]**2+2*pc.length[upper]*pc.length[lower]*math.cos(math.radians(140)))
    delta=target-pc.head(upper)
    if delta.length<minimum:target=pc.head(upper)+delta.normalized()*minimum
    short,bend=c.br.hinge_limb(pc,upper,lower,target,u,sen.signs[upper])
    assert short<.001 and 10<bend<145,(short,bend)
    roll=rolla+(rollb-rolla)*t
    pc.rotate(lower,c.Quaternion(pc.axis(lower,1),math.radians(roll)))
    pc.set('hand_'+side,pc.m[lower]@pc.rel['hand_'+side]@sen.grip[side]['straight'].to_matrix().to_4x4())
    return pc
def install(f,p,tag):
    f['pose']=p;f['basis']=p.basis();f['bow']=p.m['hand_l']@sen.bow_in_hand(prm['roll'])
    f['rep']['coherent']=tag
def copy_arm(p,source,side):
    for n in ('upperarm_'+side,'lowerarm_'+side,'hand_'+side):p.set(n,source.m[n])

# A 55-degree full-draw hand-axis twist belongs in forearm pronation. Preserve
# the physical bow hand frame while transferring it to the separate roll.
for i in range(7,15):
    p=fs[i]['pose'].clone();hand=p.m['hand_l'].copy();angle=twist(p,'l')
    p.rotate('lowerarm_l',c.Quaternion(p.axis('lowerarm_l',1),math.radians(angle)))
    p.set('hand_l',hand);install(fs[i],p,{'wrist_to_forearm_deg':angle})
    assert abs(twist(p,'l'))<1,twist(p,'l')
full=fs[7]['pose'];low=fs[0]['pose'];fullroll=v.joint_report(sen,full)['l']['forearm_axial_roll_deg']
point=(low.m['hand_l']@sen.sock_l).translation
found=None
params=sorted([(sw,roll) for sw in range(-180,180,10) for roll in range(-75,76,15)],key=lambda a:abs(a[0]-75)+abs(a[1]-60))
for sw,roll in params:
    pc,r=c.natural_arm(sen,low,'l',point,sw,roll)
    if r['short_mm']>1 or r['socket_error_mm']>1:continue
    if check(pc,'l')==0:found=(pc,sw,roll);break
assert found is not None,'No bounded low wrist/forearm posture'
low,sw,roll=found
for i in (0,1):
    p=fs[i]['pose'].clone();copy_arm(p,low,'l');install(fs[i],p,{'low_left_swivel':sw,'low_left_roll':roll})
low=fs[0]['pose']
receipt.append({'low_left_swivel':sw,'low_left_roll':roll})
lowroll=v.joint_report(sen,low)['l']['forearm_axial_roll_deg']

# Find a nocking posture along the coherent raised bow arm. Right hand must
# reach the actual brace/arrow pass with its own natural wrist and clear skin.
best=None
lefts=[]
for forward in (.35,.30,.40,.25):
    point=fs[3]['pose'].head('upperarm_l')+sen.chest_front(fs[3]['pose'])*forward+c.bs.TARGET*.10+Vector((0,0,-.12))
    for lroll in sorted(range(-75,76,15),key=lambda a:abs(a-fullroll)):
        for lsw in sorted(range(-90,136,15),key=lambda a:abs(a-30)):
            p,r=c.natural_arm(sen,fs[3]['pose'],'l',point,lsw,lroll)
            if r['short_mm']>1 or r['socket_error_mm']>1:continue
            bow=p.m['hand_l']@sen.bow_in_hand(prm['roll'])
            if bow.to_3x3().col[2].dot(Vector((0,0,1)))<.4:continue
            rp=(bow@Vector((0,-sen.brace,c.bs.ARROW_PASS))).lerp((full.m['hand_r']@sen.sock_r).translation,.5)
            if (rp-p.head('upperarm_r')).length>.53:continue
            lefts.append((abs(lroll-fullroll)+abs(lsw-90)*.15,p,forward,lsw,lroll))
for lcost,p,forward,lsw,lroll in sorted(lefts,key=lambda a:a[0]):
    if check(p,'l'):continue
    bow=p.m['hand_l']@sen.bow_in_hand(prm['roll']);point=(bow@Vector((0,-sen.brace,c.bs.ARROW_PASS))).lerp((full.m['hand_r']@sen.sock_r).translation,.5)
    candidates=[]
    for sw in range(-180,180,15):
        for roll in (0,-30,30,-60,60):
            pc,r=c.natural_arm(sen,p,'r',point,sw,roll)
            if r['short_mm']>1 or r['socket_error_mm']>1 or r['elbow_deg']>145:continue
            cost=(pc.head('lowerarm_r')-fs[3]['pose'].head('lowerarm_r')).length*100+abs(roll)*.1
            candidates.append((cost,pc,sw,roll))
    smallest=None
    for cost,pc,sw,roll in sorted(candidates,key=lambda q:q[0]):
        n=check(pc,'r')
        smallest=n if smallest is None else min(smallest,n)
        if n==0:
            best=(pc,forward,sw,roll,lroll,lsw);break
    print('## nock probe',forward,lsw,lroll,'point',list(point),'right_candidates',len(candidates),'smallest_contacts',smallest,'clear',best is not None,flush=True)
    if best:break
assert best is not None,'No clear native-wrist nocking posture'
nock,forward,sw,nockroll,nock_lroll,lsw=best;install(fs[3],nock,{'nock_forward_m':forward,'left_swivel':lsw,'left_roll':nock_lroll,'right_swivel':sw,'right_roll':nockroll})
receipt.append(fs[3]['rep']['coherent'])

# From retrieval to nock, then nock to full draw, segment directions and
# anatomical forearm rolls travel together. Hands use the calibrated profile.
for i,aa,bb,tL,tR,rl0,rl1,rr0,rr1 in (
    (2,fs[1]['pose'],nock,.5,.5,lowroll,nock_lroll,0,nockroll),
    (4,nock,full,.15,.15,nock_lroll,fullroll,nockroll,-30),
    (5,nock,full,.55,.55,nock_lroll,fullroll,nockroll,-30),
    (6,nock,full,.88,.88,nock_lroll,fullroll,nockroll,-30),
    (15,fs[14]['pose'],low,.65,.65,v.joint_report(sen,fs[14]['pose'])['l']['forearm_axial_roll_deg'],lowroll,0,0)):
    p=fs[i]['pose'].clone()
    for side,tvalue,ra,rb in (('l',tL,rl0,rl1),('r',tR,rr0,rr1)):
        candidate=blend(p,aa,bb,side,tvalue,ra,rb)
        if check(candidate,side):
            for arc in (.15,.3,.5,.7):
                candidate=blend(p,aa,bb,side,tvalue,ra,rb,arc)
                if check(candidate,side)==0:break
            else:raise AssertionError((i,side,'coherent key contact'))
            receipt.append({'phase_index':i,'side':side,'forward_arc':arc})
        copy_arm(p,candidate,side)
    install(fs[i],p,{'whole_chain_blend':True,'left_t':tL,'right_t':tR})

sen.arrow_pass,rest=sen.arrow_rest(full,fs[7]['bow'])
for f in fs:
    f.update(sen.props(f['pose'],f['spec'],f['bow'],(f['pose'].m['hand_r']@sen.sock_r).translation,prm,0))
fs[-1]['pose']=low.clone();fs[-1]['basis']=low.basis();fs[-1]['rep']=fs[0]['rep']
for k in ('bow','arrow','nock'):fs[-1][k]=fs[0][k]
for f in fs:
    assert abs(twist(f['pose'],'l'))<5 and abs(twist(f['pose'],'r'))<5
    f.pop('pose')
c.json_write('coherent_recipe.json',{'source_frame_sha256':c.shot.sha(HERE/'frames.json'),'selected_postures':receipt,'loading_string_draw_fraction':.5,'low_left_roll':lowroll,'full_left_roll':fullroll})
c.json_write('frames.json',{**data,'frames':fs,'arrow_rest':rest})
print('## coherent wrists and whole chains saved',flush=True)
