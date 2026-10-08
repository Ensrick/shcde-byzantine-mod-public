"""Reuse R27 stance and arrow handling; remain ready between successive shots."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
code=(HERE.parent/'shooting_recovery_r73/render.py').read_text()
start=code.index("        rig.animation_data.action=bpy.data.actions['Sentinel_Alert_Idle_R38'")
end=code.index('        self.samples={}',start)
code=code[:start]+'''        # Reuse the already-authored full-draw lower body and pre-draw bow arm.
        # A stationary combat ready state is separate from relaxed/alert idle.
        receipt=self.shot_receipt;times=receipt['phase_times_s']
        rig.animation_data.action=shot_action
        anchor=self.shot.native(s,receipt.get('aim_end_s',times[16]))
        rig.animation_data.action=shot_action
        bow_ready=self.shot.native(s,times[6])
        rig.animation_data.action=shot_action
        initial=self.shot.native(s,0.)
        rig.animation_data.action=None
        self.lower_names=('pelvis','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r','ball_l','ball_r')
        self.left_names=('clavicle_l','upperarm_l','lowerarm_l','hand_l')
        self.anchor_basis=anchor['pose'].basis()
        self.left_ready=bow_ready['pose'].basis()
        basis=initial['pose'].basis()
        for n in self.lower_names:basis[n]=self.anchor_basis[n].copy()
        for n in self.left_names:basis[n]=self.left_ready[n].copy()
        ready_pose=self.a.c.br.Pose(rig).fk(basis)
        self.idle_grip=bow_ready['pose'].m['hand_l'].inverted()@bow_ready['bow']
        bow=ready_pose.m['hand_l']@self.idle_grip
        # Ready is an undrawn bow hold, with no arrow until retrieval begins.
        local_nock=Vector(s.flex.rest_nock)
        self.idle={**initial,'pose':ready_pose,'bow':bow,'nock':bow@local_nock,'arrow':None}
        self.shot_action=shot_action
        self.original_fingers={n:mat.copy() for n,mat in initial['pose'].basis().items() if n.startswith(('index_','middle_','pinky_','ring_','thumb_'))}
''' +code[end:]
start=code.index('    def sample(self,t):')
end=code.index('    def pose(self,p,alt):',start)
code=code[:start]+'''    def sample(self,t):
        s=self.sen;rig=s.rig;rig.animation_data.action=self.shot_action
        if self.shot_action.slots:rig.animation_data.action_slot=self.shot_action.slots[0]
        f=self.shot.native(s,t)
        prefix='R27_' if self.block.endswith('level') else 'R31_'
        loaded=bool(rig[prefix+'loaded'])
        rig.animation_data.action=None
        times=self.shot_receipt['phase_times_s'];end=self.shot_receipt['duration_s']
        # Keep original retrieval/draw/release until the short follow-through.
        # Recovery returns only the upper body to combat ready, not walking idle.
        release=times[20]
        w=smooth((t-(release+.12))/(end-(release+.12))) if t>release+.12 else 0.
        source=f['pose'];basis={n:blend(mat,self.idle['pose'].basis()[n],w) for n,mat in source.basis().items()}
        for n in self.lower_names:basis[n]=self.anchor_basis[n].copy()
        if t<times[6]:
            for n in self.left_names:basis[n]=self.left_ready[n].copy()
        finger_error=max(abs(basis[n][i][j]-mat[i][j]) for n,mat in self.original_fingers.items() for i in range(4) for j in range(4))
        assert finger_error<2e-5,('Original fingers changed',finger_error)
        pose=self.a.c.br.Pose(rig).fk({n:Matrix.LocRotScale(*mat.decompose()) for n,mat in basis.items()})
        grip=source.m['hand_l'].inverted()@f['bow']
        if t<times[6]:grip=self.idle_grip
        bow=pose.m['hand_l']@blend(grip,self.idle_grip,w)
        if loaded:
            nock=(pose.m['hand_r']@s.sock_r).translation
        else:
            local_nock=f['bow'].inverted()@f['nock']
            if t<times[6]:local_nock=Vector(s.flex.rest_nock)
            nock=bow@local_nock.lerp(Vector(s.flex.rest_nock),w)
        arrow=None
        if f['arrow'] is not None:
            assert w==0,'Recovery touched loaded arrow'
            arrow=pose.m['hand_r']@source.m['hand_r'].inverted()@f['arrow']
            if loaded:arrow=self.shot.c.bs.frame_z(nock,(bow@s.arrow_pass-nock).normalized(),self.shot.c.bs.ARROW_ROLL,self.shot.c.bs.UP)
        f.update(pose=pose,bow=bow,nock=nock,arrow=arrow)
        return f
''' +code[end:]
code=code.replace("'recovery_idle_blend_from_source_s':times[26]", "'recovery_ready_blend_from_source_s':release+.12,'feet':'existing full-draw stance fixed across the shot','ready_bow_arm_source_s':times[6],'recovery_target':'combat ready, no per-shot relaxed idle'")
if __name__=='__main__':exec(compile(code,str(HERE/'render.py'),'exec'),{'__file__':str(HERE/'render.py'),'__name__':'__main__'})
