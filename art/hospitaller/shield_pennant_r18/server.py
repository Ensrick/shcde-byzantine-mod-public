"""Loopback-only review service. Serves PNGs, never models or arbitrary files."""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import subprocess
import threading
from urllib.parse import urlsplit
import numpy as np
from PIL import Image
from common import COATS, CROSSES, DEFAULT, FINISHES, HERE, PATTERNS, SHIELDS, VIEWS, sha, validated

parser = argparse.ArgumentParser()
parser.add_argument('--scene', required=True, type=Path)
parser.add_argument('--work', required=True, type=Path)
parser.add_argument('--public', required=True, type=Path)
parser.add_argument('--palette', required=True, type=Path)
parser.add_argument('--blender', required=True)
parser.add_argument('--port', type=int, default=8768)
args = parser.parse_args()
args.work.mkdir(parents=True, exist_ok=True)
args.public.mkdir(parents=True, exist_ok=True)
(args.work/'pending').mkdir(exist_ok=True)
palette = json.loads(args.palette.read_text())
teams = [dict(index=e['index'], rgb=e['rgb'], name=n) for e,n in zip(palette['colours'][:9],
         ('Neutral', 'Red', 'Blue', 'Orange', 'Yellow', 'Purple', 'Black', 'Cyan', 'Green'))]
identity = hashlib.sha256(json.dumps(dict(scene=sha(args.scene), worker=sha(HERE/'worker.py'),
    common=sha(HERE/'common.py'), server=sha(HERE/'server.py'), palette=sha(args.palette)), sort_keys=True).encode()).hexdigest()
lock = threading.Lock()
worker_log = (args.work/'worker.log').open('ab', buffering=0)
worker = subprocess.Popen([args.blender, '-b', '-t', '2', '--python-exit-code', '1', '--python',
    str(HERE/'worker.py'), '--', str(args.scene), str(args.work)], stdout=worker_log,
    stderr=subprocess.STDOUT, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


def atomic(path, value):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(value, indent=2))
    temp.replace(path)


def key(selection):
    return hashlib.sha256(json.dumps(dict(selection=validated(selection), identity=identity), sort_keys=True).encode()).hexdigest()[:24]


def enqueue(selection):
    selection = validated(selection)
    job = key(selection)
    with lock:
        raw = args.work/'raw'/job
        if (raw/'error.json').exists():
            # A retry is explicit and keeps the previous diagnostic.
            (raw/'error.json').replace(raw/'previous_error.json')
        if not (raw/'complete.json').exists() and not (args.work/'pending'/f'{job}.json').exists():
            atomic(args.work/'pending'/f'{job}.json', dict(selection=selection, cache_identity=identity))
    return job


