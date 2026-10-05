"""Resolve actual fixed-camera matrices after dependency evaluation."""
import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path('D:/CodexArtBackups/lord-attack-r18/flicker_r19');path=ROOT/'render_receipt.json';r=json.loads(path.read_text())
source_hash=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest();assert source_hash==r['candidate_sha256']
cam=bpy.data.objects.new('R19 camera receipt verification',bpy.data.cameras.new('R19 camera receipt verification'));bpy.context.scene.collection.objects.link(cam)
resolved={}
for name,loc in r['configuration']['views'].items():
 cam.location=loc;cam.rotation_euler=(Vector((-.15,-.35,1.28))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.7
 bpy.context.view_layer.update();resolved[name]=[list(row) for row in cam.matrix_world]
previous=r['camera_bank'];r['camera_bank']=resolved
r['camera_receipt_check']=dict(previous_bank=previous,reason='Matrices resolved after view-layer evaluation; same fixed inputs used by render worker. Renderer updates the view layer before every frame render.',source_scene_unchanged=True)
path.write_text(json.dumps(r,indent=2));print('## camera matrices resolved',list(resolved),flush=True)
