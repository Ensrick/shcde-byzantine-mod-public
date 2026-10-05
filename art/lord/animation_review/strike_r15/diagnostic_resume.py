"""Resume only complete diagnostic PNGs attested by the original render log.

Use after the bounded original process has exited, never concurrently. This
retains the failed-WIP scope; cached pixels are not newly rendered or approved.
"""
from pathlib import Path
import json, hashlib
import struct, zlib

F = Path(__file__).resolve()
ROOT = F.parent
log = ROOT.parents[2] / 'varangian/_scratch/logs/lord_r15_diagnostic_render.log'
assert log.exists()
saved = set()
for line in log.read_text(errors='replace').splitlines():
    if line.startswith("Saved: '") and line.endswith("'"):
        saved.add(str(Path(line[8:-1]).resolve()).lower())
cached = {}
for name in ('front', 'quarter', 'side'):
    for f in range(89):
        path = ROOT / 'diagnostic_frames' / f'{name}_{f:03d}.png'
        if str(path.resolve()).lower() not in saved or not path.exists():
            continue
        try:
            raw = path.read_bytes()
            assert raw[:8] == b'\x89PNG\r\n\x1a\n'
            offset = 8
            ended = False
            while offset < len(raw):
                length = struct.unpack('>I', raw[offset:offset+4])[0]
                kind = raw[offset+4:offset+8]
                payload = raw[offset+8:offset+8+length]
                crc = struct.unpack('>I', raw[offset+8+length:offset+12+length])[0]
                assert zlib.crc32(kind + payload) & 0xffffffff == crc
                if kind == b'IHDR':
                    assert struct.unpack('>II', payload[:8]) == (384, 512)
                offset += 12 + length
                if kind == b'IEND':
                    ended = True
                    break
            assert ended and offset == len(raw)
        except Exception:
            continue
        cached[str(path.resolve()).lower()] = hashlib.sha256(path.read_bytes()).hexdigest()

p = F.with_name('diagnostic_render.py')
code = p.read_text()
replacement = '''exec(compile(code,str(p),'exec'))'''
assert code.count(replacement) == 1
code = code.replace(replacement, '''
original_render = "gk.render_png(cam,path,size);receipts[name][str(f)]=sha(path)"
assert code.count(original_render) == 1
code = code.replace(original_render, """\n  cached_sha=cached.get(str(path.resolve()).lower())
  if cached_sha is not None:
   assert sha(path)==cached_sha
  else:
   gk.render_png(cam,path,size)
  receipts[name][str(f)]=sha(path)""")
exec(compile(code,str(p),'exec'))
''')
exec(compile(code, str(p), 'exec'))
receipt = ROOT / 'diagnostic_render_receipt.json'
data = json.loads(receipt.read_text())
data['resume_provenance'] = {
    'original_log_sha256': hashlib.sha256(log.read_bytes()).hexdigest(),
    'cached_frame_count': len(cached),
    'cached_frame_hashes': cached,
    'resume_script_sha256': hashlib.sha256(F.read_bytes()).hexdigest(),
    'note': 'Complete original-job PNGs retained; missing frames rendered with the same diagnostic settings.'
}
receipt.write_text(json.dumps(data, indent=2))
