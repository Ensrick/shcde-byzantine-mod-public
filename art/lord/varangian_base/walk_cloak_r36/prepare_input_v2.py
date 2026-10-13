"""Capture and fit only a new garment; no native saves or actor edits."""
import bpy, sys, json, hashlib, time
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[3]
sys.path[:0] = [str(OWN), str(REPO/'art/tools')]
import gear_kit as gk
from fit_pattern_v2 import make_pattern, PINS

sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
source = Path(bpy.data.filepath)
assert sha(source) == '5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
out = Path(sys.argv[-1]); out.mkdir(parents=True, exist_ok=False)
s = bpy.context.scene; s.frame_set(240); bpy.context.view_layer.update()
excluded = {'Ground','CC0_Eyes','CC0_Eyebrows','Lord_Helmet_Lips_Jan_27','Lord_Mace'}
names = [o.name for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render
         and not o.hide_viewport and not o.hide_get() and o.name not in excluded]
surfaces = {n: gk.world_mesh(bpy.data.objects[n]) for n in names}
surfaces = {n: pair for n, pair in surfaces.items() if len(pair[0]) and len(pair[1])}
print('## R36 actual input surfaces', len(surfaces), flush=True)
start = time.monotonic()
v, faces, fit = make_pattern(surfaces)
mesh = bpy.data.meshes.new('R36 continuous mantle input')
mesh.from_pydata(v.tolist(), [], faces); mesh.update(); mesh.calc_loop_triangles()
t = np.asarray([p.vertices[:] for p in mesh.loop_triangles],dtype=np.int32)
old = bpy.data.objects['Lord_R25_Native_Cape_Replay']
uv = np.asarray([tuple(d.uv) for d in old.data.uv_layers.active.data])
assert uv.shape == (len(faces)*4,2)
data = {'positions':v,'triangles':t,'faces':np.asarray(faces),'pins':PINS,'uv':uv}
inventory = []
tree = BVHTree.FromPolygons(v,t,all_triangles=True)
counts = {}
for i,(n,(q,qt)) in enumerate(surfaces.items()):
    data['world_'+str(i)] = q; data['triangles_'+str(i)] = qt
    inventory.append({'name':n,'key':str(i),'vertices':len(q),'triangles':len(qt)})
    pairs = tree.overlap(BVHTree.FromPolygons(q,qt,all_triangles=True))
    if pairs: counts[n] = {'pairs':len(pairs),'upper_pairs':sum(any(k//37<=5 for k in t[a]) for a,b in pairs)}
np.savez_compressed(out/'input.npz',**data)
(out/'inventory.json').write_text(json.dumps({'source':str(source),'source_sha256':sha(source),
    'frame':240,'surfaces':inventory,'excluded':sorted(excluded)},indent=2))
(out/'fit.json').write_text(json.dumps({'status':'FITTED INPUT; EXACT TRIANGLE AND VISUAL GATES PENDING',
    **fit,'bvh_candidates':counts,'elapsed_s':time.monotonic()-start,
    'source_sha256':sha(source),'input_sha256':sha(out/'input.npz'),
    'recipe_sha256':sha(__file__),'fit_recipe_sha256':sha(OWN/'fit_pattern_v2.py')},indent=2))
print('## R36 fitted input',json.dumps(counts),flush=True)
