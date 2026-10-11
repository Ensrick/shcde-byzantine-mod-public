"""Separate support-centered G recipe; reuse only exact unchanged forward pass."""
from pathlib import Path
O=Path(__file__).resolve().parent
def edit(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
s=(O/'build_f.py').read_text().replace('fitting_manifest_f.json','fitting_manifest_g.json').replace('R150F.blend','R150G.blend')
s=edit(s,'from refine_f import axis as refined_axis','from refine_g import axis as refined_axis\nimport rigid_mount')
s=edit(s,'for row in data[\'records\']:',"for row in data['records']:\n        if row['id']=='standing_aim_0':\n            old=json.loads((O/'fitting_manifest_f.json').read_bytes());records.append(next(r for r in old['sources'] if r['id']==row['id']));continue")
s=edit(s,'refined_axis(row,phase)',"refined_axis(row,phase,json.loads((O/'quarter_refine_g.json').read_bytes())['chosen']['delta'])")
s=edit(s,'guides.append(np.array([bottom,bottom+axis]))','guides.append(np.array([mount,mount+axis]))')
s=edit(s,'rigid_lance.attach(pole,guide,local)','rigid_mount.attach(pole,guide,local,1.85)')
s=edit(s,"'guide':guide.name,'motion':motion","'guide':guide.name,'guide_origin':'support','quarter_refine_g':'quarter_refine_g.json','motion':motion")
(O/'build_g.py').write_text(s,encoding='utf-8')
for name in ('audit','preservation_contract','render','compose','backup','finish'):
    s=(O/(name+'_f.py')).read_text().replace('_f.json','_g.json').replace('native_f','native_g').replace('carry_f.gif','carry_g.gif').replace('frames_f.jpg','frames_g.jpg').replace('turn_f.jpg','turn_g.jpg')
    if name=='audit':
        s=edit(s,"for row in bank['sources']:","for row in bank['sources']:\n        if row['id']=='standing_aim_0':\n            original=json.loads((O/'saved_audit_f.json').read_bytes());passed=next(r for r in original['records'] if r['id']==row['id']);assert passed['pass'] and passed['candidate_sha256']==row['candidate_sha256'] and read.sha(R/row['candidate'])==row['candidate_sha256'];results.append({**passed,'reused_exact_saved_audit':'saved_audit_f.json'});continue")
        s=edit(s,"mount=q[0]+axis*row['motion'][j]['below_support_m']","mount=q[0] if row.get('guide_origin')=='support' else q[0]+axis*row['motion'][j]['below_support_m']")
        s=s.replace("label='f'","label='g'")
    if name=='preservation_contract':
        s=edit(s,"mount=q[0]+axis*row['motion'][0]['below_support_m']","mount=q[0] if row.get('guide_origin')=='support' else q[0]+axis*row['motion'][0]['below_support_m']")
        s=edit(s,"for row in bank['sources']:","for row in bank['sources']:\n        if row['id']=='standing_aim_0':\n            old=json.loads((O/'preservation_contract_f.json').read_bytes());passed=next(r for r in old['records'] if r['id']==row['id']);assert passed['pass'] and passed['candidate_sha256']==row['candidate_sha256'] and read.sha(R/row['candidate'])==row['candidate_sha256'];records.append({**passed,'reused_exact_preservation':'preservation_contract_f.json'});continue")
    if name=='finish':
        s=s.replace("'refined_e.json','native_agreement_c.json'","'refined_e.json','saved_audit_f.json','native_agreement_c.json'")
    (O/(name+'_g.py')).write_text(s,encoding='utf-8')
s=(O/'prepare_commit.py').read_text().replace('fitting_manifest_f.json','fitting_manifest_g.json').replace('R150F RESULT','R150G RESULT').replace('R150F right-shoulder','R150G right-shoulder')
(O/'prepare_commit_g.py').write_text(s,encoding='utf-8')
print('G native source-centred attachment recipes prepared; F failed audit unchanged.')
