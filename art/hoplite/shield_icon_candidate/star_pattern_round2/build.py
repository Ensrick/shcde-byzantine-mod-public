"""Lighten star artwork in the frozen round-one shield scene."""
from pathlib import Path
import sys,json,hashlib,bpy
HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,d):p.write_bytes((json.dumps(d,indent=2)+'\n').encode('utf-8'))
c=json.loads((HERE/'edit_contract.json').read_text(encoding='utf-8'));assert sha(c['base'])==c['base_sha256']
bpy.ops.wm.open_mainfile(filepath=c['base'])
image=bpy.data.images['Hoplite_Shield_Reference_Artwork'];image.unpack(method='REMOVE');image.filepath=str(HERE/'scalloped_star.png');image.reload();image.pack()
assert hashlib.sha256(image.packed_file.data).hexdigest()==sha(HERE/'scalloped_star.png')
folder=HERE/'scalloped_star';folder.mkdir(exist_ok=True);candidate=folder/'hoplite_scalloped_star.blend'
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
m=json.loads((Path(c['base']).parent/'manifest.json').read_text(encoding='utf-8'))
# atlas_clip's assembly manifest contract identifies the existing beard.
m.update(object='Hoplite_CC0_Black_Beard',paint_target='Byzantine_Left_Forearm_Shield',source=c['base'],source_sha256=c['base_sha256'],candidate=str(candidate),candidate_sha256=sha(candidate),artwork_sha256=sha(HERE/'scalloped_star.png'),vector_sha256=sha(HERE/'scalloped_star.svg'),status='Lighter star tone pending author review; round 1 pattern accepted subject to this correction')
write(folder/'manifest.json',m);write(HERE/'manifest.json',{'scalloped_star':m})
print('Saved lighter star artwork only.',flush=True)
