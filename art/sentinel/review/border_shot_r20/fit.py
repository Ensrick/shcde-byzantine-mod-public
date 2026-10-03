"""Fit source bow trajectories to the Sentinel's existing grip, head and hip quiver."""
import importlib.util,json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r20_adapter',HERE/'adapt.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
sp=importlib.util.spec_from_file_location('r20_verify',HERE/'geometry.py');geom=importlib.util.module_from_spec(sp);sp.loader.exec_module(geom);v=geom.v
c=v.c
def angle(x,y):
    q=x.rotation_difference(y);return min(q.angle,2*math.pi-q.angle)
def calibrate(sen):
    p=sen.pose0;wr=p.head('hand_l');el=p.head('lowerarm_l')
    mcp=sum((p.head(n+'_01_l') for n in ('index','middle','ring','pinky')),Vector())/4
    rest=p.m['hand_l'].to_quaternion();sen.grip['l']['straight']=rest.inverted()@(mcp-wr).rotation_difference((wr-el).normalized())@rest
def fixed(sen,body,side,hand,sw):
    pc=body.clone()
    for n in ('upperarm_'+side,'lowerarm_'+side,'hand_'+side):pc.set(n,pc.m[pc.parent[n]]@pc.rel[n])
    rep=sen.arm(pc,side,hand,sw)
    natural=pc.m['lowerarm_'+side]@pc.rel['hand_'+side]@sen.grip[side]['straight'].to_matrix().to_4x4()
    q=natural.to_quaternion().inverted()@hand.to_quaternion()
    if q.w<0:q=-q
    axis=natural.to_3x3().inverted()@pc.axis('lowerarm_'+side,1)
    twist=2*math.atan2(Vector((q.x,q.y,q.z)).dot(axis),q.w)
    pc.rotate('lowerarm_'+side,Quaternion(pc.axis('lowerarm_'+side,1),twist))
    pc.set('hand_'+side,Matrix.Translation(pc.head('hand_'+side))@hand.to_3x3().to_4x4())
    return pc,rep
