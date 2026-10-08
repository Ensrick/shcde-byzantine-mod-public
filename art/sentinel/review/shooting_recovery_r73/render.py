"""Complete native-clock source preview, preserving R27/R31 and current outfit.

Uses the production Cycles/mask/shadow path. No old source file is rewritten.
Recovery and entry converge to an explicit current idle, with both feet fitted
to the blended world-space contacts instead of interpolating leg angles alone.
"""
import bpy,math,sys,types,json
from pathlib import Path
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
args=sys.argv[sys.argv.index('--')+1:]
style='alert' if '--alert' in args else 'relaxed'
if '--alert' in args:args.remove('--alert')
sys.argv=sys.argv[:sys.argv.index('--')+1]+args
base=UNIT/'game_ready_r66/render.py';code=base.read_text(encoding='utf-8')
# Preview uses the production renderer at reduced samples, as ART_PROCESS allows.
code=code.replace("cfg=read(HERE/'sprite_config.json')","cfg=read(HERE/'sprite_config.json');cfg['render']['samples']=16")
m=types.ModuleType('r73_production');m.__file__=str(base)
exec(compile(code,str(base),'exec'),m.__dict__)
Base=m.Approved
def blend(a,b,u):
    la,qa,sa=a.decompose();lb,qb,sb=b.decompose()
    return Matrix.LocRotScale(la.lerp(lb,u),qa.slerp(qb,u),sa.lerp(sb,u))
