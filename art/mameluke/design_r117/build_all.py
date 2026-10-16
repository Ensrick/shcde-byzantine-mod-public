from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).parent))
import build
for style in ['scale','lamellar']:
 for kind in build.S:
  receipt=build.H/f'{style}_{kind}_native_palette.json'
  if receipt.exists():
   row=json.loads(receipt.read_text());assert build.sha(row['scene'])==row['sha256'];print('## retain verified',style,kind,flush=True);continue
  build.build(style,kind)
print('## all twelve current-outfit death/cheer natives built',flush=True)
