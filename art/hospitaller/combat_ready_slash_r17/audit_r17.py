"""Fresh saved-action preservation, native guard, mounts and equipped surfaces."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *
from build_r17 import Guard, AUTHORED


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--frozen',action='store_true')
    p.add_argument('--skip-assets',action='store_true',help='Diagnostic only; final review requires the full asset check.')
    p.add_argument('--phase-frames',type=int,nargs='+')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    record=json.loads(a.source.with_name('bake.json' if a.frozen else 'build.json').read_text())
    build=json.loads(Path(record['body_build']).read_text()) if a.frozen else record
    assert sha(a.source)==record['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    scene,rig=bpy.context.scene,bpy.data.objects['Templar']
    frame(build['start'])
    actual=compact_assets() if not a.skip_assets else None
    mismatches=[] if actual is None else [(kind,n) for kind,bank in build['source_asset_hashes'].items()
        for n,expected in bank.items() if actual[kind].get(n)!=expected]
    assert not mismatches, ('Protected source changed',mismatches)
    assert prior.limits(rig)==build['native_limits']
    for name in build['mounts']:
        o=bpy.data.objects[name]
        o.hide_viewport=False
        o.hide_set(False)
        if 'socket_constraints' in build:
            expected=build['socket_constraints'][name]
            assert len(o.constraints)==1 and o.constraints[0].type=='CHILD_OF'
            c=o.constraints[0]
            assert c.target==rig and c.name==expected['name'] and c.subtarget==expected['bone']
            assert [list(r) for r in c.inverse_matrix]==expected['inverse'] and c.influence==1
    guard=Guard(rig)
    for n in guard.fixed:
        s=build['source_pose'][n]
        guard.fixed[n]=(tuple(s['rotation']),tuple(s['location']),tuple(s['scale']))
    for n,values in build['source_pose'].items():
        guard.locations[n]=tuple(values['location'])
    guard.origin=Vector(build['source_pose'][P+'Hips']['location'])
    samples=[]
    maximum_mount=0
    maximum_step=0
    previous=None
    markers={}
    marker_matrices={}
    for f in np.arange(build['start'],build['end']+.01,.5):
        frame(float(f))
        measured=guard.check()
        current=pose(rig)
        for n in current:
            if 'Hand' in n or n==P+'LeftForeArm':
                assert current[n]==build['source_pose'][n], ('Fixed grasp changed',f,n)
        if previous:
            maximum_step=max(maximum_step,max(math.degrees(Quaternion(v['rotation']).rotation_difference(
                Quaternion(previous[n]['rotation'])).angle) for n,v in current.items()))
        previous=current
        for n,m in build['mounts'].items():
            matrix=fit.world(rig,rig.pose.bones[P+m['bone']]).inverted()@bpy.data.objects[n].matrix_world
            maximum_mount=max(maximum_mount,float(np.max(np.abs(np.array(matrix)-np.array(m['matrix'])))))
        connections={side:max((rig.pose.bones[P+side+'Arm'].tail-rig.pose.bones[P+side+'ForeArm'].head).length,
            (rig.pose.bones[P+side+'ForeArm'].tail-rig.pose.bones[P+side+'Hand'].head).length)
            for side in ('Right','Left')}
        assert max(connections.values())<2e-5
        samples.append(dict(frame=float(f),anatomy=measured,connections=connections,
            hips=list(fit.position(rig,rig.pose.bones[P+'Hips'])),
            chest=list(fit.position(rig,rig.pose.bones[P+'Spine2'])),
            feet={s:list(fit.position(rig,rig.pose.bones[P+s+'Foot'])) for s in ('Right','Left')}))
        if f in (161,221,281,301):
            markers[str(int(f))]=current
            marker_matrices[int(f)]={b.name:np.array(fit.world(rig,b)) for b in rig.pose.bones}
    assert maximum_mount<1e-4, ('Grip mount drift',maximum_mount)
    assert maximum_step<15, ('Unbounded half-frame change',maximum_step)
    recovery_error=max(float(np.max(np.abs(value-marker_matrices[161][n])))
        for f,row in marker_matrices.items() for n,value in row.items())
    # Native transforms normalize quaternion magnitude; raw component equality
    # is not physical recovery equality. Fixed grasp components remain exact.
    assert recovery_error<2e-6, ('Native guard recovery mismatch',recovery_error)
    frame(221)
    negatives=[]
    for bone,axis,degrees,label in [('RightHand',(0,1,0),120,'wrist roll'),
        ('RightForeArm',(1,0,0),60,'off-hinge elbow'),('RightForeArm',(0,0,1),90,'reversed elbow')]:
        target=rig.pose.bones[P+bone]
        before=tuple(target.rotation_quaternion)
        try:
            guard.attempt(lambda:setattr(target,'rotation_quaternion',target.rotation_quaternion@
                Quaternion(Vector(axis),math.radians(degrees))))
            raise AssertionError('Invalid native pose accepted: '+label)
        except (ValueError,AssertionError) as error:
            assert tuple(target.rotation_quaternion)==before, 'Native guard rollback changed pose'
            assert 'Invalid native pose accepted' not in str(error)
            negatives.append(dict(case=label,rejected=True,exact_rollback=True,reason=str(error)))
    body=bpy.data.objects['Foot R1 | body']
    board=bpy.data.objects['R9 board | templar_heater']
    geometry=[]
    phases=a.phase_frames or sorted(set([121,141,161,191,221,281,301]+list(range(221,282,2))))
    for f in phases:
        frame(f)
        surfaces={n:fit.evaluated(o) for n,o in [('body',body),('helmet',bpy.data.objects['Helmet']),('shield',board)]}
        glove=prior.regions.selection(body,['RightHand','RightHandThumb','RightHandIndex','RightHandMiddle','RightHandRing','RightHandPinky'],.35)
        fore=prior.regions.selection(body,['RightForeArm'],.55)
        torso=prior.regions.selection(body,['Spine'],.55)
        assert glove[2]['vertices']>20 and fore[2]['vertices']>20 and torso[2]['vertices']>50
        metals={}
        for n in SWORD:
            if n.endswith('Hild_low'):
                continue
            shape=fit.evaluated(bpy.data.objects[n])
            metals[n]={role:len(fit.crossings(*shape,*mesh)) for role,mesh in surfaces.items()}
            metals[n]['glove']=len(fit.crossings(*shape,*glove[:2]))
        row=dict(frame=f,sword=metals,shield_body=len(fit.crossings(*surfaces['shield'],*surfaces['body'])),
            shield_helmet=len(fit.crossings(*surfaces['shield'],*surfaces['helmet'])),
            right_forearm_torso=len(fit.crossings(*fore[:2],*torso[:2])),
            blade_min_z=min(v.z for v in fit.evaluated(bpy.data.objects[SWORD[0]])[0]),
            selections=dict(glove=glove[2],forearm=fore[2],torso=torso[2]))
        if a.frozen:
            garments={g['role']:fit.evaluated(bpy.data.objects[g['display']]) for g in record['garments']}
            arms={s:prior.regions.selection(body,[s+'Arm',s+'ForeArm'],.35) for s in ('Right','Left')}
            row['cloth']={role:dict(body=len(fit.crossings(*mesh,*surfaces['body'])),
                arms={s:len(fit.crossings(*mesh,*region[:2])) for s,region in arms.items()},
                weapons={n:len(fit.crossings(*mesh,*fit.evaluated(bpy.data.objects[n])))
                    for n in SWORD+['Foot R1 | short sheath']}) for role,mesh in garments.items()}
        geometry.append(row)
        print('ACTUAL R17 EQUIPPED PHASE',f,flush=True)
    enabled=[(o.name,m.name) for o in scene.objects for m in o.modifiers
        if m.type in ('CLOTH','COLLISION') and (m.show_render or m.show_viewport)]
    if a.frozen:
        assert not enabled
    failures=[r for r in geometry if r['shield_body'] or r['shield_helmet'] or r['right_forearm_torso'] or
        any(v for row in r['sword'].values() for v in row.values())]
    cloth_clear=None
    if a.frozen:
        cloth_clear=not any(layer['body'] or any(layer['arms'].values()) or any(layer['weapons'].values())
            for row in geometry for layer in row['cloth'].values())
    dump(a.out,dict(candidate=str(a.source),candidate_sha256=sha(a.source),
        protected_counts=build['protected_counts'],source_assets_preserved=actual is not None,
        native_constraints_unchanged=True,joint_samples=samples,maximum_half_frame_degrees=maximum_step,
        maximum_mount_matrix_error=maximum_mount,guard_world_matrix_error=recovery_error,
        guard_endpoints_raw_equal=markers['161']==markers['221']==markers['281']==markers['301'],negative_tests=negatives,
        geometry_samples=geometry,body_equipment_clear=not failures,
        cloth_contact_clear=cloth_clear,enabled_physics=enabled,
        limitations=['Triangle crossing samples do not cover every containment or strap compression.',
            'Left grasp/local chain protected, but native R7 calibrated joint guard is right-arm-specific.',
            'No game cadence/root translation routing or final cloth-loop seam acceptance.'],
        author_status='PROPOSED; self-audit only'))
    assert not failures, ('Physical equipment/body contact',[(r['frame'],r['sword'],r['shield_body'],r['right_forearm_torso']) for r in failures])
    print('SAVED R17 AUDIT',len(samples),len(geometry),maximum_step,maximum_mount,flush=True)
    if a.frozen:
        print('SEPARATE CLOTH CONTACT GATE', 'PASS' if cloth_clear else 'FAIL; body audit is not a cloth pass',flush=True)


if __name__=='__main__':
    main()
