"""Reuse the exercised review/preservation path; change only scoped round labels."""
from pathlib import Path
import ast
H=Path(__file__).resolve().parent;P=H.parent/'design_r109'
for name in ['preview.py','compose.py','record_review.py','finalize.py']:
    text=(P/name).read_text(encoding='utf-8').replace('r109','r110').replace('R109','R110')
    text=text.replace('slow riding','full-speed riding').replace('slow-riding','full-speed riding').replace('Slow_Riding','Full_Speed_Riding').replace('walking gait','galloping gait')
    if name=='preview.py':
        needle="else:target=[0,-.3,1.6 if p['loadout']=='lance' else 1.15];direction=VIEWS[view];ortho=4.5 if p['loadout']=='lance' else 3.35"
        assert text.count(needle)==1
        text=text.replace(needle,"else:\n            bb=np.array(p['complete_equipped_bounds']);target=bb.mean(0).tolist();direction=VIEWS[view]\n            corners=[Vector((x,y,z)) for x in bb[:,0] for y in bb[:,1] for z in bb[:,2]]\n            fit.old.gk.aim_camera(cam,target,direction,1);bpy.context.view_layer.update()\n            points=np.array([list(cam.matrix_world.inverted()@v) for v in corners]);ortho=float(max(np.ptp(points[:,0]),np.ptp(points[:,1]))*1.16)")
    if name=='finalize.py':
        text=text.replace('Full-speed riding on current outfits, then combat/bow/death and full variants; see CURRENT_CHECKLIST.md.','Current-outfit combat, bow/death banks and full variants; see CURRENT_CHECKLIST.md.')
    text=text.replace('Original covered forearm/lining overlaps and scale underarm opening','Original covered forearm/lining overlaps, scale underarm opening and original gallop rear seam')
    ast.parse(text);out=H/name;assert not out.exists();out.write_text(text,encoding='utf-8')
print('R110 native production renderer/full-GIF review/backup recipes prepared from exercised R109 path.')
