"""Patch arc/data.trpfd so the game loads loose .dat files from romfs (Switch CFW / Eden / Ryujinx / yuzu).

Removes the hashes of the mod's files from `file_hashes` (field 0) and the matching entries from
`file_info` (field 2) in place. Everything else (pack names, pack info, other files) is untouched.
"""

from __future__ import annotations

import argparse
import struct
from pathlib import Path
from typing import Dict, Iterable, List, Set

from gf_dat import RomfsTrinityReader, _fb_field, _fb_vec, _u32, _u64, fnv1a_64_gf


def read_trpfd(romfs_path: Path) -> bytes:
    reader = RomfsTrinityReader(romfs_path=romfs_path)
    off, sz = reader.romfs_files["/arc/data.trpfd"]
    with open(romfs_path, "rb") as f:
        f.seek(off)
        return f.read(sz)


def file_map(buf: bytes) -> Dict[int, int]:
    """hash -> pack_index"""
    root = _u32(buf, 0)
    fh_pos, fh_n = _fb_vec(buf, root, 0)
    fi_pos, fi_n = _fb_vec(buf, root, 2)
    assert fh_pos is not None and fi_pos is not None and fh_n == fi_n
    out = {}
    for i in range(fh_n):
        h = _u64(buf, fh_pos + i * 8)
        t = fi_pos + i * 4
        t += _u32(buf, t)
        o = _fb_field(buf, t, 0)
        out[h] = _u64(buf, t + o) if o else 0
    return out


def unlist(buf: bytes, remove: Set[int]) -> bytes:
    out = bytearray(buf)
    root = _u32(buf, 0)
    fh_pos, fh_n = _fb_vec(buf, root, 0)
    fi_pos, fi_n = _fb_vec(buf, root, 2)
    assert fh_pos is not None and fi_pos is not None and fh_n == fi_n

    keep_idx: List[int] = [i for i in range(fh_n) if _u64(buf, fh_pos + i * 8) not in remove]

    # Rewrite file_hashes (inline u64s)
    for new_i, old_i in enumerate(keep_idx):
        struct.pack_into("<Q", out, fh_pos + new_i * 8, _u64(buf, fh_pos + old_i * 8))
    struct.pack_into("<I", out, fh_pos - 4, len(keep_idx))

    # Rewrite file_info (u32 offsets relative to each element's own position)
    for new_i, old_i in enumerate(keep_idx):
        old_slot = fi_pos + old_i * 4
        target = old_slot + _u32(buf, old_slot)
        new_slot = fi_pos + new_i * 4
        struct.pack_into("<I", out, new_slot, target - new_slot)
    struct.pack_into("<I", out, fi_pos - 4, len(keep_idx))

    # Zero the now-unused tail slots for cleanliness
    for i in range(len(keep_idx), fh_n):
        struct.pack_into("<Q", out, fh_pos + i * 8, 0)
        struct.pack_into("<I", out, fi_pos + i * 4, 0)
    return bytes(out)


def mod_hashes(mod_romfs: Path) -> Dict[int, str]:
    out = {}
    for f in mod_romfs.rglob("*"):
        if f.is_file() and f.suffix != ".trpfd":
            rel = f.relative_to(mod_romfs).as_posix()
            out[fnv1a_64_gf(rel)] = rel
    return out


def patch(romfs_path: Path, mod_romfs: Path, out_path: Path) -> None:
    orig = read_trpfd(romfs_path)
    before = file_map(orig)
    hashes = mod_hashes(mod_romfs)
    listed = {h for h in hashes if h in before}
    not_listed = [hashes[h] for h in hashes if h not in before]

    patched = unlist(orig, listed)
    after = file_map(patched)

    # Strict verification
    assert len(after) == len(before) - len(listed), "count mismatch"
    assert not (set(after) & listed), "removed hash still present"
    for h, p in after.items():
        assert before[h] == p, f"pack index changed for {h:#x}"
    root = _u32(patched, 0)
    fh_pos, fh_n = _fb_vec(patched, root, 0)
    hs = [_u64(patched, fh_pos + i * 8) for i in range(fh_n)]
    assert hs == sorted(hs), "hashes not sorted"
    assert len(patched) == len(orig)
    for fi in (1, 3):  # pack_names / pack_info untouched
        a = _fb_vec(orig, _u32(orig, 0), fi)
        b = _fb_vec(patched, _u32(patched, 0), fi)
        assert a == b

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(patched)
    print(f"{out_path}: unlisted {len(listed)}/{len(hashes)} mod files "
          f"({len(before)} -> {len(after)} entries); not in trpfd: {len(not_listed)}")
    if not_listed:
        print("  not listed (loaded loose already):", not_listed[:5])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--romfs", required=True, type=Path)
    ap.add_argument("--mod-romfs", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    patch(a.romfs, a.mod_romfs, a.out)


if __name__ == "__main__":
    main()
