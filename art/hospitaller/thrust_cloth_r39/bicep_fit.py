"""Clear the whole left bicep from the baked thrust mantle."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bake import END, START, dump, fit, frame, sha
from shoulder_fit import assess, emblem_faces

SOURCE = '928a96a54ec61da467ece4818477d12d9b326290a62755e8fcb7364b1c485384'
BOARD = 'R9 board | templar_heater'


def left_sleeve(body, faces):
    names = {f'mixamorig:Left{name}' for name in ('Arm','Shoulder','ForeArm')}
    groups = {g.index for g in body.vertex_groups if g.name in names}
    assert len(groups) == len(names)
    weights = [sum(g.weight for g in v.groups if g.group in groups) for v in body.data.vertices]
    sleeve = [face for face in faces if max(weights[i] for i in face) > .28]
    assert 200 < len(sleeve) < len(faces)
    return sleeve


def protect(mantle, scene):
    rig = bpy.data.objects['Templar']
    mounts = sorted((o for o in scene.objects if o.type=='MESH' and not o.hide_render),key=lambda o:o.name)
    assert len(mounts)==19
    digest = hashlib.sha256()
    for layer in mantle.data.uv_layers:
        digest.update(layer.name.encode())
        digest.update(np.asarray([tuple(v.uv) for v in layer.data]).tobytes())
    digest.update(mantle.data.materials[0].name.encode())
    digest.update(repr([tuple(p.vertices) for p in mantle.data.polygons]).encode())
    motion = []
    cape = bpy.data.objects['R39 | cloak']
    for t in np.arange(START,END+.01,.5):
        frame(float(t))
        motion.append(np.asarray([np.asarray(rig.matrix_world @ b.matrix) for b in rig.pose.bones] +
                     [np.asarray(o.matrix_world) for o in mounts]))
        digest.update(np.asarray(fit.evaluated(cape)[0],dtype=np.float32).tobytes())
    return digest.hexdigest(), np.asarray(motion)


def collision_rows(mantle, body, sleeve, glyph, times):
    result = []
    for t in times:
        frame(float(t))
        skin, _ = fit.evaluated(body)
        result.append(assess(mantle,sleeve,skin,glyph,check_context=True))
    return result


def smooth(values, allowed, neighbors, passes):
    floor = values.copy()
    for _ in range(passes):
        updated = values.copy()
        for i in allowed:
            updated[i] = max(floor[i], .45*values[i]+.55*values[neighbors[i]].mean())
        values = updated
    return values


def offset_sample(sample, matrix, skin, sleeve, faces, allowed, neighbors, direction):
    points = [matrix @ Vector(p) for p in sample]
    collisions = fit.crossings(points, faces, skin, sleeve)
    tree = BVHTree.FromPolygons(skin,sleeve,all_triangles=True)
    shifts = np.zeros(len(points))
    for iteration in range(65):
        if not collisions:
            break
        affected = {i for face,_ in collisions for i in faces[face]} & allowed
        if not affected:
            break
        for i in affected:
            point = points[i]
            hit, _, _, _ = tree.ray_cast(point+direction*1.6,-direction,1.65)
            lift = (hit-point).dot(direction)+.024 if hit is not None else 0
            shifts[i] = min(.75,max(lift,shifts[i]+.014))
        if iteration%4 == 0:
            shifts = smooth(shifts,allowed,neighbors,8)
        corrected = [p+direction*float(v) for p,v in zip(points,shifts)]
        collisions = fit.crossings(corrected,faces,skin,sleeve)
    return shifts,len(collisions)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--direction',nargs=3,type=float,default=(.19,.43,.88))
    p.add_argument('--verify',type=Path)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(a.source)==SOURCE
    a.out.mkdir(parents=True,exist_ok=False)
    bank = a.source.with_name('native_cloth.npz')
    recipe = json.loads(a.source.with_name('bake.json').read_text())
    assert sha(bank)==recipe['raw_samples_sha256']
    with np.load(bank) as data:
        raw = {role:data[role] for role in ('cloak','mantle')}
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    mantle = bpy.data.objects['R39 | mantle']
    body = bpy.data.objects['Foot R1 | body']
    frame(START)
    skin, skin_faces = fit.evaluated(body)
    sleeve = left_sleeve(body,skin_faces)
    faces = [tuple(p.vertices) for p in mantle.data.polygons]
    assert all(len(face)==3 for face in faces)
    glyph = emblem_faces(mantle)
    times = np.arange(START,END+.01,.5)
    before = collision_rows(mantle,body,sleeve,glyph,times)
    assert before[0]['left_arm'] > 0
    dump(a.out/'baseline.json',dict(source_sha256=SOURCE,sleeve_faces=len(sleeve),times=times.tolist(),rows=before))
    if a.verify:
        source_guard = protect(mantle,scene)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        saved_recipe = json.loads(a.verify.with_name('bake.json').read_text())
        assert sha(a.verify)==saved_recipe['candidate_sha256']
        bpy.ops.wm.open_mainfile(filepath=str(a.verify),load_ui=False,use_scripts=False)
        mantle,body = (bpy.data.objects[n] for n in ('R39 | mantle','Foot R1 | body'))
        candidate_guard = protect(mantle,bpy.context.scene)
        assert source_guard[0]==candidate_guard[0] and np.array_equal(source_guard[1],candidate_guard[1])
        hard_group = mantle.vertex_groups['Hard-sewn edge'].index
        pins = [v.index for v in mantle.data.vertices
                if any(g.group == hard_group and g.weight > .99 for g in v.groups)]
        keys = list(mantle.data.shape_keys.key_blocks)[-len(raw['mantle']):]
        saved_samples = np.empty_like(raw['mantle'])
        for key, sample in zip(keys, saved_samples, strict=True):
            key.data.foreach_get('co', sample.ravel())
        assert len(pins) == 123 and np.array_equal(saved_samples[:, pins], raw['mantle'][:, pins])
        assert np.array_equal(saved_samples[0], saved_samples[-1])
        results=collision_rows(mantle,body,sleeve,glyph,times)
        assert all(row['left_arm'] == row['emblem_arm'] == row[BOARD] == 0 for row in results)
        dump(a.out/'verify.json',dict(candidate_sha256=saved_recipe['candidate_sha256'],
             protected_exact=True, hard_pins=len(pins), matched_cloth_samples=True,
             times=times.tolist(), results=results))
        print('REOPENED',max(r['left_arm'] for r in results),max(r[BOARD] for r in results),flush=True)
        return
    hard_group = mantle.vertex_groups['Hard-sewn edge'].index
    hard = {v.index for v in mantle.data.vertices if any(g.group==hard_group and g.weight>.99 for g in v.groups)}
    assert len(hard)==123
    neighbors = [set() for _ in mantle.data.vertices]
    for edge in mantle.data.edges:
        i,j=edge.vertices
        neighbors[i].add(j)
        neighbors[j].add(i)
    neighbor_ids = [list(ids) for ids in neighbors]
    allowed = set()
    for t in times[::2]:
        frame(float(t))
        skin,_=fit.evaluated(body)
        cloth,_=fit.evaluated(mantle)
        assert len(cloth)==len(neighbors)
        allowed.update(i for face,_ in fit.crossings(cloth,faces,skin,sleeve) for i in faces[face])
    for _ in range(5):
        allowed |= {i for j in allowed for i in neighbors[j]}
    allowed -= hard
    frame(START)
    local = mantle.matrix_world.inverted().to_3x3() @ Vector(a.direction).normalized()
    corrections=[]
    remaining=[]
    for i,t in enumerate(times):
        frame(float(t))
        sample = raw['mantle'][i//2] if i%2==0 else (raw['mantle'][i//2]+raw['mantle'][i//2+1])*.5
        skin,_=fit.evaluated(body)
        matrix=mantle.matrix_world
        shifts, residual = offset_sample(sample,matrix,skin,sleeve,faces,allowed,neighbor_ids,
            (matrix.to_3x3() @ local).normalized())
        corrections.append(shifts)
        remaining.append(residual)
        if i%24==0:
            print('BICEP',t,before[i]['left_arm'],residual,round(float(shifts.max()),4),flush=True)
    corrections=np.asarray(corrections)
    samples=raw['mantle'].copy()
    for i in range(len(samples)):
        around = [(2*i+j)%(len(times)-1) for j in range(-2,3)]
        offset=np.max(corrections[around]*np.array([.82,.97,1.,.97,.82])[:,None],axis=0)
        samples[i] += offset[:,None]*np.asarray(local)
    samples[-1]=samples[0]
    assert np.array_equal(samples[:,sorted(hard)],raw['mantle'][:,sorted(hard)])
    keys=list(mantle.data.shape_keys.key_blocks)[-len(samples):]
    for key,sample in zip(keys,samples,strict=True):
        key.data.foreach_set('co',sample.ravel())
    mantle.data.update()
    results=collision_rows(mantle,body,sleeve,glyph,times)
    metrics=dict(sleeve_faces=len(sleeve),affected_points=len(allowed),direction=a.direction,
        maximum_displacement=float(np.linalg.norm(samples-raw['mantle'],axis=-1).max()),
        baseline_peaks={k:max(r[k] for r in before) for k in before[0]},
        candidate_peaks={k:max(r[k] for r in results) for k in results[0]},
        baseline_totals={k:sum(r[k] for r in before) for k in before[0]},
        candidate_totals={k:sum(r[k] for r in results) for k in results[0]})
    dump(a.out/'fit.json',dict(source_sha256=SOURCE,times=times.tolist(),metrics=metrics,
         before=before,after=results,solver_residuals=remaining))
    print('RESULT',json.dumps(metrics),flush=True)
    frame(START)
    bpy.context.preferences.filepaths.save_version=0
    target=a.out/'inspection_frozen.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    np.savez_compressed(a.out/'native_cloth.npz',mantle=samples,cloak=raw['cloak'])
    recipe.update(candidate_sha256=sha(target),raw_samples_sha256=sha(a.out/'native_cloth.npz'),
                  bicep_fit=dict(source_sha256=SOURCE,**metrics))
    dump(a.out/'bake.json',recipe)


if __name__=='__main__':
    main()
