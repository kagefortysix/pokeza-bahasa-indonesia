"""Validate translated JSON files under data/id/ and build ZA Recomp .dat mod."""

from __future__ import annotations

import argparse
import json
import shutil
from collections import Counter
from pathlib import Path
from typing import List, Tuple

from gf_dat import DatEntry, decode_dat, encode_dat, extract_required_tags, extract_tags, text_to_u16s

WORKSPACE = Path(__file__).resolve().parent
EN_DIR = WORKSPACE / "data" / "en"
ID_DIR = WORKSPACE / "data" / "id"
DIST_DIR = WORKSPACE / "dist" / "BahasaIndonesia"

DEFAULT_INSTALL_TARGETS = [
    Path(r"C:\Recomp Library\pokez-arecomp\recompdata\mods\BahasaIndonesia"),
    Path(r"C:\Recomp Library\pokez-arecomp\mods\BahasaIndonesia"),
]


def validate_file(en_path: Path, id_path: Path) -> Tuple[List[DatEntry], List[str]]:
    en_data = json.loads(en_path.read_text(encoding="utf-8"))
    id_data = json.loads(id_path.read_text(encoding="utf-8"))

    en_entries = en_data["entries"]
    id_entries = id_data["entries"]
    errors: List[str] = []

    if len(en_entries) != len(id_entries):
        errors.append(f"Line count mismatch: en={len(en_entries)} vs id={len(id_entries)}")
        return [], errors

    built: List[DatEntry] = []
    for e_en, e_id in zip(en_entries, id_entries):
        idx = e_en["index"]
        if e_id["index"] != idx:
            errors.append(f"Line {idx}: index mismatch ({e_id['index']})")
            continue

        txt_en = e_en["text"]
        txt_id = e_id["text"]

        # Verify required tags match as multiset and no invented tags exist
        req_en = Counter(extract_required_tags(txt_en))
        req_id = Counter(extract_required_tags(txt_id))
        all_en = Counter(extract_tags(txt_en))
        all_id = Counter(extract_tags(txt_id))
        extra_tags = all_id - all_en
        if req_en != req_id or extra_tags:
            errors.append(
                f"Line {idx} ({e_en['label']}): tag mismatch\n"
                f"  EN req: {dict(req_en)}\n"
                f"  ID req: {dict(req_id)}\n"
                f"  Extra : {dict(extra_tags)}\n"
                f"  EN: {txt_en!r}\n"
                f"  ID: {txt_id!r}"
            )
            continue

        # Verify braces / encoding
        try:
            u16s = text_to_u16s(txt_id)
            if len(u16s) > 0xFFFF:
                errors.append(f"Line {idx}: exceeds u16 length ({len(u16s)})")
                continue
        except Exception as exc:
            errors.append(f"Line {idx} ({e_en['label']}): encode error: {exc}")
            continue

        # Always preserve original index, label, and flags from EN
        built.append(
            DatEntry(
                index=idx,
                label=e_en["label"],
                flags=e_en["flags"],
                text=txt_id,
            )
        )

    return built, errors


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--install", action="store_true", help="Copy built mod to ZA Recomp mods folders")
    parser.add_argument("--strict", action="store_true", help="Fail if any validation error occurs")
    args = parser.parse_args()

    id_files = sorted(ID_DIR.rglob("*.json"))
    if not id_files:
        raise SystemExit(f"No translated JSON files found in {ID_DIR}")

    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    (DIST_DIR / "romfs").mkdir(parents=True, exist_ok=True)

    total_files = 0
    total_lines = 0
    total_translated = 0
    all_errors: List[str] = []

    for id_path in id_files:
        rel = id_path.relative_to(ID_DIR)
        en_path = EN_DIR / rel
        if not en_path.exists():
            all_errors.append(f"{rel}: missing source file {en_path}")
            continue

        en_data = json.loads(en_path.read_text(encoding="utf-8"))
        entries, errs = validate_file(en_path, id_path)
        if errs:
            for err in errs:
                all_errors.append(f"{rel}: {err}")
            if args.strict:
                continue

        if not entries:
            continue

        dat_bytes = encode_dat(entries)
        # Round-trip decode verify!
        check = decode_dat(dat_bytes)
        if len(check) != len(entries) or any(c.text != e.text or c.flags != e.flags for c, e in zip(check, entries)):
            all_errors.append(f"{rel}: post-encode decode verification failed!")
            continue

        out_dat = DIST_DIR / "romfs" / en_data["rel_dat_path"]
        out_dat.parent.mkdir(parents=True, exist_ok=True)
        out_dat.write_bytes(dat_bytes)

        changed = sum(
            1
            for e_en, e_id in zip(en_data["entries"], entries)
            if e_en["text"].strip() and e_en["text"] != e_id.text
        )
        total_files += 1
        total_lines += sum(1 for e in en_data["entries"] if e["text"].strip())
        total_translated += changed

    print(f"Built {total_files} .dat files ({total_translated}/{total_lines} non-empty lines localized) -> {DIST_DIR}")
    if all_errors:
        print(f"VALIDATION ERRORS ({len(all_errors)}):")
        for e in all_errors[:50]:
            print("  -", e)
        if args.strict:
            raise SystemExit(1)

    if args.install:
        for target in DEFAULT_INSTALL_TARGETS:
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(DIST_DIR, target)
            print(f"Installed mod -> {target}")


if __name__ == "__main__":
    main()
