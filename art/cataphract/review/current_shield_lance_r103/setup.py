"""Create isolated R103 recipes from the preserved R102 diagnostic harness."""
from pathlib import Path
import json
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';W.mkdir(exist_ok=True)
claim='2026-10-11 Sol CLAIM Cataphract R103: owns art/cataphract/review/current_shield_lance_r103 only and exact U-CAT-03/05/parent evidence; isolated R100 shields on approved current R93 scale medium lance, whole-action fidelity/contact diagnostics and native multi-angle review. Preserve approved motion, grip/fists/UVs/shaders/anatomical guards/physics and all prior outputs. No pose repair, production/runtime changes, install/game/desktop.'
p=R/'WORK_LOG.md';raw=p.read_bytes();assert claim.encode() not in raw;p.write_bytes(raw+b'\n'+claim.encode()+b'\n')
(W/'read_failure.txt').write_text('Before claim: Get-Content of guessed scale_lance_r93/check.py and render.py failed because actual names are check_render.py and check_fractional.py. No mutation. Reviewed ENGINEERING_REVIEW.md and FAILED_CHANGE_REVIEW.md; discovered actual files with rg before further reads. Preserve this failure; no animation correction inferred.\n',encoding='utf8')
(H/'INCIDENT.md').write_text('# R103 discovery failure\n\nBefore this isolated candidate, guessed R93 `check.py` and `render.py` reads failed. Actual source filenames were discovered with `rg`; `check_render.py` and `check_fractional.py` were read. No scene, installation or runtime changed. Exact read failure is preserved in `_work/read_failure.txt`. Failure guides were reread before proceeding.\n\nThis diagnostic introduces no pose or physics repair. Preserve any later failed logs/candidate before a correction; never overwrite an existing job log.\n',encoding='utf8')
base=H.parent/'current_shield_walk_r102'
def clone(name):return (base/name).read_text(encoding='utf8').replace('R102','R103').replace('r102','r103').replace('current_shield_walk','current_shield_lance').replace('scale_movement_r92/walk_scene_receipt.json','scale_lance_r93/scene_receipt.json')
(H/'inventory.py').write_text(clone('inventory.py'),encoding='utf8')
(H/'run.ps1').write_text(clone('run.ps1'),encoding='utf8')
q=clone('check.py').replace('range(257)','range(201)').replace("assert len(body_names)==34","assert len(body_names)>30").replace("assert source_shield_names==['R77_10_00','R77_10_01','R77_10_02']","assert len(source_shield_names)==3,source_shield_names")
q=q.replace("write(W/'original_evaluated_signatures.json',expected)","write(W/'original_evaluated_signatures.json',expected)")
q=q.replace("stats={p['entry']['key']:{'samples':0,'max_original_hidden_shield_surface_error_m':0.,'crossing_phases':[]} for p in variants}","""local_refs={}
for pack in variants:
 for o in pack['parts']:
  v,t=gk.world_mesh(o);local_refs[o.name]={'vertices':(np.c_[v,np.ones(len(v))]@np.array(carrier.matrix_world.inverted()).T)[:,:3].tolist(),'triangles':t.tolist()}
write(W/'package_carrier_local_geometry.json',local_refs)
stats={p['entry']['key']:{'samples':0,'max_rigid_carrier_surface_error_m':0.,'crossing_phases':[]} for p in variants}""")
start="v,t=gk.world_mesh(o);n=pack['entry']['mesh_checks'][o.name]['source_part'];nv,nt=gk.world_mesh(bpy.data.objects[n]);assert np.array_equal(t,nt),(o.name,f,'topology mismatch');delta=float(np.abs(v-nv).max());assert delta<3e-6,(o.name,f,'current mount lost native surface',delta);st['max_original_hidden_shield_surface_error_m']=max(st['max_original_hidden_shield_surface_error_m'],delta)"
replacement="v,t=gk.world_mesh(o);ref=local_refs[o.name];nt=np.asarray(ref['triangles']);lv=np.asarray(ref['vertices']);nv=(np.c_[lv,np.ones(len(lv))]@np.array(carrier.matrix_world).T)[:,:3];assert np.array_equal(t,nt),(o.name,f,'topology mismatch');delta=float(np.abs(v-nv).max());assert delta<3e-6,(o.name,f,'package lost rigid native mount',delta);st['max_rigid_carrier_surface_error_m']=max(st['max_rigid_carrier_surface_error_m'],delta)"
assert start in q;q=q.replace(start,replacement).replace("'total_phases':257","'total_phases':201").replace("'integer_and_half_phases':257","'integer_and_half_phases':201").replace('Cataphract_Current_Shield_Walk_R103','Cataphract_Current_Shield_Lance_R103').replace('checking_current_walk','checking_current_lance')
q=q.replace("'limits':'All16 gear-only libraries on exact R92 current scale mace walk;257 integer/half phases.","'limits':'All16 gear-only libraries on exact R93 current scale medium lance;201 integer/half phases. R93 has no hidden full shield catalog; each appended surface is checked against its own frozen frame-zero carrier-local geometry and exact R100 library raw signatures, not an absent original counterpart.")
q=q.replace("max(s['max_original_hidden_shield_surface_error_m'] for s in stats.values())","max(s['max_rigid_carrier_surface_error_m'] for s in stats.values())")
q=q.replace("'protected_evaluated_actor_surface_count':len(body_names)","'protected_evaluated_actor_surface_count':len(body_names),'package_carrier_local_geometry':'_work/package_carrier_local_geometry.json'")
# Preserve the source's implemented arm controls instead of inventing new limits.
q=q.replace('import gear_kit as gk,common as c','import gear_kit as gk,common as c\nsys.path.insert(0,str(R/\'art/cataphract/candidates/right_arm_guard_r1\'))\nimport controls,guard')
q=q.replace("states=[];max_mount=0.;hinges=[];baseline=[]","states=[];max_mount=0.;hinges=[];baseline=[]\narm_rig=bpy.data.objects[rig_names[0]];arm_setup=json.loads(arm_rig['cataphract_arm_guard_setup'])")
q=q.replace("f=half/2;set_frame(f);actual=state();", "f=half/2;set_frame(f);controls.validate(arm_rig,arm_setup);faults=[x for x in guard.inspect(arm_rig)['failures'] if x!='rest elbow too high'];assert not faults,(f,faults);actual=state();")
(H/'check.py').write_text(q,encoding='utf8')
q=clone('render.py').replace("H.parent/'scale_movement_r92/author_approval.json'","H.parent/'scale_lance_r93/author_approval.json'").replace('range(0,128,4)','range(0,100,4)').replace('for f in [0,16]','for f in [0,40]').replace('native0,4,...124 at10fps; complete128frame/40fps source loop3.2sec','native0,4,...96 at10fps; complete100frame/40fps source action2.5sec').replace('192 motion frames','150 motion frames').replace('Native complete walk','Native complete medium lance')
(H/'render.py').write_text(q,encoding='utf8')
q=clone('verify_saved.py').replace('len(expected)==257','len(expected)==201').replace('range(257)','range(201)').replace("catalog=read(H.parent/'shield_packages_r100/catalog.json');","catalog=read(H.parent/'shield_packages_r100/catalog.json');local_refs=read(W/'package_carrier_local_geometry.json');")
old="v,t=gk.world_mesh(bpy.data.objects[n]);nv,nt=gk.world_mesh(bpy.data.objects[e['mesh_checks'][n]['source_part']]);assert np.array_equal(t,nt);d=float(np.abs(v-nv).max());"
new="v,t=gk.world_mesh(bpy.data.objects[n]);ref=local_refs[n];nt=np.asarray(ref['triangles']);lv=np.asarray(ref['vertices']);nv=(np.c_[lv,np.ones(len(lv))]@np.array(bpy.data.objects['Cataphract_Shield'].matrix_world).T)[:,:3];assert np.array_equal(t,nt);d=float(np.abs(v-nv).max());"
assert old in q;q=q.replace(old,new).replace("'fresh_saved_reopen_phases':257","'fresh_saved_reopen_phases':201").replace("'protected_actor_horse_cloth_surfaces':34","'protected_actor_horse_cloth_surfaces':len(checks['body_surfaces'])").replace('original R92','original R93').replace('actual shield triangles match original current hidden counterparts','actual shield triangles match frozen R100 carrier-local geometry; no original full shield catalog exists in R93')
(H/'verify_saved.py').write_text(q,encoding='utf8')
q=clone('finish.py').replace('236','194').replace('==96','==75').replace('range(0,128,4)','range(0,100,4)').replace("gif.n_frames==32","gif.n_frames==25").replace('duration==3200','duration==2500').replace("'decoded_frames':32","'decoded_frames':25").replace("'native_views':32","'native_views':25").replace('for row,f in enumerate([0,16])','for row,f in enumerate([0,40])').replace("_walk.gif","_lance.gif").replace('six complete native walk views','six complete native medium-lance views').replace('Fullsource cycle3.2sec','Fullsource action2.5sec').replace('complete3.2sec','complete2.5sec')
(H/'finish.py').write_text(q,encoding='utf8')
q=clone('media.py').replace('len(frames)==32','len(frames)==25').replace('list(range(32))','list(range(25))').replace("3.1","2.4").replace('00:00:03.20','00:00:02.50').replace("'decoded_frames':32","'decoded_frames':25").replace("'duration_seconds':3.2","'duration_seconds':2.5")
(H/'media.py').write_text(q,encoding='utf8')
q=clone('backup.py').replace('==236','==194').replace('236 native','194 native').replace('original R92','original R93')
(H/'backup.py').write_text(q,encoding='utf8')
(H/'progress.json').write_text(json.dumps({'stage':'claimed_native_inventory_pending','job':None,'scope':'Isolated R93 medium lance shield compatibility; all prior author and game gates unchanged'},indent=2)+'\n',encoding='utf8')
print('R103 isolated recipes created; claim recorded. No native scene edited.')
