"""One retained refined raw sample with unchanged source body at matching time."""
from pathlib import Path
import sys,numpy as np
base=Path(__file__).with_name('render_native_checkpoint.py');code=base.read_text()
old="code=base.read_text()";assert code.count(old)==1
replacement="""code=base.read_text()
code=code.replace('mesh=old.data.copy()', '''design=np.load(folder/'refined_physical_input.npz',allow_pickle=True)
mesh=bpy.data.meshes.new('R14 refined physical sample geometry');mesh.from_pydata(design['rest'].tolist(),[],design['faces'].tolist());mesh.update()
for material in old.data.materials:mesh.materials.append(material)
assert len(mesh.polygons)==len(design['material_indices'])
for polygon,index in zip(mesh.polygons,design['material_indices']):polygon.material_index=int(index)
uv=mesh.uv_layers.new(name='Inherited refined UV');assert len(uv.data)==len(design['uv'])
for point,value in zip(uv.data,design['uv']):point.uv=tuple(value)''')
"""
code=code.replace(old,replacement)
exec(compile(code,str(base),'exec'),globals())
