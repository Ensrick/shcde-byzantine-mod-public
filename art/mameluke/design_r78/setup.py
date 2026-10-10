"""One-time scoped R78 intake and recipe derivation; refuse existing outputs."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;P=H.parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r78')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert not (H/'intake.json').exists() and not O.exists()
O.mkdir(parents=True)
(H/'.gitattributes').write_text('* -text whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol\n',encoding='utf-8')
(H/'.gitignore').write_text('__pycache__/\n',encoding='utf-8')
source=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r74/saber/Mameluke_R74_Relaxed_saber_Review.blend')
assert sha(source)=='67f603c573b5fe856d0018abfbadf74a7bdd3794d115b07948cd45905edd4c4a'
ap=json.loads((P/'design_r77/AUTHOR_APPROVAL_2026-10-10.json').read_text(encoding='utf-8'));assert sha(ap['scene'])==ap['scene_sha256']
deps=json.loads((P/'design_r77/intake.json').read_text(encoding='utf-8'))['dependency_hashes']
deps.update({str(p):sha(p) for p in [P/'design_r77/motion.py',P/'design_r77/AUTHOR_APPROVAL_2026-10-10.json',P/'design_r2/manifest.json',P/'design_r74/saber_media_receipt.json']})
for p,h in deps.items():assert sha(p)==h
i={'request':'Excelent, next!: attentive/selected mounted saber idle matching the approved R77 lance posture, original drawn saber palm mount and subtle complete horse/rider movement.','source_scene':str(source),'source_scene_sha256':sha(source),'attentive_posture_reference':ap['scene'],'attentive_posture_reference_sha256':ap['scene_sha256'],'source_reason':'Original complete approved R74 saber idle; R77 local torso/elbow deltas. Original CC0 horse Idle, not human mounted mocap.','output':str(O),'period_seconds':3.6,'frames':[1,145],'fps':40,'allowed':'Only intact torso/neck and original whole-arm native hinge rotations; rigid saber follows original right-palm mount.','protected':'Approved R74 relaxed/R76 gallop/R77 lance scenes; original fists/meshes/materials/horse/saddle/hip/legs/constraints, hidden lance exact source transforms. No sprites/runtime/install/game/desktop.','dependency_hashes':deps,'author_review':'pending','installed':False}
(H/'intake.json').write_text(json.dumps(i,indent=2),encoding='utf-8')
def derive(name,replacements):
 t=(P/'design_r77'/name).read_text(encoding='utf-8')
 for old,new in replacements:
  assert old in t,(name,'missing exact marker',old)
  t=t.replace(old,new)
 (H/name).write_text(t,encoding='utf-8')
derive('motion.py',[
 ("assert sha(I['source_scene'])==I['source_scene_sha256']","assert sha(I['source_scene'])==I['source_scene_sha256']\n assert sha(I['attentive_posture_reference'])==I['attentive_posture_reference_sha256']"),
 ("native_guard=json.loads(rig['cataphract_arm_guard_setup']);anatomy=signature(rig)","native_guard=json.loads(rig['cataphract_arm_guard_setup']);anatomy=signature(rig)\n assert lance.hide_render and not saber.hide_render,'Wrong equipped loadout'\n prop_states={o.name:{'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,'hide_render':o.hide_render,'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in o.modifiers]} for o in s.objects if o.type in ['MESH','CURVE']}"),
 ('saber_rel=(rig.matrix_world@rig.pose.bones[\'pelvis\'].matrix).inverted()@saber.matrix_world','saber_rel=(rig.matrix_world@rig.pose.bones[\'hand_r\'].matrix).inverted()@saber.matrix_world'),
 ("x['lance'].matrix_world=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@x['lance_rel'];x['saber'].matrix_world=(rig.matrix_world@rig.pose.bones['pelvis'].matrix)@x['saber_rel']","x['lance'].matrix_world=z['lance'];x['saber'].matrix_world=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@x['saber_rel']"),
 (".inverted()@x['lance'].matrix_world,x['lance_rel']",".inverted()@x['saber'].matrix_world,x['saber_rel']"),
 ("'loadout':'lance'","'loadout':'saber'"),
 ("'grip':Vector((0,0,0))","'grip':Vector(json.loads((H.parent/'design_r2/manifest.json').read_text(encoding='utf-8'))['sabre_grip_local'])"),
 ('Mameluke_R77_Alert_Lance','Mameluke_R78_Alert_Saber'),
 ('actual equipped pole surface','actual equipped saber surface'),
 ('complete forearm/fist/shield or lance','complete forearm/fist/shield or saber')])
derive('bake.py',[('R77','R78'),('Alert_Lance','Alert_Saber'),('Actual held lance surface','Actual held saber surface'),("assert a.signature(rig)==x['anatomy'],'Source bind/length/control altered'","assert a.signature(rig)==x['anatomy'],'Source bind/length/control altered'\nfor n,state in x['prop_states'].items():\n ob=bpy.data.objects[n];actual={'parent':ob.parent.name if ob.parent else None,'parent_type':ob.parent_type,'parent_bone':ob.parent_bone,'hide_render':ob.hide_render,'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in ob.modifiers]};assert actual==state,('equipped visibility/parent/modifier',n)")])
derive('shield_check.py',[])
derive('render.py',[('R77_Alert_Lance','R78_Alert_Saber'),("import recurve_bow as rb","import recurve_bow as rb\nsource_bow=json.loads((H.parent/'design_r74/saber_render_bow_checks.json').read_text(encoding='utf-8'))\nassert a.sha(rb.MODEL_BLEND)==source_bow['private_bow_source_sha256'] and a.sha(rb.MODEL_DATA)==source_bow['private_bow_data_sha256'],'Comparison bow source changed'")])
derive('compose.py',[
 ('design_r74/lance','design_r74/saber'),
 ('Alert lance','Alert saber'),('mameluke_alert_lance_r77','mameluke_alert_saber_r78'),('mameluke_relaxed_vs_alert_r77','mameluke_relaxed_vs_alert_r78'),('Full horse/lance clipped','Full horse/saber clipped'),
 ('scale=min(360/max(b[2]-b[0] for b in boxes.values()),345/max(b[3]-b[1] for b in boxes.values()))','scale=min(320/max(b[2]-b[0] for b in boxes.values()),305/max(b[3]-b[1] for b in boxes.values()))'),
 ("row=Image.new('RGB',(1080,380)","row=Image.new('RGB',(960,340)"),
 ('j*360+(360-im.width)//2,30+(345-im.height)//2','j*320+(320-im.width)//2,30+(305-im.height)//2'),
 ('j*360+12,8','j*320+12,8'),
 ("'frames':im.n_frames}","'frames':im.n_frames,'resolution':list(im.size)}")])
derive('inventory.py',[("'Mameluke_Arabic_Lance_R42']","'Mameluke_Arabic_Lance_R42','Mameluke_Sabre_Roll_Corrected_R10']")])
with (R/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n2026-10-10 Sol CLAIM Mameluke R78: private design_r78 only, native attentive SABER idle on exact R74 approved saber scene with approved R77 posture deltas. Preserve original palm mount, all fists/horse/legs/appearance/constraints and other approved scenes. Shared modifications limited to owned work-item evidence and log. No game, desktop, installation, sprites or runtime changes.\n')
print('Frozen source and approved posture; separate saber idle recipes ready.')
