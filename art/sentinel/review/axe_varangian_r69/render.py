"""Current-look four-view review of the saved Varangian-transfer native action."""
from pathlib import Path
import types, sys, json, math, bpy
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
base=UNIT/'game_ready_r66/render.py';code=base.read_text(encoding='utf-8')
for old,new in (("'chop':6,'sweep':3","'chop':64,'sweep':3"),
    ("if b=='chop':u=(0,.20,.38,.48,.59,1)[p]","if b=='chop':u=p/(n-1)")):
    assert code.count(old)==1;code=code.replace(old,new)
m=types.ModuleType('sentinel_r69_review');m.__file__=str(base)
needle='s.rig.animation_data.action=self.action\n'
assert code.count(needle)==2
code=code.replace(needle,needle+'                if self.action.slots:s.rig.animation_data.action_slot=self.action.slots[0]\n')
exec(compile(code,str(base),'exec'),m.__dict__)
Base=m.Approved
MEDIA=Path('D:/CodexArtReviews/sentinel_axe_varangian_r69')
fit=m.read(MEDIA/'fitted.json')
class Transfer(Base):
    def __init__(self,block):
        assert block=='chop';super().__init__(block)
        self.source=Path(fit['candidate']);assert m.sha(self.source)==fit['candidate_sha256']
        self.action=m.append_action(self.sen,self.source,fit['candidate_action'])
        self.source_sha=m.sha(self.source)
        self.sen.axe_mount=Matrix(fit['axe_mount']);self.sen.held_mount=Matrix(fit['held_mount'])
        # Blender 4.4 imported legacy actions can have no automatically selected
        # slot, silently leaving the checkpoint pose. Bind the slot explicitly.
        self.reference={};rig=self.sen.rig
        for p in range(64):
            rig.animation_data.action=self.action
            if self.action.slots:rig.animation_data.action_slot=self.action.slots[0]
            t=1+48*p/63;bpy.context.scene.frame_set(math.floor(t),subframe=t%1);bpy.context.view_layer.update()
            self.reference[p]={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
        rig.animation_data.action=None
        assert max(abs(self.reference[32]['upperarm_r'][i][j]-self.reference[0]['upperarm_r'][i][j]) for i in range(4) for j in range(4))>.5
    def pose(self,p,alt):
        frame=super().pose(p,alt)
        error=max(abs(mat[i][j]-self.reference[p][name][i][j]) for name,mat in frame['pose'].basis().items() for i in range(4) for j in range(4))
        assert error<2e-5,('render pose differs from saved replacement action',p,error)
        return frame
def frames(block):
    for phase in range(64):
        for facing in (3,1,2,7):yield phase,facing,False,14336+phase*8+facing
m.Approved=Transfer;m.slots.frames=frames;m.main()
