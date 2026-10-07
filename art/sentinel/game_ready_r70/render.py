"""Dense complete R69/R53 melee and fitted joins, all facings/patterns."""
import bpy, math, sys, types
from pathlib import Path
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent
ROOT=Path('D:/CodexArtReviews/sentinel_game_ready_r70')
base=UNIT/'game_ready_r66/render.py';code=base.read_text(encoding='utf-8')
for old,new in (("'chop':6,'sweep':3","'chop':64,'sweep':88"),
 ("if b=='chop':u=(0,.20,.38,.48,.59,1)[p]","if b=='chop':u=p/(n-1)"),
 ("if b=='sweep':u=(0,.55,1)[p]","if b=='sweep':u=p/(n-1)")):
    assert code.count(old)==1;code=code.replace(old,new)
needle='s.rig.animation_data.action=self.action\n';assert code.count(needle)==2
code=code.replace(needle,needle+'                if self.action.slots:s.rig.animation_data.action_slot=self.action.slots[0]\n')
m=types.ModuleType('sentinel_r70');m.__file__=str(base)
exec(compile(code,str(base),'exec'),m.__dict__)
Base=m.Approved;fit=m.read(HERE/'fitted.json')
original_fingers={n:Matrix(mat) for n,mat in m.read(UNIT/'review/alert_elbow_open_r39/alert_base.json')['basis'].items() if n.startswith(('index_','middle_','pinky_','ring_','thumb_'))}
def blend(a,b,u):
    la,qa,sa=a.decompose();lb,qb,sb=b.decompose()
    return Matrix.LocRotScale(la.lerp(lb,u),qa.slerp(qb,u),sa.lerp(sb,u))
class Equipped(Base):
    def __init__(self,block):
        join='_to_' in block;super().__init__('chop' if join else block);self.block=block
        if block=='chop':
            self.source=Path(fit['candidate']);assert m.sha(self.source)==fit['candidate_sha256']
            self.action=m.append_action(self.sen,self.source,fit['candidate_action']);self.source_sha=m.sha(self.source)
            self.sen.axe_mount=Matrix(fit['axe_mount']);self.sen.held_mount=Matrix(fit['held_mount'])
        self.reference={}
        if not join:
            rig=self.sen.rig;count=64 if block=='chop' else 88
            for p in range(count):
                rig.animation_data.action=self.action
                if self.action.slots:rig.animation_data.action_slot=self.action.slots[0]
                lo,hi=self.action.frame_range;t=lo+(hi-lo)*p/(count-1)
                bpy.context.scene.frame_set(math.floor(t),subframe=t%1);bpy.context.view_layer.update()
                self.reference[p]={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
            rig.animation_data.action=None
            assert max(abs(self.reference[count//2]['upperarm_r'][i][j]-self.reference[0]['upperarm_r'][i][j]) for i in range(4) for j in range(4))>.2
        else:
            self.source=Path(fit['candidate']);self.source_sha=m.sha(self.source);self.ends=[];self.mounts=[]
            for action,index in zip(block.split('_to_'),(-1,0)):
                source_root=Path('D:/CodexArtReviews/sentinel_axe_varangian_r69' if action=='chop' else 'D:/CodexArtReviews/sentinel_game_ready_r68')
                data=m.read(source_root/'pattern_1/raw'/action/'poses.json')
                fitted=fit if action=='chop' else m.read(UNIT/'review/axe_sweep_r53/fitted.json')
                expected=m.read(UNIT/'review/axe_varangian_r69/fitted.json')['candidate_sha256'] if action=='chop' else m.read(UNIT/'review/axe_sweep_r53/approval.json')['candidate_sha256']
                assert data['source_sha256']==expected
                poses=sorted(data['poses'],key=lambda r:r['p'])
                self.ends.append({n:Matrix(mat) for n,mat in poses[index]['basis'].items()})
                self.ends[-1].update({n:mat.copy() for n,mat in original_fingers.items()})
                self.mounts.append((Matrix(fitted['axe_mount']),Matrix(fitted['held_mount'])))
    def pose(self,p,alt):
        if self.reference:
            f=super().pose(p,alt)
            finger_error=max(abs(f['pose'].basis()[name][i][j]-mat[i][j]) for name,mat in original_fingers.items() for i in range(4) for j in range(4))
            assert finger_error<2e-5,('original finger control changed',self.block,p,finger_error)
            error=max(abs(mat[i][j]-self.reference[p][name][i][j]) for name,mat in f['pose'].basis().items() for i in range(4) for j in range(4))
            assert error<2e-5,('saved action/export differs',self.block,p,error)
            return f
        s=self.sen;s.rig.animation_data.action=None;u=(p+1)/17
        if (p,False) not in self.cache:
            pose=self.a.c.br.Pose(s.rig).fk({n:blend(mat,self.ends[1][n],u) for n,mat in self.ends[0].items()})
            self.cache[(p,False)]=(self.a.frame(s,pose,'walk',p),None)
        f,_=self.cache[(p,False)]
        s.axe_mount=blend(self.mounts[0][0],self.mounts[1][0],u);s.held_mount=blend(self.mounts[0][1],self.mounts[1][1],u)
        self.root.old.show(s,f);bpy.context.view_layer.update()
        error=max(abs(s.rig.pose.bones[n].matrix[i][j]-mat[i][j]) for n,mat in f['pose'].m.items() for i in range(4) for j in range(4))
        assert error<2e-5,('join pose changed',p,error)
        return f
def frames(block):
    count,first={'chop':(64,14336),'sweep':(88,14848),'chop_to_sweep':(16,15552),'sweep_to_chop':(16,15680)}[block]
    for p in range(count):
        for facing in range(8):yield p,facing,False,first+p*8+facing
m.slots.BLOCKS=('chop','sweep','chop_to_sweep','sweep_to_chop');m.slots.frames=frames;m.Approved=Equipped;m.main()
