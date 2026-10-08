"""Scoped R74 wrapper; preserve all protected R73/source files."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
source=HERE.parent/'shooting_recovery_r73/render.py'
code=source.read_text()
start=code.index('        for side in (\'lr\' if w>0 else \'\'):')
end=code.index('        # Exact endpoint joints;',start)
old=code[start:end]
new='''        # Entry still uses the protected R73 fitted contact path.
        for side in ('lr' if w>0 and t<times[3] else ''):
            target=blend(source.m['foot_'+side],self.idle['pose'].m['foot_'+side],w)
            local_toe=source.m['foot_'+side].inverted().to_3x3()@(source.head('ball_'+side)-source.head('foot_'+side))
            toe=target.to_3x3()@local_toe;toe.z=0
            short,_=self.a.c.br.hinge_limb(pose,'thigh_'+side,'calf_'+side,target.translation,toe,signs['thigh_'+side])
            assert short<1e-5,('entry target unreachable',t,side,short)
            pose.set('foot_'+side,Matrix.Translation(pose.head('foot_'+side))@target.to_3x3().to_4x4())
        release=times[20]
        step_start=release+.20
        if t>=release+1/60:
            # Fixed support references, not already-recovering source ankles.
            s.rig.animation_data.action=self.shot_action
            support=self.shot.native(s,release+1/60)['pose'];s.rig.animation_data.action=None
            u=max(0.,min(1.,(t-step_start)/(end-step_start)))
            right_u=max(0.,min(1.,u/.82));left_u=max(0.,min(1.,(u-.82)/.18))
            hip=blend(support.m['pelvis'],self.idle['pose'].m['pelvis'],smooth(u))
            pose.set('pelvis',hip)
            for side,q,lift in (('r',right_u,.085),('l',left_u,.025)):
                target=blend(support.m['foot_'+side],self.idle['pose'].m['foot_'+side],smooth(q))
                target.translation.z+=lift*math.sin(math.pi*q)**2
                toe_local=support.m['foot_'+side].inverted().to_3x3()@(support.head('ball_'+side)-support.head('foot_'+side))
                toe=target.to_3x3()@toe_local;toe.z=0
                short,_=self.a.c.br.hinge_limb(pose,'thigh_'+side,'calf_'+side,target.translation,toe,signs['thigh_'+side])
                assert short<1e-5,('return step unreachable',t,side,short)
                pose.set('foot_'+side,Matrix.Translation(pose.head('foot_'+side))@target.to_3x3().to_4x4())
'''
assert code.count(old)==1
code=code.replace(old,new)
code=code.replace("if not self.shot:return super().pose(p,alt)",'''if not self.shot:
            if (p,alt) not in self.cache:
                saved=self.cache;self.cache={};self.shown_key=None
                super().pose(p/4,alt);row=self.cache[(p/4,alt)]
                self.cache=saved;self.cache[(p,alt)]=row;self.shown_key=None
            return super().pose(p,alt)''')
code=code.replace("count=15 if block=='rest' else 16;first={'alert':49152,'relaxed':49280,'rest':49408}[block]", "count=64;first={'alert':49152,'relaxed':49664,'rest':50176}[block]")
code=code.replace("'recovery_idle_blend_from_source_s':times[26]", "'recovery_idle_blend_from_source_s':times[26],'foot_step_start_s':release+.20,'right_step_end_fraction':.82,'right_lift_m':.085,'left_lift_m':.025")
if __name__=='__main__':exec(compile(code,str(source),'exec'),{'__file__':str(HERE/'render.py'),'__name__':'__main__'})
