"""Three-angle actual native phase-zero snapshot; no new solve or source save."""
import hashlib,json,runpy,sys
from pathlib import Path
import bpy
import numpy as np

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
out=Path(sys.argv[-1]);plan_path=out.with_name(out.name+'_PLAN.json')
plan=json.loads(plan_path.read_text(encoding='utf-8'))
assert sha(bpy.data.filepath)==plan['scene_sha256']
assert plan['frames']==[0] and plan['scope']=='ACTUAL_NATIVE_PHASE0_SNAPSHOT_ONLY'
assert sha(plan['fit'])==plan['fit_sha256']
with np.load(plan['fit'],allow_pickle=False) as source:
    data={key:source[key].copy() for key in source.files}
assert data['positions'].shape==(1413,3) and np.isfinite(data['positions']).all()
mesh=bpy.data.meshes.new('R43 diagnostic initial fitted cape')
mesh.from_pydata(data['positions'].tolist(),[],data['faces'].tolist());mesh.update()
mesh.materials.append(bpy.data.materials['team_colour_varangian_cloak_red'])
uv=mesh.uv_layers.new(name='UVMap')
for item,value in zip(uv.data,data['uv']):item.uv=value
for face in mesh.polygons:face.use_smooth=True
cape=bpy.data.objects.new(plan['cape_object'],mesh);bpy.context.scene.collection.objects.link(cape)
solid=cape.modifiers.new('Actual2mm wool shell','SOLIDIFY');solid.thickness=.002;solid.offset=0
assert not any(m.type=='CLOTH' and (m.show_render or m.show_viewport) for o in bpy.data.objects for m in o.modifiers)
renderer=Path(__file__).resolve().parent.parent/'greeting_r42/render.py'
assert sha(renderer)==plan['renderer_sha256']
runpy.run_path(str(renderer),run_name='__main__')
