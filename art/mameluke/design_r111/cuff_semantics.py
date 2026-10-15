"""Separate the author's restored original glove-base underlay from exposed palm/fingers."""
import inspect
from core import *
RESTORED=set(read('design_r101/real_wrist_mesh_delta.json')['restored_mask_vertices'])
assert len(RESTORED)>50
text=inspect.getsource(old.cuff_contacts)
needle='original_hand_faces={p.index for p in hand.data.polygons if all(i in kept for i in p.vertices)}'
assert text.count(needle)==1
replacement='original_hand_faces={p.index for p in hand.data.polygons if all(i in kept for i in p.vertices) and not (set(p.vertices) & RESTORED)}'
env=dict(old.cuff_contacts.__globals__,RESTORED=RESTORED)
exec(compile(text.replace(needle,replacement),'R111_original_wrist_underlap_classifier','exec'),env)
measured=env['cuff_contacts']
def contacts(scope):
    raw=old.cuff_contacts(scope);surface=measured(scope)
    for n,row in surface.items():
        row['original_weight_based_hand_crossings']=raw[n]['exposed_hand_crossings']
        row['restored_glove_base_underlap_crossings']=raw[n]['exposed_hand_crossings']-row['exposed_hand_crossings']
        assert row['restored_glove_base_underlap_crossings']>=0
        row['semantic_boundary']='Only original R101 restored/masked wrist-underlay faces excluded from exposed hand. Original palm/finger selector retained otherwise; raw crossing counts preserved.'
    return surface
