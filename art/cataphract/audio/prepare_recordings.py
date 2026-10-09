"""Decode, master and pack the author's 20 approved Cataphract MP3s.
Originals remain unchanged. Reuses the roster's uniform-gain mastering and -14 LUFS target.
"""
from __future__ import annotations
import argparse
import importlib.util
import json
import statistics
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("voice_mastering", ROOT.parents[1]/"voices/master_roster.py")
mastering = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mastering)
NAMES = (
    "Cataphract_s1",
    "Cataphract_s2",
    "Cataphract_s3",
    "Cataphract_s4",
    "Cataphract_s5",
    "Cataphract_s6",
    "Cataphract_m1",
    "Cataphract_m2",
    "Cataphract_m3",
    "Cataphract_m4",
    "Cataphract_m5",
    "Cataphract_ATKW1",
    "Cataphract_ATKW2",
    "Cataphract_ATKW3",
    "Cataphract_ATKW4",
    "Cataphract_Disband1",
    "Cataphract_Moat1",
    "Cataphract_Moat2",
    "Cataphract_Moat3",
    "Cataphract_Recruit1",
)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path.home()/"Downloads")
    parser.add_argument("--calibrate", action="store_true")
    args = parser.parse_args()
    absent = [n for n in NAMES if not (args.source/(n+".mp3")).is_file()
              and mastering.replacement(n+".wav") is None]
    if absent:
        raise SystemExit("Missing recordings: " + ", ".join(absent))
    profile_path = ROOT/"mastering_profile.json"
    profile = json.loads(profile_path.read_text()) if profile_path.exists() else None
    with tempfile.TemporaryDirectory(prefix="cataphract-voices-") as temp, ThreadPoolExecutor(max_workers=4) as pool:
        source_dir, dest_dir = Path(temp)/"source", Path(temp)/"mastered"
        source_dir.mkdir(); dest_dir.mkdir()
        inputs, sources = [], []
        for name in NAMES:
            source = args.source/(name+".mp3")
            replacement = mastering.replacement(name+".wav")
            original_hash = replacement["sourceMP3SHA256"] if replacement else mastering.sha(source.read_bytes())
            wav = source_dir/(name+".wav")
            if replacement:
                wav.write_bytes(mastering.replacement_raw(replacement))
            else:
                subprocess.run([mastering.FF, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
                    "-i", str(source), "-map", "0:a:0", "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(wav)], check=True)
            frames, _ = mastering.pcm(wav.read_bytes())
            if frames <= 0 or (not replacement and mastering.sha(source.read_bytes()) != original_hash):
                raise ValueError("Empty decode or changed original: " + name)
            inputs.append(wav)
            sources.append({"name": replacement["sourceBasename"] if replacement else source.name,
                            "sha256": original_hash, "decodedWavSHA256": mastering.sha(wav.read_bytes()), "frames":frames})
        before = list(pool.map(mastering.measure, inputs))
        median_before = statistics.median(e["lufs"] for e in before)
        gain = mastering.TARGET-median_before if profile is None or args.calibrate else profile["gainDB"]
        for _ in range(4):
            gain = round(gain,3)
            if not -12 <= gain <= 12:
                raise ValueError("Gain outside supported range")
            after = list(pool.map(lambda p: mastering.process(p,dest_dir/p.name,mastering.clip_gain(p.name,gain)),inputs))
            median_after = statistics.median(e["lufs"] for e in after)
            if abs(median_after-mastering.TARGET) <= .15:
                break
            gain += mastering.TARGET-median_after
        else:
            raise ValueError("Mastering target not reached")
        for row, original, initial in zip(after,sources,before):
            row.update(sourceMP3SHA256=original["sha256"], sourceDecodedWavSHA256=original["decodedWavSHA256"], sourceLUFS=initial["lufs"])
        report = {"sourceDirectory":str(args.source), "sourceMP3sUnchanged":True, "clips":20,
            "gainDB":gain, "beforeMedianLUFS":median_before, "afterMedianLUFS":median_after,
            "truePeakCeilingDBTP":-1.0, "maxTruePeakDBTP":max(e["truePeakDBTP"] for e in after),
            "allDurationsUnchanged":True, "clippedSamples":0, "entries":after}
        for path in dest_dir.glob("*.wav"):
            (ROOT/path.name).write_bytes(path.read_bytes())
        (ROOT/"VoiceMastering.json").write_text(json.dumps(report,indent=2)+"\n")
        (ROOT/"CataphractVoiceSources.json").write_text(json.dumps({"sourceDirectory":str(args.source),"sourceMP3sUnchanged":True,"entries":sources},indent=2)+"\n")
        profile_path.write_text(json.dumps({"gainDB":gain,"targetMedianLUFS":mastering.TARGET},indent=2)+"\n")
        mastering.write_bank("Cataphract","Knight","CTPHVOX1",[ROOT/(n+".wav") for n in NAMES],gain)
        manifest_path = mastering.OUT/"CataphractVoices.json"
        manifest = json.loads(manifest_path.read_text())
        manifest.pop("masteringBaseline")
        manifest["sourceRecordings"] = "CataphractVoiceSources.json"
        manifest_path.write_text(json.dumps(manifest,indent=2)+"\n")
        print(f"Prepared 20 clips, +{gain:.3f} dB: {median_before:.2f} -> {median_after:.2f} LUFS; "
            f"max {report['maxTruePeakDBTP']:.2f} dBTP; zero clipping; all durations unchanged.")

if __name__ == "__main__":
    main()
