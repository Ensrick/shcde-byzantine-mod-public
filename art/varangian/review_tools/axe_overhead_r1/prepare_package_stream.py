from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'package_s.py').read_text().replace('records={};assert',"records=json.loads((O/'media_receipt_s.json').read_text()) if (O/'media_receipt_s.json').exists() else {};assert")
s=s.replace("for view in ['game','quarter','side']:\n paths=", "for view in ['game','quarter','side']:\n if view not in r or view in records:continue\n paths=")
(H/'package_stream_s.py').write_text(s)
