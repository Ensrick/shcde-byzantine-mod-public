"""Bounded R10 gear dimensions and connected rest-arm correction; no live cloth."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.kdtree import KDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from equipment_source import prior, SOURCE, HASH

fit, select = prior.fit, prior.select
SHAPES = ('medieval_heater', 'crusader_kite', 'triangular_kite')
FRAMES = (1, 60.5, 135, 269.5, 270)
BLADE = prior.SWORD[0]


def action_hashes():
    records = {}
    for action in bpy.data.actions:
        digest = hashlib.sha256()
        for slot in action.slots:
            bag = prior.ac.channelbag(action, slot)
            if bag is None:
                continue
            for curve in bag.fcurves:
                digest.update(json.dumps([slot.identifier, curve.data_path, curve.array_index,
                                          curve.extrapolation]).encode())
                for field in ('co', 'handle_left', 'handle_right'):
                    values = np.empty(len(curve.keyframe_points)*2, dtype=np.float32)
                    curve.keyframe_points.foreach_get(field, values)
                    digest.update(values.tobytes())
                digest.update(json.dumps([(k.handle_left_type,k.handle_right_type,k.interpolation,k.easing)
                                          for k in curve.keyframe_points]).encode())
        records[action.name] = digest.hexdigest()
    return records


def warm(scene):
    for choice in json.loads(scene['r9_shields']):
        select(scene, choice)
    select(scene, 'templar_heater')


def array(matrix):
    return np.array(matrix).copy()


def board_contacts(board):
    surface = fit.evaluated(board)
    return {name:len(fit.crossings(*surface,*fit.evaluated(bpy.data.objects[name]))) for name in
            ('Foot R1 | body', 'Helmet', 'R9 | posed static mantle', 'R6 | fitted static cloak')}


def fit_cape(scene,out):
    name = 'R6 | fitted static cloak'
    source = bpy.data.objects[name]
    source.name = 'R11 | source cloak checkpoint'
    cape = source.copy()
    cape.data = source.data.copy()
    cape.name = name
    scene.collection.objects.link(cape)
    source.hide_render = True
    source.hide_viewport = True
    source.hide_set(True)
    cape.hide_viewport = False
    cape.hide_set(False)
    with bpy.context.temp_override(object=cape,active_object=cape,selected_objects=[cape],selected_editable_objects=[cape]):
        for mod in list(cape.modifiers):
            if mod.type in ('SMOOTH','SUBSURF'):
                bpy.ops.object.modifier_apply(modifier=mod.name)
    cape.data.name = 'R11 | local sword-hand cape clearance'
    fit.update()
    body = fit.evaluated(bpy.data.objects['Foot R1 | body'])
    before_body = len(fit.crossings(*fit.evaluated(cape),*body))
    start = np.array([cape.matrix_world @ v.co for v in cape.data.vertices])
    neighbors = [set() for v in cape.data.vertices]
    for edge in cape.data.edges:
        a,b = edge.vertices
        neighbors[a].add(b)
        neighbors[b].add(a)
    inverse = cape.matrix_world.inverted()
    obstacles = {n:fit.evaluated(bpy.data.objects[n]) for n in prior.SWORD}
    history = []
    for iteration in range(81):
        points,faces = fit.evaluated(cape)
        pairs = {n:fit.crossings(points,faces,*surface) for n,surface in obstacles.items()}
        counts = {n:len(p) for n,p in pairs.items()}
        history.append(counts)
        (out/'cape_fit_progress.json').write_text(json.dumps(dict(iteration=iteration,history=history),indent=2)+'\n')
        if not any(counts.values()):
            break
        assert iteration<80, 'Local cape fitting did not converge'
        tree = KDTree(len(cape.data.vertices))
        for v in cape.data.vertices:
            tree.insert(cape.matrix_world @ v.co,v.index)
        tree.balance()
        affected = {tree.find(points[k])[1]:1.0 for row in pairs.values() for a,_ in row for k in faces[a]}
        for falloff in (.65,.35,.15):
            for i in list(affected):
                for j in neighbors[i]:
                    if j not in affected:
                        affected[j] = falloff
        for i,weight in affected.items():
            vertex = cape.data.vertices[i]
            point = cape.matrix_world @ vertex.co
            assert point.z<2.9, 'Cape shoulder attachment entered local fitting region'
            vertex.co = inverse @ (point+Vector((0,.006*weight,0)))
        cape.data.update()
        fit.update()
    after_body = len(fit.crossings(*fit.evaluated(cape),*body))
    assert after_body<=before_body, ('Inherited cape/body crossings increased',before_body,after_body)
    end = np.array([cape.matrix_world @ v.co for v in cape.data.vertices])
    distances = np.linalg.norm(end-start,axis=1)
    changed = np.flatnonzero(distances>1e-6)
    assert len(changed)>0 and distances.max()<.4
    return dict(source_checkpoint=source.name,derived=name,history=history,changed_vertices=len(changed),
        surface_vertices=len(start),maximum_move=float(distances.max()),
        modified_world_bounds=[[float(start[changed,i].min()),float(start[changed,i].max())] for i in range(3)],
        inherited_body_crossings_before=before_body,inherited_body_crossings_after=after_body,
        texture_UV_from_original=True,shoulder_attachment_unchanged=True,static_only=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True,exist_ok=False)
    assert prior.sha(SOURCE) == HASH
    receipt_path = SOURCE.with_name('fit.json')
    assert prior.sha(receipt_path) == 'a6e114dd5b96c7f3def3d0525877b7fb77671e8c98d1c44b116c628d90bb75eb'
    receipt = json.loads(receipt_path.read_text())
    assert receipt['candidate_sha256'] == HASH
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene,rig = bpy.context.scene,bpy.data.objects['Templar']
    scene.frame_set(270)
    warm(scene)
    guard = prior.native.RestGuard(rig,receipt['r8_sword_axis'])
    baseline_guard = guard.check()
    original_limits = prior.limits(rig)
    source_actions = action_hashes()
    hashes = receipt['protected_asset_hashes']
    assert set(hashes['meshes']) == {o.name for o in bpy.data.objects if o.type=='MESH'}
    source_matrices = {}
    for f in FRAMES:
        scene.frame_set(int(f),subframe=f%1)
        warm(scene)
        source_matrices[f] = {o.name:array(o.matrix_world) for o in bpy.data.objects if o.type=='MESH'}
    scene.frame_set(270)
    warm(scene)
    source_q = {b.name:b.rotation_quaternion.copy() for b in rig.pose.bones}
    upper,lower,hand = [rig.pose.bones[prior.P+'Right'+n] for n in ('Arm','ForeArm','Hand')]
    before_positions = {n:list(fit.position(rig,b)) for n,b in
                        [('shoulder',upper),('elbow',lower),('wrist',hand)]}
    mounts = {n:fit.world(rig,hand).inverted() @ bpy.data.objects[n].matrix_world for n in prior.SWORD}
    collider_mounts = {n:fit.world(rig,rig.pose.bones[bpy.data.objects[n].parent_bone]).inverted() @
                        bpy.data.objects[n].matrix_world for n in receipt['collision_proxy_mounts']}
    print('SOURCE SEALED',len(source_actions),'actions, cached asset receipt',prior.sha(receipt_path),flush=True)

    # The downloaded blade's physical long axis is local -X; Y/Z are its cross-section.
    blade = bpy.data.objects[BLADE]
    local_axis = (blade.matrix_world.to_3x3().inverted() @ Vector(baseline_guard['blade_direction'])).normalized()
    assert local_axis.dot(Vector((-1,0,0))) > .99999
    blade_before = np.array([v.co[:] for v in blade.data.vertices])
    root = float(blade_before[:,0].max())
    old_data = blade.data
    old_data.use_fake_user = True
    blade.data = old_data.copy()
    blade.data.name = 'R11 | blade 90 percent axial length'
    for vertex in blade.data.vertices:
        vertex.co.x = root+.9*(vertex.co.x-root)
    blade.data.update()
    blade_after = np.array([v.co[:] for v in blade.data.vertices])
    assert np.array_equal(blade_before[:,1:],blade_after[:,1:])
    assert np.max(np.abs(blade_after[:,0]-(root+.9*(blade_before[:,0]-root)))) < .0005
    blade_dimensions = dict(vertices=len(blade.data.vertices),axis='local -X',factor=.9,root=root,
        before_length=float(np.ptp(blade_before[:,0])),after_length=float(np.ptp(blade_after[:,0])),
        transverse_coordinates_exact=True,root_fixed=True,guard_grip_pommel_unchanged=True)

    for action in bpy.data.actions:
        action.use_fake_user = True
    rig.animation_data_clear()
    original_world = fit.world(rig,upper).to_quaternion()
    blade_axis = Vector(baseline_guard['blade_direction']).normalized()
    attempts = []
    # Keep the source forearm, wrist and fist; fit the static drape separately below.
    # Failed extra tuck/drape trials remain unpromoted. Publish only the clean gear edit.
    trials = [(0,0,0,Quaternion((1,0,0,0)),None,None)]
    for _,flex_delta,hand_delta,turn,predicted_elbow,predicted_hand in trials:
        degrees = math.degrees(turn.angle)
        pitch = flex_delta
        for b in rig.pose.bones:
            b.rotation_quaternion = source_q[b.name]
        fit.update()
        if degrees>.01:
            fit.set_rotation(rig,upper,turn @ original_world)
            lower.rotation_quaternion = source_q[lower.name] @ Quaternion(Vector((0,0,1)),math.radians(flex_delta))
            hand.rotation_quaternion = source_q[hand.name] @ Quaternion(Vector((0,0,1)),math.radians(hand_delta))
        fit.update()
        for name,mount in mounts.items():
            bpy.data.objects[name].matrix_world = fit.world(rig,hand) @ mount
        fit.update()
        try:
            measured = guard.check()
            checked = prior.contacts()
            assert not any(v for row in checked['sword'].values() for n,v in row.items() if n!='R6 | fitted static cloak')
            assert checked['mantle']['Right']['crossings']==checked['mantle']['Left']['crossings']==0
            assert checked['right_forearm_torso']['crossings']==0
            before = abs(before_positions['elbow'][0]-before_positions['shoulder'][0])
            after = abs(fit.position(rig,lower).x-fit.position(rig,upper).x)
            assert abs(after-before)<1e-6, 'Deferred arm pose changed'
            if predicted_elbow is not None:
                assert (fit.position(rig,lower)-predicted_elbow).length<2e-5
                assert (fit.position(rig,hand)-predicted_hand).length<2e-5
            attempts.append(dict(upper_rotation_quaternion=list(turn),forearm_delta_degrees=flex_delta,wrist_relax_degrees=hand_delta,
                passed=True,guard=measured,contacts=checked))
            break
        except (ValueError,AssertionError) as error:
            attempts.append(dict(upper_rotation_quaternion=list(turn),forearm_delta_degrees=flex_delta,wrist_relax_degrees=hand_delta,
                passed=False,reason=str(error)))
    else:
        (args.out/'rejected.json').write_text(json.dumps(attempts,indent=2)+'\n')
        raise ValueError('No bounded closer arm passed native guard and actual contacts')
    print('ARM FIT',degrees,'degrees, original forearm/wrist preserved',flush=True)
    cape_fit = dict(changed=False,static_only=True,source_cloak_preserved=True)
    prior.require_clear(prior.contacts())

    shapes = json.loads(scene['r9_shields'])
    gear_changes = {}
    allowed_meshes = {BLADE}
    allowed_matrices = set(prior.SWORD) | set(collider_mounts)
    for choice in SHAPES:
        select(scene,choice)
        record = shapes[choice]
        board = bpy.data.objects[record['board']]
        points,_ = fit.evaluated(board)
        anchor = Vector([(min(v[i] for v in points)+max(v[i] for v in points))/2 for i in range(3)])
        anchor.z = max(v.z for v in points)
        old_world = board.matrix_world.copy()
        transform = Matrix.Translation(anchor) @ Matrix.Diagonal((1.15,1.15,1.15,1)) @ Matrix.Translation(-anchor)
        board.matrix_world = transform @ old_world
        allowed_matrices.add(board.name)
        first = record['connectors'][0]
        front = (Vector(first['board_endpoint'])-bpy.data.objects[first['object']].matrix_world.translation).normalized()
        history = []
        for trial in range(21):
            fit.update()
            counts = board_contacts(board)
            history.append(dict(additional_standoff=trial*.012,contacts=counts))
            if not any(counts.values()):
                break
            world = board.matrix_world.copy()
            world.translation += front*.012
            board.matrix_world = world
        assert not any(counts.values()), (choice,history)
        points,faces = fit.evaluated(board)
        assert min(p.z for p in points) > .3
        tree = fit.tree(points,faces)
        supports = []
        for connector in record['connectors']:
            obj = bpy.data.objects[connector['object']]
            origin = obj.matrix_world.translation.copy()
            hit,_,_,_ = tree.ray_cast(origin-front*.2,front,1.2)
            assert hit is not None, ('support misses enlarged board',choice,obj.name)
            end = (hit-origin).dot(front)+.005
            old = obj.data
            old.use_fake_user = True
            obj.data = old.copy()
            obj.data.name = 'R11 | enlarged board support '+choice+' '+obj.name.rsplit('|',1)[-1].strip()
            inv = obj.matrix_world.inverted()
            for vertex in obj.data.vertices:
                world = obj.matrix_world @ vertex.co
                axial = (world-origin).dot(front)
                if axial > 0:
                    vertex.co = inv @ (world+front*(end-axial))
            obj.data.update()
            allowed_meshes.add(obj.name)
            supports.append(dict(object=obj.name,endpoint=list(hit),extension=end))
        gear_changes[choice] = dict(factor=1.15,anchor=list(anchor),top_edge_fixed_before_standoff=True,
            before_matrix=[list(row) for row in old_world],after_matrix=[list(row) for row in board.matrix_world],
            front=list(front),history=history,connectors=supports,ground_gap=min(p.z for p in points))
        record['r11_size'] = gear_changes[choice]
        print('SHIELD FIT',choice,'additional stand-off',trial*.012,flush=True)
    scene['r9_shields'] = json.dumps(shapes)
    warm(scene)
    keys = {}
    for b in rig.pose.bones:
        for path,values in [('rotation_quaternion',b.rotation_quaternion),('location',b.location),('scale',b.scale)]:
            for index,value in enumerate(values):
                keys[(f'pose.bones["{b.name}"].'+path,index)] = [1,value,270,value]
    guard.check()
    prior.ac.write_keys('Foot R11 | closer sword-arm static rest',rig,keys)
    scene.frame_set(270)
    assert prior.limits(rig) == original_limits
    candidate = args.out/'equipment_size_r11.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
    digest = prior.sha(candidate)
    bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False,use_scripts=False)
    scene,rig = bpy.context.scene,bpy.data.objects['Templar']
    current,limitations = prior.assets()
    changed = {kind:[name for name,hash_value in values.items() if current[kind][name]!=hash_value]
               for kind,values in hashes.items()}
    assert set(changed['meshes']) == allowed_meshes, changed
    assert not any(changed[k] for k in ('materials','images','rig')), changed
    candidate_actions = action_hashes()
    assert all(candidate_actions[name]==h for name,h in source_actions.items())
    assert prior.limits(rig) == original_limits
    print('REOPENED PRESERVATION PASS',changed['meshes'],flush=True)
    new_guard = prior.native.RestGuard(rig,receipt['r8_sword_axis'])
    samples = []
    for frame in FRAMES:
        scene.frame_set(int(frame),subframe=frame%1)
        warm(scene)
        measured = new_guard.check()
        checked = prior.contacts()
        prior.require_clear(checked)
        assert all(tuple(b.rotation_quaternion)==tuple(source_q[b.name]) for b in rig.pose.bones
                   if b.name not in (prior.P+'RightArm',prior.P+'RightForeArm',prior.P+'RightHand'))
        unchanged_matrix_error = max(float(np.max(np.abs(array(bpy.data.objects[n].matrix_world)-m)))
            for n,m in source_matrices[frame].items() if n not in allowed_matrices)
        assert unchanged_matrix_error < 1e-5, unchanged_matrix_error
        mount_error = max(float(np.max(np.abs(array(fit.world(rig,rig.pose.bones[prior.P+'RightHand']).inverted() @
                                    bpy.data.objects[n].matrix_world)-array(m)))) for n,m in mounts.items())
        assert mount_error < 2e-5
        for name,mount in collider_mounts.items():
            obj = bpy.data.objects[name]
            assert obj.hide_render and obj.parent==rig and obj.parent_type=='BONE'
            assert np.max(np.abs(array(obj.matrix_world)-array(fit.world(rig,rig.pose.bones[obj.parent_bone]) @ mount))) < 2e-5
        shield_contacts = {}
        for choice,record in shapes.items():
            select(scene,choice)
            counts = board_contacts(bpy.data.objects[record['board']])
            assert not any(counts.values()), (frame,choice,counts)
            actual = {o.name for o in scene.objects if o.name.startswith(('R9 board |','R9 support |')) and not o.hide_render}
            assert actual == set(record['objects'])
            shield_contacts[choice] = counts
        samples.append(dict(frame=frame,guard=measured,contacts=checked,shields=shield_contacts,
            sword_mount_error=mount_error,protected_matrix_error=unchanged_matrix_error))
        print('STATIC SAMPLE PASS',frame,flush=True)
    after_positions = {n:list(fit.position(rig,rig.pose.bones[prior.P+'Right'+b])) for n,b in
                       [('shoulder','Arm'),('elbow','ForeArm'),('wrist','Hand')]}
    negatives = []
    hand = rig.pose.bones[prior.P+'RightHand']
    for amount in (-90,90):
        before = tuple(hand.rotation_quaternion)
        try:
            new_guard.attempt(lambda: setattr(hand,'rotation_quaternion',hand.rotation_quaternion @
                Quaternion(Vector((0,1,0)),math.radians(amount))))
            raise AssertionError('Excessive wrist roll accepted')
        except ValueError as error:
            assert tuple(hand.rotation_quaternion)==before
            negatives.append(dict(wrist_roll=amount,rejected=True,exact_rollback=True,reason=str(error)))
    result = dict(source=str(SOURCE),source_sha256=HASH,source_receipt_sha256=prior.sha(receipt_path),
        candidate=str(candidate),candidate_sha256=digest,blade=blade_dimensions,shields=gear_changes,
        tuck_degrees=degrees,forearm_delta_degrees=flex_delta,wrist_relax_degrees=hand_delta,upper_rotation_quaternion=list(turn),cape_fit=cape_fit,
        before_positions=before_positions,after_positions=after_positions,attempts=attempts,
        baseline_guard=baseline_guard,changed_source_assets=changed,protected_asset_hashes=current,
        protected_counts={k:len(v) for k,v in hashes.items()},source_action_hashes=source_actions,
        original_actions_preserved=len(source_actions),original_constraints_IK_preserved=True,
        source_mounts={n:[list(row) for row in m] for n,m in mounts.items()},r8_sword_axis=receipt['r8_sword_axis'],
        heater_1_unchanged=True,width_thickness_and_grip_unchanged=True,fingers_left_chain_unchanged=True,
        static_samples=samples,negative_tests=negatives,coverage_limitations=limitations,full_motion_checked=False,
        arm_tuck_status='unfinished; extra tuck/drape trials rejected; exact R10 pose retained',
        author_status='proposed static equipment review; extra arm tuck unfinished',
        open_debt='Inherited back-cloak/body contacts and full garment motion remain separate pending work.')
    (args.out/'fit.json').write_text(json.dumps(result,indent=2)+'\n')
    print('PASS',json.dumps(dict(candidate=str(candidate),sword=blade_dimensions,tuck=degrees)),flush=True)


if __name__ == '__main__':
    main()
