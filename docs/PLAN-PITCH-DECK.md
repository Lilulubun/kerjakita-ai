# Rencana deck pitch KerjaKitaAI (Bolt Slides)

Status: rencana saja, belum ada kode. Ditulis 30 Nov 2026 untuk pitching ANGEL 1 Des 2026.
Ditulis supaya model yang lebih murah bisa mengerjakannya langkah demi langkah tanpa menebak.

## 0. Sudut pandang investor: apa yang membuat saya mau mendanai

Investor tidak mendanai fitur. Mereka mendanai lima hal, dan deck ini disusun untuk menjawab kelimanya:

1. **Masalah yang terasa, dengan angka.** "Penilaian ada, tapi tidak dibaca dan tidak dipakai."
2. **Produk nyata, bukan janji.** Data masuk, keputusan keluar, setiap klaim bisa ditelusuri ke bukti. Tunjukkan layar asli, bukan mockup.
3. **Alasan HR berani membeli (kepercayaan).** Anonim, bukan alat pengawasan, bukan dasar sanksi, AI tidak menulis langsung ke data. Untuk produk HR, ini moat, bukan catatan kaki.
4. **Bukti eksekusi tim.** Repo mulai 27 Nov 2026; per 30 Nov: 146 commit, 225 tes otomatis lulus, live di satu VPS.
5. **Model bisnis, pasar, dan permintaan yang jelas.** **Ini yang belum ada di repo.** Tanpa ini investor tidak bisa bilang ya. Lihat §6, jangan dikarang.

Aturan keras: semua angka di deck berasal dari repo/PRD (sumbernya disebut di §4) atau dari tim. Tidak ada angka pasar, harga, kutipan pelanggan, atau nama yang dikarang.

## 1. Tempat dan cara membangun

- **Lokasi:** folder baru `pitch/` di repo `kerjakita-ai`, berisi salinan `stackblitz/bolt-slides` (lisensi MIT; simpan `LICENSE`-nya di `pitch/`). Hapus `.git`, `.github/`, dan `.bolt/` dari salinan.
- **Isolasi:** `pitch/` tidak ikut Docker/app. Tambahkan `pitch/` ke `.dockerignore` (bila ada) dan pastikan `ruff`/pytest tidak menyentuhnya.
- **Jalankan:** `cd pitch && npm install && npm run dev`. Build: `npm run build` → `pitch/dist/`. Set `base: './'` di `vite.config.ts` supaya `dist/` bisa dibuka dari path mana pun.
- **Ikuti skill Bolt Slides** (`.bolt/skills/slides/SKILL.md` di repo asal): jangan sentuh `src/deck/`, hapus semua slide demo di `src/App.tsx`, tema hanya lewat blok `:root` di `src/styles/tokens.css`.
- **Bagikan:** publikasikan `dist/` sebagai tautan (Artifact claude.ai privat) untuk juri/investor; presentasi dari laptop dengan `npm run dev` atau `npm run preview`.

## 2. Tema (dari brand emerald di `static/app.css`)

| Token Bolt Slides | Nilai | Sumber |
|---|---|---|
| `--primary` | `#08785E` | `static/app.css` baris 308 (Emerald Theme) |
| warna hover/gelap aksen | `#065C48` | `static/app.css` baris 393 |
| `--fg` (teks) | `#172B25` | `static/app.css` baris 315 |
| `--bg` | putih hangat (keluarga *warm minimal* di skill) | pilihan desain |
| `--font-head`, `--font-body` | Figtree (Google Fonts, `@import` di `base.css`) | `--font-family-heading/body` di tema Astryx |

- Mode terang (`color-scheme: light`), satu aksen emerald, dipakai hemat.
- `index.html`: `<title>KerjaKitaAI — Pitch ANGEL 2026</title>`, favicon emoji 🌿 (atau 📈).
- Gambar sampul: `static/images/login-cover.jpg` (1014×590, sudah ada di repo) → `pitch/public/cover.jpg`.

## 3. Bahan visual yang harus disiapkan dulu

Tangkapan layar aplikasi asli, bukan mockup. Jalankan app lokal dengan seed demo (`make reset-demo` di DB lokal), login HR, lalu Playwright pada 1440×900, `deviceScaleFactor: 2`, mode terang:

| Berkas | Route | Untuk slide |
|---|---|---|
| `public/shot-beranda.png` | `/` | 6 |
| `public/shot-profil.png` | `/employees/<id Ana>` (gulir ke "Profil kinerja per indikator" + "Dari mana angka ini") | 7 |
| `public/shot-bukti.png` | `/evidence` atau jejak bukti di profil | 7 (cadangan) |
| `public/shot-laporan.png` | `/reports/organization` (radar + sebaran) | 10 (opsional) |

