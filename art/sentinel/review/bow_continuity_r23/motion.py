"""R23 continuous native pose path and dependent inextensible bow.

R22 is the immutable spatial checkpoint, not a human-approved action.
Quaternion component Hermite interpolation uses hemisphere alignment and
normalization. Planted feet are solved in world space after interpolation.
The string is solved from its nock at every sample, never beta-interpolated.
"""
import importlib.util,json,math,sys
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;OUT=HERE/'out';OUT.mkdir(exist_ok=True)
BASE=HERE.parent/'stance_draw_r22'
def module(name,path):
    sp=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
old=module('r23_source_motion',BASE/'motion.py');c=old.c
c.HERE=HERE;c.OUT=OUT;c.SOURCE=BASE/'Sentinel_Full_Body_Flex_Bow_R22.blend'
c.a.HERE=HERE;c.a.OUT=OUT;c.a.r18.CANDIDATE=c.SOURCE
c.a.r18.r17.HERE=HERE
FPS=60;ACTION='Sentinel_Continuous_Bow_R23';CANDIDATE=HERE/(ACTION+'.blend')
def write(name,data): (HERE/name).write_text(json.dumps(data,indent=2)+'\n')
def setup():
    sen=c.setup();old.fit.calibrate(sen);old.flex_setup(sen);return sen
def pose_rows(sen):
    data=json.loads((BASE/'frames.json').read_text())['frames']
    return [{**f,'pose':c.br.Pose(sen.rig).fk({n:Matrix(v) for n,v in f['basis'].items()}),'bow':Matrix(f['bow']),
             'arrow':Matrix(f['arrow']) if f['arrow'] else None,'nock':Vector(f['nock'])} for f in data]
def hermite(values,times,t,quat=False):
    arr=np.array(values,dtype=float).copy()
    if quat:
        for i in range(1,len(arr)):
            if np.dot(arr[i-1],arr[i])<0:arr[i]*=-1
    i=max(0,min(len(times)-2,int(np.searchsorted(times,t,side='right')-1)))
    dt=times[i+1]-times[i];u=max(0.,min(1.,(t-times[i])/dt))
    def tangent(j):
        if j in (0,len(arr)-1):return np.zeros(arr.shape[1])
        a=(arr[j]-arr[j-1])/(times[j]-times[j-1]);b=(arr[j+1]-arr[j])/(times[j+1]-times[j])
        v=(a*(times[j+1]-times[j])+b*(times[j]-times[j-1]))/(times[j+1]-times[j-1])
        if quat:return v-arr[j]*np.dot(v,arr[j])
        # Shape-preserving harmonic tangents: no positional overshoot.
        v=np.zeros_like(a);mask=a*b>0
        v[mask]=2*a[mask]*b[mask]/(a[mask]+b[mask]);return v
    out=(2*u**3-3*u**2+1)*arr[i]+(u**3-2*u**2+u)*dt*tangent(i)+(-2*u**3+3*u**2)*arr[i+1]+(u**3-u**2)*dt*tangent(i+1)
    return Quaternion(out/np.linalg.norm(out)) if quat else Vector(out)
