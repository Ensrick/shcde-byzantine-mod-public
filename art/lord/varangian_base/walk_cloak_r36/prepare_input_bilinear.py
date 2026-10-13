"""Refine the actual fitted rest sheet, never the recorded simulated output.

Upper rows and all columns are subdivided linearly. Eight existing anchor
positions remain exact. Lower vertical density is unchanged. No actor save.
"""
import bpy
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

OWN = Path(__file__).resolve().parent
SOURCE_SHA = '5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
BASE = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36/input_dense18_v1')
BASE_SHA = '988fcded208ac9a3a560c647b5018c5653747b35858d93a21f2ef624067e0e5b'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    assert sha(bpy.data.filepath) == SOURCE_SHA
    assert sha(BASE / 'input.npz') == BASE_SHA, 'Actual fitted rest source changed'
    out = Path(sys.argv[-1]); out.mkdir(parents=True, exist_ok=False)
    with np.load(BASE / 'input.npz', allow_pickle=False) as a:
        data = {k: a[k].copy() for k in a.files}
    old = data['positions'].reshape(42, 37, 3)
    olduv = data['uv'].reshape(41, 36, 4, 2)
    rows = np.r_[np.arange(37) / 2, np.arange(19, 42)]
    cols = np.arange(73) / 2
    assert len(rows) == 60
    positions = []
    for r in rows:
        ri = min(int(r), 40); a = r - ri
        for c in cols:
            ci = min(int(c), 35); b = c - ci
            positions.append((1-a)*((1-b)*old[ri,ci]+b*old[ri,ci+1])
                             +a*((1-b)*old[ri+1,ci]+b*old[ri+1,ci+1]))
    v = np.asarray(positions)
    faces = []; uv = []
    for r in range(59):
        for c in range(72):
            faces.append((r*73+c,r*73+c+1,(r+1)*73+c+1,(r+1)*73+c))
            ri = min(int(rows[r]),40); ci = min(int(cols[c]),35)
            q = olduv[ri,ci]
            for rr,cc in ((rows[r],cols[c]),(rows[r],cols[c+1]),
                          (rows[r+1],cols[c+1]),(rows[r+1],cols[c])):
                a,b = rr-ri,cc-ci
                uv.append((1-a)*((1-b)*q[0]+b*q[1])+a*((1-b)*q[3]+b*q[2]))
    f = np.asarray(faces,dtype=np.int32)
    mesh = bpy.data.meshes.new('R36 bilinear physical rest inspection')
    mesh.from_pydata(v.tolist(),[],f.tolist()); mesh.update(); mesh.calc_loop_triangles()
    t = np.asarray([q.vertices[:] for q in mesh.loop_triangles],dtype=np.int32)
    pins = np.asarray([0,2,34,36,38,40,70,72],dtype=np.int32)
    assert np.array_equal(v[pins],data['positions'][data['pins']]), 'Anchor moved during refinement'
    old_indices = np.asarray([int(np.flatnonzero(rows==r)[0])*73+c*2 for r in range(42) for c in range(37)])
    assert np.array_equal(v[old_indices],data['positions']), 'Original rest vertices moved'
    edges = np.roll(f,-1,axis=1)
    lengths = np.linalg.norm(v[f]-v[edges],axis=2)
    upper = f[:,0]//73 < 36
    data.update(positions=v,faces=f,triangles=t,pins=pins,uv=np.asarray(uv))
    np.savez_compressed(out/'input.npz',**data)
    (out/'inventory.json').write_bytes((BASE/'inventory.json').read_bytes())
    (out/'fit.json').write_text(json.dumps({
        'status':'ACTUAL BILINEAR REST REFINEMENT; INPUT GATE PENDING',
        'source_sha256':SOURCE_SHA,'input_sha256':sha(out/'input.npz'),
        'base_input_sha256':BASE_SHA,'base_input':str(BASE/'input.npz'),
        'recipe_sha256':sha(__file__),'rows':60,'columns':73,
        'upper_intervals':36,'lower_intervals':23,'pins':pins.tolist(),
        'original_rest_vertices_exact':len(old_indices),'original_anchor_positions_exact':8,
        'row_samples':rows.tolist(),'column_samples':cols.tolist(),
        'maximum_upper_rest_edge_m':float(lengths[upper].max()),
        'maximum_lower_rest_edge_m':float(lengths[~upper].max()),
        'rest':'Bilinear subdivision of fitted dense18 input only; no replay projection',
        'protected':'Actor, original hidden garment, source action, original material unchanged',
        'limits':'New native solve and actual saved-shell motion/drape/loop/author review required'
    },indent=2))
    bpy.data.meshes.remove(mesh)
    print('## R36 physical refinement',len(v),'vertices;',len(f),'quads; upper edge',lengths[upper].max(),flush=True)

main()
