from pathlib import Path
O=Path(__file__).resolve().parent
c=(O/'finish_final.py').read_text().replace('fitting_manifest_final.json','fitting_manifest_clean.json').replace('_final.json','_clean.json').replace('layout_manifest.json','layout_manifest_clean.json').replace('proof_layout.json','proof_layout_clean.json').replace('SELF_REVIEW.json','SELF_REVIEW.json')
(O/'finish_clean.py').write_text(c)
c=(O/'prepare_commit_final.py').read_text().replace('saved_audit_final.json','saved_audit_clean.json').replace('fitting_manifest_final.json','fitting_manifest_clean.json').replace('Two B candidates','Two C candidates')
(O/'prepare_commit_clean.py').write_text(c)