def finish(job):
    raw = args.work/'raw'/job
    dst = args.public/'renders'/job
    if (dst/'ready.json').exists():
        return json.loads((dst/'ready.json').read_text())
    receipt = json.loads((raw/'complete.json').read_text())
    if receipt['cache_identity'] != identity:
        raise ValueError('Stale render identity')
    dst.mkdir(parents=True, exist_ok=True)
    checks = []
    for view in VIEWS:
        pixels = {}
        for stage in ('neutral', 'mask', 'black'):
            path = raw/f'{stage}_{view}.png'
            if sha(path) != receipt['images'][path.name]:
                raise ValueError('Raw PNG checksum changed')
            pixels[stage] = np.array(Image.open(path).convert('RGBA'))
        neutral, mask, black = (pixels[k] for k in ('neutral', 'mask', 'black'))
        if not (np.array_equal(neutral[:,:,3], mask[:,:,3]) and np.array_equal(neutral[:,:,3], black[:,:,3])):
            raise ValueError('Paired alpha mismatch')
        if not np.count_nonzero(neutral[:,:,3]) > 1500:
            raise ValueError('Empty or clipped render')
        y,x = np.where(neutral[:,:,3]>0)
        margin = min(int(x.min()),int(y.min()),neutral.shape[1]-1-int(x.max()),neutral.shape[0]-1-int(y.max()))
        if margin < 2:
            raise ValueError('Model silhouette clips the camera frame')
        coverage = mask[:,:,:1].astype(np.float64)/255
        for team in teams:
            source = black if team['index'] == 6 else neutral
            rgb = np.array(team['rgb'], dtype=np.float64)
            colored = source.copy()
            colored[:,:,:3] = np.rint(source[:,:,:3].astype(np.float64)*(1-coverage+coverage*rgb)).clip(0,255).astype(np.uint8)
            zero = coverage[:,:,0] == 0
            if not np.array_equal(colored[zero], source[zero]):
                raise ValueError('Tint changed protected pixels')
            Image.fromarray(colored).save(dst/f"{team['index']}_{view}.png")
        checks.append(dict(view=view, alpha_equal=True, covered_pixels=int(np.count_nonzero(coverage)),
                           framing_margin_pixels=margin,
                           native_tint_formula='sourceRGB*(1-maskR+maskR*rendererTeamRGB)', protected_pixels_exact=True))
    result = dict(state='ready', job=job, selection=receipt['selection'], cache_identity=identity,
                  views=VIEWS, teams=teams, checks=checks,
                  urls={str(t['index']):[f"/renders/{job}/{t['index']}_{v}.png" for v in VIEWS] for t in teams})
    atomic(dst/'ready.json', result)
    return result


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def respond(self, value, status=200):
        data = json.dumps(value).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == '/config':
            self.respond(dict(default=DEFAULT, cross=CROSSES, pattern=PATTERNS, shield=SHIELDS,
                finish=FINISHES, coat=COATS, teams=teams, views=VIEWS, combinations=648))
            return
        match = re.fullmatch(r'/status/([0-9a-f]{24})', path)
        if match:
            job = match[1]
            raw = args.work/'raw'/job
            if not raw.exists() and not (args.work/'pending'/f'{job}.json').exists():
                self.respond(dict(error='Unknown render job'), 404)
                return
            try:
                with lock:
                    if (raw/'error.json').exists():
                        self.respond(dict(state='failed', message='Render failed; diagnostic saved locally.'), 200)
                    elif (raw/'complete.json').exists():
                        self.respond(finish(job))
                    elif worker.poll() is not None:
                        self.respond(dict(state='failed', message='Render worker stopped.'))
                    elif (raw/'status.json').exists():
                        self.respond(json.loads((raw/'status.json').read_text()))
                    else:
                        self.respond(dict(state='queued', completed=0, total=24))
            except Exception as error:
                self.respond(dict(state='failed', message=str(error)), 500)
            return
        if path == '/':
            file = HERE/'index.html'
            mime = 'text/html; charset=utf-8'
        elif re.fullmatch(r'/renders/[0-9a-f]{24}/[0-8]_(?:'+ '|'.join(VIEWS) +r')\.png', path):
            file = args.public/path.lstrip('/')
            mime = 'image/png'
        else:
            self.respond(dict(error='Not found'), 404)
            return
        if not file.is_file():
            self.respond(dict(error='Not found'), 404)
            return
        data = file.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path != '/render':
            self.respond(dict(error='Not found'), 404)
            return
        origin = self.headers.get('Origin')
        if origin and origin not in (f'http://127.0.0.1:{args.port}', f'http://localhost:{args.port}'):
            self.respond(dict(error='Foreign origin'), 403)
            return
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 2048:
                raise ValueError('Invalid request size')
            job = enqueue(json.loads(self.rfile.read(length)))
            self.respond(dict(job=job))
        except (ValueError, TypeError, KeyError) as error:
            self.respond(dict(error=str(error)), 400)


atomic(args.work/'server.json', dict(url=f'http://127.0.0.1:{args.port}', worker_pid=worker.pid,
    cache_identity=identity, candidate_sha256=sha(args.scene)))
enqueue(DEFAULT)
try:
    ThreadingHTTPServer(('127.0.0.1', args.port), Handler).serve_forever()
finally:
    (args.work/'stop').touch()
    try:
        worker.wait(timeout=30)
    except subprocess.TimeoutExpired:
        worker.terminate()
        worker.wait(timeout=10)
    worker_log.close()
