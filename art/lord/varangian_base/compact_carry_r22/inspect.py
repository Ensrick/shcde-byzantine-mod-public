import bpy,json,sys,hashlib
from pathlib import Path
s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
r=dict(scene=bpy.data.filepath,sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),action=rig.animation_data.action.name,slot=rig.animation_data.action_slot.identifier,bones={})
for b in rig.pose.bones:
 if any(x in b.name.lower() for x in ['arm','hand','clav','lord_r','vg_anat']):
  r['bones'][b.name]=dict(head=list(rig.matrix_world@b.head),tail=list(rig.matrix_world@b.tail),parent=b.parent.name if b.parent else None,mode=b.rotation_mode,location=list(b.location),scale=list(b.scale),rotation=list(b.rotation_euler),constraints=[dict(name=c.name,type=c.type,influence=c.influence,mute=c.mute) for c in b.constraints])
r['mace']=dict(matrix=[list(x) for x in bpy.data.objects['Lord_Mace'].matrix_world],dimensions=list(bpy.data.objects['Lord_Mace'].dimensions),constraints=[dict(name=c.name,type=c.type) for c in bpy.data.objects['Lord_Mace'].constraints])
(out/'inventory.json').write_text(json.dumps(r,indent=2))
print('## current rig',r['action'],r['slot'],json.dumps(r['bones']),flush=True)
