"""Package only the author's prepared foot/shared WAVs, without changing their PCM."""
import argparse
import hashlib
import json
import shutil
import wave
from pathlib import Path

SHARED = [1, 2, 3, 4, 5, 6, 7, 26, 29]
FOOT = [8, 9, 10, 11, 12, 19, 20, 21]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = json.loads((args.source / "PreparationManifest.json").read_text(encoding="utf-8-sig"))
    entries = {item["number"]: item for item in source["entries"]}
    args.output.mkdir(parents=True, exist_ok=False)
    result = {"schema": 1, "mountedIncluded": False, "provenance": "Author ElevenLabs Knight recordings prepared 2026-10-05; private local test, not a redistribution licence.",
              "gainChanged": False, "fallbacks": {"Sword_ATKW1.wav": "Knight_Foot_ATKW2.wav", "Sword_Moat2.wav": "Knight_Moat1.wav", "Sword_Moat3.wav": "Knight_Moat1.wav"}, "clips": []}
    for number in sorted(SHARED + FOOT):
        entry = entries[number]
        filename = entry["file"]
        if Path(filename).name != filename or "Mounted" in filename:
            raise ValueError("Unsafe or mounted source")
        path = args.source / filename
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        if sha != entry["outputSHA256"]:
            raise ValueError(f"Prepared audio changed: {filename}")
        with wave.open(str(path)) as audio:
            if audio.getparams()[:3] != (1, 2, 44100) or not 0 < audio.getnframes() <= 441000:
                raise ValueError(f"Invalid speech format: {filename}")
            samples = audio.getnframes()
        name = filename.split("_", 1)[1]
        shutil.copyfile(path, args.output / name)
        result["clips"].append({"name": name, "sha256": sha, "samples": samples, "source": filename,
                                "sourceMP3Sha256": entry["sourceSHA256"], "preparedSpeech": entry["provisionalASR"]})
    (args.output / "voices.json").write_text(json.dumps(result, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(f"Prepared {len(result['clips'])} byte-identical foot/shared WAVs; mounted excluded; gain unchanged.")


if __name__ == "__main__":
    main()
