"""Read-only equipped source and compatible ragdoll rest inventory."""
import bpy, json, hashlib
from pathlib import Path
from mathutils import Matrix
HERE=Path(__file__).resolve().parent; REPO=HERE.parents[3]
m=json.loads((HERE.parent/'walk_r90/manifest.json').read_text())
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256']
rig=bpy.data.objects[m['rig']]; bpy.context.scene.frame_set(1)
src=json.loads((REPO/'art/hoplite/actions/death_physics_r2/back_arrow_build.json').read_text())
diff={n:max(abs(float(b.matrix_local[i][j])-v['matrix'][i*4+j]) for i in range(4) for j in range(4)) for n,v in src['rest'].items() if (b:=rig.data.bones.get(n))}
d=dict(scene=m['scene'],sha256=m['sha256'],rig=rig.name,world=[list(r) for r in rig.matrix_world],rest_differences=diff,
 bones={p.name:dict(q=list(p.rotation_quaternion),loc=list(p.location),scale=list(p.scale)) for p in rig.pose.bones},
 objects={o.name:dict(parent=o.parent.name if o.parent else None,bone=o.parent_bone,hide_render=o.hide_render,hide_viewport=o.hide_viewport,matrix=[list(r) for r in o.matrix_world],materials=[x.name if x else None for x in o.data.materials]) for o in bpy.data.objects if o.type=='MESH'})
(HERE/'source_inventory.json').write_text(json.dumps(d,indent=2)+'\n')
print('REST MAX',max(diff.values()),'VISIBLE',[(n,v['bone']) for n,v in d['objects'].items() if not v['hide_render']],flush=True)
