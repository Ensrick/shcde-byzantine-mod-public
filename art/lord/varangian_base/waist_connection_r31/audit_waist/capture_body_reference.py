"""Read-only current CC0 clothing/bind landmarks for pristine-guide mapping."""
import bpy, sys, hashlib
from pathlib import Path
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(repo/'art/lord/varangian_base/skirt_restore_r29')]
from protected_skirt import snapshot
from evidence import write_evidence
source=Path(bpy.data.filepath)
sha=hashlib.sha256(source.read_bytes()).hexdigest()
assert sha=='160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08'
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
scene=bpy.context.scene;scene.frame_set(240);bpy.context.view_layer.update()
names=['Male_Peasant_Body','Male_Peasant_Legs']
objects={}
for name in names:
    obj=bpy.data.objects[name];obj.data.calc_loop_triangles()
    objects[name]=dict(state=snapshot(obj),triangles=[list(t.vertices) for t in obj.data.loop_triangles],
      matrix_world=[list(row) for row in obj.matrix_world],
      armature_modifiers=[dict(name=m.name,rig=m.object.name if m.object else None,
                              preserve_volume=m.use_deform_preserve_volume)
                          for m in obj.modifiers if m.type=='ARMATURE'],
      shape_keys=[dict(name=k.name,value=k.value) for k in obj.data.shape_keys.key_blocks] if obj.data.shape_keys else [])
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
landmarks={b:dict(head=list(rig.data.bones[b].head_local),tail=list(rig.data.bones[b].tail_local),
                 matrix=[list(row) for row in rig.data.bones[b].matrix_local])
           for b in ['pelvis','spine_01','spine_02','spine_03','thigh_l','thigh_r']}
write_evidence(out/'current_body_reference.json',dict(source=str(source),source_sha256=sha,objects=objects,
  rig=rig.name,rig_matrix_world=[list(row) for row in rig.matrix_world],bind_landmarks=landmarks,
  scope='Read-only current modified/rebased CC0 body clothing and bind landmarks; compare against pristine glTF source before using as human-authored guide. No save.'))
print('## R31 current reference', {n:len(v['state']['co']) for n,v in objects.items()},landmarks,flush=True)
