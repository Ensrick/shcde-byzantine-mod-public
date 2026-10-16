from pathlib import Path
import json,subprocess
H=Path(__file__).parent;root=Path('C:/CodexArtReviews/shcde-mameluke-r117');maintenance='C:/Users/danjo/source/repos/.storage-maintenance/Invoke-AIStorageMaintenance.ps1'
def gate(mode):subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',maintenance,'-Mode',mode,'-ProtectPath',str(root),'-RequiredGiB','0.01'],check=True)
gate('Retention');gate('Check');body=['<h1>Mameluke · deaths and cheers</h1><p>Current outfits on the previously approved actions. Ordinary and arrow deaths include their final corpse hold. Click an animation to replay it, or open its complete timeline below.</p>']
for style in ['scale','lamellar']:
 body.append('<h2>'+style.title()+'</h2>')
 for kind in ['ordinary_saber','arrow_saber','ordinary_lance','arrow_lance','cheer_saber','cheer_lance']:
  assert (H/f'{style}_{kind}_delivery.json').exists();body.append('<h3>'+kind.replace('_',' ').title()+'</h3><div class="grid">')
  for view in ['game','quarter']:body.append(f'<figure><img src="{style}_{kind}/{view}.webp" onclick="this.src=this.src.split(\'?\')[0]+\'?replay=\'+Date.now()" title="Click to replay"><figcaption>{view.title()} view · <a href="{style}_{kind}/{view}_chronology.webp">Complete timeline</a></figcaption></figure>')
  body.append('</div>')
body.append('<p>Native review only; game export and installation remain pending.</p>');(root/'review.html').write_text('<!doctype html><meta charset="utf-8"><title>Mameluke deaths/cheers</title><style>body{background:#272b30;color:#eee;font:16px system-ui;margin:25px;max-width:1300px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:15px}figure{margin:0}img{width:100%;background:#33383f;cursor:pointer}a{color:#b8d6f4}</style>'+''.join(body),encoding='utf-8');gate('Retention')
