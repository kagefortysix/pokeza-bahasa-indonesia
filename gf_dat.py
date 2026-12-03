"""Game Freak .dat (UTF-16LE XOR) + AHTB .tbl + Switch RomFS / Trinity (TRPFD/TRPFS) helpers."""

from __future__ import annotations

import ctypes
import re
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

DEFAULT_ROMFS_PATH = Path(r"C:\Recomp Library\pokez-arecomp\recompdata\extracted\romfs.bin")
DEFAULT_OOZ_DLL = Path(r"C:\Recomp Library\pokez-arecomp\zaprompts\_internal\ooz.dll")

TAG_RE = re.compile(
    r"\{\{|\}\}"
    r"|\{ICON:([^}]+)\}"
    r"|\{VAR:([0-9A-Fa-f]{4})(?::([0-9A-Fa-f,]+))?\}"
    r"|\{NULL\}"
    r"|\{U16:([0-9A-Fa-f]{4})\}"
    r"|\{SYM:([0-9A-Fa-f]{4})\}"
)

# Extract only special tags (excluding escaped braces) for validation
SPECIAL_TAG_RE = re.compile(
    r"\{ICON:[^}]+\}|\{VAR:[0-9A-Fa-f]{4}(?::[0-9A-Fa-f,]+)?\}|\{NULL\}|\{U16:[0-9A-Fa-f]{4}\}|\{SYM:[0-9A-Fa-f]{4}\}"
)

# English-only grammar tags that may be omitted in Indonesian (articles, plural -s, he/she, soft-wrap BE00)
OPTIONAL_GRAMMAR_TAG_RE = re.compile(
    r"^\{VAR:(?:1000|1001|1100|1101|1300|1301|1302|1303|BE00)(?::[0-9A-Fa-f,]+)?\}$"
)


