# Keputusan yang sudah dibuat (rujukan peta)

Catatan ini memegang detail keputusan yang diindeks di [MAP.md](../MAP.md). Satu keputusan tinggal di sini; peta hanya meringkasnya.

## Sembilan output final

1. Profil kekuatan dan kelemahan per orang.
2. Rekomendasi pelatihan.
3. Rekomendasi promosi / jalur karier.
4. Strategi pengembangan individu.
5. Entity graph — jejak audit: orang → jabatan → target → indikator → bukti → penilai → keputusan. Bentuk default untuk pengguna non-IT adalah daftar "jejak bukti" berbahasa sehari-hari (klaim → kutipan verbatim → penilai → sumber → keputusan); graf hanya toggle sekunder "Lihat sebagai graf" (diputuskan 2026-11-27, tiket 10).
6. Alert digest — setiap kali data baru diimpor, HR menerima laporan singkat tanpa diminta tentang tema baru atau tema yang melonjak.
7. Analisis progres pengembangan — per orang, apakah gap-nya tertutup setelah pengembangan yang ia ikuti; membaca data baru terhadap rencana yang disepakati periode sebelumnya.
8. Decision log — setiap analisis ditautkan ke keputusan yang berubah gara-gara analisis itu atau "belum ada", plus metrik dan tanggal pengecekan (diadopsi 2026-11-27, tiket 06).
9. Resep agent terpandu yang bisa disalin — resep siap pakai untuk pekerjaan HR yang umum, instruksinya terbuka, bisa disalin dan diedit (diadopsi 2026-11-27, tiket 06).

## Layar prototipe (diputuskan sejauh ini)

Dashboard, daftar karyawan (layar sendiri), tampilan per orang (output 1–4 + 7), setup jabatan, target, asisten percakapan, detail tema (drill-down dari alert digest). Entity graph bukan layar sendiri — jejak audit defaultnya daftar "jejak bukti", graf hanya toggle sekunder. Layar analisis AI dipensiunkan 2026-11-27 (tiket 12): brief review jadi seksi di tampilan per orang, flag dan tema pindah ke dashboard. Tidak ada layar formulir 360; formulir 360 adalah non-goal dan berjalan konvensional di luar aplikasi. Jumlah layar tidak saklek (Nawal, 2026-11-27).

## Jalur data masuk

Connector-first: jalur utama lewat connector layer (Composio atau OpenConnector self-hosted — pilihan masih terbuka). Fallback manual upload CSV/Excel bila aplikasi tidak terdaftar. Data contoh demo tetap tersedia.

## Positioning

Dashboard pusat untuk aksi post-assessment. Aplikasi terdaftar di Composio tersambung seamless. Aplikasi HRIS custom (seperti Javan) disambung lewat MCP kita yang dipelajari dan di-patch agent customer, dipandu copy prompt. Copy prompt menyambungkan DATA saja, bukan fitur.

## Aturan kepercayaan

Confidence score hanya untuk klaim dari data kualitatif (tema, pola, ringkasan, rekomendasi). Data kuantitatif (rating, rata-rata) dihitung deterministik, jadi dapat keterlacakan (sumber + rumus), bukan skor.

## Syarat nilai AI

Kolom feedback tertulis pada output 360 adalah syarat nilai AI. Tanpa kolom itu AI hanya membaca dan memvisualisasikan angka.

## Agent loop dan batasan

Agent memegang satu pekerjaan tetap per karyawan (menutup gap pengembangan dari review terakhir) dan bekerja tanpa disuruh: (a) saat impor data baru, memeriksa gap yang belum tertutup, konflik bukti-rating, penilai/bukti yang hilang, dan menyiapkan brief review + usulan rating + flag; (b) antar periode, mengawasi rencana pengembangan yang disepakati dan memberi peringatan bila deadline lewat tanpa progres; (c) bila bukti tipis, menyusun draf satu pertanyaan recall yang terbatas untuk penilai yang tepat (HR menyetujui pengiriman); (d) belajar dari override HR dan menyesuaikan usulan/flag berikutnya. Batasan: agent bertindak otonom pada DATA, tidak pernah pada ORANG; semua tindakan keluar dan keputusan lewat manusia.

## Metodologi penilaian

360 untuk pengembangan, bukan hukuman. BARS menggantikan BEI-STAR. Penilai berbobot dengan eligibility per aspek. Anonimitas 360: penilai anonim bagi yang dinilai. Lapisan anonimitas ala obsei (redact + pseudonim sebelum LLM + k-anonymous) TIDAK dipakai. Forget TIDAK dipakai; export tetap menjadi bagian dari janji audit.
