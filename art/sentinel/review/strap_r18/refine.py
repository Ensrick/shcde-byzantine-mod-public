"""Smooth a bounded leather strap; dress borrowed gear only in memory."""
import importlib.util, json, math, sys
from pathlib import Path
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ART = HERE.parents[2]
OUT = HERE / 'out'
OUT.mkdir(exist_ok=True)
spec = importlib.util.spec_from_file_location('sentinel_r17', HERE.parent / 'quiver_r17/refine.py')
r17 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r17)
shot = r17.shot
SOURCE = HERE.parent / 'quiver_r17/Sentinel_Oval_Quiver_R17.blend'
CANDIDATE = HERE / 'Sentinel_Smooth_Strap_R18.blend'
P = json.loads((HERE / 'contract.json').read_text())['proposed_controls']
STRAP = 'Hip_Quiver_Strap'
r17.HERE = HERE  # Dependent reports must not overwrite the immutable R17 package.
r17.OUT = OUT


def smooth(values, iterations, strength=.5):
    values = [v.copy() for v in values]
    for _ in range(iterations):
        values = [v if i in (0, len(values)-1) else v.lerp((values[i-1]+values[i+1])*.5, strength)
                  for i, v in enumerate(values)]
    return values


def profile_material():
    mat = r17.leather('Sentinel_Dark_Strap_R18', P['srgb'])
    mat.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value = P['roughness']
    return mat