def fnv1a_64_gf(s: str) -> int:
    h = 0xCBF29CE484222645
    for b in s.encode("utf-8"):
        h ^= b
        h = (h * 0x00000100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def _u16(buf: bytes, o: int) -> int:
    return struct.unpack_from("<H", buf, o)[0]


def _u32(buf: bytes, o: int) -> int:
    return struct.unpack_from("<I", buf, o)[0]


def _i32(buf: bytes, o: int) -> int:
    return struct.unpack_from("<i", buf, o)[0]


def _u64(buf: bytes, o: int) -> int:
    return struct.unpack_from("<Q", buf, o)[0]


def _fb_field(buf: bytes, tbl: int, idx: int) -> int:
    vt = tbl - _i32(buf, tbl)
    vlen = _u16(buf, vt)
    if 4 + idx * 2 >= vlen:
        return 0
    return _u16(buf, vt + 4 + idx * 2)


def _fb_vec(buf: bytes, tbl: int, idx: int) -> Tuple[int | None, int]:
    fo = _fb_field(buf, tbl, idx)
    if fo == 0:
        return None, 0
    v = tbl + fo
    v += _u32(buf, v)
    return v + 4, _u32(buf, v)


def _fb_str(buf: bytes, off: int) -> str:
    off += _u32(buf, off)
    n = _u32(buf, off)
    return buf[off + 4 : off + 4 + n].decode("utf-8", errors="replace")


def u16s_to_text(u16s: List[int]) -> str:
    if not u16s or u16s[-1] != 0:
        raise ValueError("DAT string missing null terminator")
    out: List[str] = []
    j = 0
    n = len(u16s) - 1
    while j < n:
        c = u16s[j]
        j += 1
        if c == 0x10:
            tlen = u16s[j]
            j += 1
            ttype = u16s[j]
            j += 1
            args = u16s[j : j + tlen - 1]
            j += tlen - 1
            if ttype == 0xBD0A and len(args) == 1 and j + args[0] <= n:
                icon_u16s = u16s[j : j + args[0]]
                icon_name = "".join(chr(x) for x in icon_u16s)
                if "{" not in icon_name and "}" not in icon_name and all(0x20 <= x < 0x7F for x in icon_u16s):
                    j += args[0]
                    out.append(f"{{ICON:{icon_name}}}")
                    continue
            if args:
                out.append(f"{{VAR:{ttype:04X}:" + ",".join(f"{a:04X}" for a in args) + "}")
            else:
                out.append(f"{{VAR:{ttype:04X}}}")
        elif c == 0x00:
            out.append("{NULL}")
        elif c == 0x0A:
            out.append("\n")
        elif 0xD800 <= c <= 0xDFFF:
            out.append(f"{{U16:{c:04X}}}")
        elif 0xE000 <= c <= 0xF8FF:
            out.append(f"{{SYM:{c:04X}}}")
        else:
            ch = chr(c)
            if ch == "{":
                out.append("{{")
            elif ch == "}":
                out.append("}}")
            else:
                out.append(ch)
    return "".join(out)


def text_to_u16s(text: str) -> List[int]:
    out: List[int] = []
    pos = 0
    for m in TAG_RE.finditer(text):
        if m.start() > pos:
            seg = text[pos : m.start()]
            if "{" in seg or "}" in seg:
                raise ValueError(f"Unmatched brace in segment: {seg!r} (full: {text!r})")
            raw = seg.encode("utf-16-le")
            out.extend(struct.unpack(f"<{len(raw) // 2}H", raw))
        tok = m.group(0)
        if tok == "{{":
            out.append(ord("{"))
        elif tok == "}}":
            out.append(ord("}"))
        elif tok == "{NULL}":
            out.append(0)
        elif m.group(1) is not None:
            icon_name = m.group(1)
            raw_icon = icon_name.encode("utf-16-le")
            icon_u16s = struct.unpack(f"<{len(raw_icon) // 2}H", raw_icon)
            out.append(0x10)
            out.append(2)
            out.append(0xBD0A)
            out.append(len(icon_u16s))
            out.extend(icon_u16s)
        elif m.group(2) is not None:
            ttype = int(m.group(2), 16)
            args = [int(x, 16) for x in m.group(3).split(",")] if m.group(3) else []
            out.append(0x10)
            out.append(1 + len(args))
            out.append(ttype)
            out.extend(args)
        elif m.group(4) is not None:
            out.append(int(m.group(4), 16))
        elif m.group(5) is not None:
            out.append(int(m.group(5), 16))
        pos = m.end()
    if pos < len(text):
        seg = text[pos:]
        if "{" in seg or "}" in seg:
            raise ValueError(f"Unmatched brace in tail segment: {seg!r} (full: {text!r})")
        raw = seg.encode("utf-16-le")
        out.extend(struct.unpack(f"<{len(raw) // 2}H", raw))
    out.append(0)
    return out


def extract_tags(text: str) -> List[str]:
    return SPECIAL_TAG_RE.findall(text)


def extract_required_tags(text: str) -> List[str]:
    return [t for t in SPECIAL_TAG_RE.findall(text) if not OPTIONAL_GRAMMAR_TAG_RE.match(t)]


@dataclass
class DatEntry:
    index: int
    label: str
    flags: int
    text: str


def decode_dat(data: bytes, labels: List[str] | None = None) -> List[DatEntry]:
    text_sections, line_count, total_len, initial_key, sec_off = struct.unpack_from("<HHIII", data, 0)
    if text_sections != 1 or initial_key != 0 or sec_off != 0x10:
        raise ValueError(f"Unsupported DAT header: {(text_sections, line_count, total_len, initial_key, sec_off)}")
    sec_len = _u32(data, sec_off)
    if sec_len != total_len or sec_len != len(data) - 0x10:
        raise ValueError(f"DAT section length mismatch: sec_len={sec_len}, total_len={total_len}, actual={len(data) - 0x10}")

    entries: List[DatEntry] = []
    key = 0x7C89
    for i in range(line_count):
        off, length, flags = struct.unpack_from("<IHH", data, sec_off + 4 + i * 8)
        k = key
        pos = sec_off + off
        u16s: List[int] = []
        for j in range(length):
            c = _u16(data, pos + j * 2) ^ k
            k = ((k << 3) | (k >> 13)) & 0xFFFF
            u16s.append(c)
        lbl = labels[i] if (labels is not None and i < len(labels)) else f"line_{i:04d}"
        entries.append(DatEntry(index=i, label=lbl, flags=flags, text=u16s_to_text(u16s)))
        key = (key + 0x2983) & 0xFFFF
    return entries


def encode_dat(entries: List[DatEntry]) -> bytes:
    line_count = len(entries)
    out_entries = bytearray()
    meta_out: List[Tuple[int, int, int]] = []
    base_off = 4 + line_count * 8
    key = 0x7C89
    for entry in entries:
        u16s = text_to_u16s(entry.text)
        if len(u16s) > 0xFFFF:
            raise ValueError(f"Entry {entry.index} ({entry.label}) exceeds u16 length: {len(u16s)}")
        cur_off = base_off + len(out_entries)
        meta_out.append((cur_off, len(u16s), entry.flags))
        k = key
        for c in u16s:
            out_entries += struct.pack("<H", c ^ k)
            k = ((k << 3) | (k >> 13)) & 0xFFFF
        if len(out_entries) % 4 != 0:
            out_entries += b"\x00\x00"
        key = (key + 0x2983) & 0xFFFF

    new_sec_len = 4 + line_count * 8 + len(out_entries)
    out = bytearray()
    out += struct.pack("<HHIII", 1, line_count, new_sec_len, 0, 0x10)
    out += struct.pack("<I", new_sec_len)
    for o, l, fl in meta_out:
        out += struct.pack("<IHH", o, l, fl)
    out += out_entries
    return bytes(out)


def decode_ahtb(data: bytes) -> List[str]:
    if data[:4] != b"AHTB":
        raise ValueError(f"Invalid AHTB magic: {data[:4]!r}")
    count = _u32(data, 4)
    pos = 8
    labels: List[str] = []
    for _ in range(count):
        _hash = _u64(data, pos)
        slen = _u16(data, pos + 8)
        raw = data[pos + 10 : pos + 10 + slen]
        labels.append(raw.rstrip(b"\x00").decode("utf-8", errors="replace"))
        pos += 10 + slen
    return labels


class RomfsTrinityReader:
    def __init__(self, romfs_path: Path = DEFAULT_ROMFS_PATH, ooz_dll: Path = DEFAULT_OOZ_DLL):
        self.romfs_path = romfs_path
        self.ooz = ctypes.CDLL(str(ooz_dll))
        self.ooz.ooz_decompress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
        self.ooz.ooz_decompress.restype = ctypes.c_int

        with open(self.romfs_path, "rb") as f:
            hdr = struct.unpack("<10Q", f.read(80))
            _, _, _, dir_meta_off, dir_meta_sz, _, _, file_meta_off, file_meta_sz, data_off = hdr
            f.seek(dir_meta_off)
            dir_meta = f.read(dir_meta_sz)
            f.seek(file_meta_off)
            file_meta = f.read(file_meta_sz)

            self.romfs_files = self._walk_romfs(dir_meta, file_meta, data_off, 0, "")
            trpfd_off, trpfd_sz = self.romfs_files["/arc/data.trpfd"]
            self.trpfs_off, trpfs_sz = self.romfs_files["/arc/data.trpfs"]

            f.seek(trpfd_off)
            trpfd = f.read(trpfd_sz)
            f.seek(self.trpfs_off)
            magic = f.read(8)
            if magic != b"ONEPACK\x00":
                raise ValueError(f"Unexpected ONEPACK magic: {magic!r}")
            fs_tbl_off = struct.unpack("<Q", f.read(8))[0]
            f.seek(self.trpfs_off + fs_tbl_off)
            trpfs_meta = f.read(trpfs_sz - fs_tbl_off)

        fs_root = _u32(trpfs_meta, 0)
        fs_h_pos, fs_h_n = _fb_vec(trpfs_meta, fs_root, 0)
        fs_o_pos, fs_o_n = _fb_vec(trpfs_meta, fs_root, 1)
        assert fs_h_pos is not None and fs_o_pos is not None
        all_offs = [_u64(trpfs_meta, fs_o_pos + i * 8) for i in range(fs_o_n)]
        self.pack_offsets: Dict[int, Tuple[int, int]] = {}
        for i in range(fs_h_n):
            h = _u64(trpfs_meta, fs_h_pos + i * 8)
            start = all_offs[i]
            end = all_offs[i + 1] if i + 1 < fs_o_n else fs_tbl_off
            self.pack_offsets[h] = (start, end - start)

        root = _u32(trpfd, 0)
        pn_pos, pn_n = _fb_vec(trpfd, root, 1)
        assert pn_pos is not None
        self.packs: List[str] = [_fb_str(trpfd, pn_pos + i * 4) for i in range(pn_n)]

    def _walk_romfs(
        self, dir_meta: bytes, file_meta: bytes, data_off: int, dir_off: int, prefix: str
    ) -> Dict[str, Tuple[int, int]]:
        INVALID = 0xFFFFFFFF
        _, _, child_dir, child_file, _, name_len = struct.unpack_from("<6I", dir_meta, dir_off)
        name = dir_meta[dir_off + 24 : dir_off + 24 + name_len].decode("utf-8", errors="replace")
        cur = f"{prefix}/{name}" if name else ""
        res: Dict[str, Tuple[int, int]] = {}
        fo = child_file
        while fo != INVALID:
            _, f_sib, f_off, f_sz, _, f_nlen = struct.unpack_from("<IIQQII", file_meta, fo)
            fname = file_meta[fo + 32 : fo + 32 + f_nlen].decode("utf-8", errors="replace")
            res[f"{cur}/{fname}"] = (data_off + f_off, f_sz)
            fo = f_sib
        co = child_dir
        while co != INVALID:
            res.update(self._walk_romfs(dir_meta, file_meta, data_off, co, cur))
            _, co, _, _, _, _ = struct.unpack_from("<6I", dir_meta, co)
        return res

    def list_english_message_packs(self) -> List[Tuple[str, str, str]]:
        """Return list of (category, stem, pack_name) for common, script, and sk (DLC)."""
        out: List[Tuple[str, str, str]] = []
        for p in self.packs:
            if not p.startswith("arc/ik_messagedatEnglish"):
                continue
            rest = p[len("arc/ik_messagedatEnglish") :]
            if rest.startswith("common"):
                cat = "common"
                stem = re.sub(r"\.(dat|tbl)\.trpak$", "", rest[len("common") :])
            elif rest.startswith("script"):
                cat = "script"
                stem = re.sub(r"\.(dat|tbl)\.trpak$", "", rest[len("script") :])
            elif rest.startswith("sk"):
                cat = "sk"
                stem = re.sub(r"\.(dat|tbl)\.trpak$", "", rest[len("sk") :])
            else:
                continue
            out.append((cat, stem, p))
        return sorted(out)

    def read_trpak_members(self, pack_name: str) -> Dict[int, bytes]:
        ph = fnv1a_64_gf(pack_name)
        poff, psz = self.pack_offsets[ph]
        with open(self.romfs_path, "rb") as f:
            f.seek(self.trpfs_off + poff)
            trpak = f.read(psz)
        pk_root = _u32(trpak, 0)
        pk_h_pos, pk_h_n = _fb_vec(trpak, pk_root, 0)
        pk_f_pos, pk_f_n = _fb_vec(trpak, pk_root, 1)
        assert pk_h_pos is not None and pk_f_pos is not None
        members: Dict[int, bytes] = {}
        for i in range(pk_f_n):
            h = _u64(trpak, pk_h_pos + i * 8)
            ftbl = pk_f_pos + i * 4
            ftbl += _u32(trpak, ftbl)
            fo1 = _fb_field(trpak, ftbl, 1)
            fo3 = _fb_field(trpak, ftbl, 3)
            ctype = trpak[ftbl + fo1] if fo1 else 0
            usize = _u64(trpak, ftbl + fo3) if fo3 else 0
            dpos, dlen = _fb_vec(trpak, ftbl, 4)
            assert dpos is not None
            raw = trpak[dpos : dpos + dlen]
            if ctype == 3:
                out = ctypes.create_string_buffer(usize + 64)
                res = self.ooz.ooz_decompress(raw, len(raw), out, usize)
                if res != usize:
                    raise RuntimeError(f"ooz_decompress failed for {pack_name} hash={h:#x}: got {res}, expected {usize}")
                members[h] = out.raw[:usize]
            else:
                members[h] = raw
        return members

    def read_english_dat_and_labels(self, cat: str, stem: str, pack_name: str) -> Tuple[bytes, List[str]]:
        members = self.read_trpak_members(pack_name)
        h_dat = fnv1a_64_gf(f"ik_message/dat/English/{cat}/{stem}.dat")
        h_tbl = fnv1a_64_gf(f"ik_message/dat/English/{cat}/{stem}.tbl")
        dat_bytes = members[h_dat]
        labels = decode_ahtb(members[h_tbl]) if h_tbl in members else []
        return dat_bytes, labels
