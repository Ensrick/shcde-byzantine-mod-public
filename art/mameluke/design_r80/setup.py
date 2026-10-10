"""Create scoped lance-cheer recipes from the audited saber-cheer pipeline."""
from pathlib import Path
import json,hashlib,ast
H=Path(__file__).resolve().parent;P=H.parent/'design_r79';O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r80')
assert not (H/'intake.json').exists(),'One-time recipe creation; preserve frozen round inputs'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
I=json.loads((P/'intake.json').read_text())
I.update(request='Good, next: prepare complete mounted LANCE cheer after R79 saber-cheer approval.',source_scene='C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r77/Mameluke_R77_Alert_Lance_Review.blend',source_scene_sha256='a0000f9124982c7862d2c60a400b2eecdc510ed5de11f037a8177292bcfab546',output=str(O),allowed='Source-relative complete torso/head cheer and original native right-arm controls; exact original R77 lance palm mount follows the hand. No weapon resizing.',protected='Original R77 current lance appearance, all meshes/materials/fists/native constraints/hips/legs/left carry/prop parent/visibility; existing approval files immutable. No export/install/game/desktop.',preview_target=[0,0,2.1],preview_ortho=6.2)
for p in [P/'motion.py',P/'AUTHOR_APPROVAL_2026-10-10.json',P/'case.json',H.parent/'design_r77/motion.py']:
 I['dependency_hashes'][str(p)]=sha(p)
assert sha(I['source_scene'])==I['source_scene_sha256']
(H/'intake.json').write_text(json.dumps(I,indent=2),encoding='utf-8')
def replace(s,old,new):
 assert old in s,old
 return s.replace(old,new)