Untuk slide 8 (Chat): jalankan dua pertanyaan di `/assistant` pada app lokal/live dan **salin jawaban aslinya** (boleh dipotong, jangan diubah isinya): "Budi bagus di aspek apa?" lalu satu pertanyaan bukti, mis. "Bukti apa yang mendukung Komunikasi klien Budi?".

## 4. Fakta yang boleh dipakai (sudah dicek 30 Nov 2026)

| Fakta | Nilai | Sumber |
|---|---|---|
| Positioning | "Dashboard pusat untuk aksi post-assessment" | PRD v2 hlm. 3 |
| Kalimat pitch | "GPT menunggu kamu bertanya. KerjaKitaAI bekerja sebelum kamu bertanya." | PRD v2 hlm. 3 |
| Masalah | subjektif, recency bias, hasil berhenti jadi arsip; Excel menghitung tapi tidak membaca feedback | PRD v2 hlm. 2 |
| Alternatif | spreadsheet/formulir, chatbot AI umum, dashboard memori | PRD v2 hlm. 3 |
| Data demo | 1 jabatan (Business Development), 4 indikator, 8 orang fiktif, 2 periode terisi + 1 kosong untuk impor live, 244 kutipan feedback, 7 tema | `app/services/seed.py`, DB hasil seed |
| MCP | 13 tool (10 baca, 3 tulis ke staging), Bearer per customer, `/mcp/v1` | PRD v2 hlm. 11 |
| Eksekusi | repo mulai 27 Nov 2026; 146 commit; 225 tes lulus (4 dilewati); ruff bersih; smoke lulus | `git log`, `make check`, 30 Nov |
| Infrastruktur | satu VPS, Dokploy Compose 2 service, ±250–350 MB RAM | PRD v2 hlm. 11 |
| Kalimat penjaga | "bahan diskusi pengembangan, bukan dasar promosi atau sanksi" | ADR 0006 / `app/copy.py` |

Catatan: 8 orang dan 244 kutipan adalah **data demo**, bukan traksi. Selalu sebut "data demo".

## 5. Alur slide (14 slide, ±6–7 menit)

Bahasa slide: Indonesia. Setiap slide wajib punya `notes` (poin bicara). Tidak ada `Agenda`, `Section`, `Globe`, `Pricing` (kecuali harga sudah diputuskan), `Quote` (tidak ada kutipan pelanggan nyata).

| # | Komponen | Isi (judul → isi) | Build / catatan |
|---|---|---|---|
| 1 | `Cover` + `image` | Kicker "ANGEL Innovation Hackathon 2026 · Track AI". Judul **KerjaKitaAI**. Subjudul "Penilaian kinerja yang dibaca, lalu dipakai." Foot: nama tim · 1 Desember 2026 | gambar `cover.jpg` |
| 2 | `Slide center` | "Penilaian ada. **Tapi tidak dibaca.**" | Build 1–3: (1) penilai mengandalkan ingatan terakhir, (2) ratusan feedback tertulis tidak pernah dibaca, (3) hasil berhenti jadi arsip, bukan keputusan |
| 3 | `BigNumber` + `CountUp` | Angka dramatis satu saja. **Pilihan A:** statistik eksternal bersumber (tugas riset, wajib dikutip di `foot`). **Pilihan B (cadangan, nyata):** **244** "kutipan feedback hanya untuk 8 orang dalam 2 periode (data demo). Siapa yang membacanya?" | Pakai B bila A tidak menemukan sumber kredibel |
| 4 | `Contrast` | Sekarang (feedback dibaca manual/tidak dibaca; skor jadi arsip) vs Dengan KerjaKitaAI (semua data satu periode terbaca; tiap kesimpulan bisa ditelusuri; jadi rencana pengembangan) | Dari tabel PRD hlm. 3 |
| 5 | `Steps` | "Dari Excel ke keputusan, dalam 4 langkah": Unggah (Excel/HRIS) → HR menyetujui (staging) → AI membaca (profil, tema, bukti) → Keputusan (rencana pengembangan, pemantauan, catatan keputusan) | connector draw-in |
| 6 | `Split` + `BrowserFrame` | "Bekerja **sebelum** ditanya." Beranda: siapa perlu ditinjau dan kenapa, muncul sendiri setelah impor | `shot-beranda.png` |
| 7 | `Split flip` + `BrowserFrame` | "Setiap angka **punya asal-usul**." Profil per indikator vs standar + "Dari mana angka ini" | `shot-profil.png` |
| 8 | `Chat` | "Tanya datanya, dapat buktinya." Dua giliran tanya-jawab asli dari `/assistant` | Syarat `Chat` terpenuhi: produk memang punya asisten percakapan |
| 9 | `Bento` | "Dirancang agar HR berani memakainya": anonim (hanya peran penilai) · bukan dasar promosi atau sanksi · angka dihitung deterministik + rumus · AI tidak menulis langsung (staging + persetujuan HR) · data tetap di sistem perusahaan | tile besar = anonimitas |
| 10 | `Comparison` | KerjaKitaAI vs Spreadsheet vs Chatbot AI umum vs Dashboard memori; baris: baca feedback tertulis, punya konteks & proses, jejak audit, bekerja tanpa diminta, data tetap di perusahaan | kolom KerjaKitaAI di-highlight |
| 11 | `Bento` atau `Tabs` | "Masuk lewat pintu yang sudah ada": Excel fleksibel (klien tanpa HRIS, sudah jalan) · MCP 13 tool + copy prompt (HRIS custom seperti milik Javan, sudah jalan) · connector layer (rencana) | tandai jelas mana yang sudah jalan dan mana rencana |
| 12 | `StatGrid` + `CountUp` | "Dibangun dalam 4 hari": 146 commit · 225 tes otomatis lulus · live di 1 VPS · ±250–350 MB RAM | angka dari §4 |
| 13 | `Timeline` | 1 Des: pitching (kerangka hidup) → Demo Day Des 2026: demo penuh → pilot 1 periode penilaian bersama PT Javan (metrik pilot ditetapkan bersama) → connector layer → multi-perusahaan | jangan beri tanggal yang belum diputuskan |
| 14 | `Slide center` (CTA) | Permintaan: "Pilot satu periode penilaian bersama PT Javan." + permintaan dana/dukungan dari tim (§6) + tautan/QR ke app live | penutup; ulang kalimat pitch |

