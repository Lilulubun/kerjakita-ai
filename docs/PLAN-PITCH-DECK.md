# Rencana deck pitch KerjaKitaAI (Bolt Slides)

Status: rencana saja, belum ada kode. Ditulis 30 Nov 2026 untuk pitching ANGEL 1 Des 2026.
Ditulis supaya model yang lebih murah bisa mengerjakannya langkah demi langkah tanpa menebak.

Keputusan tim (30 Nov 2026): tanpa slide tim, tanpa slide permintaan (ask), model bisnis **SaaS**,
durasi **15 menit termasuk tanya jawab** → ±10 menit presentasi + ±5 menit tanya jawab.

## 0. Sudut pandang investor: apa yang membuat saya mau mendanai

Investor tidak mendanai fitur. Deck ini disusun untuk menjawab lima hal:

1. **Masalah yang terasa, dengan angka.** "Penilaian ada, tapi tidak dibaca dan tidak dipakai."
2. **Produk nyata, bukan janji.** Data masuk, keputusan keluar, setiap klaim bisa ditelusuri ke bukti. Layar asli, bukan mockup.
3. **Alasan HR berani membeli (kepercayaan).** Anonim, bukan alat pengawasan, bukan dasar sanksi, AI tidak menulis langsung ke data. Untuk produk HR, ini moat.
4. **Bukti eksekusi tim.** Repo mulai 27 Nov 2026; per 30 Nov: 146 commit, 225 tes otomatis lulus, live di satu VPS.
5. **Bisnis yang bisa tumbuh.** SaaS: satu produk dipakai banyak perusahaan, data masuk lewat Excel atau MCP tanpa integrasi khusus.

Aturan keras: semua angka di deck berasal dari repo/PRD (sumbernya di §4). Tidak ada angka pasar, harga, kutipan pelanggan, atau nama yang dikarang. Harga SaaS **tidak ditampilkan** karena belum ditetapkan.

## 1. Tempat dan cara membangun

- **Lokasi:** folder baru `pitch/` di repo `kerjakita-ai`, berisi salinan `stackblitz/bolt-slides` (lisensi MIT; simpan `LICENSE`-nya di `pitch/`). Hapus `.git`, `.github/`, dan `.bolt/` dari salinan.
- **Isolasi:** `pitch/` tidak ikut Docker/app. Tambahkan `pitch/` ke `.dockerignore` (bila ada) dan pastikan `ruff`/pytest tidak menyentuhnya.
- **Jalankan:** `cd pitch && npm install && npm run dev`. Build: `npm run build` → `pitch/dist/`. Set `base: './'` di `vite.config.ts` supaya `dist/` bisa dibuka dari path mana pun.
- **Ikuti skill Bolt Slides** (`.bolt/skills/slides/SKILL.md` di repo asal): jangan sentuh `src/deck/`, hapus semua slide demo di `src/App.tsx`, tema hanya lewat blok `:root` di `src/styles/tokens.css`.
- **Bagikan:** publikasikan `dist/` sebagai tautan (Artifact claude.ai privat); presentasi dari laptop dengan `npm run preview`.

## 2. Tema (dari brand emerald di `static/app.css`)

| Token Bolt Slides | Nilai | Sumber |
|---|---|---|
| `--primary` | `#08785E` | `static/app.css` baris 308 (Emerald Theme) |
| warna hover/gelap aksen | `#065C48` | `static/app.css` baris 393 |
| `--fg` (teks) | `#172B25` | `static/app.css` baris 315 |
| `--bg` | putih hangat (keluarga *warm minimal* di skill) | pilihan desain |
| `--font-head`, `--font-body` | Figtree (Google Fonts, `@import` di `base.css`) | `--font-family-heading/body` di tema Astryx |

- Mode terang (`color-scheme: light`), satu aksen emerald, dipakai hemat.
- `index.html`: `<title>KerjaKitaAI — Pitch ANGEL 2026</title>`, favicon emoji 🌿.
- Gambar sampul: `static/images/login-cover.jpg` (1014×590, sudah ada di repo) → `pitch/public/cover.jpg`.

## 3. Bahan visual yang harus disiapkan dulu

Tangkapan layar aplikasi asli, bukan mockup. Jalankan app lokal dengan seed demo (`make reset-demo` di DB lokal), login HR, lalu Playwright pada 1440×900, `deviceScaleFactor: 2`, mode terang:

