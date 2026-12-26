#!/usr/bin/env python3
"""Build a Polish Jade Empire StylesMod TLK while preserving the original Polish table."""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EN_PATH = ROOT / "Dialogtlk instylesmod" / "dialog.tlk"
PL_PATH = ROOT / "Folder Orginalnego Polskiego dialogtlk" / "dialog.tlk"
OUT_PATH = ROOT / "Polish-StylesMod" / "dialog.tlk"
TRANSLATIONS_PATH = ROOT / "Polish-StylesMod" / "translations.json"
MAGIC = b"TLK V4.0"
BASE_COUNT = 130741
MOD_COUNT = 131052


def parse_tlk(path: Path):
    data = path.read_bytes()
    if data[:8] != MAGIC:
        raise ValueError(f"{path}: unsupported TLK header")
    language, count, table_offset, strings_offset = struct.unpack_from("<IIII", data, 8)
    if table_offset + count * 10 != strings_offset:
        raise ValueError(f"{path}: invalid V4 table/string offsets")
    entries = []
    for index in range(count):
        sound_id, offset, length = struct.unpack_from("<IIH", data, table_offset + index * 10)
        if length:
            if offset < strings_offset or offset + length > len(data):
                raise ValueError(f"{path}: string {index} is outside the file")
            raw = data[offset:offset + length]
            raw.decode("utf-8")
        else:
            raw = b""
        entries.append((sound_id, raw))
    return data, language, entries


def main():
    en_data, en_language, en = parse_tlk(EN_PATH)
    pl_data, pl_language, pl = parse_tlk(PL_PATH)
    if en_language != 0 or pl_language != 5:
        raise ValueError(f"Unexpected language IDs: English={en_language}, Polish={pl_language}")
    if len(en) != MOD_COUNT or len(pl) != BASE_COUNT:
        raise ValueError(f"Unexpected entry counts: English={len(en)}, Polish={len(pl)}")
    if len(en) - len(pl) != 311:
        raise ValueError("Expected exactly 311 mod-added entries")

    translations = {int(k): v for k, v in json.loads(TRANSLATIONS_PATH.read_text(encoding="utf-8")).items()}
    required = {i for i in range(BASE_COUNT, MOD_COUNT) if en[i][1]}
    missing = required - set(translations)
    extra = set(translations) - required
    if missing or extra:
        raise ValueError(f"Translation coverage mismatch; missing={sorted(missing)}, extra={sorted(extra)}")
    for index, value in translations.items():
        if not isinstance(value, str):
            raise TypeError(f"Translation {index} is not text")
        encoded = value.encode("utf-8")
        if not encoded or len(encoded) > 65535:
            raise ValueError(f"Invalid translation byte length at entry {index}")

    # Keep every original Polish string and sound ID byte-for-byte.
    records = list(pl)
    for index in range(BASE_COUNT, MOD_COUNT):
        sound_id, english_text = en[index]
        translated = translations[index].encode("utf-8") if english_text else b""
        records.append((sound_id, translated))

    table_offset = 32
    strings_offset = table_offset + len(records) * 10
    output = bytearray(pl_data[:32])
    struct.pack_into("<IIII", output, 8, 5, len(records), table_offset, strings_offset)

    payload = bytearray()
    position = strings_offset
    for sound_id, raw in records:
        if raw:
            output.extend(struct.pack("<IIH", sound_id, position, len(raw)))
            payload.extend(raw)
            position += len(raw)
        else:
            output.extend(struct.pack("<IIH", sound_id, 0xFFFFFFFF, 0))
    output.extend(payload)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_bytes(output)

    # Re-open the finished file and validate header, all original strings and all new translations.
    _, check_language, check = parse_tlk(OUT_PATH)
    if check_language != 5 or len(check) != MOD_COUNT:
        raise ValueError("Built file failed header/count verification")
    if [raw for _, raw in check[:BASE_COUNT]] != [raw for _, raw in pl]:
        raise ValueError("Original Polish entries changed during build")
    for index in required:
        if check[index][1].decode("utf-8") != translations[index]:
            raise ValueError(f"Translation verification failed at entry {index}")

    digest = hashlib.sha256(output).hexdigest()
    print("BUILD OK")
    print(f"Output: {OUT_PATH.relative_to(ROOT)}")
    print(f"Entries: {len(check)}")
    print(f"Original Polish entries preserved: {BASE_COUNT}")
    print(f"New mod entries translated: {len(required)}")
    print(f"Language ID: {check_language}")
    print(f"Size: {len(output)} bytes")
    print(f"SHA256: {digest}")


if __name__ == "__main__":
    main()
