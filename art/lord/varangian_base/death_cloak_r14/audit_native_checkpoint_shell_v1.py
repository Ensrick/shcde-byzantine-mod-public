"""Read-only actual2mm shell/contact checks on retained native checkpoints.

Partial checkpoints cannot certify the complete action or half-frame replay.
"""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent
frames=[int(f) for f in sys.argv[-1].split(',')]
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth']
for ob in bpy.context.scene.objects:
 for modifier in ob.modifiers:
  if modifier.type=='CLOTH':modifier.show_viewport=modifier.show_render=False
protected=[ob for ob in bpy.context.scene.objects if ob.type=='MESH' and not ob.hide_render and ob.name!='Lord_R11_Continuous_Cloak']
mesh=cloth.data.copy();probe=bpy.data.objects.new('R14 private checkpoint shell',mesh);bpy.context.scene.collection.objects.link(probe)
probe.shape_key_clear();probe.hide_render=True
shell=probe.modifiers.new('Actual2mm shell','SOLIDIFY');shell.thickness=.002;shell.offset=0
rows=[]
for frame in frames:
 path=folder/f'preview_{frame:03d}.npz';receipt=json.loads((folder/f'preview_{frame:03d}.json').read_text())
 assert hashlib.sha256(path.read_bytes()).hexdigest()==receipt['raw_sha256']
 bpy.context.scene.frame_set(frame);mesh.vertices.foreach_set('co',np.load(path)['positions'].ravel());mesh.update();bpy.context.view_layer.update()
 tree=gk.world_bvh(probe);contacts={ob.name:len(tree.overlap(gk.world_bvh(ob))) for ob in protected if len(ob.data.vertices)}
 contacts={n:v for n,v in contacts.items() if v}
 minimum=float(gk.world_mesh(probe)[0][:,2].min())
 rows.append(dict(frame=frame,contacts=contacts,minimum_z_m=minimum,raw_sha256=receipt['raw_sha256']))
 print('## Native actual shell',frame,contacts,minimum,flush=True)
record=dict(samples=len(frames),rows=rows,pass_sampled_shell=not any(r['contacts'] or r['minimum_z_m']<-.00001 for r in rows),
 scope='Actual2mm Solidify on retained raw checkpoint positions, evaluated deformed-face tessellation, all displayed protected body/gear and floor. Partial specified integer checkpoints only; no complete action/half-frame/visual certification.')
(folder/f'checkpoint_shell_{frames[0]}_{frames[-1]}.json').write_text(json.dumps(record,indent=2));assert record['pass_sampled_shell']
