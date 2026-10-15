"""Greeting sibling imports and unchanged core stages, under its frozen actor clock."""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from case_common import c,PIPE
def stage_recipe(stage):
    c.require(stage in ('prepare','solve','saved_audit'),'Explicit native stage only')
    recipe=PIPE/('audit_saved.py' if stage=='saved_audit' else stage+'_native.py');text=recipe.read_text(encoding='utf-8')
    if stage=='prepare':
        old="    c.write(out / 'RESULTS.json', result)\n    print('R39 prepared actual action'"
        new="    c.require(time.monotonic()-started<600, 'Preparation final signature/hash work exceeded600s; do not certify late completion')\n"+old
        c.require(text.count(old)==1,'Original preparation final deadline insertion no longer exact');text=text.replace(old,new)
    if stage=='saved_audit':
        old="        c.write(out / 'RESULTS.json', result)\n        print('R39 actual saved audit'"
        new="        c.require(time.monotonic()-started<1200, 'Saved audit final proof work exceeded1200s; do not certify late completion')\n"+old
        c.require(text.count(old)==1,'Original saved audit final deadline insertion no longer exact');text=text.replace(old,new)
    if stage=='solve':
        old="        c.write(out / 'SETUP.json', {"
        new="        c.require(abs(cs.bending_stiffness-.012)<1e-8 and abs(settings.self_distance_min-.002)<1e-8, 'Actual bending-only profile readback differs')\n        c.write(out / 'PHYSICS_READBACK.json', {'actual_bending_stiffness': cs.bending_stiffness, 'actual_self_distance_min': settings.self_distance_min, 'allowed_delta': {'bending_stiffness': [.006,.012]}})\n"+old
        c.require(text.count(old)==1,'Original actual physics readback anchor differs');text=text.replace(old,new)
    return recipe,text

def main():
    stage=sys.argv[-2];freeze=Path(sys.argv[-1]);c.require(stage in ('prepare','solve','saved_audit'),'Explicit native stage only')
    import native_common, completed_output
    c.require(Path(native_common.__file__).resolve()==(PIPE/'native_common.py').resolve(), 'Native source helper import differs')
    c.require(Path(completed_output.__file__).resolve()==(PIPE/'completed_output.py').resolve(), 'Native output helper import differs')
    print('R41 actual Blender sibling/core imports passed before actor capture',flush=True)
    if stage!='saved_audit':c.validate_freeze(c.read(freeze))
    from material_readback import verify
    verify()
    recipe,text=stage_recipe(stage)
    # run with original __file__: native sibling/provenance references stay exact.
    namespace={'__file__':str(recipe),'__name__':'__main__'}
    exec(compile(text,str(recipe),'exec'),namespace)
if __name__=='__main__':main()