Opsional bila waktu ada (bukan wajib): slide `Team` sebelum slide 14 dan slide model bisnis/pasar sebelum slide 13, **hanya** bila tim mengisi §6.

## 6. Yang harus diisi tim (jangan dikarang)

Investor akan bertanya ini. Isi atau slide terkait dibuang.

1. **Nama tim + peran** untuk `Team` dan foot sampul. (Git menampilkan beberapa nama penulis commit, tetapi peran tidak boleh ditebak.)
2. **Model bisnis:** siapa yang membayar (HR perusahaan? vendor HRIS seperti Javan?), bentuk harga (per karyawan/bulan? lisensi?), angkanya.
3. **Pasar:** angka ukuran pasar bersumber. Bisa dicarikan lewat riset web dengan kutipan bila tim setuju.
4. **Validasi:** apakah 360 di PT Javan punya kolom feedback tertulis, apakah aplikasi mereka punya API (dua pertanyaan terbuka di PRD hlm. 14). Jawaban dari Javan = satu-satunya "traksi" yang jujur saat ini.
5. **Permintaan:** apa yang diminta dari juri/investor (pilot, dana, akses data), dan untuk apa.
6. **Durasi pitch** (untuk menyesuaikan jumlah slide; rencana ini ±6–7 menit).

## 7. Urutan kerja (untuk model pelaksana)

1. Salin bolt-slides ke `pitch/`, `npm install`, cek demo jalan. Commit.
2. Tema (§2) + `index.html` + `cover.jpg`. Commit.
3. Tangkapan layar + jawaban asisten asli (§3). Commit.
4. Tulis slide 1–14 di `src/App.tsx` sesuai §5, dengan `notes`. Commit.
5. Isi atau buang slide yang bergantung pada §6.
6. Verifikasi (§8), lalu `npm run build`, publikasikan `dist/` sebagai tautan.

## 8. Selesai bila

- `npx tsc --noEmit && npm run build` lulus; `npm run dev` tanpa error konsol.
- `src/deck/` tidak berubah (cek `git diff --stat` terhadap salinan awal).
- Setiap slide dicek di 1440×900 dan 390×844: tidak ada yang terpotong atau perlu digulir; slide tanpa visual samping rata tengah (aturan keras 3 skill).
- Builds muncul berurutan, maju dan mundur.
- Setiap angka di deck ada di §4 atau diisi tim di §6; tidak ada placeholder, nama palsu, atau sisa demo ("Northwind", "Acme").
- App utama tidak terpengaruh: `make check` tetap 225 lulus, `ruff check .` bersih.