| Berkas | Route | Untuk slide |
|---|---|---|
| `public/shot-beranda.png` | `/` | 6 |
| `public/shot-profil.png` | `/employees/<id Ana>` (gulir ke "Profil kinerja per indikator" + "Dari mana angka ini") | 7 |
| `public/shot-unggah.png` | `/imports` (langkah unggah hasil 360) | 11 |
| `public/shot-laporan.png` | `/reports/organization` (radar + sebaran) | L3 |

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
| Stack | Python 3.12 + FastAPI + Postgres 16 (graph sebagai tabel), Jinja2 + HTMX, FastMCP | PRD v2 hlm. 11 |
| Kalimat penjaga | "bahan diskusi pengembangan, bukan dasar promosi atau sanksi" | ADR 0006 / `app/copy.py` |
| Status SaaS | prototipe saat ini melayani satu perusahaan; multi-perusahaan ada di roadmap (non-goal prototipe) | PRD v2 hlm. 9, `wayfinder/ship-priority.md` |

Catatan: 8 orang dan 244 kutipan adalah **data demo**, bukan traksi. Selalu sebut "data demo".

## 5. Alur slide: 15 slide utama (±10 menit) + 3 lampiran untuk tanya jawab

Bahasa slide: Indonesia. Setiap slide wajib punya `notes` (poin bicara + target waktu). Tidak dipakai: `Agenda`, `Section`, `Globe`, `Pricing` (harga belum ditetapkan), `Quote` (tidak ada kutipan pelanggan nyata), `Team` (keputusan tim). Tiap komponen spesialis paling banyak sekali; dua slide berdampingan tidak boleh berbentuk sama.

| # | Waktu | Komponen | Isi (judul → isi) | Build / catatan |
|---|---|---|---|---|
| 1 | 0:20 | `Cover` + `image` | Kicker "ANGEL Innovation Hackathon 2026 · Track AI". Judul **KerjaKitaAI**. Subjudul "Penilaian kinerja yang dibaca, lalu dipakai." Foot: "1 Desember 2026" | gambar `cover.jpg` |
| 2 | 0:45 | `Slide center` | "Penilaian ada. **Tapi tidak dibaca.**" | Build 1–3: (1) penilai mengandalkan ingatan terakhir, (2) ratusan feedback tertulis tidak pernah dibaca, (3) hasil berhenti jadi arsip, bukan keputusan |
| 3 | 0:30 | `BigNumber` + `CountUp` | **Pilihan A:** satu statistik eksternal bersumber tentang penilaian kinerja (tugas riset, wajib dikutip di `foot`). **Pilihan B (cadangan, nyata):** **244** "kutipan feedback hanya untuk 8 orang dalam 2 periode (data demo). Siapa yang membacanya?" | Pakai B bila A tidak menemukan sumber kredibel |
| 4 | 0:40 | `Contrast` | Sekarang (feedback dibaca manual/tidak dibaca; skor jadi arsip) vs Dengan KerjaKitaAI (semua data satu periode terbaca; tiap kesimpulan bisa ditelusuri; jadi rencana pengembangan) | dari tabel PRD hlm. 3 |
| 5 | 0:45 | `Steps` | "Dari Excel ke keputusan, dalam 4 langkah": Unggah (Excel/HRIS) → HR menyetujui (staging) → AI membaca (profil, tema, bukti) → Keputusan (rencana pengembangan, pemantauan, catatan keputusan) | connector draw-in |
| 6 | 0:45 | `Split` + `BrowserFrame` | "Bekerja **sebelum** ditanya." Beranda: siapa perlu ditinjau dan kenapa, muncul sendiri setelah impor | `shot-beranda.png` |
| 7 | 0:45 | `Split flip` + `BrowserFrame` | "Setiap angka **punya asal-usul**." Profil per indikator vs standar + "Dari mana angka ini" | `shot-profil.png` |
| 8 | 0:50 | `Chat` | "Tanya datanya, dapat buktinya." Dua giliran tanya-jawab asli dari `/assistant` | syarat `Chat` terpenuhi: produk punya asisten percakapan |
| 9 | 0:50 | `Bento` | "Dirancang agar HR berani memakainya": anonim (hanya peran penilai) · bukan dasar promosi atau sanksi · angka dihitung deterministik + rumus · AI tidak menulis langsung (staging + persetujuan HR) · data tetap di sistem perusahaan | tile besar = anonimitas |
| 10 | 0:40 | `Comparison` | KerjaKitaAI vs Spreadsheet vs Chatbot AI umum vs Dashboard memori; baris: baca feedback tertulis, punya konteks & proses, jejak audit, bekerja tanpa diminta, data tetap di perusahaan | kolom KerjaKitaAI di-highlight |
| 11 | 0:40 | `Tabs` | "Masuk lewat pintu yang sudah ada": tab Excel (klien tanpa HRIS, **sudah jalan**, `shot-unggah.png` kecil) · tab MCP 13 tool + copy prompt (HRIS custom seperti milik Javan, **sudah jalan**) · tab Connector layer (**rencana**) | label "sudah jalan" vs "rencana" wajib |
| 12 | 0:45 | `Split` + visual baru `SaasVisual` | "Model bisnis: **SaaS**." Kiri: berlangganan, tanpa instalasi di sisi klien; satu produk untuk banyak perusahaan; data tiap perusahaan terpisah (token MCP per customer); pembaruan otomatis untuk semua. Kanan: diagram SVG sederhana: beberapa kotak "Perusahaan" → awan "KerjaKitaAI" → "Dashboard HR". Catatan kaki jujur: "Prototipe saat ini: satu perusahaan; multi-perusahaan di roadmap." | **tanpa angka harga**; `SaasVisual` dibuat dengan token `var(--…)`, SVG polos, responsif |
| 13 | 0:40 | `StatGrid` + `CountUp` | "Dibangun dalam 4 hari": 146 commit · 225 tes otomatis lulus · live di 1 VPS · ±250–350 MB RAM | angka dari §4 |
| 14 | 0:40 | `Timeline` | 1 Des: pitching (kerangka hidup) → Demo Day Des 2026: demo penuh → pilot satu periode penilaian (metrik pilot ditetapkan bersama problem owner) → connector layer → multi-perusahaan (SaaS penuh) | jangan beri tanggal yang belum diputuskan |
| 15 | 0:30 | `Slide center` | Penutup: "GPT menunggu kamu bertanya. **KerjaKitaAI bekerja sebelum kamu bertanya.**" + tautan/QR ke app live + "Tanya jawab" | tanpa permintaan (keputusan tim) |