class Path:
    def __init__(self,sen):
        self.sen=sen;self.rows=pose_rows(sen);self.times=[0.]
        # The sampled front/side recovery proof shows that phases 28/29
        # raise and spin the upper limb beside the helmet before lowering it.
        # Remove that unnecessary flourish as a full left-arm segment, keeping
        # its shoulder connection, finger locals and the two endpoint carries.
        a,b=self.rows[26],self.rows[29]
        ma=a['pose'].m['hand_l'].inverted()@a['bow'];mb=b['pose'].m['hand_l'].inverted()@b['bow']
        for j in (27,28):
            u=(j-26)/3;f=self.rows[j];basis=f['pose'].basis()
            for n in ('upperarm_l','lowerarm_l','hand_l'):
                la,qa,sa=a['pose'].basis()[n].decompose();lb,qb,sb=b['pose'].basis()[n].decompose()
                basis[n]=Matrix.LocRotScale(la.lerp(lb,u),qa.slerp(qb,u),sa.lerp(sb,u))
            f['pose']=c.br.Pose(sen.rig).fk(basis);f['basis']=f['pose'].basis()
            la,qa,sa=ma.decompose();lb,qb,sb=mb.decompose()
            f['bow']=f['pose'].m['hand_l']@Matrix.LocRotScale(la.lerp(lb,u),qa.slerp(qb,u),sa.lerp(sb,u))
            f['nock']=f['bow']@Vector(sen.flex.rest_nock)
        for a,b in zip(self.rows,self.rows[1:]):
            angle=max([math.degrees(old.fit.angle(a['pose'].m[n].to_quaternion(),b['pose'].m[n].to_quaternion())) for n in ('upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r')]+[math.degrees(old.fit.angle(a['bow'].to_quaternion(),b['bow'].to_quaternion()))])
            # Give large preparation/recovery arcs enough time; release stays quick.
            dt=max(.060,angle/240.)
            if a['phase']==20:dt=.14
            if a['phase']==21:dt=.10
            self.times.append(self.times[-1]+dt)
        self.duration=math.ceil(self.times[-1]*FPS)/FPS;self.times[-1]=self.duration
        self.channels={}
        for n in self.rows[0]['basis']:
            trs=[Matrix(f['basis'][n]).decompose() for f in self.rows]
            self.channels[n]=[[list(x[k]) for x in trs] for k in range(3)]
        self.mounts=[f['pose'].m['hand_l'].inverted()@f['bow'] for f in self.rows]
        self.mount_trs=[[list(m.decompose()[k]) for m in self.mounts] for k in range(3)]
        self.nocks=[list(f['bow'].inverted()@f['nock']) for f in self.rows]
        self.feet={s:[[list(f['pose'].m['foot_'+s].decompose()[k]) for f in self.rows] for k in range(3)] for s in 'lr'}
        self.signs=c.br.hinge_signs(self.rows[0]['pose'])
    def sample(self,t):
        t=max(0.,min(self.duration,t));i=max(0,min(30,int(np.searchsorted(self.times,t,side='right')-1)))
        phase=1+i+(t-self.times[i])/(self.times[i+1]-self.times[i])
        basis={n:Matrix.LocRotScale(hermite(v[0],self.times,t),hermite(v[1],self.times,t,True),hermite(v[2],self.times,t)) for n,v in self.channels.items()}
        p=c.br.Pose(self.sen.rig).fk(basis)
        for s in 'lr':
            v=self.feet[s];foot=Matrix.LocRotScale(hermite(v[0],self.times,t),hermite(v[1],self.times,t,True),hermite(v[2],self.times,t))
            pole=p.head('calf_'+s)-(p.head('thigh_'+s)+p.head('foot_'+s))/2
            short,bend=c.br.hinge_limb(p,'thigh_'+s,'calf_'+s,foot.translation,pole,self.signs['thigh_'+s])
            assert short<1e-5,(t,s,short)
            p.set('foot_'+s,Matrix.Translation(p.head('foot_'+s))@foot.to_3x3().to_4x4())
        # Four dense native retrieval samples crossed the real right torso.
        # A -1deg shoulder-to-wrist swivel cleared each diagnostic while
        # retaining the quiver/arrow hand socket. Ease that small correction
        # through the whole retrieval interval instead of frame-only offsets.
        if 3.7<phase<5.3:
            w=math.sin(math.pi*(phase-3.7)/1.6)**2;hand=p.m['hand_r'].copy()
            axis=(p.head('hand_r')-p.head('upperarm_r')).normalized()
            p.rotate('upperarm_r',Quaternion(axis,math.radians(-2.5*w)))
            p.set('hand_r',Matrix.Translation(p.head('hand_r'))@hand.to_3x3().to_4x4())
        # Native location/quaternion/scale keys cannot encode accumulated
        # shear from a world-space IK matrix. Canonicalize before constructing
        # dependent prop mounts, without widening the saved-native tolerance.
        p=c.br.Pose(self.sen.rig).fk({n:Matrix.LocRotScale(*mat.decompose()) for n,mat in p.basis().items()})
        v=self.mount_trs;mount=Matrix.LocRotScale(hermite(v[0],self.times,t),hermite(v[1],self.times,t,True),hermite(v[2],self.times,t))
        bow=p.m['hand_l']@mount
        if self.times[8]<=t<=self.times[20]:nock=(p.m['hand_r']@self.sen.sock_r).translation
        else:nock=bow@hermite(self.nocks,self.times,t)
        arrow=None
        if t<self.times[20]:
            if i<8:
                aa=self.rows[i]['arrow'];bb=self.rows[i+1]['arrow']
                if aa is not None and bb is not None:
                    aa=self.rows[i]['pose'].m['hand_r'].inverted()@aa;bb=self.rows[i+1]['pose'].m['hand_r'].inverted()@bb
                    u=(t-self.times[i])/(self.times[i+1]-self.times[i]);arrow=p.m['hand_r']@Matrix.LocRotScale(aa.translation.lerp(bb.translation,u),aa.to_quaternion().slerp(bb.to_quaternion(),u),Vector((1,1,1)))
                elif aa is not None:arrow=p.m['hand_r']@self.rows[i]['pose'].m['hand_r'].inverted()@aa
            else:arrow=c.bs.frame_z(nock,(bow@self.sen.arrow_pass-nock).normalized(),c.bs.ARROW_ROLL,c.bs.UP)
        f={'phase':int(round(t*FPS))+1,'source_phase':phase,'time_s':t,'pose':p,'bow':bow,'nock':nock,'arrow':arrow,'block':self.rows[i]['block'],'spec':self.rows[i]['spec']}
        betas,pts,k,report=self.sen.flex.solve(bow.inverted()@nock);f['mechanics']=report
        return f
def render(sen,f,label,angle,native=False):
    old.show(sen,f);sen.tt.rotation_euler.z=math.radians(angle)
    if native:
        cfg=json.loads((c.ART/'hoplite/game_ready_r1/sprite_config.json').read_text());c.shot.current.h.render.rs.Camera(cfg)
    else:
        scene=bpy.context.scene;scene.render.resolution_x=360;scene.render.resolution_y=420
        cam=bpy.data.objects['Sentinel_Body_Review_Camera'];scene.camera=cam;cam.data.ortho_scale=2.65
        cam.location=(0,-8,3.9);cam.rotation_euler=(Vector((0,-.10,1.05))-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update();bpy.context.scene.render.filepath=str(OUT/f'{label}_{f["phase"]:04}.png');bpy.ops.render.render(write_still=True)
def probe():
    sen=setup();path=Path(sen);records=[]
    for j in range(round(path.duration*FPS)*2+1):
        t=j/(FPS*2);f=path.sample(t)
        records.append({'time_s':t,'phase':f['source_phase'],'mechanics':f['mechanics']})
    write('mechanics_probe.json',{'duration_s':path.duration,'sample_fps':120,'samples':records,'times':path.times,'source_sha256':c.shot.sha(c.SOURCE)})
    print('## R23 MECHANICS',len(records),path.duration,flush=True)
if __name__=='__main__':{'probe':probe}[sys.argv[sys.argv.index('--')+1]]()