def smooth(u):return max(0.,min(1.,u))**2*(3-2*max(0.,min(1.,u)))
class Equipped(Base):
    def __init__(self,block):
        super().__init__(block)
        self.contract={};self.reference={}
        if not self.shot:return
        s=self.sen;rig=s.rig;shot_action=self.action
        rig.animation_data.action=bpy.data.actions['Sentinel_Alert_Idle_R38' if style=='alert' else 'Sentinel_Alert_Idle_R39']
        if rig.animation_data.action.slots:rig.animation_data.action_slot=rig.animation_data.action.slots[0]
        bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
        self.idle=self.a.frame(s,self.belt.pose_of(s),'walk',0)
        rig.animation_data.action=None
        self.idle_grip=self.idle['pose'].m['hand_l'].inverted()@self.idle['bow']
        self.shot_action=shot_action
        self.original_fingers={n:mat.copy() for n,mat in self.idle['pose'].basis().items() if n.startswith(('index_','middle_','pinky_','ring_','thumb_'))}
        self.samples={}
        receipt=self.shot_receipt;times=receipt['phase_times_s'];full=receipt.get('aim_end_s',times[16]);release=times[20];end=receipt['duration_s']
        self.contract={'style':style,'draw_updates':57,'release_updates':69,'arrow_release_update':45,
            'source_duration_s':end,'source_sha256':self.source_sha,'source_full_draw_s':full,'source_release_s':release,
            'entry_until_source_s':times[3],'recovery_idle_blend_from_source_s':times[26]}
        self.sample_times=([full*p/56 for p in range(57)] if block.startswith('draw_') else
            [full] if block.startswith('aim_') else
            [full+(release-1/120-full)*p/44 if p<45 else release+1/60+(end-release-1/60)*(p-45)/23 for p in range(69)])
        for p,t in enumerate(self.sample_times):self.samples[p]=self.sample(t)
        if block.startswith('release_'):
            assert all(self.samples[p]['arrow'] is None for p in range(45,69)), 'native phase-six fired arrow still on body'
        rig.animation_data.action=None
        # Save a separate complete pose/control record; source scenes are protected.
        out=Path(args[args.index('--out')+1]);out.mkdir(parents=True,exist_ok=True)
        (out/(block+'_motion.json')).write_text(json.dumps({'contract':self.contract,'samples':[{'p':p,'source_s':t,
            'basis':self.a.c.shot.plain(self.samples[p]['pose'].basis()),'frame':self.a.c.shot.plain({k:v for k,v in self.samples[p].items() if k!='pose'})} for p,t in enumerate(self.sample_times)]},indent=1)+'\n')
    def sample(self,t):
        s=self.sen;rig=s.rig;rig.animation_data.action=self.shot_action
        if self.shot_action.slots:rig.animation_data.action_slot=self.shot_action.slots[0]
        f=self.shot.native(s,t);rig.animation_data.action=None
        times=self.shot_receipt['phase_times_s'];end=self.shot_receipt['duration_s']
        w=1-smooth(t/times[3]) if t<times[3] else smooth((t-times[26])/(end-times[26])) if t>times[26] else 0.
        source=f['pose'];basis={n:blend(mat,self.idle['pose'].basis()[n],w) for n,mat in source.basis().items()}
        # Use the original protected digits everywhere, including exact idle joins.
        finger_error=max(abs(basis[n][i][j]-mat[i][j]) for n,mat in self.original_fingers.items() for i in range(4) for j in range(4))
        assert finger_error<2e-5,('source/idle original digits differ',finger_error)
        pose=self.a.c.br.Pose(rig).fk(basis)
        signs=self.a.c.br.hinge_signs(source)
        for side in ('lr' if w>0 else ''):
            target=blend(source.m['foot_'+side],self.idle['pose'].m['foot_'+side],w)
            local_toe=source.m['foot_'+side].inverted().to_3x3()@(source.head('ball_'+side)-source.head('foot_'+side))
            toe=target.to_3x3()@local_toe;toe.z=0
            short,_=self.a.c.br.hinge_limb(pose,'thigh_'+side,'calf_'+side,target.translation,toe,signs['thigh_'+side])
            assert short<1e-5,('blended foot target unreachable',t,side,short)
            pose.set('foot_'+side,Matrix.Translation(pose.head('foot_'+side))@target.to_3x3().to_4x4())
        # Exact endpoint joints; interior feet retain source steps and contact targets.
        if w>1-1e-8:pose=self.idle['pose'].clone()
        # During lowering, the new carry blend crossed the torso in two left
        # arm triangles at source 3.02714 s. Swing the complete connected chain
        # outward by at most two degrees; preserve elbow articulation and grip.
        if times[26]<t<end:
            u=(t-times[26])/(end-times[26]);angle=math.radians(2)*math.sin(math.pi*u)**2
            shoulder=pose.head('upperarm_l');axis=s.chest_front(pose).normalized()
            pose.apply('upperarm_l',Matrix.Translation(shoulder)@Matrix.Rotation(angle,4,axis)@Matrix.Translation(-shoulder))
        # Blender controls store TRS, not arbitrary sheared matrices. Use the same
        # canonical native decomposition as the protected R27 dense action.
        pose=self.a.c.br.Pose(rig).fk({n:Matrix.LocRotScale(*mat.decompose()) for n,mat in pose.basis().items()})
        grip=source.m['hand_l'].inverted()@f['bow']
        bow=pose.m['hand_l']@blend(grip,self.idle_grip,w)
        local_nock=f['bow'].inverted()@f['nock']
        # The blends are outside the loaded interval. Never interpolate the fired arrow.
        assert w==0 or f['arrow'] is None,('idle blend touched loaded arrow',t)
        f['pose']=pose;f['bow']=bow;f['nock']=bow@local_nock
        return f
    def pose(self,p,alt):
        if not self.shot:return super().pose(p,alt)
        # Base.pose still applies approved equipment, bow deformation and belt fitting.
        if (p,alt) not in self.cache:
            f=self.samples[p];self.sen.rig.animation_data.action=None
            self.root.old.show(self.sen,f);bpy.context.view_layer.update()
            w,_=self.holder.world();rel,_,_,deg=self.r60.lean_swing(self.sen,w,self.belt.targets(self.sen))
            assert deg>=0
            axe=self.belt.tt_local(self.sen,w@rel);self.cache[(p,alt)]=(f,axe)
        return super().pose(p,alt)
def frames(block):
    if block.startswith(('draw_','aim_','release_')):
        band={'level':0,'up':1,'down':2}[block.split('_')[1]];first=43008+band*2048+(1024 if style=='alert' else 0)
        count=57 if block.startswith('draw_') else 1 if block.startswith('aim_') else 69
        if block.startswith('aim_'):first+=456
        if block.startswith('release_'):first+=464
    else:
        count=15 if block=='rest' else 16;first={'alert':49152,'relaxed':49280,'rest':49408}[block]
    views=(3,1,2,7) if block.startswith(('draw_','aim_','release_')) else range(8)
    for p in range(count):
        for facing in views:yield p,facing,False,first+p*8+facing
m.Approved=Equipped;m.slots.frames=frames
m.slots.BLOCKS=('draw_level','aim_level','release_level','draw_up','aim_up','release_up','draw_down','aim_down','release_down','alert','relaxed','rest')
m.main()
