# Pokémon Legends: Z-A — Mod Bahasa Indonesia (100% Full + DLC Mega Dimension)

Terjemahan **Bahasa Indonesia 100% penuh** untuk *Pokémon Legends: Z-A* (Base Game **v1.0.0**, Update **v2.0.2**, hingga **DLC *Mega Dimension***).  
*(Full 100% Indonesian localization for Pokémon Legends: Z-A, supporting ZA Recomp, Switch CFW, and Emulators.)*

👉 **Unduh paket siap pakai:**
- **[GitHub Releases](https://github.com/kagefortysix/pokeza-bahasa-indonesia/releases/latest)**
- **[Nexus Mods](https://www.nexusmods.com/pokemonlegendsza/mods/65)**
- **[GameBanana](https://gamebanana.com/mods/749744)**

---

## ✨ Fitur & Cakupan

- **100% Terjemahan Penuh:**
  - **UI & Menu:** Menu utama, Opsi, Tas, Box, Status, Ringkasan Pokémon, Peta, Mode Foto, Ganti Baju, Emote, Simpan/Muat, Mystery Gift & Link Play.
  - **Pertarungan & Deskripsi:** UI Battle, seluruh pesan serangan & efek status, Rogue Mega Evolution, serta deskripsi semua Move, Ability, dan Item.
  - **Cerita Utama & Cutscene:** 100% dialog cerita utama, cutscene, Riset Mable, Z-A Royale, & seluruh tutorial/tips.
  - **NPC, Pokédex & Side Quest:** Seluruh dialog NPC kota, kafe, taksi, restoran, entri Pokédex, gelar, ribbon, dan seluruh Misi Sampingan.
  - **DLC *Mega Dimension* (paket v2.0.2):** 100% cerita utama DLC, Hyperspace Lumiose, sistem Donat, Misi DLC, dan seluruh Side Quest DLC (**383 file `.dat` / 37.881 baris teks**).
- **Gaya Bahasa Alami & Santai:** Bahasa Indonesia luwes (*aku/kamu*), enak dibaca, bukan terjemahan kaku.
- **Istilah Khas Pokémon Dipertahankan:** Nama Pokémon, Move, Ability, Item, Tipe, dan lokasi ikonik (*Lumiose City, Wild Zone, Mega Evolution, Poké Ball, Pokédex*, dll.) tetap dalam bahasa Inggris agar familiar.
- **Validasi Otomatis (`0` Error):** Seluruh tag variabel (`{VAR:...}`), ikon tombol (`{ICON:...}`), tag warna, dan jeda dialog divalidasi ketat dengan uji *round-trip* biner, serta tag artikel/jamak bahasa Inggris (`a/an/the`, `-s`) sudah dibersihkan.

---

## 📦 Pilihan Paket Unduhan (Releases)

> ⚠️ **PENTING:** Pilih file yang **sesuai persis** dengan versi game kamu, dan pastikan bahasa di dalam game disetel ke **English** (mod ini menimpa jalur `ik_message/dat/English/`).

| Versi Game | Paket Universal (ZA Recomp + Emulator + Switch CFW) | Paket Ringan (khusus ZA Recomp) |
|---|---|---|
| **v2.0.2 (+ DLC *Mega Dimension*)** | `PokeZA_BahasaIndonesia_v2.0.2_DLC_Universal.zip` (383 `.dat` + `data.trpfd`) | `PokeZA_BahasaIndonesia_v2.0.2_DLC.zip` (383 `.dat`) |
| **v1.0.0 (Base Game)** | `PokeZA_BahasaIndonesia_v1.0.0_Universal.zip` (273 `.dat` + `data.trpfd`) | `PokeZA_BahasaIndonesia_v1.0.0.zip` (273 `.dat`) |

---

## 🛠️ Cara Pasang

1. **ZA Recomp (PC Native Port):**
   - *Drag & drop* file `.zip` langsung ke jendela ZA Recomp (halaman **Mods**), atau ekstrak folder `BahasaIndonesia` ke folder `mods/` ZA Recomp, lalu pastikan aktif (dicentang).
2. **Emulator (Eden / Citron / Sudachi / Yuzu):**
   - Klik kanan game → **Open Mod Data Location** → ekstrak folder `BahasaIndonesia` ke sana (`.../load/0100F43008C44000/BahasaIndonesia/romfs/...`) → aktifkan di **Properties → Add-Ons**.
3. **Ryujinx:**
   - Klik kanan game → **Open Mods Directory** → ekstrak folder `BahasaIndonesia` ke sana (`.../mods/contents/0100f43008c44000/BahasaIndonesia/romfs/...`).
4. **Nintendo Switch CFW (Atmosphère):**
   - Buka folder `BahasaIndonesia` di dalam paket **Universal**, lalu salin folder `romfs` ke:
     `sdmc:/atmosphere/contents/0100F43008C44000/romfs/`

> **Catatan Mod Lain (Switch CFW / Emulator):** Paket Universal menyertakan `romfs/arc/data.trpfd` yang sudah di-*patch* agar langsung *plug & play*. Jika dipakai bersamaan dengan mod `romfs` lain yang juga membawa `arc/data.trpfd`, gabungkan dulu menggunakan **TRPFD Mod Manager** atau **Trinity Mod Loader**. Di **ZA Recomp**, `trpfd_unlist` berjalan otomatis sehingga aman dipakai bersama mod lain.

---

## 🔧 Build Ulang dari Source (Untuk Kontributor / Edit Teks)

Repo ini tidak menyertakan file asli Nintendo (`romfs.bin`, `data/en/`, atau `data.trpfd`). Untuk mengedit teks dan mem-build ulang file `.dat` menggunakan salinan game milikmu sendiri:

1. Siapkan `romfs.bin` dari instalasi ZA Recomp milikmu (pastikan path di `extract_v2.py` / `extract_texts.py` sesuai).
2. Ekstrak referensi teks Inggris:
   ```bash
   python extract_v2.py      # untuk v2.0.2 + DLC
   # atau:
   python extract_texts.py   # untuk v1.0.0
   ```
3. Edit terjemahan JSON di `data_v2/id/` (atau `data/id/` untuk v1.0.0).
4. Validasi ketat & build file `.dat`:
   ```bash
   python build_mod_v2.py --strict --install
   ```
5. *(Opsional, untuk Switch CFW / Emulator)* Patch `arc/data.trpfd`:
   ```bash
   python patch_trpfd.py --romfs <path/to/romfs.bin> --mod-romfs dist_v2/BahasaIndonesia/romfs --out data.trpfd
   ```

---

## 🙏 Credits & Disclaimer

- **Translation & Packaging:** Dibuat dari nol dengan bantuan AI (*AI-assisted translation*), tools `.dat`/`trpfd` kustom, dan validasi tag kontrol otomatis.
- **PC Port:** Terima kasih kepada [Hexveil404](https://github.com/Hexveil404/PokeZ-ARecomp) (**ZA Recomp**) dan [Peiikai](https://github.com/peiikai/LASRecomp) (**LAS Recomp**).
- **Disclaimer:** Ini adalah proyek lokalisasi penggemar (*fan-made*) tidak resmi dan tidak berafiliasi dengan Nintendo, Game Freak, Creatures, atau The Pokémon Company.