def recipe_object(rig, recipe):
    old = bpy.data.objects.get(STRAP)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    mesh = bpy.data.meshes.new('Sentinel_Smooth_Strap_R18_Mesh')
    mesh.from_pydata(recipe['vertices'], [], recipe['faces'])
    mesh.update()
    mesh.materials.append(profile_material())
    for face in mesh.polygons:
        face.use_smooth = face.index < len(recipe['faces'])-2
    uv = mesh.uv_layers.new(name='Strap_UV_R18')
    for face, coords in zip(mesh.polygons, recipe['uv']):
        for li, point in zip(face.loop_indices, coords):
            uv.data[li].uv = point
    obj = bpy.data.objects.new(STRAP, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = rig
    obj.parent_type = recipe['parent_type']
    obj.matrix_parent_inverse = Matrix(recipe['matrix_parent_inverse'])
    obj.matrix_basis = Matrix(recipe['matrix_basis'])
    for name, values in recipe['weights'].items():
        group = obj.vertex_groups.new(name=name)
        for ids, weight in values:
            group.add(ids, weight, 'REPLACE')
    mod = obj.modifiers.new('Armature', 'ARMATURE')
    mod.object = rig
    obj['sentinel_r18_controls'] = json.dumps(P, sort_keys=True)
    obj['sentinel_r18_fitting'] = 'smoothed rest centerline / smooth torso weights; no native cloth simulation'
    return obj


def setup(after):
    r17.CANDIDATE = CANDIDATE if after else SOURCE
    drop_saved_strap = None
    if after:
        recipe = json.loads((HERE / 'strap.json').read_text())
        # The helmet's procedural drape includes the strap in its collision set.
        # Dress against the unchanged R17 strap first, then replace only the strap.
        @bpy.app.handlers.persistent
        def drop_saved_strap(_):
            obj = bpy.data.objects.get(STRAP)
            if obj and obj.get('sentinel_r18_controls'):
                bpy.data.objects.remove(obj, do_unlink=True)
        bpy.app.handlers.load_post.append(drop_saved_strap)
    try:
        sen = r17.setup(True)
    finally:
        if drop_saved_strap in bpy.app.handlers.load_post:
            bpy.app.handlers.load_post.remove(drop_saved_strap)
    if after:
        old = bpy.data.objects[STRAP]
        sen.body = [o for o in sen.body if o != old]
        torso = [o for o in sen.torso if o != old]
        new = recipe_object(sen.rig, recipe)
        sen.body.append(new)
        sen.torso = torso+[new]
    return sen


def poses(sen):
    cache = HERE / 'r17_pose_overrides.json'
    if not cache.exists():
        return r17.frames_for(sen, True)
    data = json.loads(cache.read_text())
    assert data['source_sha256'] == shot.sha(SOURCE)
    assert data['r17_adapter_sha256'] == shot.sha(HERE.parent / 'quiver_r17/refine.py')
    frames = shot.load_frames(sen)
    for f in frames:
        old = data['frames'].get(f'{f["block"]}_{f["phase"]}')
        if old:
            f['pose'].m = {n:Matrix(m) for n,m in old['world_m'].items()}
            f['bow'] = Matrix(old['bow'])
            f['arrow'] = Matrix(old['arrow']) if old['arrow'] else None
            f['nock'] = Vector(old['nock'])
            f['rep'] = old['rep']
    return frames


def outline():
    hw, ht, b = P['width_m']/2, P['thickness_m']/2, P['bevel_m']
    return [(-hw,-ht+b),(-hw+b,-ht),(hw-b,-ht),(hw,-ht+b),
            (hw,ht-b),(hw-b,ht),(-hw+b,ht),(-hw,ht-b)]


def draft():
    sen = setup(False)
    obj = bpy.data.objects[STRAP]
    assert len(obj.data.vertices) > 0 and len(obj.data.vertices) % 4 == 0
    assert len(obj.data.polygons) == len(obj.data.vertices)-2
    proof = {'object': STRAP, 'vertices': len(obj.data.vertices), 'faces': len(obj.data.polygons),
             'parent': obj.parent.name, 'parent_type': obj.parent_type,
             'materials': [m.name for m in obj.data.materials], 'modifiers': [m.type for m in obj.modifiers]}
    (HERE / 'selection.json').write_text(json.dumps(proof, indent=2)+'\n')
    source_state = shot.snapshot()
    (HERE / 'dressed_baseline_state.json').write_text(json.dumps(source_state, indent=2)+'\n')
    action = sen.rig.animation_data.action
    bases = {p.name: p.matrix_basis.copy() for p in sen.rig.pose.bones}
    sen.rig.animation_data.action = None
    for pb in sen.rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    sen.tt.rotation_euler.z = 0
    bpy.context.view_layer.update()
    groups = {g.index: g.name for g in obj.vertex_groups}
    centers, normals, weights = [], [], []
    for start in range(0, len(obj.data.vertices), 4):
        ring = [obj.data.vertices[start+j] for j in range(4)]
        centers.append(sum((v.co for v in ring), Vector())/4)
        normals.append(((ring[2].co+ring[3].co)-(ring[0].co+ring[1].co)).normalized())
        wg = {}
        for v in ring:
            for g in v.groups:
                wg[groups[g.group]] = wg.get(groups[g.group], 0)+g.weight/4
        weights.append(wg)
    original_centers = [v.copy() for v in centers]
    centers = smooth(centers, P['center_smooth_iterations'])
    normals = [v.normalized() for v in smooth(normals, P['normal_smooth_iterations'])]
    # Rest-pose outward support envelope from the actual selected coat/body surfaces.
    coords, triangles = [], []
    import hip_quiver
    inv = obj.matrix_world.inverted()
    surfaces = []
    for name in hip_quiver.STRAP_ON:
        surface = bpy.data.objects.get(name)
        if surface is None:
            continue
        surfaces.append(name)
        co, tr = shot.bs.hc.ac.world_mesh(surface)
        assert len(co) and len(tr)
        offset = len(coords)
        coords.extend(inv @ Vector(v) for v in co)
        triangles.extend(tuple(offset+i for i in t) for t in tr)
    tree = BVHTree.FromPolygons(coords, triangles, all_triangles=True)
    assert len(surfaces) >= 2
    heights = []
    for i, (c, n) in enumerate(zip(centers, normals)):
        if i < 5 or i >= len(centers)-5:
            heights.append(0.)
            continue
        hit = tree.ray_cast(c+n*.15, -n, .25)
        need = max(0., (hit[0]-c).dot(n)+P['thickness_m']/2+P['surface_clearance_m']) if hit[0] else 0.
        heights.append(need)
    # Broaden support over neighbors, then smooth without cutting below the envelope.
    envelope = [max(heights[max(0,i-3):min(len(heights),i+4)]) for i in range(len(heights))]
    lift = smooth([Vector((v,0,0)) for v in envelope], 10)
    for i in range(1, len(centers)-1):
        taper = min(1., i/5, (len(centers)-1-i)/5)
        centers[i] += normals[i] * max(heights[i], lift[i].x) * taper
    # Continuous torso weights avoid independent edge twisting and abrupt ring hinges.
    names = sorted({n for w in weights for n in w})
    for name in names:
        field = smooth([Vector((w.get(name,0),0,0)) for w in weights], 16)
        for i, value in enumerate(field):
            weights[i][name] = max(0., value.x)
    for i in range(len(weights)):
        total = sum(weights[i].values())
        weights[i] = {n:v/total for n,v in weights[i].items() if v/total > 1e-6}
    vertices, faces, uvs = [], [], []
    for i, (c,n) in enumerate(zip(centers,normals)):
        tangent = (centers[min(i+1,len(centers)-1)]-centers[max(i-1,0)]).normalized()
        n = (n-tangent*n.dot(tangent)).normalized()
        width_axis = tangent.cross(n).normalized()
        vertices.extend(tuple(c+width_axis*w+n*d) for w,d in outline())
    for i in range(len(centers)-1):
        for j in range(8):
            k = (j+1)%8
            faces.append((i*8+j,i*8+k,(i+1)*8+k,(i+1)*8+j))
            uvs.append([(j/8,i/(len(centers)-1)),((j+1)/8,i/(len(centers)-1)),
                        ((j+1)/8,(i+1)/(len(centers)-1)),(j/8,(i+1)/(len(centers)-1))])
    faces += [list(reversed(range(8))), list(range((len(centers)-1)*8,len(centers)*8))]
    uvs += [[((x/P['width_m'])+.5,(y/P['thickness_m'])+.5) for x,y in reversed(outline())],
            [((x/P['width_m'])+.5,(y/P['thickness_m'])+.5) for x,y in outline()]]
    recipe = {'vertices': vertices, 'faces': faces, 'uv': uvs, 'ring_count': len(centers),
              'ring_vertices': 8, 'controls': P, 'centerline': [tuple(c) for c in centers],
              'source_centerline': [tuple(c) for c in original_centers],
              'weights': {n:[[list(range(i*8,(i+1)*8)),w[n]] for i,w in enumerate(weights) if n in w] for n in names},
              'parent_type': obj.parent_type, 'matrix_parent_inverse': shot.plain(obj.matrix_parent_inverse),
              'matrix_basis': shot.plain(obj.matrix_basis),
              'actual_support_surfaces': surfaces,
              'end_anchor_error_m': [(centers[i]-original_centers[i]).length for i in (0,-1)]}
    assert max(recipe['end_anchor_error_m']) == 0
    (HERE / 'strap.json').write_text(json.dumps(recipe, indent=2)+'\n')
    sen.rig.animation_data.action = action
    for name, basis in bases.items():
        sen.rig.pose.bones[name].matrix_basis = basis
    frames = poses(sen)
    cache = {'source_sha256':shot.sha(SOURCE), 'r17_adapter_sha256':shot.sha(HERE.parent/'quiver_r17/refine.py'),
             'frames':{f'{f["block"]}_{f["phase"]}':{
                 'world_m':shot.plain(f['pose'].m), 'bow':shot.plain(f['bow']),
                 'arrow':shot.plain(f['arrow']), 'nock':shot.plain(f['nock']), 'rep':f['rep']}
                 for f in frames if (f['block'],f['phase']) in {('draw',1),('draw',2),('release',8)}}}
    (HERE / 'r17_pose_overrides.json').write_text(json.dumps(cache, indent=2)+'\n')
    (HERE / 'baseline_pose_props.json').write_text(json.dumps([{
        'block':f['block'], 'phase':f['phase'], 'digest':shot.current.h.render.digest({
            'basis':shot.plain(f['pose'].basis()), 'bow':shot.plain(f['bow']),
            'arrow':shot.plain(f['arrow']), 'nock':shot.plain(f['nock'])})} for f in frames], indent=2)+'\n')
    print('## Strap recipe', len(vertices), 'vertices; anchors fixed', flush=True)


def build():
    assert shot.sha(SOURCE) == json.loads((HERE / 'contract.json').read_text())['baseline_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    state = shot.snapshot()
    (HERE / 'clean_baseline_state.json').write_text(json.dumps(state, indent=2)+'\n')
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    obj = recipe_object(rig, json.loads((HERE / 'strap.json').read_text()))
    bpy.context.scene['sentinel_strap_r18_controls'] = json.dumps(P, sort_keys=True)
    after = shot.snapshot()
    assert after['actions'] == state['actions'] and after['rest_bones'] == state['rest_bones']
    assert all(after['meshes'][n] == digest for n,digest in state['meshes'].items())
    assert set(after['meshes'])-set(state['meshes']) == {STRAP}
    (HERE / 'candidate_state.json').write_text(json.dumps(after, indent=2)+'\n')
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE))
    (HERE / 'candidate.json').write_text(json.dumps({'source_sha256':shot.sha(SOURCE),
        'candidate_sha256':shot.sha(CANDIDATE), 'controls':P, 'added_clean_meshes':[STRAP],
        'saved_actions_changed':[]}, indent=2)+'\n')
    print('## Saved clean strap and case, no borrowed geometry', flush=True)


