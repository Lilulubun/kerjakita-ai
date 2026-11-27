# Glosarium KerjaKitaAI

Istilah kanonik yang dipakai peta Wayfinder dan PRD. Diperbarui saat istilah diputuskan, bukan ditumpuk.

- **Output** — satu dari tujuh deliverable final produk (profil, rekomendasi pelatihan, rekomendasi promosi, strategi pengembangan, entity graph, alert digest, analisis progres pengembangan).
- **Calon output** — ide deliverable yang berstatus kandidat dan belum diputuskan (enam dari riset Threads).
- **Post-assessment** — semua yang terjadi setelah penilaian (360) selesai: analisis, rekomendasi, tindak lanjut, pelacakan.
- **Dashboard pusat post-assessment** — peran produk: satu tempat untuk semua aksi post-assessment.
- **360** — penilaian dari semua pihak yang melihat seseorang (atasan, bawahan, rekan, diri sendiri). Berjalan konvensional di luar aplikasi; aplikasi membaca outputnya.
- **Kolom feedback tertulis** — kolom komentar/feedback pada output 360; syarat nilai AI. Tanpa kolom ini AI hanya membaca angka.
- **BARS** — Behaviorally Anchored Rating Scale: tiap titik skala didefinisikan deskripsi perilaku konkret. Menggantikan BEI-STAR.
- **Entity graph** — graph per orang: orang → jabatan → target → indikator → bukti → penilai → keputusan. Jejak audit di balik setiap rekomendasi.
- **Connector layer** — lapisan integrasi (Composio atau OpenConnector self-hosted) untuk aplikasi terdaftar; fallback manual upload CSV/Excel.
- **MCP** — Model Context Protocol: interface tool yang diekspos KerjaKitaAI agar agent customer bisa mempelajari dan mem-patch-nya ke aplikasi HRIS custom mereka.
- **Copy prompt** — prompt yang disalin ke agent customer sebagai guide membangun koneksi ke aplikasi custom. Menyambungkan DATA saja, bukan fitur.
- **Alert digest** — laporan singkat tanpa diminta tentang tema baru atau tema yang melonjak, dikirim setiap kali data baru diimpor.
- **Confidence score** — skor kepercayaan yang hanya berlaku untuk klaim dari data kualitatif (tema, pola, ringkasan, rekomendasi).
- **Keterlacakan (traceability)** — untuk data kuantitatif: tiap angka tertaut ke sumber + rumus perhitungannya.
- **Agent loop** — pekerjaan tetap agent per karyawan: memeriksa gap saat impor, mengawasi rencana antar periode, menyusun draf pertanyaan recall, belajar dari override HR. Bertindak otonom pada DATA, tidak pernah pada ORANG.
- **Decision log** — calon output: tiap analisis dikaitkan dengan keputusan yang berubah karenanya atau "belum ada", lengkap dengan metrik dan tanggal pengecekan.
- **Staging** — antrean data hasil impor (Excel atau MCP) yang belum masuk graph; HR menyetujui atau menolak. Data staging tidak pernah dihitung sebagai angka resmi.
- **Theme (tema)** — pola yang diekstrak dari feedback tertulis lintas penilai dalam satu periode, dengan kind strength/risk/pattern dan confidence (klaim kualitatif).
- **Evidence trail (jejak bukti)** — rantai kutipan verbatim dari penilai ke tema/keputusan; identitas penilai disembunyikan, hanya perannya yang tampil.
- **Astryx tokens** — variabel desain resmi (`--color-*`, `--font-*`, `--radius-*`) dari tema neutral Astryx yang di-vendor ke `static/astryx/`, dipakai semua komponen tanpa React.
