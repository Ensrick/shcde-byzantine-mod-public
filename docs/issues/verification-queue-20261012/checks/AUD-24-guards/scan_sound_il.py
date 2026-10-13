"""AUD-24 offline guard: attribute every sound-capable call site in ilspycmd IL to its method.

Usage: py -3 -I scan_sound_il.py <out.json> <name>=<file.il> [...]
Read-only; prints a report and writes JSON.
"""
import json
import re
import sys

INSTR = re.compile(r"^\s*(IL_[0-9a-f]+):\s+(call|callvirt|calli|newobj|ldftn|ldvirtftn|ldsfld|ldfld|stfld|stsfld|ldstr)\s+(.*)$")
CLASS_OPEN = re.compile(r"^(\s*)\.class\b.*?([\w.<>`'$|-]+)\s*$")
CLASS_END = re.compile(r"^\s*\}\s*//\s*end of class\s+(.+)$")
METHOD_END = re.compile(r"^\s*\}\s*//\s*end of method\s+(.+)$")
METHOD_OPEN = re.compile(r"^\s*\.method\b")

# Sinks: anything that can emit or forward an audible request.
SINKS = [
    ("MyAudioManager", re.compile(r"MyAudioManager::(?!get_Instance)\w+")),
    ("UnityAudioSource", re.compile(r"UnityEngine\.AudioSource::(Play|PlayOneShot|PlayDelayed|PlayScheduled|set_clip)")),
    ("UnityPlayClipAtPoint", re.compile(r"AudioSource::PlayClipAtPoint")),
    ("HUDScrollSwish", re.compile(r"HUD_Main::StartScrollSwish")),
    ("SoundDelegateInvoke", re.compile(r"(Sound|Speech|Audio|Sfx|Swish|Clank|Cue)\w*Delegate::Invoke", re.I)),
    ("SoundTrampoline", re.compile(r"ManagedFunctionDetour`1<class [\w.]+/(\w*(Sound|Speech|Audio|Sfx|Order)\w*)>::get_Trampoline", re.I)),
    ("calli", re.compile(r"^")),
    ("QuietPageTransition", re.compile(r"QuietPageTransition::")),
    ("GetDelegateForFunctionPointer", re.compile(r"GetDelegateForFunctionPointer")),
]


def scan(name, path):
    hits = []
    class_stack = []
    method = None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for lineno, line in enumerate(fh, 1):
            m = CLASS_END.match(line)
            if m:
                if class_stack:
                    class_stack.pop()
                continue
            if line.lstrip().startswith(".class"):
                # class name is the last token on the .class line
                tok = line.strip().split()[-1]
                class_stack.append(tok)
                continue
            if METHOD_OPEN.match(line):
                method = "<pending>"
                continue
            m = METHOD_END.match(line)
            if m:
                # back-fill the pending hits with the resolved method name
                full = "/".join(class_stack) + "::" + m.group(1).split("::", 1)[-1]
                for h in hits:
                    if h["method"] == "<pending>":
                        h["method"] = full
                        h["methodEndLine"] = lineno
                method = None
                continue
            m = INSTR.match(line)
            if not m:
                continue
            op, operand = m.group(2), m.group(3)
            for kind, rx in SINKS:
                if kind == "calli":
                    if op != "calli":
                        continue
                elif op not in ("call", "callvirt", "newobj", "ldftn", "ldvirtftn"):
                    continue
                elif not rx.search(operand):
                    continue
                hits.append({
                    "assembly": name, "kind": kind, "line": lineno, "il": m.group(1),
                    "op": op, "operand": operand.strip(), "method": method or "<none>",
                })
                break
    return hits


def main():
    out = sys.argv[1]
    allhits = []
    for arg in sys.argv[2:]:
        name, path = arg.split("=", 1)
        allhits.extend(scan(name, path))
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(allhits, fh, indent=1)
    for h in allhits:
        print(f'{h["assembly"]}:{h["line"]} [{h["kind"]}] {h["method"]} {h["il"]}: {h["op"]} {h["operand"][:160]}')
    print(f"TOTAL {len(allhits)}")


if __name__ == "__main__":
    main()