s=(P/'motion.py').read_text()
s=replace(s,"assert lance.hide_render and not saber.hide_render","assert not lance.hide_render")
s=replace(s,'saber_rel=(rig.matrix_world@rig.pose.bones[\'hand_r\'].matrix).inverted()@saber.matrix_world','lance_rel=(rig.matrix_world@rig.pose.bones[\'hand_r\'].matrix).inverted()@lance.matrix_world')
s=replace(s,"x['lance'].matrix_world=z['lance'];x['saber'].matrix_world=(r.matrix_world@r.pose.bones['hand_r'].matrix)@x['saber_rel']","x['lance'].matrix_world=(r.matrix_world@r.pose.bones['hand_r'].matrix)@x['lance_rel'];x['saber'].matrix_world=z['saber']")
s=replace(s,"@x['saber'].matrix_world,x['saber_rel']","@x['lance'].matrix_world,x['lance_rel']")
s=replace(s,"'loadout':'saber'","'loadout':'lance'")
s=replace(s,"Vector(json.loads((H.parent/'design_r2/manifest.json').read_text())['sabre_grip_local'])","Vector((0,0,0))")
s=replace(s,"(0,0,1.5),d,4.9","tuple(I['preview_target']),d,I['preview_ortho']")
s=s.replace('Mameluke_R79_Cheer','Mameluke_R80_Cheer')
assert "x['saber_rel']" not in s and "'loadout':'saber'" not in s
ast.parse(s);(H/'motion.py').write_text(s,encoding='utf-8')
s=(P/'bake.py').read_text().replace('R79','R80').replace('Cheer_Saber','Cheer_Lance')
s=replace(s,"saber=x['saber']","weapon=x['lance']")
s=replace(s,"'saber':saber.matrix_world.copy()","'lance':weapon.matrix_world.copy()")
s=replace(s,"saber.animation_data.action","weapon.animation_data.action")
s=replace(s,"saber.rotation_mode","weapon.rotation_mode").replace('previous_saber','previous_weapon')
s=replace(s,"saber.matrix_world=t['saber']","weapon.matrix_world=t['lance']")
s=replace(s,'saber.rotation_quaternion','weapon.rotation_quaternion')
s=replace(s,'saber.keyframe_insert','weapon.keyframe_insert')
s=replace(s,"'lance':a.err(x['lance'].matrix_world,z['lance']),'saber':a.err(x['saber'].matrix_world,t['saber'])","'lance':a.err(x['lance'].matrix_world,t['lance']),'saber':a.err(x['saber'].matrix_world,z['saber'])")
ast.parse(s);(H/'bake.py').write_text(s,encoding='utf-8')
s=(P/'shield_check.py').read_text();ast.parse(s);(H/'shield_check.py').write_text(s,encoding='utf-8')
s=(P/'render.py').read_text().replace('R79','R80').replace('Cheer_Saber','Cheer_Lance')
start=s.index("resume='resume=1'");end=s.index('# Matched complete source comparison',start)
fresh=s[s.index(' for f in range(1,181,2):',s.index('else:\n',start)):end]
fresh='\n'.join(line[1:] if line.startswith(' ') else line for line in fresh.splitlines())+'\n'
s=s[:start]+fresh+s[end:]
s=replace(s,"(0,0,1.5),d,4.9","tuple(a.I['preview_target']),d,a.I['preview_ortho']")
s=replace(s,"(0,0,1.5),views['right'],4.9","tuple(a.I['preview_target']),views['right'],a.I['preview_ortho']")
s=replace(s,"(0,0,1.5),views[v],4.9","tuple(a.I['preview_target']),views[v],a.I['preview_ortho']")
s=replace(s,"assert all(a.sha(p)==h for p,h in retained.items())\n",'')
start=s.index(",'retained_candidate_bank':");end=s.index(",'author_review':",start)
s=s[:start]+s[end:];ast.parse(s);(H/'render.py').write_text(s,encoding='utf-8')
s=(P/'compose.py').read_text().replace('r79','r80').replace('cheer_saber','cheer_lance').replace('Mounted saber cheer','Mounted lance cheer').replace('horse or saber cropped','horse or lance cropped');ast.parse(s);(H/'compose.py').write_text(s,encoding='utf-8')
s=(P/'finish.py').read_text().replace('R79','R80').replace('design_r79','design_r80')
start=s.index("assert json.loads((H/'euler_regression.json')");end=s.index('case={',start);s=s[:start]+s[end:]
s=s.replace('270 retained original passed2e-6 pose assertions; raw numeric values unavailable. Exact failed recipe/log/PNG hashes preserved. Actual saved pose comparisons have serialized measured errors.','270 fresh production pose checks; measured errors serialized in render_receipt.json. Saved half-phase comparisons serialized separately.')
s=s.replace('Representative saber/','Representative lance/').replace('Lance cheer, remaining appearances/loadout banks','Other appearances/loadout banks').replace('mounted SABER cheer','mounted LANCE cheer').replace('exact approved R78 appearance','exact approved R77 lance appearance').replace('equipped saber audits','equipped lance audits').replace('Lance cheer, other appearances/loadout banks','Other appearances/loadout banks')
ast.parse(s);(H/'finish.py').write_text(s,encoding='utf-8')
s=(P/'package.py').read_text().replace('R79','R80').replace('Cheer_Saber','Cheer_Lance')
start=s.index("for tag in [");end=s.index("for p in Path(I['output']).glob",start)
s=s[:start]+"for tag in ['mam_r80_probe','mam_r80_bake','mam_r80_shield','mam_r80_render']:\n for ext in ['log','err']:\n  p=R/'art/varangian/_scratch/logs'/f'{tag}.{ext}';assert p.exists();files[p]='logs/'+p.name\n"+s[end:]
ast.parse(s);(H/'package.py').write_text(s,encoding='utf-8')
(H/'.gitattributes').write_text('* -text whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol\n',encoding='utf-8');(H/'.gitignore').write_text('__pycache__/\n',encoding='utf-8')
(H/'changes.md').write_text('Complete mounted lance cheer, separate from approved R79 saber cheer. Original R77 appearance, lance dimensions/palm mount, fists, guards and horse/seat preserved. Whole action and recovery; full native review before sprites/game.\n',encoding='utf-8')
(H/'README.md').write_text('''# R80 mounted lance cheer

Author direction: "Good, next" approves shown R79 saber cheer. Prepare its
lance counterpart on exact approved R77 current appearance and original palm
mount. Original KayKit Knight Cheer (CC0) is the human-authored reference;
Cataphract R73 supplies compatible mounted adaptation, not human rider mocap.
Existing Mameluke R79 approval covers that saber action, not this lance action.

Run headlessly from this private worktree, one writer at a time:
motion.py (probe), inspect all phases; bake.py; shield_check.py; render.py;
bundled Python compose.py; inspect all sheets, decoded GIF snapshots and
unobstructed arm views; record inspection_notes.json; finish.py; package.py.
Wrapper: ../shcde-byzantine-mod/art/varangian/gear/run_blender.ps1.
Check each exit before launching a dependent operation. Refuse overwrite of
native candidate. Current native paths/hashes are in intake/scene_receipt.

Whole torso/head rotations and native right-arm controls perform a complete
4.5s raise, celebratory gestures and return. Original R77 horse/cloth/seat loop
maps 144 to180 frames. Fists, mesh/materials, original actions, joint limits,
hips/legs, left carry, parents and visibility remain immutable. Cheer profile
excludes only rest-only elbow-height styling; other limits remain blockers.
Lance retains full3.3m length and original shaft station1.333333m. Camera
framing expands instead of changing equipment to fit the preview.

Fresh Cycles production frames: 90 phases each game/right/front and90 matched
source comparison frames. Detailed bow loads render-only in memory and is
never saved or redistributed. Reload recurve_bow after every scene load to
avoid stale Mesh RNA. Numeric surface checks are sampled crossing tests, not
containment/clearance/clinical anatomy certificates; original guard has hidden
donor envelope. Visible shield/chest/horse checks and actual image review
supplement it. Canonicalize existing inspection paths on both sides to handle
the Windows AppData junction. Author review remains distinct from self-review,
sprite export, installation and game acceptance.
''',encoding='utf-8')
print('R80 scoped recipes created and parsed; source/dependencies frozen.')
