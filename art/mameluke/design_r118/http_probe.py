"""Read-only local HTTP/path validation. Does not queue or generate art."""
from pathlib import Path
import sys,threading,urllib.request,urllib.error,json
H=Path(__file__).parent;sys.path.insert(0,str(H));import server
http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start();base='http://127.0.0.1:'+str(http.server_port);results=[]
try:
 for path in ['/api/options','/','/media/../../server.py','/api/status/not_a_job']:
  try:
   with urllib.request.urlopen(base+path) as r:status=r.status;body=r.read()
  except urllib.error.HTTPError as e:status=e.code;body=e.read()
  expected=200 if path in ['/api/options','/'] else 404 if path.startswith('/media/') else 400;assert status==expected,(path,status);results.append({'path':path,'status':status})
 request=urllib.request.Request(base+'/api/render',data=json.dumps({'style':'../../outside'}).encode(),headers={'Content-Type':'application/json'},method='POST')
 try:urllib.request.urlopen(request);raise AssertionError('Invalid render selection accepted')
 except urllib.error.HTTPError as e:assert e.code==400
 assert server.Q.empty(),'Probe must not queue or render anything';results.append({'invalid_selector_rejected':True,'render_queue_empty':True});(H/'http_probe.json').write_text(json.dumps(results,indent=2)+'\n');print('Local HTTP and path/selector validation passed; no art queued.')
finally:http.shutdown();http.server_close()