Total ±10:25. Bila waktu mepet, slide 10 dan 3 yang pertama dipersingkat.

### Lampiran untuk tanya jawab (setelah slide 15, `nav="Lampiran"`, tidak dipresentasikan kecuali ditanya)

| # | Komponen | Isi |
|---|---|---|
| L1 | `Table` | Arsitektur: lapisan → pilihan (backend, database + graph, frontend, MCP, AI, deploy) dari PRD hlm. 11 |
| L2 | `Table` atau `CodeWindow` | 13 tool MCP: 10 baca, 3 tulis (staging + persetujuan HR), tanpa tool update/delete/menilai |
| L3 | `Split` + `BrowserFrame` | Laporan organisasi (radar + sebaran) — `shot-laporan.png` |

Catatan: `BrowserFrame` dipakai di slide 6, 7, dan L3 karena tiap slide produk memang layar asli; `Split` dipakai berulang (workhorse), tetapi tidak berdampingan.

## 6. Persiapan tanya jawab (isi `notes` slide 15 dan lampiran)

Jawaban dari PRD, boleh dipakai langsung:

| Pertanyaan yang mungkin | Jawaban (sumber) |
|---|---|
| Bedanya dengan ChatGPT? | Model umum sama; bedanya ingatan terstruktur (graph), proses (peran, bobot, BARS), jejak audit, agen yang bekerja sebelum ditanya, data tetap di sistem perusahaan (PRD hlm. 3) |
| Kalau data 360 hanya angka? | AI hanya membaca dan memvisualisasi angka; rangkuman butuh kolom feedback tertulis (PRD hlm. 1) |
| Privasi dan anonimitas? | Identitas penilai disembunyikan, hanya peran, termasuk lewat MCP (PRD hlm. 6, 11) |
| Apakah AI memutuskan promosi? | Tidak; keputusan tetap di HR, AI menyiapkan bahan + bukti; impor masuk staging dulu (PRD hlm. 8, ship-priority) |
| Integrasi dengan HRIS? | Excel fleksibel dan MCP sudah jalan; connector layer (Composio/OpenConnector) di roadmap (PRD hlm. 5) |

Yang harus disiapkan tim sendiri (tidak ada di repo, jangan dikarang di deck):

- **Harga SaaS** (per karyawan/bulan? per perusahaan?) — jawab lisan bila ditanya.
- **Ukuran pasar** — jawab lisan, atau minta riset web bersumber sebelum pitch.
- **Validasi PT Javan:** apakah 360 mereka punya kolom feedback tertulis, apakah aplikasinya punya API (pertanyaan terbuka PRD hlm. 14).

