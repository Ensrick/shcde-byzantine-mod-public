"""Pinned original production renderer plus uniformly mounted triangular gear.

Run one paint per process. Preserve source body/hand/action bytes. All new gear
participates in actual production geometry, shadows, masks and facing renders.
"""
import hashlib, sys
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
import triangle_patterns

original=H.parent/'game_ready_r135/render.py'
assert hashlib.sha256(original.read_bytes()).hexdigest()=='739c7117f749f31beb7b2b16805d05a1f576da6477709b546b68926c713cd4ba'
if '--group' in sys.argv and sys.argv[sys.argv.index('--group')+1]=='dig':
    sys.path.insert(0,str(H.parent/'game_ready_r137'))
    import render_dig
    text=render_dig.adapted()
    # Its source-relative H expression expects the R137 adapter's filename.
    filename=H.parent/'game_ready_r137/render_dig.py'
else:
    text=original.read_text()
    filename=original

changes=[
 ("samples=g['samples'][:1] if a.smoke else g['samples'];receipts=[];geometry_cache={};cache_checks=[]",
  "assert len(patterns)==1;triangle_gear=triangle_patterns.install(patterns[0]['key'],bpy.data.objects['Vanguard_Kite_Shield']);triangle_objects=set(triangle_gear.objects.values());samples=g['samples'][:1] if a.smoke else g['samples'];receipts=[];geometry_cache={};cache_checks=[]"),
 ("or any(c.name.startswith('Vanguard_R129_Spathion') for c in o.users_collection)",
  "or any(c.name.startswith('Vanguard_R129_Spathion') for c in o.users_collection) or o in triangle_objects"),
 ("scene.frame_set(math.floor(frame),subframe=frame%1)",
  "scene.frame_set(math.floor(frame),subframe=frame%1);triangle_gear.refresh()"),
 ("scene.frame_set(math.floor(rec['source_frame']),subframe=rec['source_frame']%1);table.rotation_euler.z=math.radians((3-rec['facing'])*45)",
  "scene.frame_set(math.floor(rec['source_frame']),subframe=rec['source_frame']%1);triangle_gear.refresh();table.rotation_euler.z=math.radians((3-rec['facing'])*45)"),
 ("saved=paint.apply_mask(visible)","saved=triangle_patterns.apply_mask(visible)"),
 ("'schema':'preview_unit_raw/1','unit':'Vanguard'",
  "'schema':'preview_unit_raw/1','shield_shape':'triangular','uniform_shield_fit_sha256':triangle_patterns.base.FIT_SHA,'unit':'Vanguard'")]
for old,new in changes:
    assert text.count(old)==1,('Changed original production contract',old)
    text=text.replace(old,new)
exec(compile(text,str(original),'exec'),{
    '__file__':str(filename),'__name__':'__main__','triangle_patterns':triangle_patterns})
