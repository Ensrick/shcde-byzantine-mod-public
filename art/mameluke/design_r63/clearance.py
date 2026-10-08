"""R63b uppercut: rigid saber roll clears its knuckle guard, original clip intact."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent
src=H/'melee.py';code=src.read_text()
old="grip_rel=sabre_rel@grip"
assert code.count(old)==1
code=code.replace(old,"""# R63b: native measured contacts are on the knuckle guard, not the blade.
# The actual bounded rigid-fit probe clears both crossings at -20 degrees.
# Rotate the whole intact saber around the existing grip / blade length axis;
# no hand, finger, wrist, arm, mesh or source motion key is changed.
assert ACTION=='uppercut'
sabre_rel=sabre_rel@Matrix.Translation(grip)@Matrix.Rotation(math.radians(-20),4,'X')@Matrix.Translation(-grip)
grip_rel=sabre_rel@grip""")
assert code.count('D:/CodexArt/shcde-mameluke-design/design_r63')==1
code=code.replace('D:/CodexArt/shcde-mameluke-design/design_r63','D:/CodexArt/shcde-mameluke-design/design_r63b')
code=code.replace("H/f'{ACTION}_{MODE}_checks.json'","H/f'{ACTION}_{MODE}_checks_b.json'")
code=code.replace("O/f'Mameluke_R63_Sabre_{ACTION}_Native.blend'","O/f'Mameluke_R63b_Sabre_{ACTION}_Native.blend'")
if __name__=='__main__':
    (H/'clearance_adapter.json').write_text(json.dumps(dict(source=str(src),source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
        compiled_source_sha256=hashlib.sha256(code.encode()).hexdigest(),
        operation='Uppercut only: constant -20-degree rigid saber roll at original grip; same complete native source motion and original weapon geometry. Separate candidate/output preserves failed contact baseline.'),indent=2))
    exec(compile(code,str(src),'exec'),{'__file__':str(src),'__name__':'r63b_native_review'})
