from pathlib import Path
import json,html,subprocess
H=Path(__file__).parent;root=Path('C:/CodexArtReviews/shcde-mameluke-r116');maintenance='C:/Users/danjo/source/repos/.storage-maintenance/Invoke-AIStorageMaintenance.ps1'
def gate(mode):subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',maintenance,'-Mode',mode,'-ProtectPath',str(root),'-RequiredGiB','0.01'],check=True)
gate('Retention');gate('Check');body=['<h1>Mameluke · shooting while riding</h1><p>Full shooting cycles, plus a held draw while the horse keeps moving. Both armor types and weapon loadouts. Click still images to enlarge.</p>']
for style in ['scale','lamellar']:
 assert (H/(style+'_delivery.json')).exists();body.append('<h2>'+style.title()+'</h2><div class="grid">')
 for weapon in ['saber','lance']:
  for aim in [0,6]:body.append(f'<figure><img src="{style}/{weapon}_aim{aim}.webp"><figcaption>{weapon.title()} · '+('forward' if aim==0 else 'rear-side')+' shooting</figcaption></figure>')
  body.append(f'<figure><img src="{style}/{weapon}_held_draw.webp"><figcaption>{weapon.title()} · holding a draw through the gait</figcaption></figure>')
 body.append('</div>')
 for weapon in ['saber','lance']:
  path=f'{style}/{weapon}_eight_aims.webp';body.append(f'<a href="{path}"><img class="sheet" src="{path}"></a>')
 layer=H/(style+'_layer_anatomy_delivery.json')
 if layer.exists():
  report=json.loads(layer.read_text());assert report['all_numeric_pass'],'Do not publish a failed layer proof as complete'
  for weapon in ['saber','lance']:
   path=f'layers_anatomy/{style}/{weapon}_layer_comparison.webp';body.append(f'<p>{weapon.title()} · full / lower / upper / combined, eight facings</p><a href="{path}"><img class="sheet" src="{path}"></a>')
 else:body.append('<p>Eight-facing layer composition is still being checked.</p>')
body.append('<p>Native animation review. Sprite export and in-game validation remain pending.</p>');page='<!doctype html><meta charset="utf-8"><title>Mameluke riding/shooting</title><style>body{background:#272b30;color:#eee;font:16px system-ui;margin:25px}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}figure{margin:0}img{width:100%;background:#33383f}.sheet{max-width:1300px}a{color:#b8d6f4}</style>'+''.join(body);(root/'review.html').write_text(page,encoding='utf-8');gate('Retention')
