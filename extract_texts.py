"""Extract all English .dat + .tbl message files from romfs.bin to data/en/ JSON."""

from __future__ import annotations

import json
from pathlib import Path

from gf_dat import RomfsTrinityReader, decode_dat, encode_dat

WORKSPACE = Path(__file__).resolve().parent
OUT_DIR = WORKSPACE / "data" / "en"


def main() -> None:
    reader = RomfsTrinityReader()
    packs = reader.list_english_message_packs()
    print(f"Found {len(packs)} English message packs")

    manifest = []
    exact_ok = 0

    for cat, stem, pack_name in packs:
        dat_bytes, labels = reader.read_english_dat_and_labels(cat, stem, pack_name)
        entries = decode_dat(dat_bytes, labels)
        repacked = encode_dat(entries)
        if repacked != dat_bytes:
            raise RuntimeError(f"Round-trip mismatch on {cat}/{stem}")
        exact_ok += 1

        rel_dat_path = f"ik_message/dat/English/{cat}/{stem}.dat"
        out_path = OUT_DIR / cat / f"{stem}.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "category": cat,
            "stem": stem,
            "rel_dat_path": rel_dat_path,
            "entries": [
                {
                    "index": e.index,
                    "label": e.label,
                    "flags": e.flags,
                    "text": e.text,
                }
                for e in entries
            ],
        }
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

        non_empty = sum(1 for e in entries if e.text.strip())
        words = sum(len(e.text.split()) for e in entries if e.text.strip())
        manifest.append(
            {
                "category": cat,
                "stem": stem,
                "rel_dat_path": rel_dat_path,
                "total_lines": len(entries),
                "non_empty_lines": non_empty,
                "words": words,
            }
        )

    manifest_path = WORKSPACE / "data" / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Extracted {len(packs)} files ({exact_ok}/{len(packs)} byte-exact verified) -> {OUT_DIR}")


if __name__ == "__main__":
    main()
