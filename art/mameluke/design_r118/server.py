"""Loopback-only, enum-limited, single headless render worker. No UI automation."""
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
import json,hashlib,threading,queue,subprocess,urllib.parse,time,os,re,mimetypes
H=Path(__file__).parent;ROOT=Path('C:/CodexArtReviews/shcde-mameluke-r118');SOURCES=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r118/jobs');SOURCES.mkdir(parents=True,exist_ok=True)
PYTHON='C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe';BLENDER='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe';MAINT='C:/Users/danjo/source/repos/.storage-maintenance/Invoke-AIStorageMaintenance.ps1';PORT=int(os.environ.get('MAMELUKE_REVIEW_PORT','8778'))
OPTIONS={'style':['scale','lamellar'],'finish':['warm','blue_grey','ruddy','brass','charcoal'],'trim':['gold','silver'],'weapon':['saber','lance'],'team':['red','blue','orange','yellow','purple','black','light_blue','green'],'coat':['white','chestnut','dark_brown','black','grey']}
def version():return hashlib.sha256(b''.join((H/p).read_bytes() for p in ['variant_scene.py','variant_materials.py','render_variant.py','palettes.json'])).hexdigest()
Q=queue.Queue();STATE={};LOCK=threading.Lock();FLAGS=subprocess.CREATE_NO_WINDOW
def gate(mode,required=.05):
 result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',MAINT,'-Mode',mode,'-ProtectPath',str(ROOT),'-RequiredGiB',str(required)],capture_output=True,text=True,creationflags=FLAGS)
 if result.returncode:raise RuntimeError('Storage gate: '+(result.stderr or result.stdout)[-1200:])
def cache(key):
 file=SOURCES/(key+'_delivery.json')
 if not file.exists():return None
 value=json.loads(file.read_text())
 if value.get('source_version')!=version():return None
 for item in value['deliverables']:
  p=Path(item['path']);assert p.resolve().is_relative_to(ROOT.resolve())
  if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest()!=item['sha256']:return None
 return value
def submit(selection):
 if not isinstance(selection,dict) or set(selection)!=set(OPTIONS) or any(selection[k] not in OPTIONS[k] for k in OPTIONS):raise ValueError('Invalid six-part variant selection')
 current_version=version();key=hashlib.sha256(json.dumps({'selection':selection,'version':current_version},sort_keys=True).encode()).hexdigest()[:20]
 with LOCK:
  existing=cache(key)
  if existing:return existing
  if key not in STATE or STATE[key]['status'] in ['error','storage_wait']:
   if Q.qsize()>=24:raise ValueError('Render queue is full')
   STATE[key]={'key':key,'selection':selection,'status':'queued'};Q.put((key,selection,current_version))
  return STATE[key]
def run():
 while True:
  key,selection,current_version=Q.get()
  try:
   from capacity import wait_for_room
   wait_for_room();gate('Retention');gate('Check');STATE[key]['status']='rendering';folder=ROOT/'jobs'/key
   # Never overwrite an interrupted job silently. Only owned generated media may
   # be removed, after preserving its input/error receipt outside review storage.
   if folder.exists():raise RuntimeError('Interrupted media exists; inspect and explicitly resume this owned job')
   assert current_version==version(),'Source changed while queued; reselect variant'
   (SOURCES/(key+'.json')).write_text(json.dumps({'selection':selection,'source_version':current_version},indent=2)+'\n')
   with (SOURCES/(key+'.log')).open('w') as log:
    result=subprocess.run([BLENDER,'-b','-t','2','--factory-startup','--python-exit-code','1','--python',str(H/'render_variant.py'),'--',key],stdout=log,stderr=subprocess.STDOUT,creationflags=FLAGS)
   if result.returncode:raise RuntimeError('Native render failed; see '+str(SOURCES/(key+'.log')))
   subprocess.run([PYTHON,'-X','utf8',str(H/'pack_variant.py'),key],check=True,creationflags=FLAGS);gate('Retention');STATE[key]=cache(key)
  except Exception as e:
   STATE[key].update(status='storage_wait' if 'Storage gate:' in str(e) else 'error',message=str(e));(SOURCES/(key+'_status.json')).write_text(json.dumps(STATE[key],indent=2)+'\n')
  finally:Q.task_done()
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def output(self,value,code=200):
  raw=json.dumps(value).encode();self.send_response(code);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(raw)
 def do_POST(self):
  try:
   if self.path!='/api/render':raise ValueError('Unknown endpoint')
   origin=self.headers.get('Origin','');assert not origin or origin in [f'http://127.0.0.1:{PORT}',f'http://localhost:{PORT}'];size=int(self.headers.get('Content-Length',0));assert 0<size<2048;value=submit(json.loads(self.rfile.read(size)));self.output(value)
  except Exception as e:self.output({'error':str(e)},400)
 def do_GET(self):
  path=urllib.parse.urlsplit(self.path).path
  if path=='/api/options':return self.output({'options':OPTIONS,'version':version()})
  if path.startswith('/api/status/'):
   key=path.removeprefix('/api/status/')
   if not re.fullmatch('[0-9a-f]{20}',key):return self.output({'error':'Invalid job'},400)
   return self.output(cache(key) or STATE.get(key,{'status':'missing'}))
  if path=='/api/catalog':return self.output([cache(p.name) for p in (ROOT/'jobs').glob('*') if p.is_dir() and cache(p.name)])
  if path in ['/','/index.html']:file=H/'index.html'
  else:
   prefix=next((p for p in ['/media/','/clock/','/actions/'] if path.startswith(p)),None)
   if not prefix:return self.output({'error':'Not found'},404)
   base={'/media/':ROOT,'/clock/':ROOT.parent/'shcde-mameluke-r116','/actions/':ROOT.parent/'shcde-mameluke-r117'}[prefix];relative=urllib.parse.unquote(path[len(prefix):]);relative='review.html' if relative=='index.html' and prefix in ['/clock/','/actions/'] else relative;file=(base/relative).resolve()
   if not file.is_relative_to(base.resolve()) or file.suffix.lower() not in ['.webp','.png','.html','.json']:return self.output({'error':'Not found'},404)
  if not file.is_file():return self.output({'error':'Review media missing or expired'},404)
  self.send_response(200);self.send_header('Content-Type',mimetypes.guess_type(file.name)[0] or 'application/octet-stream');self.send_header('Cache-Control','no-cache');self.end_headers();self.wfile.write(file.read_bytes())
if __name__=='__main__':
 threading.Thread(target=run,daemon=True).start();server=ThreadingHTTPServer(('127.0.0.1',PORT),Handler);print(f'Review available at http://127.0.0.1:{PORT}',flush=True);server.serve_forever()
