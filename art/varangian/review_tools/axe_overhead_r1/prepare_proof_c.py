from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'proof_b.py').read_text().replace('build_receipt_b.json','build_receipt_c.json').replace("proof_b'","proof_c'").replace('proof_receipt_b.json','proof_receipt_c.json')
(H/'proof_c.py').write_text(s)
