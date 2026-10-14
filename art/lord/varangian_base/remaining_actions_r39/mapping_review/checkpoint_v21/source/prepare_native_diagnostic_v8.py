"""Create a fresh V8 observer; preserve the frozen V7 writer and receipt."""
from pathlib import Path
import json,hashlib,ast
OWN=Path(__file__).resolve().parent
def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
old_freeze=OWN/'OVERHEAD_V7_FREEZE.json';frozen=json.loads(old_freeze.read_text())
for path,expected in frozen['sha256'].items():assert sha(path)==expected,('Frozen V7 dependency changed',path)
source=OWN/'build_overhead_v7.py';text=source.read_text()
replacement={
    "OWN/'OVERHEAD_V7_FREEZE.json'":"OWN/'OVERHEAD_V8_FREEZE.json'",
    "str(OWN.parent/'existing_actions')]":"str(OWN.parent/'existing_actions'),str(OWN)]",
    "    guard0=source_guard(rig,rawarm,reset);clavicle0=check_clavicles(rig,profile)":
    "    guard0=source_guard(rig,rawarm,reset);clavicle0=check_clavicles(rig,profile)\n    from capture_native_provenance import capture\n    provenance=capture(out/'source_provenance',SOURCE,SOURCE_SHA,[o['name'] for o in geometry['objects']])",
    "guard0=guard0,clavicle0=clavicle0,actual_surfaces=str(capture_file)":
    "guard0=guard0,clavicle0=clavicle0,source_provenance=str(out/'source_provenance/SOURCE_PROVENANCE.json'),source_provenance_sha256=sha(out/'source_provenance/SOURCE_PROVENANCE.json'),actual_surfaces=str(capture_file)"
}
for a,b in replacement.items():assert text.count(a)==1,('Ambiguous derivation',a);text=text.replace(a,b)
builder=OWN/'build_overhead_v8.py';freeze=OWN/'OVERHEAD_V8_FREEZE.json'
assert not builder.exists() and not freeze.exists(),'Fresh derived V8 package required'
ast.parse(text);builder.write_text(text,encoding='utf-8')
paths=[builder,OWN/'capture_native_provenance.py',Path(__file__),old_freeze]
for p in paths:
    if p.suffix=='.py':ast.parse(p.read_text())
result=dict(frozen)
result.update(status='FROZEN V8 COMPLETE NATIVE DIAGNOSTIC WITH ORIGINAL PROVENANCE; UNLAUNCHED, root exclusive grant required',
              parent_v7_freeze_sha256=sha(old_freeze),parent_v7_builder_sha256=sha(source),
              sha256={**frozen['sha256'],**{p.as_posix():sha(p) for p in paths}},
              changes='V7 native checks unchanged. Read-only original source raw/evaluated material/polygon/weight/source-index/root-binding provenance captured before any pose mutation. No source attributes are added. Generated/masked mapping remains unknown; known topology-preserving stacks require exact actual topology/material identity.',
              limitations='AST/dependency checks only. No native execution, source/candidate local depth/visible seam classification, cloth, eight-view movies, complete author approval or export yet.')
freeze.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print('FROZEN',freeze,sha(freeze),'builder',sha(builder),'dependencies',len(result['sha256']))
