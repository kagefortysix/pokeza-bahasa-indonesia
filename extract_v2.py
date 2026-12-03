"""Extract all 427 English message packs from v2.0.2 + Mega Dimension DLC romfs.bin and seed TM from v1.0.0."""

from __future__ import annotations

import json
import re
from pathlib import Path

from gf_dat import RomfsTrinityReader, SPECIAL_TAG_RE, decode_dat, encode_dat

WORKSPACE = Path(__file__).resolve().parent
V2_ROMFS = Path(r"C:\Recomp Library\pokez-arecomp\extracted\romfs.bin")
V2_EN_DIR = WORKSPACE / "data_v2" / "en"
V2_ID_DIR = WORKSPACE / "data_v2" / "id"
V1_EN_DIR = WORKSPACE / "data" / "en"
V1_ID_DIR = WORKSPACE / "data" / "id"

KEEP_EN_COMMON = {
    "monsname", "wazaname", "tokusei", "nuts_name", "typename", "seikaku",
    "itemname", "itemname_acc", "itemname_acc_classified", "itemname_classified",
    "itemname_plural", "itemname_plural_classified",
    "place_name", "place_name_indirect", "place_name_out", "place_name_per", "place_name_spe",
    "zkn_height", "zkn_weight", "staff_list", "namelist", "trname", "initial",
    "illegalname", "event_pokename", "dressup_item_name",
    "app_common", "title_backup", "btl_pokelist", "money_window", "vs_demo", "zukan_comment_B",
}

BTL_ATTACK_PATS = [
    (re.compile(r"^\{VAR:0102:0000\} used (.+)!$"), lambda m: f"{{VAR:0102:0000}} menggunakan {m.group(1)}!"),
    (re.compile(r"^The wild \{VAR:0102:0000\} used (.+)!$"), lambda m: f"{{VAR:0102:0000}} liar menggunakan {m.group(1)}!"),
    (re.compile(r"^The opposing \{VAR:0102:0000\} used (.+)!$"), lambda m: f"{{VAR:0102:0000}} lawan menggunakan {m.group(1)}!"),
    (re.compile(r"^\{VAR:0100:000A\}’s \{VAR:0102:0000\} used (.+)!$"), lambda m: f"{{VAR:0102:0000}} milik {{VAR:0100:000A}} menggunakan {m.group(1)}!"),
]


def is_translatable(s: str) -> bool:
    stripped = SPECIAL_TAG_RE.sub("", s).strip()
    if not stripped or stripped in ("-", "—", "———", "——————", "/", ":", "!", "?", "●●", "N/A", "TBD", "ダミー"):
        return False
    return bool(re.search(r"[A-Za-z]", stripped))


