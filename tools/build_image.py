"""Patch the six custom effect slots and event hooks into a candidate bin."""
from __future__ import annotations

import hashlib
from pathlib import Path

from elftools.elf.elffile import ELFFile

import argparse

ROOT = Path(__file__).resolve().parents[1]
IMAGE_BASE = 0x08007000
EXPECTED_SHA256 = "abb8221b9676ee50a2d6466d42bbc8b0718203fc16ba9873d5f102af25c71415"

EXPECTED = {
    ".patch.wave_cadence": (0x08009498, 4),
    ".text.custom_wave_cadence": (0x08008F38, 40),
    ".patch.brightness": (0x080094C4, 4),
    ".text.custom_brightness": (0x0800B9A4, 38),
    ".patch.tick_entry": (0x0800ce38, 4),
    ".text.custom_tick": (0x08008f28, 16),
    ".patch.tick_read": (0x0800cfd6, 2),
    ".patch.tick_clear": (0x0800cfde, 2),
    ".patch.mode11": (0x08008E30, 4),
    ".text.custom_release": (0x08008E34, 52),
    ".patch.mode10": (0x08008E78, 4),
    ".text.custom_wave": (0x08008E7C, 64),
    ".text.custom_smooth": (0x08008EDA, 44),
    ".patch.mode9": (0x08008F24, 4),
    ".patch.mode8": (0x08008F6C, 4),
    ".patch.mode4": (0x08009134, 4),
    ".patch.mode12": (0x08009144, 4),
    ".patch.speed_base": (0x0800923E, 4),
    ".text.custom_draw": (0x0800AA68, 300),
    ".text.custom_color": (0x0800B5AC, 120),
    ".text.custom_constellation": (0x0800B62E, 108),
    ".rodata.CUSTOM_X": (0x0800B69C, 96),
    ".rodata.CUSTOM_Y": (0x0800B944, 96),
    ".text.custom_drop": (0x0800B9FC, 52),
    ".text.custom_input": (0x0800BCAC, 128),
    ".text.custom_frame": (0x0800BDD0, 312),
    ".patch.release": (0x0800CA10, 4),
    ".patch.input": (0x0800CA64, 4),
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock", type=Path)
    parser.add_argument("elf", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = args.stock.read_bytes()
    source_hash = sha256(source)
    if len(source) != 41984 or source_hash != EXPECTED_SHA256:
        raise SystemExit(f"Source firmware mismatch: {len(source)} bytes, SHA-256 {source_hash}")

    candidate = bytearray(source)
    records = []
    spans: list[tuple[int, int, str]] = []
    with args.elf.open("rb") as fd:
        elf = ELFFile(fd)
        if elf.header["e_machine"] != "EM_ARM":
            raise SystemExit(f"Expected ARM ELF, got {elf.header['e_machine']}")
        for name, (address, expected_size) in EXPECTED.items():
            section = elf.get_section_by_name(name)
            if section is None:
                raise SystemExit(f"Missing linked section: {name}")
            if section["sh_addr"] != address or section["sh_size"] != expected_size:
                raise SystemExit(
                    f"Unexpected {name}: addr={section['sh_addr']:#x}, size={section['sh_size']}; "
                    f"expected addr={address:#x}, size={expected_size}"
                )
            start = address - IMAGE_BASE
            end = start + expected_size
            if start < 0 or end > len(candidate):
                raise SystemExit(f"Patch outside source image: {name}")
            for old_start, old_end, old_name in spans:
                if start < old_end and old_start < end:
                    raise SystemExit(f"Patch overlap: {name} intersects {old_name}")
            spans.append((start, end, name))
            data = section.data()
            candidate[start:end] = data
            records.append({
                "section": name,
                "address": f"0x{address:08x}",
                "size": expected_size,
                "sha256": sha256(data),
            })

        # The linked image must not retain unresolved ARM relocation sections.
        unresolved = [s.name for s in elf.iter_sections()
                      if s["sh_type"] in ("SHT_REL", "SHT_RELA") and s["sh_size"]]
        if unresolved:
            raise SystemExit(f"Linked ELF still has relocations: {unresolved}")

    changed = [i for i, (before, after) in enumerate(zip(source, candidate)) if before != after]
    allowed = {i for start, end, _ in spans for i in range(start, end)}
    outside = [i for i in changed if i not in allowed]
    if outside:
        raise SystemExit(f"Unexpected changed bytes outside patch sections: {outside[:8]}")

    # Keep the shared path between the repurposed Ripples and Footprint regions.
    shared_effect = slice(0x0800B720 - IMAGE_BASE, 0x0800B90C - IMAGE_BASE)
    if candidate[shared_effect] != source[shared_effect]:
        raise SystemExit("Patch overwrites the shared effect routine at 0x0800b720")

    # Mode trampolines must branch to custom_effect_frame, input/release hooks to their C handlers.
    destinations = {
        ".patch.wave_cadence": 0x08008F39,
        ".patch.brightness": 0x0800B9A5,
        ".patch.tick_entry": 0x08008F29,
        ".patch.mode11": 0x0800BDD1,
        ".patch.mode10": 0x0800BDD1,
        ".patch.mode9": 0x0800BDD1,
        ".patch.mode8": 0x0800BDD1,
        ".patch.mode4": 0x0800BDD1,
        ".patch.mode12": 0x0800BDD1,
        ".patch.input": 0x0800BCAD,
        ".patch.release": 0x08008E35,
    }
    for name, destination in destinations.items():
        address, size = EXPECTED[name]
        offset = address - IMAGE_BASE
        if candidate[offset:offset + size] != source[offset:offset + size]:
            # Verify linked B.W target by decoding its signed Thumb-2 branch displacement.
            h1 = int.from_bytes(candidate[offset:offset + 2], "little")
            h2 = int.from_bytes(candidate[offset + 2:offset + 4], "little")
            if (h1 & 0xF800) != 0xF000 or (h2 & 0xD000) != 0x9000:
                raise SystemExit(f"Invalid Thumb B.W encoding in {name}: {h1:04x} {h2:04x}")
            s = (h1 >> 10) & 1
            j1, j2 = (h2 >> 13) & 1, (h2 >> 11) & 1
            i1, i2 = (~(j1 ^ s)) & 1, (~(j2 ^ s)) & 1
            imm25 = (s << 24) | (i1 << 23) | (i2 << 22) | ((h1 & 0x3FF) << 12) | ((h2 & 0x7FF) << 1)
            if imm25 & (1 << 24):
                imm25 -= 1 << 25
            actual = (address + 4 + imm25) | 1
            if actual != destination:
                raise SystemExit(f"{name} branches to {actual:#x}, expected {destination:#x}")

    if candidate[0x0800923E - IMAGE_BASE:0x08009242 - IMAGE_BASE] != b"\x4f\xf0\x02\x0a":
        raise SystemExit("Mode 4/12 frame-base instruction is not mov.w r10,#2")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    candidate_bytes = bytes(candidate)
    args.output.write_bytes(candidate_bytes)
    print(f"SHA-256 {sha256(candidate_bytes)}  {args.output}")
    print(f"{len(changed)} changed bytes")


if __name__ == "__main__":
    main()
