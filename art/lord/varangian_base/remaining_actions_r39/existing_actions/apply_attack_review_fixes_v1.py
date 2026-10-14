"""Apply independent pre-freeze review fixes to the unlaunched new writer."""
import ast
import hashlib
import json
from pathlib import Path

own = Path(__file__).resolve().parent
writer = own / 'build_attack_diagnostic_v1.py'
before = hashlib.sha256(writer.read_bytes()).hexdigest()
assert before == '1b925916c36a3d6378d4b4d121da0514860768e0117ea32aae4c835a50b8b4ab'
text = writer.read_text()
old = """                    if name in source_attachment_pairs:
                        bad.append(dict(kind='unclassified_source_attachment_contact',object=name,pairs=[list(q) for q in pairs]))
                        attachment_records.append(attachment_witness(arm,target,pairs,surfaces))
                    else:bad.append(dict(kind='critical_unclassified_arm_body_contact',object=name,pairs=[list(q) for q in pairs]))"""
new = """                    if name in source_attachment_pairs:
                        original_pairs={tuple(q) for q in source_attachment_pairs[name]}
                        retained=[list(q) for q in pairs if tuple(q) in original_pairs]
                        novel=[list(q) for q in pairs if tuple(q) not in original_pairs]
                        if retained:bad.append(dict(kind='unclassified_source_attachment_contact',object=name,pairs=retained))
                        if novel:bad.append(dict(kind='critical_new_contact_outside_original_attachment_pairs',object=name,pairs=novel))
                        attachment_records.append(attachment_witness(arm,target,pairs,surfaces))
                    else:bad.append(dict(kind='critical_unclassified_arm_body_contact',object=name,pairs=[list(q) for q in pairs]))"""
assert text.count(old) == 1
text = text.replace(old, new)
old = '            witnesses.append(dict(arm_triangle=int(ai),body_triangle=int(bi),arm_polygon=int(a_meta[\'polygons\'][ai]),body_polygon=int(b_meta[\'polygons\'][bi]),'
new = '            witnesses.append(dict(attachment_pair_scope=\'ORIGINAL source pair; still unclassified\' if [int(ai),int(bi)] in source_attachment_pairs.get(arm+\'/\'+target,[]) else \'NOVEL pair outside original scope; critical refusal\',arm_triangle=int(ai),body_triangle=int(bi),arm_polygon=int(a_meta[\'polygons\'][ai]),body_polygon=int(b_meta[\'polygons\'][bi]),'
assert text.count(old) == 1
text = text.replace(old, new)
text = text.replace("'REJECTED UNCLASSIFIED CONTACTS; NO ARM KEYS OR NATIVE SAVE'",
                    "'STRICT PRODUCTION REFUSED: unclassified contacts; diagnostic continuation subject to all critical gates'")
text = text.replace('Source seam contacts are recorded unclassified and block saving.',
                    'Exact original source attachment triangle pairs stay unclassified and block production; novel triangle pairs and all other critical violations block even diagnostic save.')
text = text.replace('All 181 actual native poses are checked before arm/prop keys.\nUnclassified actual intersections reject saving.',
                    'Every177 or181 actual native pose is checked before arm/prop keys.\nCritical intersections reject all saving; exact source attachment triangle pairs\nremain unclassified and may permit an explicitly unaccepted preview only.')
ast.parse(text)
writer.write_text(text, encoding='utf-8')
receipt = own / 'ATTACK_DIAGNOSTIC_V1_REVIEW_FIXES.json'
assert not receipt.exists()
receipt.write_text(json.dumps(dict(status='APPLIED independent pre-freeze fixes; no native launch or acceptance',
      writer=str(writer), initial_prepared_writer_sha256=before, reviewed_writer_sha256=hashlib.sha256(writer.read_bytes()).hexdigest(),
      patch_recipe=str(Path(__file__).resolve()), patch_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
      changes='Use exact original triangle-pair membership rather than broad object-pair eligibility; all novel pairs remain critical refusals. Keep witnesses for both categories with explicit scope. Clarify PREKEY production refusal versus possible separately authorized unaccepted diagnostic save. Original matrix/physical/model/anatomy thresholds unchanged.'), indent=2)+'\n', encoding='utf-8')
print(writer, hashlib.sha256(writer.read_bytes()).hexdigest(), flush=True)
