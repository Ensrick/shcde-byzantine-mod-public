"""Run the frozen appearance renderer with only the approved ladder wrapper replaced."""
from pathlib import Path
import hashlib,math
HERE=Path(__file__).resolve().parent
old=HERE.parent/'game_ready_r1/render.py'
code=old.read_text(encoding='utf-8')
assert '# Native unit position supplies ascent' in code
start=code.index('class Ladder:')
end=code.index('\ndef props(',start)
replacement='''class Ladder:
    def __init__(self,ctx,meta,poses):
        LADDER_EXPORT.append(self)
        self.ctx=ctx;self.poses=poses;self.first=min(poses);self.shield=ctx.props[b2.SHIELD]
        o=self.shield
        self.saved=(o.parent,o.parent_type,o.parent_bone,o.matrix_parent_inverse.copy(),o.matrix_basis.copy())
        self.rig_parent=ctx.rig.parent;self.rig_inverse=ctx.rig.matrix_parent_inverse.copy()
        self.rig_basis=ctx.rig.matrix_basis.copy();self.rig_loc=ctx.rig.location.copy()
        original_apply(ctx,poses[self.first]);bpy.context.view_layer.update()
        socket=ctx.rig.matrix_world @ Matrix.Translation((0,.37,1.52))
        wanted=socket @ b2.L(b2.STRAP_PROP).inverted()
        pb=ctx.rig.pose.bones['spine_03']
        tail=ctx.rig.matrix_world @ pb.matrix @ Matrix.Translation((0,pb.bone.length,0))
        self.mount=tail.inverted() @ wanted
        self.first_z=(ctx.rig.matrix_world @ ctx.rig.pose.bones['pelvis'].head).z
        self.rises={}
        for phase,pose in poses.items():
            original_apply(ctx,pose);bpy.context.view_layer.update()
            self.rises[phase]=(ctx.rig.matrix_world @ ctx.rig.pose.bones['pelvis'].head).z-self.first_z
        anchor=Vector((0,-.2,0))
        self.tilt=bpy.data.objects.new('Hoplite_Approved_Ladder_Lean_30deg',None)
        ctx.scene.collection.objects.link(self.tilt);self.tilt.parent=self.rig_parent
        self.tilt.matrix_basis=Matrix.Translation(anchor) @ Matrix.Rotation(math.radians(30),4,'X') @ Matrix.Translation(-anchor)
        self.records={}
        self.restore()
    def __call__(self,phase):
        ctx=self.ctx;o=self.shield
        ctx.rig.parent=self.tilt;ctx.rig.matrix_parent_inverse=Matrix.Identity(4)
        ctx.rig.matrix_basis=self.rig_basis;ctx.rig.location=self.rig_loc.copy()
        original_apply(ctx,self.poses[phase])
        o.parent=ctx.rig;o.parent_type='BONE';o.parent_bone='spine_03'
        o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=self.mount
        bpy.context.view_layer.update()
        assert max(abs((p.tail-p.head).length-p.bone.length) for p in ctx.rig.pose.bones)<1e-6
        facing=int(round(3-math.degrees(ctx.turntable.rotation_euler.z)/45))%8
        rise=self.rises[phase]
        movement=ctx.turntable.matrix_world.to_3x3() @ self.tilt.matrix_basis.to_3x3() @ Vector((0,0,rise))
        self.records[(phase,facing)]={'rise_m':rise,'progress':rise/.3,'baked_delta_px':[movement.x*cfg['px_per_m'],(movement.y*.5+movement.z*math.sqrt(3)/2)*cfg['px_per_m']]}
    def restore(self):
        o=self.shield;o.parent,o.parent_type,o.parent_bone,o.matrix_parent_inverse,o.matrix_basis=self.saved
        self.ctx.rig.parent=self.rig_parent;self.ctx.rig.matrix_parent_inverse=self.rig_inverse
        self.ctx.rig.matrix_basis=self.rig_basis;bpy.context.view_layer.update()
'''
code=code[:start]+replacement+code[end:]
# The compiled recipe runs from this isolated export folder; original recipe stays intact.
LADDER_EXPORT=[]
exec(compile(code,str(old),'exec'),globals())
# Production pipeline uses phase/facing records for native seam compensation at packing.
raw=HERE/'out'/args.pattern/args.beard/'raw/ladder_private/frames.json'
doc=read(raw)
for r in doc['frames']:
    phase,facing=r['phase'],r['facing']
    measured=LADDER_EXPORT[0].records[(phase,facing)]
    r['ladder_r3']={**measured,
        'native_rung_delta_px':[[4,30],[6,30],[4,30],[0,30],[-4,30],[-6,30],[-4,30],[0,30]][facing]}
doc['ladder_recipe']='approved R3 rigid 30-degree tilt; native screen-step compensation during pack'
raw.write_text(json.dumps(doc,indent=1)+'\n')
