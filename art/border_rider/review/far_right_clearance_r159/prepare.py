"""Clone frozen recipes with explicit guarded replacements into owned output."""
import ast,hashlib,json
from pathlib import Path
O=Path(__file__).resolve().parent; R=O.parents[3]
S=R/'art/border_rider/review/directional_back_slide_r158'
selection=json.loads((O/'selection.json').read_bytes()); assert selection['amount']==.34
def replace(text,old,new,count=1):
    assert text.count(old)==count,(old,text.count(old));return text.replace(old,new)
dependencies={}
for original,dest in [('build_standing_aim_3_J.py','build.py'),('audit_standing_aim_3_J.py','audit.py'),('render_standing_aim_3_J.py','render.py'),('compose.py','compose.py')]:
    source=(S/original).read_text();dependencies[(S/original).relative_to(R).as_posix()]=hashlib.sha256((S/original).read_bytes()).hexdigest()
    source=source.replace('standing_aim_3_J','A').replace('R158_','R159_').replace('R158J','R159A').replace('## R158','## R159')
    if dest=='build.py':
        source=replace(source,"O/'case.json'","R/'art/border_rider/review/directional_back_slide_r158/case.json'")
        source=replace(source,"rear_slide=.15*", "rear_slide=float(json.loads((O/'selection.json').read_bytes())['amount'])*")
        source=replace(source,'one whole-action rearward slide driven by torso turn','one enlarged whole-action rearward slide driven by torso turn')
        source=replace(source,"'method':'Anatomical torso back contact throughout turn;", "'method':'Author-requested greater far-right clearance; anatomical torso back trajectory throughout turn;")
    if dest=='compose.py':
        source=replace(source,"variant = sys.argv[1] if len(sys.argv) > 1 else 'B'","variant = sys.argv[1] if len(sys.argv) > 1 else 'A'")
        source=replace(source,"O / ('native_render_' + ident + '_' + variant + '.json')","O / 'native_render_A.json'")
    ast.parse(source); target=O/dest;assert not target.exists();target.write_text(source,encoding='utf-8')
(O/'frozen_recipe_dependencies.json').write_text(json.dumps(dependencies,indent=2)+'\n')
print('Prepared builder, saved audit, native renderer and compositor. Original sources untouched.')
