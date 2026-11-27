# Temuan riset UI/UX: dashboard & entity graph untuk pengguna non-IT

Riset untuk tiket 09 (wayfinder:research), 2026-11-27. **Usulan saja, bukan keputusan** — semua penempatan dan perubahan layar tetap menunggu Nawal.

## 0. Koreksi premis: graph tidak pernah ada di dashboard

Nawal bertanya: "kamu katanya di dashboard itu ada entity graph kan" — perlu diluruskan. Menurut file peta, **entity graph adalah layarnya sendiri (layar 5), bukan bagian dari dashboard**. Dashboard berisi alert digest (output 6), flag pengecualian, dan ringkasan. Jadi pertanyaan yang benar bukan "apakah graph perlu dipertahankan di dashboard", melainkan: **apakah graph boleh masuk ke dashboard, dan di mana sebenarnya ia tinggal untuk pengguna non-IT?** Jawabannya ada di bagian 2.

## 1. Skill yang dipakai (sumber)

Empat skill dari GitHub, sudah dipasang di `~/workspace/custom-skills/` (hanya markdown + satu file konfigurasi `agents/openai.yaml`; pemeriksaan isi tidak menemukan script, perintah unduh, atau pola mencurigakan):

| Skill | Sumber | Lisensi | Yang dipakai dari skill ini |
|---|---|---|---|
| `ux-research` | omspradippatil/Claude-Skills, `.claude/skills/ux-research/SKILL.md` | MIT | 10 heuristik Nielsen; pengurangan beban kognitif (progressive disclosure, chunking, hierarki Judul → Ringkasan → Detail → Aksi); prinsip penulisan UX (bahasa sehari-hari, label aksi diawali kata kerja, tanpa jargon sistem) |
| `ux-researcher-designer` | Pixel-Process-UG/superkit-agents, `templates/skills/ux-researcher-designer/SKILL.md` | MIT | Persona, journey map, analisis information architecture (pola navigasi), heuristic evaluation dengan skala severity 0–4, metrik usability (SUS, task success rate) |
| `ui-ux-pro-max` | Pixel-Process-UG/superkit-agents, `templates/skills/ui-ux-pro-max/SKILL.md` | MIT | Aturan navigasi (maksimal 7 item, Miller's Law); aturan layout konten (F-pattern, satu CTA utama per viewport, value + CTA di atas lipatan); tabel pemilihan jenis chart; hierarki prioritas (aksesibilitas > sentuhan > performa > gaya > layout); warna tidak boleh jadi satu-satunya pembeda |
| `prototype` | mattpocock/skills, `skills/engineering/prototype/` (SKILL.md + UI.md + LOGIC.md + agents/) | MIT | Metode varian UI: untuk pertanyaan "seperti apa tampilannya", buat 3 varian yang berbeda secara struktural (bukan hanya warna), nilai dengan data dan kepadatan asli, biarkan pengguna memilih atau mencampur. Dipakai di bagian 6 sebagai langkah lanjut, bukan untuk membangun prototipe di tiket ini |

Yang **tidak** dipasang (dinilai tidak relevan untuk tiket ini): `design-an-interface` (mattpocock) — tidak ada di repo saat ini (hasil pencarian sudah usang); `frontend-design` (anthropics) dan `web-design-guidelines` (vercel-labs) — soal kualitas visual dan review kode UI yang sudah dibangun, sementara di sini belum ada UI yang dibangun; `ux-testing` (aictrl-dev/skills) — usability testing butuh halaman/prototipe yang bisa diuji, belum ada; dicatat sebagai langkah lanjut setelah prototipe dibuat.

Catatan kejujuran metode: penilaian heuristik di bawah ini adalah **satu evaluator** (skill menyarankan 3–5 evaluator), dan persona di bawah ini adalah **persona kerja** yang dibangun dari pengetahuan proyek (wawancara Bu Ika, fakta Javan, riset Threads) — bukan dari wawancara langsung dengan HR Javan. Keduanya perlu divalidasi di ronde validasi Javan.

## 2. Persona kerja: HR non-IT (untuk menguji setiap layar)

**"Sari, staf HR di PT Javan Cipta Solusi"** — memakai aplikasi HRIS custom setiap hari, Excel, WhatsApp, formulir. Kemahiran teknis rendah–menengah. Membuka KerjaKitaAI bukan tiap hari, melainkan dalam gelombang: setelah data baru diimpor dan menjelang review.

- Tujuan: (1) tahu apa yang perlu diurus hari ini tanpa membaca semuanya; (2) menjawab "dari mana kesimpulan ini?" saat karyawan atau manajer mempertanyakan rating/rekomendasi; (3) menyiapkan rapat review dengan bahan yang bisa dipertahankan.
- Rasa sakit: data penilaian menumpuk tidak terbaca; keputusan digugat ("catatan buruk berbasis mood atasan"); takut data bocor; tidak ada waktu membaca ulang semuanya.
- Perilaku: memindai daftar, mengklik yang menyebut nama orang; percaya angka yang sumbernya terlihat; menghindari apa pun yang tampak seperti diagram kotak-garis ("itu urusan IT").

**Journey map — skenario kunci: "data baru diimpor, HR membuka aplikasi pagi hari"**

| Tahap | Buka aplikasi | Lihat apa yang perlu diurus | Buka satu orang | Periksa sumber klaim | Putuskan / tindaklanjuti |
|---|---|---|---|---|---|
| Pikiran | "Ada apa yang baru?" | "Yang mana yang mendesak?" | "Orang ini kenapa?" | "Dari mana ini?" | "Apa yang saya putuskan?" |
| Emosi | Cemas | Lega kalau terjawab sekali lirik; frustrasi kalau harus berburu | Fokus | Percaya diri kalau kutipan + sumber terlihat; defensif kalau tidak bisa menjawab | Lega kalau aksinya jelas |
| Momen kebenaran | Layar pertama harus menjawab "apa yang harus saya urus hari ini" dalam <10 detik | — | — | Pertama kali klaim digugat, jejak audit harus satu klik jauhnya dalam bahasa sehari-hari | — |

## 3. Jawaban atas pertanyaan graph

### 3.1 Apakah entity graph perlu tampil di dashboard? Tidak.

1. **Dashboard menjawab "apa yang harus saya lakukan", graph menjawab "bagaimana ini terhubung"** — dua pertanyaan berbeda. Menaruh graph di dashboard melanggar heuristik 8 (minimalis): setiap unit informasi tambahan bersaing dengan yang relevan.
2. **Graph adalah hal yang paling "kelihatan IT" di aplikasi.** Kalau itu yang pertama dilihat pengguna non-IT, kesan pertama aplikasi ini adalah "alat untuk orang IT" — momen kebenaran pertama gagal.
3. **Nilai graph adalah verifikasi per klaim**, dan verifikasi itu terjadi di dalam laporan seseorang atau detail tema — bukan dari gambaran umum di dashboard.

### 3.2 Di mana graph tinggal, dan bagaimana HR non-IT mengakses jejak audit tanpa memahami graf?

**Usulan: ubah bentuk default jejak audit dari graf menjadi daftar "jejak bukti", dan jadikan graf tampilan sekunder.**

- **Fungsi output 5 tetap** (jejak audit: orang → target → indikator → bukti → penilai → keputusan). Yang berubah hanya **bentuk penyajiannya** untuk pengguna non-IT — model datanya (graf) tetap di belakang.
- **Bentuk default: daftar jejak bukti berbahasa sehari-hari**, per klaim, dengan progressive disclosure:
  - Ringkasan dulu: klaimnya ("Rina dinilai kuat di presentasi").
  - Dibuka: kutipan verbatim → siapa penilai (peran, anonim) → dari dokumen/impor mana → keputusan apa yang diambil darinya.
  - Aksi: "Buka sumber" / "Tandai bermasalah".
- **Graf menjadi tombol sekunder** di dalam tampilan jejak bukti: "Lihat sebagai graf". Tidak pernah default, tidak pernah di dashboard, tidak pernah satu-satunya jalan masuk. Untuk yang mau gambaran umum (Demo Day, auditor, power user).
- **Titik masuk (kontekstual, bukan layar sendiri):** dari setiap klaim/rekomendasi (output 1–4) lewat tautan "Lihat bukti"; dari detail tema (output 6) lewat kutipan yang sudah ada; dari tampilan per orang lewat seksi "Jejak bukti".
- **Bonus:** daftar jejak bukti secara alami kronologis per periode — ini menjawab pertanyaan terbuka lama "apakah layar graph butuh perubahan temporal untuk output 7". Graf tidak menunjukkan waktu; daftar menunjukkannya.

Penilaian heuristik untuk graph sebagai layar sendiri / default (skala severity 0–4, dari `ux-researcher-designer`):

| Heuristik | Temuan | Severity |
|---|---|---|
| H2 — cocok dengan dunia nyata | Node/edge adalah konsep database, bukan konsep HR. HR berpikir dalam orang, dokumen, keputusan. | 3 (mayor) |
| H6 — pengenalan, bukan hafalan | Graf memaksa pengguna mengingat arti tiap jenis node dan menelusuri jalur dengan mata — beban memori tinggi. | 3 (mayor) |
| H8 — minimalis | Graf organisasi penuh adalah kebalikan dari minimalis; bahkan subgraf satu orang menampilkan banyak jenis node sekaligus. | 2–3 |
| Beban kognitif — progressive disclosure | Graf mentah menampilkan semuanya sekaligus; tidak ada penyingkapan bertahap. | 3 (mayor) |

Sebagai satu-satunya jalan mengakses audit: severity 4 (katastrofe). Sebagai tampilan sekunder di balik daftar jejak bukti: bukan masalah.

## 4. Penilaian per layar (pengguna non-IT)

### 4.1 Dashboard — efektif, dengan satu risiko

- **Efektif untuk keputusan cepat:** satu-satunya layar yang menjawab "apa yang harus saya urus hari ini" — alert + flag diurutkan urgensi, nama orang dan aksi terlihat langsung (H6, pengenalan).
- **Yang membingungkan / harus berubah:**
  - H1 (visibilitas status sistem): status impor terakhir belum jelas — apakah impor berhasil, seberapa segar datanya? Wajib tampil ("Impor terakhir: kemarin, 42 feedback baru").
  - H2 (bahasa): alert/flag harus berbahasa HR ("3 tema baru dari 42 feedback"), bukan jargon sistem ("theme spike detected", "ingest").
  - H8: risiko tempat sampah — jangan tambah navigasi ke semua hal tanpa hierarki. Isi: aksi + ringkasan saja. **Graph tidak masuk sini (bagian 3).**
  - Chart (dari `ui-ux-pro-max`): jumlah tema → bar; tren → line/sparkline; jangan pie >5 slice; jangan warna saja sebagai pembeda — selalu ada label teks.
- **Urutan konten yang diusulkan:** Judul ("Yang perlu diurus") → Ringkasan (angka) → Detail (daftar alert + flag) → Aksi (tombol per item).

### 4.2 Daftar Karyawan — efektif, dengan satu syarat

- **Efektif untuk keputusan cepat:** daftar "siapa yang perlu saya buka", diurutkan "butuh perhatian" dulu — ini antrean kerja, bukan sekadar direktori.
- **Yang membingungkan / harus berubah:**
  - H6 + aturan warna: status per orang harus berupa **kata** ("2 gap terbuka", "rencana lewat deadline"), bukan warna saja — warna tidak boleh jadi satu-satunya pembeda.
  - Duplikasi dengan dashboard: dashboard menjawab "apa yang terjadi", daftar menjawab "siapa yang perlu saya buka". Perbedaan ini harus terlihat di copy UI-nya, bukan hanya di kepala kita. Mitigasi: flag di dashboard menautkan ke orang yang sama (dua pintu, satu objek); urutan default daftar adalah "butuh perhatian" sehingga terbaca sebagai antrean kerja.

### 4.3 Tampilan per orang — efektif HANYA jika dipecah dan diurutkan menurut keputusan

- Ini sekarang halaman terpanjang (output 1–4 + 7 + brief review yang diusulkan masuk, bagian 5). Tanpa chunking + progressive disclosure, ini satu guliran panjang — beban kognitif tinggi.
- **Urutan seksi yang diusulkan** (mengikuti keputusan, bukan urutan nomor output): (1) ringkasan satu orang (siapa, jabatan, status headline); (2) yang perlu diputuskan (brief review + usulan rating + flag, dengan aksi "Setujui usulan rating" / "Ubah rating" — label aksi diawali kata kerja); (3) profil & rekomendasi (detail); (4) progres (detail); (5) jejak bukti (detail, bisa dibuka — bagian 3).
- H2: nama seksi berbahasa HR ("Kekuatan & kelemahan", "Rencana pengembangan"), bukan istilah konsep ("Profil", "Strategi").
- H3 (kontrol pengguna): jalan keluar yang jelas — breadcrumb Dashboard / Daftar Karyawan / Rina.
- H9: persetujuan usulan rating butuh konfirmasi/undo — ini keputusan berdampak.

### 4.4 Analisis AI — layar ini sebaiknya tidak lagi berdiri sendiri

- Yang tersisa setelah tiket 03: brief review + flag + tema. Tapi flag sudah tinggal di dashboard (itulah rumahnya: "apa yang perlu ditindak"), tema dijangkau dari alert digest di dashboard, dan tampilan per orang sudah memegang profil + rekomendasi + progres.
- **Penilaian:**
  - H4 (konsistensi): layar bernama "Analisis AI" yang isinya hanya brief review adalah layar yang salah nama — namanya menjanjikan analisis, isinya dokumen. Severity 2.
  - H2: "Analisis AI" adalah bahasa sistem, bukan bahasa HR. HR berpikir "persiapan review" / "brief review". Severity 2.
  - H8 + aturan nav (maks. 7 item): layar dengan satu fungsi sisa adalah clutter di navigasi — dan jumlah permukaan sudah 8 (bagian 5).
- **Usulan: pensiunkan "Analisis AI" sebagai layar sendiri.** Fungsinya yang tersisa pindah: brief review → seksi di tampilan per orang (dibaca pada momen yang sama dengan profil/rekomendasi/progres); flag → dashboard; tema → dashboard + detail tema.
- **Pertanyaan terbuka untuk grilling:** apakah masih dibutuhkan permukaan analisis tingkat organisasi (tema lintas orang, deteksi bias/kalibrasi)? Kalau ya, ia harus punya nama yang menggambarkan kerjanya ("Tema & kalibrasi"), bukan "Analisis AI" — dan isinya hanya konten tingkat organisasi, bukan konten per orang.

### 4.5 Setup Jabatan — bukan layar keputusan, jaga agar tetap tenang

- Bukan layar keputusan cepat — dan itu tidak masalah.
- H2 + progressive disclosure: editing BARS adalah konsep tersulit untuk non-IT (skala, bobot, eligibility). Default sederhana dulu ("pakai template BARS standar"), editing lanjutan di balik "Ubah skala".
- H5 (pencegahan error): mengubah skala di tengah periode harus memberi peringatan (mengubah keterbandingan antar periode). Severity 2.
- Penempatan nav: permukaan konfigurasi — masuk navigasi utilitas ("Pengaturan"), bukan nav utama (pola navigasi dari `ux-researcher-designer`).

### 4.6 Target — bukan layar keputusan, satu kaitan yang wajib dijaga

- H6: saat menetapkan target baru, rencana periode lalu harus terlihat di tempat yang sama — jangan paksa HR mengingatnya (rencana lalu adalah pembanding output 7).
- Penempatan nav: sama seperti setup jabatan — navigasi utilitas, bukan nav utama.

### 4.7 Asisten Percakapan — bagus untuk pertanyaan spesifik

- H6: sediakan chip pertanyaan yang bisa ditanyakan ("Siapa yang gap-nya belum tertutup?") — jangan paksa pengguna mengingat apa yang bisa ditanya.
- H1: jawaban harus menunjukkan impor mana yang menjadi dasarnya (kesegaran data).
- H2: jawaban berkutipan dalam bahasa sehari-hari, selalu menautkan sumber.
- Bukan layar keputusan utama; permukaan sekunder.

### 4.8 Detail tema (drill-down dari alert digest) — sudah diputuskan, satu catatan

- Keputusan tiket 01 (klik alert → tampilan detail tema: tema + kutipan bukti + jumlah) sudah sejalan dengan progressive disclosure.
- Tambahan dari kacamata ini: detail tema sebaiknya juga menautkan **orang yang terdampak** (tautan ke tampilan per orang) — karena tema yang melonjak biasanya berujung pada "siapa yang perlu saya buka".

## 5. Masalah struktur: jumlah permukaan sudah 8

Permukaan saat ini: dashboard, daftar karyawan, tampilan per orang, setup jabatan, target, analisis AI, entity graph, asisten percakapan = **8 permukaan**. Aturan `ui-ux-pro-max` (Miller's Law): navigasi utama maksimal 7 item.

- Tampilan per orang adalah drill-down, bukan item nav — jadi item nav sebenarnya 7, tepat di batas, dan dua di antaranya bernama jargon ("Analisis AI", "Entity graph").
- Usulan pensiunnya layar Analisis AI (4.4) dan pemindahan graph ke tampilan kontekstual (bagian 3) menurunkan nav utama menjadi 5: Dashboard, Daftar Karyawan, Setup Jabatan, Target, Asisten — dengan setup/target sebaiknya dikelompokkan di bawah "Pengaturan" (utilitas), sehingga nav utama harian tinggal 3: Dashboard, Daftar Karyawan, Asisten.

## 6. Usulan peta layar yang direvisi (bukan keputusan)

| # | Layar | Isi | Peran untuk keputusan cepat |
|---|---|---|---|
| 1 | **Dashboard** | Alert digest (output 6) + flag pengecualian + ringkasan + status impor terakhir. Tanpa graph. | "Apa yang harus saya urus hari ini" |
| 2 | **Daftar Karyawan** | Semua orang, urutan default "butuh perhatian"; status per orang berupa kata, bukan warna saja. Klik → tampilan per orang. | "Siapa yang perlu saya buka" (antrean kerja) |
| 3 | **Tampilan per orang** (drill-down) | Ringkasan → yang perlu diputuskan (brief review + usulan rating + flag) → profil (1) → rekomendasi (2–3) → strategi (4) → progres (7) → jejak bukti (5, daftar; "Lihat sebagai graf" sekunder). Dibuka dari daftar dan dari flag dashboard. | "Apa yang saya putuskan untuk orang ini" |
| 4 | **Detail tema** (drill-down) | Tema + kutipan bukti + jumlah + orang terdampak (tautan ke tampilan per orang). Dibuka dari alert digest. | "Apa yang berubah, dan siapa yang kena" |
| 5 | **Jejak bukti** (kontekstual, bukan layar) | Daftar kronologis per klaim (kutipan → penilai → sumber → keputusan); graf hanya sebagai toggle sekunder. Dijangkau dari setiap klaim. | "Dari mana kesimpulan ini?" |
| 6 | **Setup Jabatan** (utilitas) | Daftar jabatan → indikator → BARS → bobot → eligibility; default template dulu. | Konfigurasi, bukan keputusan |
| 7 | **Target** (utilitas) | Target periode ini + rencana periode lalu terlihat di tempat yang sama. | Konfigurasi, bukan keputusan |
| 8 | **Asisten Percakapan** | Tanya-jawab berkutipan + chip pertanyaan yang bisa ditanyakan. | Pertanyaan spesifik |
| — | **Analisis AI** | **Dipensiunkan sebagai layar sendiri** (brief → tampilan per orang; flag → dashboard; tema → dashboard). Tanda tanya: permukaan analisis tingkat organisasi ("Tema & kalibrasi") bila masih dibutuhkan. | — |
| — | **Entity graph** | **Bukan layar sendiri, bukan di dashboard** — tampil sebagai toggle sekunder di dalam jejak bukti. | Verifikasi, bukan keputusan |

Perubahan terhadap peta lama: (a) graph keluar dari layar sendiri menjadi tampilan kontekstual; (b) Analisis AI dipensiunkan; (c) brief review pindah ke tampilan per orang; (d) setup jabatan + target ke navigasi utilitas; (e) nav utama harian tinggal Dashboard, Daftar Karyawan, Asisten.

## 7. Langkah lanjut yang diusulkan (bukan keputusan)

1. **Prototipe varian UI** (skill `prototype`, UI.md): jangan putuskan dashboard/jejak-bukti dari opini. Buat 3 varian dashboard yang berbeda secara struktural (A: daftar aksi saja; B: daftar aksi + ringkasan tema; C: daftar aksi + cuplikan jejak bukti) dan 2–3 varian jejak audit (daftar vs graf vs hibrida), dinilai dengan data asli (klaim satu orang contoh). Nawal memilih atau mencampur — itulah jawaban "klik lebih dalam" yang diminta.
2. **Uji usability setelah prototipe ada** (skill `ux-testing`, belum dipasang): 5 pengguna pertama-kali menjalankan tugas nyata ("buka orang yang flag-nya berbunyi, temukan sumber satu klaim"); ukur task success rate (>78% patokan) dan SUS (>68 rata-rata).
3. **Validasi persona + pertanyaan UX ke Javan:** siapa yang memakai aplikasi ini, seberapa sering, apa yang pertama dibuka — ditambahkan ke ronde validasi Javan (bersama Q1–Q6 yang sudah ada). Persona di bagian 2 adalah persona kerja sampai ada jawaban ini.
