"""Remove the separate mail slit liner and narrow the rounded buckle."""
import sys,json,hashlib
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'actions'),str(HERE.parent/'gear')]
import b1_common as b1,b2_common as b2,b3_common,beard_variant
STRIP='Byzantine_Mail_Front_Slit_Liner';BUCKLE='Shared_Humanoid_Rectangular_Buckle'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 c=json.loads((HERE/'edit_contract.json').read_text());base=Path(c['source'])
 assert Path(bpy.data.filepath).resolve()==base.resolve() and sha(base)==c['source_sha256']
 protected=[o for o in bpy.data.objects if o.name not in {STRIP,BUCKLE}];digest=beard_variant.protected_digest(protected)
 strip=bpy.data.objects[STRIP];assert len(strip.data.vertices)==24 and len(strip.data.polygons)==14
 bpy.data.objects.remove(strip,do_unlink=True)
 obj=bpy.data.objects[BUCKLE];obj.data=obj.data.copy()
 xs=[v.co.x for v in obj.data.vertices[:80]];center=(min(xs)+max(xs))/2
 before=max(xs)-min(xs)
 for v in obj.data.vertices:v.co.x=center+.75*(v.co.x-center)
 obj.data.update();after=max(v.co.x for v in obj.data.vertices)-min(v.co.x for v in obj.data.vertices)
 assert beard_variant.protected_digest(protected)==digest
 candidate=HERE/'hoplite_skirt_buckle.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
 old=json.loads((base.parent/'manifest.json').read_text())
 m={'object':beard_variant.OBJECT,'variant':'black_beard','source':str(base),'source_sha256':sha(base),'candidate':str(candidate),'candidate_sha256':sha(candidate),'protected_object_sha256':digest,'removed':{'object':STRIP,'vertices':24,'faces':14},'buckle':{'object':BUCKLE,'width_scale':.75,'center_x':center,'width_before_m':before,'width_after_m':after,'placement':'Y/Z and rig skin weights unchanged; strip removed first to resolve occlusion'},'actions':old['actions'],'builder_sha256':sha(HERE/'build.py'),'status':'Requested strip removal and narrower rounded buckle implemented; appearance/waist occlusion review pending. Other model/motions retained; no atlas/install.'}
 (HERE/'manifest.json').write_bytes(json.dumps(m,indent=2).encode());print('## Removed 24-vertex/14-face mail strip; buckle width',before,'->',after,flush=True)
if __name__=='__main__':main()
