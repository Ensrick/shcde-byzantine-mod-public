"""Save and reopen the material candidate, comparing named protected components."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
source=(HERE/'render.py').read_text(encoding='utf-8').split('    views=[')[0]
source=source.replace("native=OUT.parent/'Sentinel_Team_Depth_R65.blend'", "native=OUT.parent/'Sentinel_Team_Depth_R65_v4.blend'")
tail='''
    before=native_info['protected']
    bpy.ops.wm.open_mainfile(filepath=str(native))
    after=preserve.fingerprint()
    difference={kind:{'missing':sorted(set(before['components'][kind])-set(after['components'][kind])),'added':sorted(set(after['components'][kind])-set(before['components'][kind])),'changed':[name for name in before['components'][kind] if name in after['components'][kind] and before['components'][kind][name]!=after['components'][kind][name]]} for kind in before['components']}
    print('REOPEN DIFF',difference,flush=True)
    (OUT.parent/'native_difference.json').write_text(json.dumps({'before':before,'after':after,'difference':difference},indent=2)+'\\n')
    assert all(not any(d.values()) for d in difference.values())
    render=json.loads((HERE/'render_checks.json').read_text())
    render['native'].update(candidate=str(native),candidate_sha256=hashlib.sha256(native.read_bytes()).hexdigest(),protected=after)
    (HERE/'render_checks.json').write_text(json.dumps(render,indent=2)+'\\n')
    summary={k:v for k,v in after.items() if k!='components'}
    (HERE/'native_checks.json').write_text(json.dumps({'reopened':True,'candidate_sha256':render['native']['candidate_sha256'],'protected':summary,'named_component_differences':difference,'retention':'Unused imported objects and legacy stored actions retain fake users; no data dropped by native save.','scope':'Full geometry/UV/weights, rest/pose, stored keyframes and packed artwork match before and after native save/reopen.'},indent=2)+'\\n')
    break
'''
exec(compile(source+tail,str(HERE/'render.py'),'exec'))