def main() -> None:
    reader = RomfsTrinityReader(romfs_path=V2_ROMFS)
    packs = reader.list_english_message_packs()
    print(f"Found {len(packs)} English message packs in v2.0.2+DLC romfs.bin")

    # Build v1.0.0 translation memory (exact EN -> ID + per-file label fallback)
    tm_global = {}
    tm_by_file_label = {}
    for p in sorted(V1_ID_DIR.rglob("*.json")):
        rel = p.relative_to(V1_ID_DIR)
        en_d = json.loads((V1_EN_DIR / rel).read_text(encoding="utf-8"))
        id_d = json.loads(p.read_text(encoding="utf-8"))
        stem_rel = rel.with_suffix("").as_posix()
        for a, b in zip(en_d["entries"], id_d["entries"]):
            if a["text"] != b["text"]:
                tm_global[a["text"]] = b["text"]
                tm_by_file_label[(stem_rel, a["label"], a["text"])] = b["text"]

    exact_ok = 0
    v2_base_files = []
    v2_base_pending = set()
    sk_files = []
    reused_count = 0

    for cat, stem, pack_name in packs:
        dat_bytes, labels = reader.read_english_dat_and_labels(cat, stem, pack_name)
        entries = decode_dat(dat_bytes, labels)
        repacked = encode_dat(entries)
        if repacked != dat_bytes:
            raise RuntimeError(f"Round-trip mismatch on {cat}/{stem}")
        exact_ok += 1

        rel_dat_path = f"ik_message/dat/English/{cat}/{stem}.dat"
        out_en = V2_EN_DIR / cat / f"{stem}.json"
        out_en.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "category": cat,
            "stem": stem,
            "rel_dat_path": rel_dat_path,
            "entries": [
                {"index": e.index, "label": e.label, "flags": e.flags, "text": e.text}
                for e in entries
            ],
        }
        out_en.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

        rel = f"{cat}/{stem}"
        if cat == "common" and stem in KEEP_EN_COMMON:
            continue
        if cat == "sk" and stem == "sa_staff_list":
            continue

        # Seed base (common + script) files immediately from v1.0.0 TM
        if cat in ("common", "script"):
            if stem == "btl_attack":
                out_id = V2_ID_DIR / cat / f"{stem}.json"
                out_id.parent.mkdir(parents=True, exist_ok=True)
                id_payload = json.loads(json.dumps(payload))
                for e in id_payload["entries"]:
                    t = e["text"]
                    for pat, fn in BTL_ATTACK_PATS:
                        m = pat.match(t)
                        if m:
                            e["text"] = fn(m)
                            reused_count += 1
                            break
                out_id.write_text(json.dumps(id_payload, ensure_ascii=False, indent=2), encoding="utf-8")
                continue

            if not any(is_translatable(e.text) for e in entries):
                continue

            v2_base_files.append(rel)
            out_id = V2_ID_DIR / cat / f"{stem}.json"
            out_id.parent.mkdir(parents=True, exist_ok=True)
            id_payload = json.loads(json.dumps(payload))
            for e in id_payload["entries"]:
                txt = e["text"]
                if not is_translatable(txt):
                    # Also strip standalone {VAR:1303:...} in stand.json
                    if rel == "script/stand":
                        e["text"] = re.sub(r"\{VAR:1303:[0-9A-Fa-f,]+\}", "", txt)
                    continue
                k = (rel, e["label"], txt)
                if k in tm_by_file_label:
                    e["text"] = tm_by_file_label[k]
                    reused_count += 1
                elif txt in tm_global:
                    e["text"] = tm_global[txt]
                    reused_count += 1
                else:
                    v2_base_pending.add(txt)
            out_id.write_text(json.dumps(id_payload, ensure_ascii=False, indent=2), encoding="utf-8")
        else:
            if any(is_translatable(e.text) for e in entries):
                sk_files.append(rel)

    # Save v2 stage manifests
    (WORKSPACE / "stage_v2_base.json").write_text(
        json.dumps(
            {
                "stage": "v2_base",
                "description": "Update Base v2.0.2 (common + script delta over v1.0.0)",
                "llm_files": v2_base_files,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    # Split DLC sk/ into V2-2 (UI, Donut, Misi DLC, Cerita Utama main_d_*) and V2-3 (Side Quest DLC sub_*)
    sk_story_ui = [r for r in sk_files if not r.startswith("sk/sub_")]
    sk_sub = [r for r in sk_files if r.startswith("sk/sub_")]
    (WORKSPACE / "stage_v2_dlc1.json").write_text(
        json.dumps(
            {
                "stage": "v2_dlc1",
                "description": "DLC Mega Dimension Bagian 1: UI, Donut, Misi DLC & Cerita Utama (main_d_*)",
                "llm_files": sk_story_ui,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (WORKSPACE / "stage_v2_dlc2.json").write_text(
        json.dumps(
            {
                "stage": "v2_dlc2",
                "description": "DLC Mega Dimension Bagian 2: Side Quest DLC (sk/sub_*)",
                "llm_files": sk_sub,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print(f"Extracted {len(packs)} files ({exact_ok}/{len(packs)} byte-exact verified) -> {V2_EN_DIR}")
    print(f"Seeded {reused_count} lines from v1.0.0 TM into {V2_ID_DIR}")
    print(f"Stage V2-1 (base delta): {len(v2_base_files)} files, {len(v2_base_pending)} NEW unique strings to translate")
    print(f"Stage V2-2 (DLC UI/Donut/Story): {len(sk_story_ui)} files")
    print(f"Stage V2-3 (DLC Side Quests): {len(sk_sub)} files")


if __name__ == "__main__":
    main()
