"""Add a signed finger/forearm cone; never change the frozen source policy."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_k.py').read_text(encoding='utf-8')
def change(old,new):
    global s
    assert s.count(old)==1,(old,s.count(old));s=s.replace(old,new)
change('from native_both_arm_solver import NativeBothArmSolver,ArmFitError','''from native_both_arm_solver import NativeBothArmSolver as OriginalBothSolver,ArmFitError
class NativeBothArmSolver(OriginalBothSolver):
    def _physical(self,side,S,E,Mh,predicted):
        reasons,metrics=super()._physical(side,S,E,Mh,predicted)
        a=(Mh.translation-E).normalized();f=(Mh.to_3x3()@self.axes[side][0]).normalized()
        dot=f.dot(a);metrics['finger_axis_along_forearm_dot']=dot
        metrics['signed_wrist_swing_deg']=math.degrees(math.acos(max(-1,min(1,dot))))
        if dot<math.cos(math.radians(30)):reasons.append('positive_wrist_direction_cone')
        return reasons,metrics
''')
change('for pitch,sidepitch,toolroll in [(65,12,-30)]:','for pitch,sidepitch,toolroll in [(70,12,30),(70,12,-30),(65,12,30),(65,12,-30),(70,18,30),(70,18,-30),(65,12,0)]:')
change('for station in (.20,):','for station,tip_y in [(.24,-.70),(.28,-.70),(.20,-.70),(.24,-.64),(.28,-.64)]:')
change('Vector((.12,-.54,.01))','Vector((.12,tip_y,.01))')
change('for orbit in tuple(range(0,360,15)):','for orbit,channel_sign in [(o,sign) for sign in ((1,-1) if s==\'r\' else (1,)) for o in range(0,360,15)]:')
change('rd=Vector((1,0,0))','rd=Vector((channel_sign,0,0))')
change("channel=Vector(json.loads((H/'closed_hand_observations.json').read_bytes())[s]['old_channel_local']).normalized() if s=='l' else r","channel=(r*.8+f*.6).normalized() if s=='l' else r")
change("if s=='l':\n                                try:","if s=='l' and orbit in (90,105,120,135):\n                                try:")
change("audit=solver.guard.audit(rig)","audit=solver.guard.audit(rig)\n                positive={s:(W@pb['hand_'+s].matrix).to_3x3()@solver.axes[s][0] for s in 'lr'}\n                if any(positive[s].normalized().dot(((W@pb['hand_'+s].matrix).translation-(W@pb['lowerarm_'+s].matrix).translation).normalized())<math.cos(math.radians(30)) for s in 'lr'):raise ValueError('Saved signed wrist cone refused')")
s=s.replace('fresh_end_grip_k','fresh_end_grip_n')
compile(s,str(H/'build_static_n.py'),'exec')
(H/'build_static_n.py').write_text(s,encoding='utf-8')
print('Standalone native builder with signed wrist cone written')
