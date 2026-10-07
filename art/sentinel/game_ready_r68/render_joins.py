"""Eight intermediate guards between the unchanged complete approved actions."""
from pathlib import Path
import sys, types, json
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[3]
base=ROOT/'art/sentinel/game_ready_r66/render.py'
m=types.ModuleType('sentinel_r68_join_export');m.__file__=str(base)
exec(compile(base.read_text(),str(base),'exec'),m.__dict__)
Base=m.Approved
UNIT=ROOT/'art/sentinel'
out=Path(sys.argv[sys.argv.index('--out')+1])
endpoint_root=out.parent/'pattern_1'/'raw'
all_facings='--all-facings' in sys.argv
if all_facings:sys.argv.remove('--all-facings')

def blend(a,b,u):
    la,qa,sa=a.decompose();lb,qb,sb=b.decompose()
    return Matrix.LocRotScale(la.lerp(lb,u),qa.slerp(qb,u),sa.lerp(sb,u))

class Join(Base):
    def __init__(self,block):
        assert block in ('chop_to_sweep','sweep_to_chop')
        super().__init__('chop');self.block=block
        order=block.split('_to_');self.ends=[];self.mounts=[]
        for action,index in zip(order,(-1,0)):
            data=m.read(endpoint_root/action/'poses.json')
            approval=m.read(UNIT/'review'/('axe_chop_r51' if action=='chop' else 'axe_sweep_r53')/'approval.json')
            assert data['source_sha256']==approval['candidate_sha256']==m.sha(approval['candidate'])
            poses=sorted(data['poses'],key=lambda r:r['p'])
            self.ends.append({n:Matrix(mat) for n,mat in poses[index]['basis'].items()})
            fitted=m.read(UNIT/'review'/('axe_chop_r51' if action=='chop' else 'axe_sweep_r53')/'fitted.json')
            self.mounts.append((Matrix(fitted['axe_mount']),Matrix(fitted['held_mount'])))
        self.pose_errors=[]
    def pose(self,p,alt):
        s=self.sen;s.rig.animation_data.action=None
        if (p,False) not in self.cache:
            u=(p+1)/9
            basis={n:blend(mat,self.ends[1][n],u) for n,mat in self.ends[0].items()}
            pose=self.a.c.br.Pose(s.rig).fk(basis)
            f=self.a.frame(s,pose,'walk',p)
            self.cache[(p,False)]=(f,None)
        f,_=self.cache[(p,False)];u=(p+1)/9
        s.axe_mount=blend(self.mounts[0][0],self.mounts[1][0],u)
        s.held_mount=blend(self.mounts[0][1],self.mounts[1][1],u)
        self.root.old.show(s,f);m.bpy.context.view_layer.update()
        error=max(abs(s.rig.pose.bones[n].matrix[i][j]-mat[i][j]) for n,mat in f['pose'].m.items() for i in range(4) for j in range(4))
        assert error<2e-5,('join evaluated pose changed',p,error)
        return f

def frames(block):
    first=15552 if block=='chop_to_sweep' else 15616
    for p in range(8):
        for facing in (range(8) if all_facings else (3,1,2,7)):
            yield p,facing,False,first+p*8+facing
m.slots.BLOCKS=('chop_to_sweep','sweep_to_chop')
m.slots.frames=frames;m.Approved=Join;m.main()
