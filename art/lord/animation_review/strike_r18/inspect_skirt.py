"""Locate reported skirt pairs; distinguish hanging plates from hidden waist."""
from pathlib import Path
import bpy,json,sys
F=Path(__file__).resolve();ART=F.parents[3];sys.path.insert(0,str(ART/'tools'));import gear_kit as gk
ROOT=Path('D:/CodexArtBackups/lord-attack-r18/complete_diagonal');records=[]
skirt=bpy.data.objects['Lord_R12_Articulated_Lamellar_Skirt'];legs=bpy.data.objects['Male_Peasant_Legs'];torso=bpy.data.objects['Lord_R14_Lamellar_Torso']
for f in range(109):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();v,t=gk.world_mesh(skirt);pairs=gk.world_bvh(skirt).overlap(gk.world_bvh(legs));ids=sorted(set(a for a,b in pairs));centers=v[t[ids]].mean(axis=1).tolist() if ids else []
 tv,tt=gk.world_mesh(torso);row=dict(frame=f,pairs=pairs,skirt_faces=ids,centroids=centers,torso_bounds=[tv.min(axis=0).tolist(),tv.max(axis=0).tolist()]);records.append(row)
 if f%12==0:print('## skirt diagnostic',json.dumps(row),flush=True)
(ROOT/'skirt_diagnostic.json').write_text(json.dumps(records,indent=2))
