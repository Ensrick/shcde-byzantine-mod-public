"""Reuse the owned-row, private-index recorder; leave all foreign versions intact."""
from pathlib import Path
H=Path(__file__).resolve().parent;source=H.parent/'shoulder_follow/record.py';code=source.read_text(encoding='utf8');start=code.index('note=(');end=code.index('\ndata=read(',start)
note=(' 2026-10-14 R115 clasp seating: author clarifies cloak clasp rests oddly/not flat after mostly-fixed shoulder F; no blanket source approval. '
      'Separate native Cd1f907d3 seats the unchanged64mm face on49 actual armor anchors and reduces excessive disk depth12mm to4mm. '
      'Original F27-vertex shoulder repair, all other meshes/UV/materials/rig/actions/fists/cuffs/native cloth retained. '
      'Complete saved401-quarter-frame contacts and three-view material self-review in art/cataphract/production/r115/clasp_seating. '
      'Author C review, remaining source propagation and complete first one-appearance/both-weapons game build pending; game unchanged.')
code=code[:start]+'note='+repr(note)+'\n'+code[end:]
old='art(cataphract): correct hip-bound shoulder trim on forward thrust';assert code.count(old)==1;code=code.replace(old,'art(cataphract): seat and flatten cloak clasp against armor')
exec(compile(code,str(source),'exec'),{'__file__':str(H/'record.py'),'__name__':'__main__'})