def render_close(sen, frame, tag, angle=0, rotation=None):
    sen.show(frame)
    sen.tt.rotation_euler.z = math.radians(angle if rotation is None else rotation)
    bpy.context.view_layer.update()
    target = sen.H @ Vector((0,-.02,1.28))
    camera = bpy.data.objects['Sentinel_Body_Review_Camera']
    camera.location = target+Vector((0,-4,1.2))
    camera.rotation_euler = (target-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale = .8
    scene = bpy.context.scene
    scene.camera = camera
    scene.render.resolution_x = 480
    scene.render.resolution_y = 480
    scene.render.filepath = str(OUT / f'{tag}_strap_close_{angle}.png')
    bpy.ops.render.render(write_still=True)


def stills(after):
    sen = setup(after)
    frames = poses(sen)
    tag = 'after' if after else 'before'
    shot.OUT = OUT
    front = sen.H.to_3x3() @ sen.chest_front(frames[0]['pose'])
    front.z = 0
    front.normalize()
    zero = math.degrees(-math.pi/2-math.atan2(front.y,front.x))
    (HERE / f'{tag}_view_calibration.json').write_text(json.dumps({
        'posed_chest_front':list(front), 'turntable_front_deg':zero,
        'views_deg':[zero+a for a in (0,45,90,180)]},indent=2)+'\n')
    for angle in (0,45,90,180):
        render_close(sen, frames[0], tag, angle, zero+angle)
        shot.render(sen, frames[0], f'{tag}_view_{angle}', zero+angle)
    shot.render(sen, frames[0], f'{tag}_game', 45, native=True)
    if not after:
        proof = shot.current.h.render.diagnostic([STRAP])
        assert proof[STRAP]['vertices'] > 0
        (HERE / 'selection_nonempty.json').write_text(json.dumps(proof, indent=2)+'\n')
        shot.render(sen, frames[0], 'selection', 0)


def clips():
    sen = setup(True)
    shot.OUT = OUT
    for frame in poses(sen):
        shot.render(sen, frame, 'close', 45)
        shot.render(sen, frame, 'game', 45, native=True)


def audit():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    baseline = shot.snapshot()
    assert baseline == json.loads((HERE / 'clean_baseline_state.json').read_text())
    bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE))
    state = shot.snapshot()
    assert state == json.loads((HERE / 'candidate_state.json').read_text())
    assert state['actions'] == baseline['actions'] and state['rest_bones'] == baseline['rest_bones']
    assert all(state['meshes'][n] == digest for n,digest in baseline['meshes'].items())
    obj = bpy.data.objects[STRAP]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    assert all(len(e.link_faces) == 2 for e in bm.edges)
    counts = {'vertices':len(bm.verts), 'faces':len(bm.faces), 'boundary_edges':0}
    bm.free()
    sen = setup(True)
    frames = poses(sen)
    old_states = json.loads((HERE / 'baseline_pose_props.json').read_text())
    for f, old in zip(frames, old_states):
        digest = shot.current.h.render.digest({'basis':shot.plain(f['pose'].basis()),
            'bow':shot.plain(f['bow']), 'arrow':shot.plain(f['arrow']), 'nock':shot.plain(f['nock'])})
        assert digest == old['digest']
    dressed = shot.snapshot()
    old_dressed = json.loads((HERE / 'dressed_baseline_state.json').read_text())
    changed = [n for n,d in old_dressed['meshes'].items() if n != STRAP and dressed['meshes'].get(n) != d]
    print('## Non-strap dressed differences', changed, flush=True)
    (HERE / 'dressed_candidate_state.json').write_text(json.dumps(dressed,indent=2)+'\n')
    assert not changed
    report = {'clean_source_preserved':True, 'dressed_non_strap_preserved':True,
              'pose_and_prop_transforms_identical':True, 'strap_mesh':counts,
              'candidate_sha256':shot.sha(CANDIDATE), 'phases':[], 'half_phases':[],
              'author_review':'pending', 'other_actions':'Standing/walk/run/up/down not checked',
              'known_issue':'Inherited R16 bowstring/armor contacts remain; strap contact metrics are raw sampled triangle pairs'}
    recipe = json.loads((HERE / 'strap.json').read_text())
    report['end_anchor_errors_m'] = recipe['end_anchor_error_m']
    for i,f in enumerate(frames):
        report['phases'].append(contact_row(sen, f))
        if i < len(frames)-1:
            other = frames[i+1]
            basis = {n:shot.bs.blend(m,other['pose'].basis()[n],.5) for n,m in f['pose'].basis().items()}
            half = {**f,'pose':shot.bs.br.Pose(sen.rig).fk(basis), 'bow':shot.bs.blend(f['bow'],other['bow'],.5),
                    'nock':f['nock'].lerp(other['nock'],.5)}
            report['half_phases'].append(contact_row(sen, half))
    report['inputs_sha256'] = {**shot.inputs(),
        SOURCE.relative_to(ART.parent).as_posix():shot.sha(SOURCE),
        CANDIDATE.relative_to(ART.parent).as_posix():shot.sha(CANDIDATE),
        (HERE/'strap.json').relative_to(ART.parent).as_posix():shot.sha(HERE/'strap.json'),
        (HERE/'contract.json').relative_to(ART.parent).as_posix():shot.sha(HERE/'contract.json'),
        (HERE/'r17_pose_overrides.json').relative_to(ART.parent).as_posix():shot.sha(HERE/'r17_pose_overrides.json'),
        (HERE.parent/'shot_r16/frames.json').relative_to(ART.parent).as_posix():shot.sha(HERE.parent/'shot_r16/frames.json')}
    (HERE / 'audit.json').write_text(json.dumps(report, indent=2)+'\n')
    print('## Reopen and pose preservation; 33 sampled strap states', flush=True)


