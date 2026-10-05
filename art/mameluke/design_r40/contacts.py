"""Static actual-surface kit audit, excluding intentional case/bow enclosure."""
import bpy,json,sys,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/shared_gear/recurve_bow')]
import gear_kit as gk,recurve_bow as rb
m=json.loads((H/'manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=m['candidate'])
rb.MODEL_BLEND=Path(m['native_bow_source']);rb.MODEL_DATA=Path(m['native_bow_data']);rb.use_model(bpy.data.objects[m['bow_object']],'bow','cavalry')
bpy.context.view_layer.update()
targets=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and
         (o.name=='Mameluke_Dark_Metal_Lamellar_R8' or o.name=='Mameluke_Seljuk_Eagle_Shield_R28' or
          'Quarter_Armor' in o.name or 'Horse' in o.name or 'horse' in o.name)]
props=[bpy.data.objects[n] for n in (m['bow_object'],'Mameluke_R38_BR_Riding_Quiver','Mameluke_R38_Curved_Leather_Bow_Case','Mameluke_R38_Matching_Sabre_Scabbard')]
trees=gk.FrameTrees();pairs={}
for p in props:
    pairs[p.name]={t.name:trees.overlap(p,t) for t in targets}
result={'candidate_sha256':hashlib.sha256(Path(m['candidate']).read_bytes()).hexdigest(),
        'triangle_overlap_pairs':pairs,'coverage':'Static visible main torso, shield, horse and quarter barding. Excludes intentional bow/case enclosure and suspension at sash. Does not cover complete motion.'}
(H/'contacts.json').write_text(json.dumps(result,indent=2));print('## R40 static kit contacts',json.dumps(pairs),flush=True)

assert all(v==0 for row in pairs.values() for v in row.values()), pairs