def main():
    sen=a.setup();calibrate(sen)
    fs=a.solve(sen)
    a.write('initial_transfer.json',json.loads((HERE/'frames.json').read_text()))
    old=json.loads((HERE.parent/'posture_r19/frames.json').read_text())
    good=old['frames'][7];gp=a.br.Pose(sen.rig).fk({n:Matrix(m) for n,m in good['basis'].items()})
    grip=gp.m['hand_l'].inverted()@Matrix(good['bow'])
    good_anchor=gp.m['Head'].inverted()@Vector(good['nock'])
    before_full=(fs[20]['pose'].m['hand_r']@sen.sock_r).translation
    anchor_delta=fs[20]['pose'].m['Head']@good_anchor-before_full
    actual_anchor=fs[20]['pose'].m['Head']@good_anchor
    right_side=a.bs.TARGET.cross(Vector((0,0,1))).normalized()
    quiver_goal=sen.quiver_frame(fs[3]['pose'])@Vector((0,0,a.r18.r17.P['mouth_z_local_m']+.075))
    retrieval_delta=quiver_goal-(fs[3]['pose'].m['hand_r']@sen.sock_r).translation
    selection=c.regions(sen);permissions=v.seam_permissions(sen)
    chosen=[];previous={};graphs={s:[] for s in 'lr'}
    for f in fs:
        phase=f['phase'];source=f['pose'].clone();body=source.clone();rep={}
        # Anatomical shoulder protraction gives the existing thicker chest
        # armor room; this is a joint rotation, with the chain still connected.
        body.rotate('clavicle_r',Quaternion(Vector((0,0,1)),math.radians(12)))
        extension=0. if phase<9 else a.bs.smooth(min(1,(phase-9)/11)) if phase<=21 else 1. if phase<=24 else a.bs.smooth(max(0,(28-phase)/4))
        f['bow'].translation+=a.bs.TARGET*(.055*extension)
        for side in 'lr':
            desired=source.m['hand_'+side]
            target=f['bow']@grip.inverted() if side=='l' else None
            point=(desired@sen.sock_r).translation
            if side=='r':
                # Same donor retrieval arc, translated to the actual hip mouth,
                # with smooth removal of that fit by the nocking key.
                w=1. if phase<=6 else max(0.,1.-a.bs.smooth((phase-6)/3)) if phase<=9 else 0.
                if phase>=28:w=a.bs.smooth((phase-28)/4)
                point+=retrieval_delta*w
                draw=0 if phase<9 or phase>=28 else min(1.,(phase-9)/11) if phase<=21 else max(0.,(28-phase)/6)
                point+=anchor_delta*a.bs.smooth(draw)
                q=sen.quiver_frame(body);qz=q.to_3x3().col[2].normalized()
                fetch=q@Vector((0,0,a.r18.r17.P['mouth_z_local_m']+.085))
                low=body.head('upperarm_r')+sen.chest_rot(body)@Vector((-.20,-.17,-.36))
                withdrawn=fetch+qz*.23+sen.chest_rot(body)@Vector((-.035,-.08,0))
                if phase<=4:
                    t=(phase-1)/3
                    point=low.lerp(fetch,a.bs.smooth(t))+sen.chest_rot(body)@Vector((-.08*math.sin(math.pi*t),0,0))
                elif phase<=6:point=fetch.lerp(withdrawn,a.bs.smooth((phase-4)/2))
                elif phase<=9:
                    t=(phase-6)/3
                    point=withdrawn.lerp(point,a.bs.smooth(t))+sen.chest_rot(body)@Vector((-.08*math.sin(math.pi*t),0,.08*math.sin(math.pi*t)))
                elif phase>=28:
                    t=(phase-28)/4
                    point=fetch.lerp(low,a.bs.smooth(t))+sen.chest_rot(body)@Vector((-.08*math.sin(math.pi*t),0,0))
                if 22<=phase<=24:
                    t=a.bs.smooth((phase-22)/2)
                    point=actual_anchor+right_side*(.03+.06*t)-a.bs.TARGET*(.02+.02*t)
                elif 24<phase<28:
                    t=(phase-24)/4
                    release=actual_anchor+right_side*.09-a.bs.TARGET*.04
                    point=release.lerp(fetch,a.bs.smooth(t))+right_side*(.07*math.sin(math.pi*t))
            candidates=[]
            for sw in range(-180,180,15):
                if side=='l':
                    zero,zr=c.natural_arm(sen,body,side,f['bow'].translation,sw,0)
                    bow_zero=zero.m['hand_l']@grip
                    diff=bow_zero.to_quaternion().inverted()@f['bow'].to_quaternion()
                    if diff.w<0:diff=-diff
                    axis=bow_zero.to_3x3().inverted()@zero.axis('lowerarm_l',1)
                    wanted=math.degrees(2*math.atan2(Vector((diff.x,diff.y,diff.z)).dot(axis),diff.w))
                    wanted=max(-90,min(90,wanted))
                    for roll in sorted(set(max(-90,min(90,wanted+d)) for d in (-15,0,15))):
                        pc,r=c.natural_arm(sen,body,side,f['bow'].translation,sw,roll)
                        if r['short_mm']>1 or r['socket_error_mm']>1 or r['elbow_deg']>145 or r['elbow_deg']<12:continue
                        candidates.append((pc,r,sw,roll))
                else:
                    for roll in (-60,-30,0,30,60):
                        pc,r=c.natural_arm(sen,body,side,point,sw,roll)
                        if r['short_mm']>1 or r['socket_error_mm']>1 or r['elbow_deg']>145:continue
                        candidates.append((pc,r,sw,roll))
            def cost(item):
                pc,r,sw,roll=item
                val=(pc.head('lowerarm_'+side)-source.head('lowerarm_'+side)).length*100
                if side=='l':val+=angle((pc.m['hand_l']@grip).to_quaternion(),f['bow'].to_quaternion())*16
                else:val+=angle(pc.m['hand_'+side].to_quaternion(),desired.to_quaternion())*3
                if side in previous:
                    prior=previous[side];val+=(pc.head('lowerarm_'+side)-prior.head('lowerarm_'+side)).length*80
                    val+=angle(pc.m['upperarm_'+side].to_quaternion(),prior.m['upperarm_'+side].to_quaternion())*8
                return val
            candidates.sort(key=cost)
            best=None;failures=[];valid=[]
            for pc,r,sw,roll in candidates:
                sen.apply(pc);check=v.check(sen,selection,permissions,(side,))[0][side]
                hits=sum(check['surface_pairs'].values())+sum(check['contained_points'].values())
                failures.append({'hits':hits,'cost':cost((pc,r,sw,roll)),'sw':sw,'roll':roll,'check':check,'joints':v.joint_report(sen,pc)[side],
                    'bone_heads':{n:pc.head(n+'_'+side) for n in ('upperarm','lowerarm','hand')},'basis':pc.basis()})
                if hits==0:
                    if best is None:best=(pc,r,sw,roll,check)
                    valid.append({'pose':pc,'solver':r,'sw':sw,'roll':roll,'source_cost':(pc.head('lowerarm_'+side)-source.head('lowerarm_'+side)).length*100,
                        'bow_angle_cost':angle((pc.m['hand_l']@grip).to_quaternion(),f['bow'].to_quaternion())*16 if side=='l' else 0})
                    if len(valid)>=3:break
            if best is None:
                print('## No source grip fit',phase,side,'candidates',len(candidates),flush=True)
                a.write('failed_fit.json',{'phase':phase,'side':side,'candidates':len(candidates),'point':point,'best':sorted(failures,key=lambda d:d['hits'])[:3]})
                raise RuntimeError('Source trajectory needs a bounded fitting correction')
            body,r,sw,roll,check=best;previous[side]=body.clone()
            graphs[side].append(valid)
            rep[side]={'swivel':sw,'roll':roll,'solver':r,'source_elbow_fit_m':(body.head('lowerarm_'+side)-source.head('lowerarm_'+side)).length}
        f['pose']=body;f['basis']=body.basis();f['bow']=body.m['hand_l']@grip
        f['rep']={'source':'Border Rider 32-phase bow/torso sequence fitted to target grip/quiver/face','fit':rep}
        f.update(sen.props(body,f['spec'],f['bow'],None,{},0))
        chosen.append(rep)
        print('## Source fit',phase,rep,flush=True)
    # Choose each complete arm timeline jointly. The greedy first clear elbow
    # above is only a construction checkpoint, never the final motion.
    for side,graph in graphs.items():
        start=graph[0][0]['pose'];costs=[0]+[1e10]*(len(graph[0])-1);parents=[]
        for i,now in enumerate(graph[1:],1):
            updated=[];back=[]
            for b in now:
                options=[]
                for j,aa in enumerate(graph[i-1]):
                    qa=aa['pose'].m['upperarm_'+side].to_quaternion();qb=b['pose'].m['upperarm_'+side].to_quaternion()
                    turn=angle(qa,qb)
                    elbow=(aa['pose'].head('lowerarm_'+side)-b['pose'].head('lowerarm_'+side)).length
                    hand=angle(aa['pose'].m['hand_'+side].to_quaternion(),b['pose'].m['hand_'+side].to_quaternion())
                    options.append(costs[j]+elbow*1000+turn*100+hand*30+max(0,turn-math.radians(25))**2*1000)
                val=b['source_cost']+b['bow_angle_cost']
                if i==len(graph)-1:
                    val+=(b['pose'].head('lowerarm_'+side)-start.head('lowerarm_'+side)).length*10000
                    val+=angle(b['pose'].m['hand_'+side].to_quaternion(),start.m['hand_'+side].to_quaternion())*1000
                j=min(range(len(options)),key=options.__getitem__);updated.append(options[j]+val);back.append(j)
            costs=updated;parents.append(back)
        index=min(range(len(costs)),key=costs.__getitem__);path=[index]
        for back in reversed(parents):index=back[index];path.append(index)
        path.reverse()
        for f,nodes,index in zip(fs,graph,path):
            selected=nodes[index];p=f['pose']
            for n in ('clavicle_'+side,'upperarm_'+side,'lowerarm_'+side,'hand_'+side):p.set(n,selected['pose'].m[n])
            f['basis']=p.basis();f['rep']['fit'][side].update({'swivel':selected['sw'],'roll':selected['roll'],'timeline_selection':'whole-chain dynamic programming'})
    fs[-1]['pose']=fs[0]['pose'].clone();fs[-1]['basis']=fs[-1]['pose'].basis()
    for f in fs:
        f['bow']=f['pose'].m['hand_l']@grip
        f.update(sen.props(f['pose'],f['spec'],f['bow'],None,{},0))
    sen.arrow_pass,rest=sen.arrow_rest(fs[20]['pose'],fs[20]['bow'])
    for f in fs:f.update(sen.props(f['pose'],f['spec'],f['bow'],None,{},0))
    a.write('frames.json',{'source':'donor.json','frames':[{k:a.shot.plain(val) for k,val in f.items() if k!='pose'} for f in fs]})
    a.write('fitting.json',{'grip':grip,'target_face_anchor_local':good_anchor,'retrieval_delta_m':retrieval_delta,'anchor_delta_m':anchor_delta,'frames':chosen,
        'note':'R19 serves only as physical grip/jaw-fitting checkpoint, not motion reference; source donor supplies all 32 motion phases, torso, head and bow trajectory.'})
    a.shot.OUT=a.OUT
    for phase in (1,6,9,16,21,22,28,32):
        for name,turn in (('close',45),('side',135)):
            a.shot.render(sen,fs[phase-1],name,turn)
if __name__=='__main__':main()