def contact_row(sen, f):
    sen.show(f)
    obj = bpy.data.objects[STRAP]
    co,tr = shot.bs.hc.ac.world_mesh(obj)
    assert len(co) and len(tr)
    tree = BVHTree.FromPolygons(co,tr,all_triangles=True)
    contacts = {}
    for other in sen.body+sen.review_shield+[sen.quiver]:
        if other == obj:
            continue
        other_co,other_tr = shot.bs.hc.ac.world_mesh(other)
        assert len(other_co) and len(other_tr)
        pairs = len(tree.overlap(BVHTree.FromPolygons(other_co,other_tr,all_triangles=True)))
        if pairs:
            contacts[other.name] = pairs
    overlap = tree.overlap(tree)
    nonlocal_pairs = [(i,j) for i,j in overlap if i<j and not set(tr[i]).intersection(tr[j])
                      and abs(min(tr[i])//8-min(tr[j])//8)>2]
    # Adjacent seam triangles are excluded; this is a local folding diagnostic.
    return {'block':f['block'], 'phase':f['phase'], 'strap_contacts':contacts,
            'nonadjacent_strap_self_pairs':len(nonlocal_pairs), 'evaluated_vertices':len(co)}


if __name__ == '__main__':
    mode = sys.argv[sys.argv.index('--')+1]
    {'draft':draft,'build':build,'before':lambda:stills(False),
     'after':lambda:stills(True),'clips':clips,'audit':audit}[mode]()
