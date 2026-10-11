from pathlib import Path
O=Path(__file__).resolve().parent
c=(O/'build_final.py').read_text().replace('body_sling_l as sling','body_sling_clean as sling').replace('fitting_manifest_final.json','fitting_manifest_clean.json').replace('_Body_Sling_R152B.blend','_Body_Sling_R152C.blend').replace("'sling_recipe':'body_sling_l.py'","'sling_recipe':'body_sling_clean.py'")
(O/'build_clean.py').write_text(c)
c=(O/'probe_b.py').read_text().replace('body_sling_b as sling','body_sling_clean as sling').replace('R152B PROBE','R152 CLEAN PROBE').replace("O/'probe_b.json'","O/'probe_clean.json'")
(O/'probe_clean.py').write_text(c)
for name in ('validate_final','render_final','render_proof_final'):
 c=(O/(name+'.py')).read_text().replace('fitting_manifest_final.json','fitting_manifest_clean.json').replace('body_sling_l as body_sling','body_sling_clean as body_sling').replace('_final.json','_clean.json').replace('native_final','native_clean').replace('close_final','close_clean')
 (O/(name.replace('_final','_clean')+'.py')).write_text(c)
for name,action in [('forward','standing_aim_0'),('rear','standing_aim_4')]:
 (O/('validate_'+name+'_clean.py')).write_text("from pathlib import Path\nACTION="+repr(action)+"\nexec(compile((Path(__file__).resolve().parent/'validate_clean.py').read_text(),str(Path(__file__).resolve().parent/'validate_clean.py'),'exec'))\n")
c=(O/'compose_final.py').read_text().replace('render_manifest_final.json','render_manifest_clean.json').replace('_body_sling.gif','_body_sling_clean.gif').replace('_all_frames.jpg','_all_frames_clean.jpg').replace('_rest_turn.jpg','_rest_turn_clean.jpg').replace('layout_manifest.json','layout_manifest_clean.json')
(O/'compose_clean.py').write_text(c)
c=(O/'render_proof_clean.py').read_text().replace("O/'proof_manifest.json'","O/'proof_manifest_clean.json'");(O/'render_proof_clean.py').write_text(c)
c=(O/'compose_proof.py').read_text().replace('proof_manifest.json','proof_manifest_clean.json').replace('_sling_close.jpg','_sling_close_clean.jpg').replace('proof_layout.json','proof_layout_clean.json');(O/'compose_proof_clean.py').write_text(c)
