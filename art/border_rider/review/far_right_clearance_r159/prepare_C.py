"""Separate C candidate; protect failed A and all approved source banks."""
import ast,json
from pathlib import Path
O=Path(__file__).resolve().parent
choice=json.loads((O/'selection_C.json').read_bytes());assert choice['amount']==.34 and choice['lateral']==.30
for source_name,target_name in [('build.py','build_C.py'),('audit.py','audit_C.py'),('render.py','render_C.py'),('compose.py','compose_C.py'),('finalize.py','finalize_C.py')]:
    text=(O/source_name).read_text()
    for a,b in [('build_A','build_C'),('saved_audit_A','saved_audit_C'),('native_render_A','native_render_C'),('back_support_recipe_A','back_support_recipe_C'),('captured_gear_A','captured_gear_C'),('approved_sling_reference_A','approved_sling_reference_C'),('R159A.blend','R159C.blend'),('render_A','render_C')]:text=text.replace(a,b)
    if source_name=='build.py':
        assert text.count("O/'selection.json'")==1;text=text.replace("O/'selection.json'","O/'selection_C.json'")
        old='np.array([0.,rear_slide,0.])';assert text.count(old)==1
        text=text.replace(old,"np.array([float(json.loads((O/'selection_C.json').read_bytes())['lateral'])*math.sin(min(abs(math.radians(yaw)),math.pi)/2)**2,rear_slide,0.])")
        text=text.replace('one enlarged whole-action rearward slide driven by torso turn','one enlarged whole-action rearward-and-lateral slide driven by torso turn')
    if source_name=='audit.py':
        old="'BR_R89_Display_Male_Peasant_Arms'};";assert text.count(old)==1
        text=text.replace(old,"'BR_R89_Display_Male_Peasant_Arms','BR_R89_Display_BR_Bow'};")
    if source_name=='compose.py':text=text.replace("else 'A'","else 'C'")
    if source_name=='finalize.py':
        text=text.replace("'_A.gif'","'_C.gif'").replace("'_decoded_A.jpg'","'_decoded_C.jpg'").replace('close_phases_A.jpg','close_phases_C.jpg')
        text=text.replace("'round':'R159A'","'round':'R159C'").replace("P+'/selection.json'","P+'/selection_C.json'").replace("P+'/probe.json'","P+'/probe_C.json'")
        text=text.replace('increased from0.15 to0.34m at upper guide reference','increased from0.15 to0.34m rearward with0.30m lateral travel at upper guide reference')
        text=text.replace('A remains a failed trial.','Candidate remains a failed trial.')
        assert text.count("assert review['complete_decoded_sheets_opened']")==1
        text=text.replace("assert review['complete_decoded_sheets_opened']","assert review['variant']=='C'\nassert review['complete_decoded_sheets_opened']")
        # Include failed A raw receipt in the private archive as well.
        old="as z:z.write(O/'build_C.json','build_C.json')";assert text.count(old)==1
        text=text.replace(old,"as z:\n    z.write(O/'build_C.json','build_C.json')\n    z.write(O/'build_A.json','build_A.json')")
        text=text.replace("'raw_local_only':['build_C.json']","'raw_local_only':['build_A.json','build_C.json']")
    ast.parse(text);dest=O/target_name;assert not dest.exists();dest.write_text(text)
print('Prepared separate C builder, ten-part hard guard, native renderer and protected finalizer.')