## 7. Urutan kerja (untuk model pelaksana)

1. Salin bolt-slides ke `pitch/`, `npm install`, cek demo jalan. Commit.
2. Tema (§2) + `index.html` + `cover.jpg`. Commit.
3. Tangkapan layar + jawaban asisten asli (§3). Commit.
4. Riset statistik slide 3 (pilihan A, dengan sumber); bila tidak ada sumber kredibel, pakai pilihan B.
5. Tulis slide 1–15 + L1–L3 di `src/App.tsx` sesuai §5, dengan `notes` (termasuk target waktu dan §6). Buat `SaasVisual` di `src/components/`. Commit.
6. Verifikasi (§8), lalu `npm run build`, publikasikan `dist/` sebagai tautan.

## 8. Selesai bila

- `npx tsc --noEmit && npm run build` lulus; `npm run dev` tanpa error konsol.
- `src/deck/` tidak berubah (cek `git diff --stat` terhadap salinan awal).
- Setiap slide dicek di 1440×900 dan 390×844: tidak ada yang terpotong atau perlu digulir; slide tanpa visual samping rata tengah (aturan keras 3 skill).
- Builds muncul berurutan, maju dan mundur.
- Gladi bersih ±10 menit untuk slide 1–15 (pakai timer di mode presenter `P`).
- Setiap angka di deck ada di §4; tidak ada harga, angka pasar, placeholder, nama palsu, atau sisa demo ("Northwind", "Acme").
- App utama tidak terpengaruh: `make check` tetap 225 lulus, `ruff check .` bersih.

## 9. Catatan hasil build (30 Nov 2026)

Deck sudah dibangun di `pitch/` (lihat `pitch/README.md`). Penyimpangan dari rencana di atas:

- **Sampul tanpa foto.** Foto `login-cover.jpg` dibuang dari deck atas permintaan tim; sampul memakai tipografi dan tema emerald saja. Kode aplikasi tidak diubah.
- **Layar aplikasi** memakai layout baru `ShotSlide` (kolom teks sempit + bingkai browser lebar) alih-alih `Split` 50/50, supaya teks di layar masih terbaca. Gambar dipotong dari tangkapan asli (tanpa sidebar): `public/crop-*.png`.
- **Slide 12 (SaaS)** memakai komponen baru `SaasVisual`; **lampiran** menjadi 4 slide (arsitektur, 13 tool MCP, laporan organisasi, unggah hasil penilaian).
- Slide 13 menampilkan "140+ commit" (angka aman; per 30 Nov jumlahnya 146+) dan "1 VPS".
- **Belum ada tautan/QR ke aplikasi live** di slide 15: alamat domain tidak ada di repo. Tambahkan sendiri bila sudah pasti.
- Jawaban asisten di slide 8 adalah hasil asli dari aplikasi (data demo, tanpa kunci API sehingga memakai jalur cadangan berbasis data), diringkas.

## 10. Versi akhir: PowerPoint bercerita (30 Nov 2026)

Atas permintaan tim, deck web Bolt Slides di `pitch/` dihapus (masih ada di riwayat git) dan diganti
**PowerPoint** di `pitch-ppt/KerjaKitaAI-Pitch-ANGEL-2026.pptx` (generator: `pitch-ppt/build.js`,
jalankan `cd pitch-ppt && npm install && npm run build`).

Deck dipangkas menjadi **11 slide bercerita** (±9 menit + tanya jawab) mengikuti satu karyawan demo,
Budi: kenalkan Budi → atasan memberi 2, rekan memberi 4, rata-rata 3,0 → angka itu diarsipkan
(244 kutipan, siapa yang membaca?) → KerjaKitaAI menandai Budi sebelum ditanya → buktinya bercerita
lain (kutipan asli per peran) → klarifikasi dulu, baru putuskan → kenapa berhasil → model bisnis SaaS
→ sudah berjalan, siap diuji → penutup: "Budi tidak butuh angka 3,0".

Dibuang karena tidak perlu untuk investor: arsitektur, 13 tool MCP, tab jalur data, tabel perbandingan,
statistik commit/VPS. Semua angka dan kutipan berasal dari data demo; dua layar adalah tangkapan asli
(`pitch-ppt/images/`). Budi belum punya rencana pengembangan di data demo, jadi slide 7 menampilkan
layar klarifikasinya yang asli, bukan rencana pinjaman dari karyawan lain.
