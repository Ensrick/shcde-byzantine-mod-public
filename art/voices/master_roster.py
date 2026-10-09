"""Master the approved six-unit voice roster from a pinned Git WAV baseline.

Run with --calibrate once to write uniform gains, then without it to reproduce.
New takes require updating the baseline; unknown WAV changes are never overwritten.
"""
from __future__ import annotations
import argparse
import array
import hashlib
import io
import json
import math
import re
import statistics
import struct
import subprocess
import tempfile
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "art/voices"
OUT = ROOT / "runtime/preview/out/audio"
BASELINE = "4670ff19e2ed8c458a2e79dab8e3daa1825f82df"
TARGET = -14.0
FAMILIES = (
    ("Hoplite", "hoplite", "Pike", "HPLTVOX1", 27),
    ("Sentinel", "sentinel", "Arch", "SNTLVOX1", 25),
    ("Vanguard", "vanguard", "Bedouin", "VNGDVOX1", 24),
    ("Varangian", "varangian", "Sword", "VRNGVOX1", 20),
    ("IconBearer", "icon_bearer", "Healer", "ICONVOX1", 24),
    ("BorderRider", "border_rider", "Ahorse", "BRDRVOX1", 20),
)
FF = imageio_ffmpeg.get_ffmpeg_exe()

def replacement(name):
    """Pinned new take; old named Downloads MP3s must not restore superseded words."""
    registry = HERE / "replacements_20261008/manifest.json"
    if not registry.exists():
        return None
    data = json.loads(registry.read_text(encoding="utf-8"))
    return next((row for row in data["entries"] if row["name"] == name), None)

def replacement_raw(row):
    path = (ROOT / row["rawPath"]).resolve()
    if not path.is_relative_to((HERE / "replacements_20261008/raw").resolve()):
        raise ValueError("Replacement raw path outside the pinned source directory")
    raw = path.read_bytes()
    if sha(raw) != row["rawWavSHA256"]:
        raise ValueError("Pinned replacement source changed: " + row["name"])
    return raw

def clip_gain(name, family_gain):
    row = replacement(name)
    return row["gainDB"] if row else family_gain

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def measure(path):
    result = subprocess.run([FF, "-hide_banner", "-nostdin", "-i", str(path),
        "-af", "loudnorm=I=-16:TP=-1:LRA=11:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True)
    data = json.loads(re.findall(r"\{[^{}]+\}", result.stderr)[-1])
    level, peak = float(data["input_i"]), float(data["input_tp"])
    if not math.isfinite(level) or not math.isfinite(peak):
        raise ValueError("Unmeasurable recording: " + str(path))
    return {"lufs": level, "truePeakDBTP": peak}

def pcm(raw):
    with wave.open(io.BytesIO(raw), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, 44100):
            raise ValueError("Unexpected WAV format")
        frames = wav.getnframes()
        return frames, wav.readframes(frames)

def process(source, target, gain):
    # Oversampled limiter catches inter-sample peaks. Compensation retains frame count.
    filt = (f"aresample=192000,volume={gain:.3f}dB,"
            "alimiter=limit=0.841395142:attack=5:release=50:level=false:latency=true,"
            "aresample=44100")
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
        "-i", str(source), "-af", filt, "-c:a", "pcm_s16le", str(target)], check=True)
    raw = target.read_bytes()
    frames, samples = pcm(raw)
    if frames != pcm(source.read_bytes())[0]:
        raise ValueError("Mastering changed duration: " + target.name)
    values = array.array("h", samples)
    if any(abs(x) >= 32767 for x in values):
        raise ValueError("Clipped samples: " + target.name)
    levels = measure(target)
    if levels["truePeakDBTP"] > -0.95:
        raise ValueError("True peak exceeds -1 dBTP: " + target.name)
    return {"name": target.name, "wavSHA256": sha(raw), "frames": frames,
            "clippedSamples": 0, **levels}

