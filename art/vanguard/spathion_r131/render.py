"""Reuse R130 frozen-source checks/cameras, but show only equipped views."""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
import fit as correction
p=H.parent/'spathion_r130/render.py';s=p.read_text()
anchor="    cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());"
assert s.count(anchor)==1
s=s.replace(anchor,"    attachment=correction.apply()\n    native=a.out/(kit+'_r131.blend');bpy.ops.wm.save_as_mainfile(filepath=str(native),compress=True)\n"+anchor)
start=s.index('    # Isolated geometry, same transform/materials;')
end=s.index('    restore()',start)
s=s[:start]+'''    if kit=='rest_sword':
        center,size=bounds(drawn)
        for name,direction in [('drawn_front',(0,1,-.1)),('drawn_outer_side',(1,.2,-.1)),('drawn_rear',(.5,-1,-.1))]:
            render(name,center,direction,size*1.15)
        grip=bpy.data.objects['Drawn_Continuous_rounded_grip_and_pommel'];center,_=bounds([grip,bpy.data.objects['Drawn_Short_straight_quillons']])
        render('drawn_grip',center,(.65,1,-.23),.42,(1200,1200))
'''+s[end:]
old="assert all(checks.digest([list(v) for v in bpy.data.objects[n].matrix_basis])==h for n,h in bases.items())"
assert s.count(old)==1
s=s.replace(old,"assert all(checks.digest([list(v) for v in bpy.data.objects[n].matrix_basis])==h for n,h in bases.items() if n!=attachment['root'])")
old="receipts.append(dict(kit=kit,source=row,"
assert s.count(old)==1
s=s.replace(old,"receipts.append(dict(kit=kit,source=row,attachment=attachment,native_candidate=str(native),native_sha256=checks.sha(native),")
s=s.replace('geometry_rigs_transforms_source_bytes_preserved=True','geometry_rigs_other_transforms_source_bytes_preserved=True')
s=s.replace('R130 UNOBSTRUCTED EQUIPMENT REVIEW COMPLETE','R131 EQUIPPED CLEARANCE REVIEW COMPLETE')
exec(compile(s,str(p),'exec'),{'__file__':str(p),'__name__':'__main__','correction':correction})
