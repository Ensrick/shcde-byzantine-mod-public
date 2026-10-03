"""Refresh only the ID review after a render-only legacy-material correction."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));import render
render.draw_blanket_id()
receipt=json.loads((render.OUT/'media_receipt.json').read_text())
for row in receipt['views']:
 if row['image']==render.views[0]['image']:row.update(render.views[0])
(render.OUT/'media_receipt.json').write_text(json.dumps(receipt,indent=2))
