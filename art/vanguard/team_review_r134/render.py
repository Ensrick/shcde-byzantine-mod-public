"""R133 identical light/camera/source, with one bounded material correction."""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import materials
p=H.parent/'team_review_r133/render.py';s=p.read_text(encoding='utf-8')
anchor='paint.set_pattern(pattern);paint.set_team(None)'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+"\noriginal_materials={m.name:checks.material_hash(m) for m in bpy.data.materials}\nbrightness_changes=materials.apply()")
anchor="assert checks.sha(p)==row['sha256']\nout="
assert s.count(anchor)==1
s=s.replace(anchor,"assert all(checks.material_hash(bpy.data.materials[n])==h for n,h in original_materials.items())\n"+anchor)
s=s.replace("'state':'PROPOSED palette brightness review; unchanged neutral brightness, no export/install'","'state':'PROPOSED reduced team brightness, no export/install','brightness_changes':brightness_changes,'original_materials_preserved':True")
s=s.replace('R133 NEUTRAL AND MASK REVIEW COMPLETE','R134 DARKER TEAM REVIEW COMPLETE')
exec(compile(s,str(p),'exec'),{'__file__':str(p),'__name__':'__main__','materials':materials})
