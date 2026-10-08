"""High/low straight thrusts over the accepted complete R127 medium body action."""
import sys,json,math,inspect,textwrap
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import build_shoulder_draw_r127 as medium
import verify_rear_draw_r124 as inventory
base=medium.base;build=medium.build
OUT=base.REPO/'art/border_rider/review/height_draw_r128'
CONFIG={'high':dict(slope=.25,wind_z=1.61,stroke_scale=.93),
        'low':dict(slope=-.23,wind_z=1.72,stroke_scale=.88)}

def arm_class(direction):
    # Reuse exact guarded solve, replacing only desired shaft direction.
    code=inspect.getsource(medium.Arm.solve)
    code=textwrap.dedent(code).replace('np.array((0,-1,0))','DIRECTION_ARRAY')
    ns=dict(medium.__dict__);ns['DIRECTION_ARRAY']=np.array(direction)
    exec(compile(code,'R128_directional_native_arm_solve','exec'),ns)
    return type('HeightArm',(medium.Arm,),{'solve':ns['solve']})

def main():
    name=sys.argv[sys.argv.index('--')+1];cfg=CONFIG[name]
    OUT.mkdir(parents=True,exist_ok=True);work=OUT/'_work';work.mkdir(exist_ok=True)
    (OUT/'.gitignore').write_text('_work/\n',newline='\n')
    (OUT/'.gitattributes').write_text('*.json -text\n',newline='\n')
    receipt=json.loads((medium.OUT/'build_receipt.json').read_text())
    path=base.REPO/receipt['candidate'];assert base.sha(path)==receipt['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(path));rig=bpy.data.objects[base.br.RIG]
    original=rig.animation_data.action;source_inventory=inventory.inventory()
    socket=Matrix(receipt['socket_hand_local']);setup=json.loads((build.OUT/'rig_checks.json').read_text())
    d=Vector((0,-1,cfg['slope'])).normalized();Arm=arm_class(d)
    arm=Arm(rig,setup['setup'],socket,setup['calibration'])
    donor=json.loads((medium.r47.OLD/'build_receipt.json').read_text())
    body=medium.r47.r.Body(rig)
    body.right_local=Vector(donor['body_right_local']);body.forward_local=Vector(donor['body_forward_local'])
    baseline=[]
    for f in range(1,62):
        bpy.context.scene.frame_set(f)
        m=build.matrices(rig,['hand_r',arm.parent]);p=(rig.matrix_world@m['hand_r']@socket).translation
        baseline.append(dict(frame=f,basis={pb.name:list(map(list,pb.matrix_basis)) for pb in rig.pose.bones},
            parent=list(map(list,m[arm.parent])),grip=list(p),controls=medium.prior.controls_vector(rig,setup['setup']).tolist()))
    wind=Vector(baseline[12]['grip']);rows=[]
    action=original.copy();action.name=f'Border_Rider_{name.title()}_Draw_R128_REVIEW'
    # Only actual native right-arm control channels are replaced.
    controls=set(setup['setup']['controls'].values())
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in list(bag.fcurves):
                    if any(fc.data_path.startswith(f'pose.bones["{n}"]') for n in controls):bag.fcurves.remove(fc)
    rig.animation_data.action=action
    for row in baseline:
        f=row['frame'];bpy.context.scene.frame_set(f)
        for n,m in row['basis'].items():rig.pose.bones[n].matrix_basis=Matrix(m)
        bpy.context.view_layer.update()
        p=Vector(row['grip']);y=wind.y+(p.y-wind.y)*cfg['stroke_scale']
        target=Vector((p.x,y,cfg['wind_z']+(wind.y-y)*cfg['slope']))
        parent=Matrix(row['parent']);right,forward=body.frame()
        # Stay on one continuous grasp branch through the thrust; cold phase
        # fitting can select a different equivalent roll at the wind-up.
        if rows:seed=np.array(rows[-1]['controls'])
        elif name=='low':seed=np.array(json.loads((OUT/'low_initial_seed.json').read_text())['controls'])
        else:seed=np.array(row['controls'])
        if f>30:
            # Guide redundant roll back to the checked starting arm smoothly,
            # instead of leaving it to accumulate then jumping at loop closure.
            w=medium.ease(min(1.,(f-30)/25))
            seed=seed*(1-w)+np.array(rows[0]['controls'])*w
        xx,report=arm.solve(target,parent,seed,seed[3],right,Vector((0,-1,0)))
        arm.apply(xx)
        if f>=55:
            for n,m in rows[0]['arm_basis'].items():rig.pose.bones[n].matrix_basis=Matrix(m)
            bpy.context.view_layer.update()
        arm_basis={n:list(map(list,rig.pose.bones[n].matrix_basis)) for n in controls}
        for n in controls:
            pb=rig.pose.bones[n];rot='rotation_euler' if pb.rotation_mode not in ('QUATERNION','AXIS_ANGLE') else 'rotation_quaternion'
            for prop in ('location',rot,'scale'):pb.keyframe_insert(prop,frame=f,group=n)
        rows.append(dict(frame=f,target=list(target),controls=xx.tolist(),metrics=report,arm_basis=arm_basis))
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for kp in fc.keyframe_points:kp.interpolation='LINEAR'
    bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=61;bpy.context.scene.render.fps=24;bpy.context.scene.frame_set(1)
    assert inventory.inventory()==source_inventory,'Model/material drift'
    candidate=work/f'Border_Rider_{name.title()}_Draw_R128.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
    (work/f'{name}_proof.json').write_text(json.dumps(dict(baseline=baseline,rows=rows,allowed=sorted(controls)),indent=2)+'\n',newline='\n')
    rec=dict(id=name,source=path.relative_to(base.REPO).as_posix(),source_sha256=receipt['candidate_sha256'],
        candidate=candidate.relative_to(base.REPO).as_posix(),candidate_sha256=base.sha(candidate),action=action.name,
        frames=61,fps=24,config=cfg,desired_direction=list(d),source_reference=receipt['reference'],
        source_medium_approval='art/border_rider/review/shoulder_draw_r127/approval.json',
        body_motion='All original R127 body/hip/legs/left shield arm unchanged; only bounded right-arm control rotations refitted',
        recipe_sha256=base.sha(Path(__file__)),author_review='pending',installed=False)
    (OUT/f'{name}_build_receipt.json').write_text(json.dumps(rec,indent=2)+'\n',newline='\n')
    print('## R128 native complete action',name,flush=True)

if __name__=='__main__':main()
