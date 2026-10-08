"""Shield-only correction; the entire source action remains untouched."""
import bpy,json,hashlib,math
from pathlib import Path
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
src=json.loads((HERE.parent/'victory_r118/manifest.json').read_text())
assert sha(src['scene'])==src['sha256']
bpy.ops.wm.open_mainfile(filepath=src['scene'])
o=bpy.data.objects['Vanguard_Kite_Shield'];assert o.parent_bone=='lowerarm_l' and not o.modifiers and not o.animation_data
before=[list(r) for r in o.matrix_basis]
# Actual shield mesh: broad top +Z, tapered tip -Z; face normal Y.
# Rotate in its own face plane about its unchanged forearm attachment origin.
o.matrix_basis=o.matrix_basis@Matrix.Rotation(math.pi,4,'Y')
bpy.context.view_layer.update()
root=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-victory-shield-r119');root.mkdir(parents=True,exist_ok=True)
dest=root/'vanguard_victory_shield_r119.blend';assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m={**src,'scene':str(dest),'sha256':sha(dest),'source_scene':src['scene'],'source_sha256':src['sha256'],'raw_render_root':str(root),'status':'PROPOSED shield-only correction; checks and visual review pending','author_review':'pending','shield_basis_before':before,'shield_basis_after':[list(r) for r in o.matrix_basis],'allowed_changes':['Vanguard_Kite_Shield.matrix_basis rotation only'],'scope':'180-degree shield-local Y turn about existing attachment origin, calibrated to actual kite tip and broad top. All bones, action curves, sword, materials and geometry preserved. No native export or installation.'}
for k in ('checks','media_review','preview_gifs'):m.pop(k,None)
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
print('R119 saved',m['sha256'])
