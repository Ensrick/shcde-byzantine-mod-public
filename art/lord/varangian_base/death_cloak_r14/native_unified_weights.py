"""Clear copied shell-weight indices before creating physical neckline pins."""
from pathlib import Path
import hashlib
base=Path(__file__).with_name('native_unified.py')
assert hashlib.sha256(base.read_bytes()).hexdigest()=='b2def7b804a098d91f095cd658c6f515ef34d9027c988d18293d07f2b276cc8f'
code=base.read_text()
marker="group=cloth.vertex_groups.new(name='Actual neckline29 only');group.add(pins,1,'REPLACE')"
assert code.count(marker)==1
before="""# Mesh.copy preserves deform-weight indices even when the new object has no
# named groups. Remove the inherited Solidify index on this COPY only.
discard=cloth.vertex_groups.new(name='Discard copied shell weights')
discard.remove(list(range(len(v))));cloth.vertex_groups.remove(discard)
assert not any(vertex.groups for vertex in cloth.data.vertices)
"""
after="""
actual_pins={vertex.index:g.weight for vertex in cloth.data.vertices for g in vertex.groups if g.group==group.index and g.weight>0}
assert set(actual_pins)==set(pins) and all(abs(weight-1)<1e-7 for weight in actual_pins.values())
print('## Unified actual pin weights',len(actual_pins),'of',len(v),flush=True)
"""
code=code.replace(marker,before+marker+'\n'+after)
marker="out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)"
assert code.count(marker)==1;code=code.replace(marker,marker+"\n(out/'effective_recipe.py').write_text(EFFECTIVE_RECIPE)")
EFFECTIVE_RECIPE=code
exec(compile(code,str(base),'exec'),globals())
report.update(actual_pin_weight_count=len(actual_pins),copied_source_weights_cleared=True,effective_recipe_sha256=hashlib.sha256(EFFECTIVE_RECIPE.encode()).hexdigest())
(out/'report.json').write_text(json.dumps(report,indent=2))
