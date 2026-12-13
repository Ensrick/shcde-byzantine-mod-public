"""Read-only status page for the Cataphract render: http://127.0.0.1:8737/ (this PC only).

Start without a window: pythonw status_page.pyw. Look: the author's frosted glass GUI.
"""
import http.server, json, threading, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BANK = ROOT / '_work/cataphract-full-variants-20261028/production_20261213'
ACTIONS = json.loads((ROOT / 'art/cataphract/production/full_variants_20261028/inputs.json')
                     .read_text(encoding='utf-8-sig'))['actions']
PORT = 8737
NAMES = {'skyrimse.exe': 'Skyrim', 'k2.exe': 'Kohan', 'blender.exe': 'another Blender',
         'stronghold crusader definitive edition.exe': 'Stronghold'}


def read(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def status():
    now, rows, speeds = time.time(), [], []
    for item in ACTIONS:
        folder = BANK / item['action']
        progress = read(folder / 'progress.json')
        complete = (folder / 'receipt.json').is_file()
        rows.append(dict(name=item['action'].replace('_', ' '), total=item['phases'],
                         done=item['phases'] if complete else progress.get('phases_done', 0)))
        if progress.get('last_phase_seconds'):
            speeds.append(((folder / 'progress.json').stat().st_mtime, progress['last_phase_seconds']))
    run = read(BANK / 'STATUS.json')
    alive = now - run.get('utc', 0) < 90
    action = (run.get('action') or '').replace('_', ' ')
    state, note = 'stalled', 'The render is not running.'
    if run.get('state') == 'DONE':
        state, note = 'done', 'All frames are rendered.'
    elif run.get('state') == 'FAILED':
        note = f'The render stopped on {action} and needs a look.'
    elif alive and run.get('state') == 'RENDERING':
        state, note = 'running', 'Rendering ' + action + '.'
        if run.get('stopping'):
            state, note = 'paused', 'Finishing this frame, then pausing: ' + run['stopping'] + '.'
    elif alive and run.get('state') == 'WAITING':
        state = 'paused'
        note = ('Paused: not enough free memory.' if 'memory' in run['reason'] else
                'Paused while ' + NAMES.get(run['reason'].split(' is ')[0], run['reason'].split(' is ')[0]) + ' is open.') + ' It continues by itself.'
    done, total = sum(r['done'] for r in rows), sum(r['total'] for r in rows)
    # Setup, checks and closing add about a fifth to the drawing time.
    pace = max(speeds)[1] * 1.2 if speeds else None
    return dict(state=state, note=note, done=done, total=total, rows=rows, now=now, active=action,
                left=(total - done) * pace if pace else None, pace=pace and pace / 1.2,
                free=run.get('free_bytes') if alive else None)


PAGE = r'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Cataphract render</title><style>
/* Frosted Glass: values from desktop-environment/tools/frosted-glass/palette.json.
   The window supplies blur and tint, so the page stays clear and each surface gets one overlay. */
:root{color-scheme:dark;--fg:#FFFFFF;--muted:#C5C5C5;--hover:#0000001A;--selected:#00000038;--fallback:#202020;
--ok:#7fd69a;--wait:#f0b56b;--bad:#ff8f85}
html,body{background:transparent}
@media(prefers-reduced-transparency:reduce){html{background:var(--fallback)}}
*{box-sizing:border-box}
body{color:var(--fg);font:15px/1.5 "Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;max-width:860px;margin:0 auto;padding:32px 24px}
h1{font-size:20px;font-weight:600;margin:0}h2{font-size:15px;font-weight:600;margin:32px 0 8px}p{margin:4px 0}.dim{color:var(--muted)}
.top{display:flex;gap:32px;align-items:center;flex-wrap:wrap}.top>div{flex:1;min-width:280px}
.big{font-size:48px;font-weight:600;line-height:1.2;margin:12px 0 8px}
progress{appearance:none;display:block;width:100%;height:8px;border:0;border-radius:4px;overflow:hidden;background:var(--selected);margin-bottom:12px}
progress::-moz-progress-bar{background:var(--fg);border-radius:4px}
progress::-webkit-progress-bar{background:transparent}progress::-webkit-progress-value{background:var(--fg);border-radius:4px}
img{height:200px;max-width:260px;object-fit:contain;image-rendering:pixelated}
#state::before{content:"";display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:9px;background:var(--muted)}
#state[data-s=done]::before,#state[data-s=running]::before{background:var(--ok)}#state[data-s=paused]::before{background:var(--wait)}
#state[data-s=stalled]::before,#state[data-s=offline]::before{background:var(--bad)}
table{border-collapse:separate;border-spacing:0 2px;width:100%;font-variant-numeric:tabular-nums}
td{padding:5px 12px}td:first-child{border-radius:6px 0 0 6px}td:last-child{border-radius:0 6px 6px 0;text-align:right}
tr:hover td{background:var(--hover)}tr.now td{background:var(--selected);font-weight:600}.todo td{color:var(--muted)}
ol{margin:0;padding-left:22px}
</style></head><body><h1>Cataphract variant render</h1><div class="big" id="pct">...</div>
<progress id="bar" max="1" value="0"></progress><p id="count"></p><p id="eta"></p><p id="state" role="status"></p><p class="dim" id="cur"></p>
<h2>Animations</h2><table><tbody id="rows"></tbody></table><p class="dim" id="upd"></p><script>
const $=i=>document.getElementById(i);
const when=s=>new Date(s*1000).toLocaleString([],{weekday:'short',hour:'numeric',minute:'2-digit'});
const dur=s=>{const m=Math.max(1,Math.round(s/60));return m<60?m+' min':Math.floor(m/60)+' h '+m%60+' min'};
async function tick(){try{const d=await(await fetch('/status.json',{cache:'no-store'})).json(),p=Math.floor(100*d.done/d.total);
document.title=(d.state=='stalled'?'! ':d.state=='paused'?'Paused ':'')+p+'% Cataphract render';$('pct').textContent=p+'%';$('bar').value=d.done/d.total;
$('count').textContent=d.done.toLocaleString()+' of '+d.total.toLocaleString()+' frames finished';
$('eta').textContent=d.state=='done'?'':d.left==null?'Time left: known after the first new frame':'About '+dur(d.left)+' of rendering left'+(d.state=='running'?', done around '+when(d.now+d.left):'');
$('state').textContent=d.note;$('state').dataset.s=d.state;
$('cur').textContent=[d.pace?Math.round(d.pace)+' seconds per frame':'',d.free?(d.free/2**30).toFixed(1)+' GB memory free':''].filter(Boolean).join(', ');
$('rows').replaceChildren(...d.rows.map(t=>{const r=document.createElement('tr');r.className=t.done==t.total?'done':t.name==d.active?'now':'todo';
for(const v of [t.name,t.done==t.total?'Done':t.name==d.active?'Rendering':t.done?'Started':'Waiting',t.done+' / '+t.total]){const c=document.createElement('td');c.textContent=v;r.append(c)}return r}));
$('upd').textContent='Updated '+new Date().toLocaleTimeString()+'. Refreshes every 5 seconds.'}
catch(e){document.title='Offline: Cataphract render';$('state').textContent='The status page has stopped answering. The render itself may still be running.';$('state').dataset.s='offline'}}
tick();setInterval(tick,5000)</script></body></html>'''


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get('Host') not in (f'127.0.0.1:{PORT}', f'localhost:{PORT}'):
            return self.send_error(403)
        path = self.path.split('?')[0]
        if path == '/':
            body, mime = PAGE.encode(), 'text/html; charset=utf-8'
        elif path == '/status.json':
            body, mime = json.dumps(status()).encode(), 'application/json'
        else:
            return self.send_error(404)
        self.send_response(200)
        for key, value in (('Content-Type', mime), ('Content-Length', str(len(body))), ('Cache-Control', 'no-store')):
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


server = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Handler)
threading.Timer(72 * 3600, server.shutdown).start()
server.serve_forever()
