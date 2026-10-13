from pathlib import Path
O=Path(__file__).resolve().parent
s=(O/'finish.py').read_text(encoding='utf-8')
s=s.replace('build_A.json','build_B.json').replace('saved_audit.json','saved_audit_B.json').replace('==251','==481').replace("'sample_count':251","'sample_count':481")
s=s.replace('native_render.json','native_render_B.json').replace("+'.gif'","+'_B.gif'").replace("+'_decoded.jpg'","+'_decoded_B.jpg'").replace('forward_shoot_close_phases.jpg','forward_shoot_close_phases_B.jpg')
s=s.replace('captured_gear_A.npz','captured_gear_B.npz').replace('approved_sling_reference.npz','approved_sling_reference_B.npz')
s=s.replace("assert audit['original_preservation']", "assert audit['numeric_carry_pass'],'Do not deliver a body-crossing candidate';assert audit['original_preservation']")
(O/'finish_B.py').write_text(s,encoding='utf-8')
print('B completion gate prepared; run only after all native sheets inspected.')
