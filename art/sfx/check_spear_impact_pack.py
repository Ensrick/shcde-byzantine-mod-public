"""Independent DAT/PCM and audible-shape checks for the local QA pack."""

from __future__ import annotations

import hashlib
import json
import struct
import wave
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "runtime" / "preview" / "out" / "audio"
pack = (OUT / "SpearImpacts.dat").read_bytes()
manifest = json.loads((OUT / "SpearImpacts.json").read_text(encoding="utf-8"))
assert hashlib.sha256(pack).hexdigest() == manifest["pack_sha256"]
assert pack[:8] == b"SPRSFX01"
clip_count = struct.unpack_from("<I", pack, 8)[0]
assert clip_count == 16 == len(manifest['clips'])
assert len({m['source'] for m in manifest['clips']}) == 6
assert len({m['pcm_sha256'] for m in manifest['clips']}) == clip_count
offset = 12
total_samples=0
for index in range(clip_count):
    rate, count, length = struct.unpack_from("<III", pack, offset)
    offset += 12
    pcm = pack[offset:offset + length]
    offset += length
    assert rate == 48000 and 2400 <= count <= 30000 and length == count * 2
    assert count == manifest['clips'][index]['samples']
    total_samples += count
    assert hashlib.sha256(pcm).hexdigest() == manifest["clips"][index]["pcm_sha256"]
    values = struct.unpack("<" + "h" * count, pcm)
    assert values[0] == 0 and values[-1] == 0, "clip edges must fade to zero"
    peak = max(abs(sample) for sample in values)
    assert 5000 < peak <= 20675, "effect is inaudible or clips above the chosen peak"
    early = max(abs(sample) for sample in values[:round(0.030 * rate)])
    assert early > 5000, "contact transient is too late for the native strike frame"
assert offset == len(pack), "unexpected DAT trailing data"
with wave.open(str(OUT / "SpearImpacts_review.wav"), "rb") as review:
    assert review.getnchannels() == 1 and review.getsampwidth() == 2
    assert review.getframerate() == 48000
    assert review.getnframes() == total_samples + clip_count * 12000
print("PASS 16 unique crops from all six recordings, bounded peaks, zeroed edges, contact onset within 30 ms; audible quality needs live listening")
