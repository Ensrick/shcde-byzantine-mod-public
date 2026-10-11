from pathlib import Path
import bpy,json,sys,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import common as c,gear_kit as gk
ref=json.loads((H.parent/'horse_scale_r91/scene_receipt.json').read_text());assert c.sha(R/ref['scene'])==ref['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/ref['scene']));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];carrier=bpy.data.objects['Cataphract_Shield'];bone=rig.pose.bones['lowerarm_l'];relative=(rig.matrix_world@bone.matrix).inverted()@carrier.matrix_world
out={'source_sha256':ref['scene_sha256'],'forearm_relative':[list(x) for x in relative],'carrier_world':[list(x) for x in carrier.matrix_world],'lowerarm_world':[list(x) for x in rig.matrix_world@bone.matrix]};(H/'shield_mount_reference.json').write_text(json.dumps(out,indent=2)+'\n');print('## R92 exact primary-scene shield reference',out['carrier_world'],flush=True)