def write_bank(name, native, magic, paths, gain):
    key = hashlib.sha256(f"ByzantineMod/{name}Voices/v1".encode()).digest()
    output = io.BytesIO()
    output.write(magic.encode() + struct.pack("<I", len(paths)))
    entries = []
    for path in paths:
        frames, samples = pcm(path.read_bytes())
        label = path.name.encode("ascii")
        nonce = hashlib.sha256(label + samples).digest()[:16]
        payload = bytearray(samples)
        for offset in range(0, len(payload), 32):
            block = hashlib.sha256(key + nonce + struct.pack("<I", offset // 32)).digest()
            for i in range(min(32, len(payload) - offset)):
                payload[offset + i] ^= block[i]
        output.write(struct.pack("<H", len(label)) + label)
        output.write(struct.pack("<IHI", 44100, 1, frames) + nonce)
        output.write(struct.pack("<I", len(payload)) + payload)
        entries.append({"name": path.name, "native": None if "Recruit" in path.name
            else ("Spear" if name == "Hoplite" and "_Ladder" in path.name else native)
                 + "_" + path.name[len(name)+1:],
            "seconds": round(frames / 44100, 3), "sha256": sha(path.read_bytes())})
    bank = OUT / (name + "Voices.dat")
    bank.write_bytes(output.getvalue())
    bank.with_suffix(".json").write_text(json.dumps({"container": bank.name,
        "clips": len(paths), "containerSHA256": sha(bank.read_bytes()),
        "entries": entries, "recruit": True, "victoryVoice": False,
        "masteringBaseline": BASELINE, "additionalGainDB": gain,
        "targetMedianLUFS": TARGET, "truePeakCeilingDBTP": -1.0}, indent=2) + "\n")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--calibrate", action="store_true")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--installed-game", type=Path)
    args = parser.parse_args()
    if args.verify:
        verify(args.installed_game)
        return
    profiles_path = HERE / "mastering_profiles.json"
    profiles = json.loads(profiles_path.read_text()) if profiles_path.exists() else {}
    report = {"baselineCommit": BASELINE, "targetMedianLUFS": TARGET,
        "processing": "one uniform gain per family, 192 kHz oversampled peak limiter, no silence trim",
        "families": {}}
    staged = []
    with tempfile.TemporaryDirectory(prefix="byzantine-voice-mastering-") as temp, ThreadPoolExecutor(max_workers=4) as pool:
        for name, folder, native, magic, count in FAMILIES:
            masters = ROOT / "art" / folder / "audio"
            paths = sorted(masters.glob(name + "_*.wav"))
            if len(paths) != count:
                raise ValueError(f"{name}: expected {count} masters")
            source_dir, dest_dir = Path(temp)/name/"source", Path(temp)/name/"mastered"
            source_dir.mkdir(parents=True); dest_dir.mkdir()
            inputs = []
            previous_path = masters / "VoiceMastering.json"
            previous = json.loads(previous_path.read_text()) if previous_path.exists() else {}
            previous_hashes = {e["name"]: e["wavSHA256"] for e in previous.get("entries", [])}
            for path in paths:
                relative = path.relative_to(ROOT).as_posix()
                new_take = replacement(path.name)
                raw = replacement_raw(new_take) if new_take else subprocess.run(
                    ["git", "show", BASELINE + ":" + relative], cwd=ROOT,
                    capture_output=True, check=True).stdout
                if sha(path.read_bytes()) not in (sha(raw), previous_hashes.get(path.name)):
                    raise ValueError("Unreviewed recording change: " + relative + "; update baseline before mastering")
                source = source_dir/path.name; source.write_bytes(raw); inputs.append(source)
            before = list(pool.map(measure, inputs))
            median_before = statistics.median(e["lufs"] for e in before)
            gain = TARGET - median_before if args.calibrate else profiles[name]["additionalGainDB"]
            for attempt in range(4 if args.calibrate else 1):
                gain = round(gain, 3)
                if not 0 <= gain <= 12:
                    raise ValueError(f"Unsafe mastering gain for {name}: {gain}")
                after = list(pool.map(lambda source: process(source, dest_dir/source.name,
                    clip_gain(source.name, gain)), inputs))
                median_after = statistics.median(e["lufs"] for e in after)
                if abs(median_after - TARGET) <= 0.15:
                    break
                gain += TARGET - median_after
            else:
                raise ValueError(f"{name}: target not reached, median {median_after}")
            profile = {"baselineCommit": BASELINE, "additionalGainDB": gain,
                "beforeMedianLUFS": median_before, "afterMedianLUFS": median_after,
                "maxTruePeakDBTP": max(e["truePeakDBTP"] for e in after),
                "clips": count, "allDurationsUnchanged": True, "clippedSamples": 0,
                "entries": [{"baselineWavSHA256": sha(p.read_bytes()), **e} for p,e in zip(inputs,after)]}
            report["families"][name] = profile
            staged.append((name, native, magic, masters, dest_dir, gain, profile))
            print(f"{name}: +{gain:.3f} dB, {median_before:.2f} -> {median_after:.2f} LUFS; "
                  f"max {profile['maxTruePeakDBTP']:.2f} dBTP", flush=True)
        # No masters are changed until every family's gain, peaks and duration checks pass.
        for name, native, magic, masters, dest_dir, gain, profile in staged:
            for path in dest_dir.glob("*.wav"):
                (masters/path.name).write_bytes(path.read_bytes())
            (masters/"VoiceMastering.json").write_text(json.dumps(profile, indent=2)+"\n")
            write_bank(name, native, magic, sorted(masters.glob(name+"_*.wav")), gain)
        if args.calibrate:
            profiles_path.write_text(json.dumps({name: {k:v for k,v in profile.items() if k != "entries"}
                for name,profile in report["families"].items()}, indent=2)+"\n")
        (HERE/"loudness_mastered_20261002.json").write_text(json.dumps(report, indent=2)+"\n")

def verify(game=None):
    total = 0
    for name, folder, _, magic, count in FAMILIES:
        masters = ROOT/"art"/folder/"audio"
        profile = json.loads((masters/"VoiceMastering.json").read_text())
        bank = OUT/(name+"Voices.dat") if game is None else game/"BepInEx/plugins"/(
            "ByzantinePreview" if name in ("Hoplite", "BorderRider") else "ByzantineUnits")/(name+"Voices.dat")
        if game is not None and name == "Hoplite":
            bank = bank.parent/"HopliteAudio"/bank.name
        raw = bank.read_bytes()
        manifest = json.loads((OUT/(name+"Voices.json")).read_text())
        if sha(raw) != manifest["containerSHA256"]:
            raise ValueError("Pack checksum differs: " + name)
        key = hashlib.sha256(f"ByzantineMod/{name}Voices/v1".encode()).digest()
        expected = {e["name"]: e for e in profile["entries"]}
        with io.BytesIO(raw) as stream:
            if stream.read(8) != magic.encode() or struct.unpack("<I", stream.read(4))[0] != count:
                raise ValueError("Invalid bank header: " + name)
            found = set()
            for _ in range(count):
                label = stream.read(struct.unpack("<H", stream.read(2))[0]).decode()
                rate, channels, frames = struct.unpack("<IHI", stream.read(10))
                nonce = stream.read(16)
                length = struct.unpack("<I", stream.read(4))[0]
                data = bytearray(stream.read(length))
                if label in found or label not in expected or (rate, channels) != (44100, 1) or length != frames*2:
                    raise ValueError("Invalid bank entry: " + label)
                found.add(label)
                # Read counter blocks as the runtime does; compare the full decoded payload.
                for counter in range((length+31)//32):
                    block = hashlib.sha256(key+nonce+counter.to_bytes(4,"little")).digest()
                    for i in range(min(32,length-counter*32)):
                        data[counter*32+i] ^= block[i]
                wav = (masters/label).read_bytes()
                if sha(wav) != expected[label]["wavSHA256"] or pcm(wav) != (frames, bytes(data)):
                    raise ValueError("PCM/master checksum differs: " + label)
                if frames != expected[label]["frames"] or expected[label]["truePeakDBTP"] > -0.95:
                    raise ValueError("Duration or true peak differs: " + label)
            if stream.read(1) or found != set(expected):
                raise ValueError("Bank inventory/trailing data differs: " + name)
        total += count
        print(f"Verified {name}: {count} clips, full PCM equals mastered WAVs", flush=True)
    print(f"ALL {total} VOICE CLIPS VERIFIED")

if __name__ == "__main__":
    main()
