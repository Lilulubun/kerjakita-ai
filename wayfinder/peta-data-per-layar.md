# Peta data per layar — KerjaKitaAI

Analisis pendukung untuk tiket 03 (tampilan per orang / daftar karyawan), dibuat 2026-11-27 atas permintaan Nawal sebelum memutuskan penempatan daftar karyawan.

## Prinsip penilaian

- **Keputusan cepat** = HR bisa melihat apa yang perlu ditindak tanpa membaca semuanya.
- **Membingungkan** = satu layar memegang terlalu banyak pekerjaan, atau data yang sama muncul di dua tempat tanpa peran yang jelas.

## 1. Dashboard — pusat aksi pasca-penilaian

Data yang tampil:

- Alert digest (output 6): tema baru + lonjakan tema per impor — nama tema, jumlah, tren, jumlah kutipan.
- Flag pengecualian: gap belum tertutup, konflik bukti–rating, penilai/bukti hilang, rencana melewati deadline tanpa progres.
- Ringkasan: jumlah orang, impor terakhir, kesiapan review.

Pengelompokan: yang butuh tindakan (alert + flag, diurutkan menurut urgensi) di atas; ringkasan di bawah.

Penilaian: **efektif untuk keputusan cepat** — ini satu-satunya layar yang menjawab "apa yang harus saya urus hari ini". Risiko membingungkan: kalau dashboard juga menampung navigasi ke semua hal tanpa hierarki, ia jadi tempat sampah. Jaga: hanya aksi + ringkasan, bukan isi analisis.

## 2. Setup jabatan — konfigurasi

Data yang tampil:

- Daftar jabatan; per jabatan: indikator, skala BARS, bobot, aturan kelayakan penilai per aspek.

Pengelompokan: per jabatan → per indikator → level BARS.

Penilaian: **bukan layar keputusan cepat** (dipakai saat menyiapkan periode) — dan itu tidak masalah. Risiko membingungkan rendah kalau tampilannya formulir per jabatan; risikonya ada pada kerumitan editing BARS, bukan pada pengambilan keputusan.

## 3. Target — penetapan target

Data yang tampil:

- Per orang: target periode ini, indikator terkait, rencana pengembangan yang disepakati periode lalu.

Pengelompokan: per orang → per target/item rencana.

Penilaian: **bukan layar keputusan cepat**. Risiko rendah; yang perlu dijaga adalah keterkaitan dengan rencana periode lalu (supaya output 7 punya pembanding).

## 4. Analisis AI — layar yang memegang paling banyak

Data yang sudah diputuskan tinggal di sini:

- Daftar semua karyawan (roster) — belum diputuskan di sini atau layar sendiri.
- Tampilan per orang (output 1–4): profil kekuatan/kelemahan, rekomendasi pelatihan, rekomendasi promosi/jalur karier, strategi pengembangan.
- Analisis progres (output 7): daftar per item rencana + status (tertutup / belum tertutup / tanpa bukti) + nilai indikator kini vs lalu.
- Brief review + flag (loop agent a): ringkasan persiapan review, usulan rating, flag.

Pengelompokan saat ini: daftar orang → orang → seksi (profil, rekomendasi, strategi, progres).

Penilaian: **layar paling berisiko membingungkan**. Ia memegang tiga pekerjaan sekaligus: memilih orang, membaca orang, dan memutuskan (brief + flag). Keputusan cepat menderita kalau HR harus menggulir laporan panjang untuk menemukan apa yang harus diputuskan. Mitigasi: urutan seksi mengikuti keputusan (flag + progres di atas, profil di bawah) — atau pisahkan daftar (roster) dari detail orang. Inilah inti pertanyaan tiket 03.

## 5. Entity graph — jejak audit

Data yang tampil:

- Graf per orang (orang → target → indikator → bukti → penilai → keputusan), output 5.

Pengelompokan: subgraf per orang; default menampilkan satu orang, bukan seluruh organisasi.

Penilaian: **efektif untuk verifikasi** ("dari mana klaim ini?"), bukan untuk keputusan cepat — dan itu tidak masalah. Risiko membingungkan: tinggi kalau menampilkan graf seluruh organisasi sekaligus. Jaga: selalu mulai dari satu orang.

## 6. Asisten percakapan — tanya-jawab

Data yang tampil:

- Percakapan; jawaban berkutipan (tema, orang, bukti, keputusan).

Pengelompokan: riwayat percakapan; jawaban selalu menautkan sumber.

Penilaian: **cepat untuk pertanyaan spesifik** ("siapa yang gap-nya belum tertutup?"), tidak untuk memindai. Risiko rendah; bukan layar keputusan utama.

## 7. (Usulan) Layar daftar karyawan — roster

Data yang tampil:

- Semua karyawan; per orang: nama, jabatan, ringkasan status (jumlah gap terbuka, rencana lewat deadline, flag), impor terakhir.

Pengelompokan: daftar yang bisa diurutkan/difilter; filter "butuh perhatian" di atas.

Penilaian: **efektif untuk keputusan cepat** — ini daftar "siapa yang perlu diurus", dan ia mengangkat beban dari layar Analisis AI. Biaya: satu layar tambahan (diperbolehkan). Risiko: duplikasi dengan dashboard — bedanya, dashboard menjawab "apa yang terjadi", roster menjawab "siapa yang perlu saya buka". Selama perbedaannya dijaga, tidak membingungkan.

## Ringkasan penilaian

- Efektif untuk keputusan cepat: dashboard (apa yang harus diurus), roster (siapa yang harus dibuka), asisten (pertanyaan spesifik).
- Berisiko membingungkan: layar Analisis AI — tiga pekerjaan dalam satu layar (pilih orang, baca orang, putuskan). Pemisahan roster ke layar sendiri adalah mitigasi paling langsung; alternatifnya adalah urutan seksi yang ketat di dalam layar Analisis AI.
- Bukan layar keputusan: setup jabatan, target, entity graph — dan itu tidak masalah, karena pekerjaan mereka memang bukan memutuskan cepat.

## Implikasi untuk tiket 03

- Kalau roster tinggal di layar Analisis AI: layar itu tetap memegang tiga pekerjaan; butuh disiplin urutan seksi yang ketat.
- Kalau roster jadi layar sendiri: Analisis AI fokus pada membaca + memutuskan satu orang; roster fokus pada memilih siapa. Pembagian pekerjaan lebih bersih.
