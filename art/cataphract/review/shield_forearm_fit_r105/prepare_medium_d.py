"""Create fresh owned D checks/renderers without overwriting C evidence."""
from pathlib import Path
H=Path(__file__).resolve().parent
src=(H/'check_medium.py').read_text(encoding='utf8')
src=src.replace("H/'medium_receipt.json'","H/'medium_d_receipt.json'").replace("H/'medium_checks.json'","H/'medium_d_checks.json'")
src=src.replace("assert actual==expected[half],(f,'Protected original actor/motion changed')", """rein_name=rec['rein_route']['object'];ref=dict(expected[half]);actual.pop(rein_name);ref.pop(rein_name)
 assert actual==ref,(f,'Protected original actor/motion changed')
 rv,rt=surfaces[rein_name];baseline=baseline_reins[half];ids=list(range(290))+list(range(556,564))
 out['rein_anchored_and_opposite_errors_m'].append(float(np.max(np.abs(rv[ids]-baseline[ids]))))
 targets={n:q for n,q in surfaces.items() if n not in [rein_name,'Cataphract_R10_Team_Leather_Bridle','Cataphract_R6_Curved_Pommel']}
 q=contacts(rv,rt,targets)
 if q:out['rein_body_crossings'].append({'frame':f,'crossings':q})""")
src=src.replace("def contacts(v,t,surfaces):", "baseline_path=R/rec['rein_route']['baseline_eval'];assert c.sha(baseline_path)==rec['rein_route']['baseline_eval_sha256'];baseline_reins=np.load(baseline_path)['world'];assert len(baseline_reins)==201\nout.update(rein_anchored_and_opposite_errors_m=[],rein_body_crossings=[])\n\ndef contacts(v,t,surfaces):")
src=src.replace("==v for n,v in rec['original_meshes'].items())", "==v for n,v in rec['original_meshes'].items() if n not in rec['declared_changed_meshes']);assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['declared_changed_meshes'].items())")
src=src.replace("out['limits']=", "assert max(out['rein_anchored_and_opposite_errors_m'])<2e-6;assert not out['rein_body_crossings'];assert not out['hard_board_crossings']\nout['limits']=")
src=src.replace('original rider/horse/fist/weapon/cloth exact', 'original rider/horse/fist/weapon/cloth exact except declared loose rein; opposite rein and eight endpoint rings checked explicitly')
src=src.replace('## R105C','## R105D')
dest=H/'check_medium_d.py';assert not dest.exists();dest.write_text(src,encoding='utf8')
src=(H/'render_medium.py').read_text(encoding='utf8').replace("H/'medium_receipt.json'","H/'medium_d_receipt.json'").replace("==v for n,v in rec['original_meshes'].items())", "==v for n,v in rec['original_meshes'].items() if n not in rec['declared_changed_meshes']);assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['declared_changed_meshes'].items())").replace('## R105C','## R105D')
dest=H/'render_medium_d.py';assert not dest.exists();dest.write_text(src,encoding='utf8')
print('R105D checks and renderer prepared')
