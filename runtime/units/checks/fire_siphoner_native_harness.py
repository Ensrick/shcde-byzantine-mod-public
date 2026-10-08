"""Execute the pinned game's burn routine in isolated Unicorn memory.

No game process is opened. This exercises native subtraction, health bars,
attribution and fire death after simulating the extender's table/context hooks.
The managed hook/policy is separately compiled and checked by UnitsChecks.
Requires unicorn (pip install unicorn). Pass the game's CrusaderDE.dll.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_64, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_RCX, UC_X86_REG_RDX, UC_X86_REG_R8, UC_X86_REG_R9,
    UC_X86_REG_RSP, UC_X86_REG_RBX,
)

PIN = "fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2"
BASE, MANAGER, STACK = 0x180000000, 0x20000000, 0x40000000
ENTRY, SITE, END = BASE + 0x192400, BASE + 0x1924DC, BASE + 0x192748


def run(dll, output):
    raw = dll.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == PIN, "Native build changed"
    pe = struct.unpack_from("<I", raw, 0x3C)[0]
    count = struct.unpack_from("<H", raw, pe + 6)[0]
    optional = struct.unpack_from("<H", raw, pe + 20)[0]
    sections = []
    for i in range(count):
        at = pe + 24 + optional + i * 40
        sections.append(struct.unpack_from("<III", raw, at + 12))

    def bytes_at(rva, size):
        for va, length, offset in sections:
            if va <= rva < va + length:
                return raw[offset + rva - va:offset + rva - va + size]
        raise ValueError(hex(rva))

    assert hashlib.sha256(bytes_at(0x192400, 256)).hexdigest() == (
        "e954995195301443ba16065da1cf36b207851e2b49ed8497c3cb0cd48fb24b1e")
    results = []

    def burn(label, hp=1000, native=0, scoped=True, matched=True,
             resistant=False, aura=False, protected=False, expected=925,
             contact_amount=75, unit_type=0x2E, max_health=1000, pulses=1):
        emu = Uc(UC_ARCH_X86, UC_MODE_64)
        emu.mem_map(BASE + 0x192000, 0x1000)
        emu.mem_write(BASE + 0x192000, bytes_at(0x192000, 0x1000))
        emu.mem_map(MANAGER, 0x10000)
        emu.mem_map(STACK, 0x10000)
        record = MANAGER + 0x490  # manager-relative unit 1

        def write(offset, fmt, value):
            emu.mem_write(record + offset, struct.pack(fmt, value))

        def read(offset, fmt):
            return struct.unpack(fmt, emu.mem_read(record + offset, struct.calcsize(fmt)))[0]

        write(0x6E6, "<H", unit_type)  # ordinary infantry or observed Slave type 71
        write(0x6EE, "<H", 1)  # victim owner
        write(0x6F0, "<I", 1234)  # victim global identity
        write(0x8F8, "<H", int(protected))
        write(0x984, "<B", 1)  # suppress external sound call inside isolated VM
        write(0xA20, "<I", hp)
        write(0xA24, "<I", max_health)
        emu.reg_write(UC_X86_REG_RCX, MANAGER)
        emu.reg_write(UC_X86_REG_RDX, 1)
        emu.reg_write(UC_X86_REG_R8, 2)  # attacker owner
        emu.reg_write(UC_X86_REG_R9, 0)
        emu.reg_write(UC_X86_REG_RSP, STACK + 0x8008)
        emu.mem_write(STACK + 0x8008, struct.pack("<Q", END))
        contacted = []

        def context(machine, address, size, unused):
            if address != SITE:
                return
            assert machine.reg_read(UC_X86_REG_RBX) == record
            contacted.append(address)
            # Represents SE's type table result followed by OnBurn's scoped
            # ContactDamage + resistance/aura composition, not a native HP write.
            damage = contact_amount if scoped and matched and read(0x6F0, "<I") == 1234 else native
            if damage > 0 and resistant:
                damage = max(1, (damage * 10 + 50) // 100)
            if damage > 0 and aura:
                damage = max(1, (damage * 70 + 50) // 100)
            machine.reg_write(UC_X86_REG_RCX, damage)

        emu.hook_add(UC_HOOK_CODE, context)
        health_history = []
        for pulse in range(pulses):
            # Re-enter the real routine on the SAME native victim record.
            emu.reg_write(UC_X86_REG_RCX, MANAGER)
            emu.reg_write(UC_X86_REG_RDX, 1)
            emu.reg_write(UC_X86_REG_R8, 2)
            emu.reg_write(UC_X86_REG_R9, 0)
            emu.reg_write(UC_X86_REG_RSP, STACK + 0x8008)
            emu.mem_write(STACK + 0x8008, struct.pack("<Q", END))
            emu.emu_start(ENTRY, END, count=1000)
            health_history.append(read(0xA20, "<I"))
        if pulses > 1:
            assert health_history == [max(0, hp-(i+1)*contact_amount) for i in range(pulses)]
        after = read(0xA20, "<I")
        assert after == expected, (label, after, expected)
        if protected:
            assert not contacted
        else:
            assert len(contacted) == pulses
            assert read(0x92C, "<H") == after * 100 // max_health
            assert read(0x690, "<H") == (after * 100 // max_health) // 10
            assert read(0xA58, "<H") == 2  # native attacker attribution
            if after == 0:
                assert read(0xA9A, "<H") == 1
                assert read(0x6E4, "<H") == 4  # native death routing
                # Pinned native switch: type 71 selects 0x192635 (animation 2),
                # whereas ordinary type 46 selects the 0x10045 fire-death bank.
                index = bytes_at(0x1926F4 + unit_type - 9, 1)[0]
                destination = struct.unpack("<I", bytes_at(0x1926E4 + 4 * index, 4))[0]
                if unit_type == 71:
                    assert destination == 0x192635
                expected_bank = {0x192635: 2, 0x192614: 0x10044, 0x192629: 0x10045}[destination]
                assert read(0x922, "<I") == expected_bank, (label, hex(read(0x922, "<I")))
        results.append({"name": label, "before": hp, "after": after,
                        "contacts": pulses, "health_history": health_history})

    burn("zero table + exact stream removes 75 HP")
    burn("nonzero table + exact stream still removes 75 HP", native=100)
    burn("unscoped native zero remains harmless", scoped=False, expected=1000)
    burn("identity mismatch does not override zero", matched=False, expected=1000)
    burn("ordinary native 100 burn remains unchanged", scoped=False, native=100, expected=900)
    burn("exact Siphoner retains 90 percent fire resistance", resistant=True, expected=992)
    burn("Icon Bearer aura composes after resistance", resistant=True, aura=True, expected=994)
    burn("lethal stream clamps health and selects native fire death", hp=50, expected=0)
    burn("native protected record is never bypassed", protected=True, expected=1000)
    burn("observed Slave 6000 HP: first new pulse halves health", hp=6000,
         contact_amount=3000, unit_type=71, max_health=6000, expected=3000)
    burn("observed Slave: second new pulse triggers native fire death", hp=3000,
         contact_amount=3000, unit_type=71, max_health=6000, expected=0)
    burn("new damage retains 90 percent Siphoner resistance", hp=16000,
         contact_amount=3000, max_health=16000, resistant=True, expected=15700)
    burn("new damage composes with Icon aura", hp=16000,
         contact_amount=3000, max_health=16000, resistant=True, aura=True, expected=15790)
    burn("10000HP Spearman: twelve rapid834HP contacts on same record", hp=10000,
         contact_amount=834, unit_type=24, max_health=10000, pulses=12, expected=0)
    burn("rapid pulse preserves90percent Siphoner resistance", hp=16000,
         contact_amount=834, max_health=16000, resistant=True, expected=15917)

    # Same native elapsed > duration rule; keep all 32 phases, do not skip the
    # phase-four hurt-cue or either action's recovery while increasing loop rate.
    for duration, expected in ((2, 96), (1, 64)):
        last, phase, ticks, visited = 0, 0, 0, []
        while phase < 32:
            ticks += 1
            if ticks > last + duration:
                last = ticks
                visited.append(phase)
                phase += 1
        assert ticks == expected and visited == list(range(32))
        results.append({"name": "cadence duration " + str(duration), "ticks": ticks,
                        "all_phases_retained": True})
    report = {"native_sha256": PIN, "tests": results,
              "scope": "Actual native burn routine with simulated managed context hooks; scalar native cadence rule",
              "live_game_acceptance": "pending author"}
    if output:
        output.write_text(json.dumps(report, indent=2) + "\n")
    print("PASS", len(results), "isolated burn/cadence cases; no game process accessed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("dll", type=Path)
    parser.add_argument("--output", type=Path)
    options = parser.parse_args()
    run(options.dll, options.output)
