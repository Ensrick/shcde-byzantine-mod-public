"""Explicit sibling imports and original stage recipe, under the R40 contract."""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from case_common import c,PIPE
def main():
    stage=sys.argv[-2];freeze=Path(sys.argv[-1]);c.require(stage in ('prepare','solve','saved_audit'),'Explicit native stage only')
    import native_common, completed_output
    c.require(Path(native_common.__file__).resolve()==(PIPE/'native_common.py').resolve(), 'Native source helper import differs')
    c.require(Path(completed_output.__file__).resolve()==(PIPE/'completed_output.py').resolve(), 'Native output helper import differs')
    print('R40 actual Blender sibling/core imports passed before actor capture',flush=True)
    if stage!='saved_audit':c.validate_freeze(c.read(freeze))
    from material_readback import verify
    verify()
    recipe=PIPE/('audit_saved.py' if stage=='saved_audit' else stage+'_native.py');text=recipe.read_text(encoding='utf-8')
    if stage=='prepare':
        old="    c.write(out / 'RESULTS.json', result)\n    print('R39 prepared actual action'"
        new="    c.require(time.monotonic()-started<600, 'Preparation final signature/hash work exceeded600s; do not certify late completion')\n"+old
        c.require(text.count(old)==1,'Original preparation final deadline insertion no longer exact');text=text.replace(old,new)
    if stage=='saved_audit':
        old="        c.write(out / 'RESULTS.json', result)\n        print('R39 actual saved audit'"
        new="        c.require(time.monotonic()-started<1200, 'Saved audit final proof work exceeded1200s; do not certify late completion')\n"+old
        c.require(text.count(old)==1,'Original saved audit final deadline insertion no longer exact');text=text.replace(old,new)
    # run with original __file__: native sibling/provenance references stay exact.
    namespace={'__file__':str(recipe),'__name__':'__main__'}
    exec(compile(text,str(recipe),'exec'),namespace)
if __name__=='__main__':main()
