# ADR 0006: Sistem UI untuk HR (side nav, kosakata, status, mode gelap)

Status: diterima 2026-11-29 (arah UI disetujui pemilik produk).

## Keputusan
- **Navigasi:** side nav terkelompok (Beranda; Tindak lanjut; Orang; Data dan laporan) + tombol "Tanya Asisten"; di ponsel menjadi menu geser + bilah bawah 5 pintasan.
- **Hierarki halaman:** remah roti → judul + satu kalimat tujuan + maksimal satu tombol utama → isi → rel samping. Spasi (4/8/12/16/24/32) menyatakan hubungan sebelum menambah kartu.
- **Bahasa:** Indonesia, sapaan "Anda", tanpa istilah internal. Satu sumber kosakata di `app/copy.py`; tes `tests/test_copy.py` menjaga kata terlarang, kode periode mentah, satu `h1`, landmark, dan lompat-ke-isi.
- **Periode:** tampil "Semester 1 2026" (bukan "2026-H1"); angka berkoma desimal; tanggal "28 Jan 2027".
- **Status:** selalu warna + ikon + teks (Sesuai standar, Perlu perhatian, Perlu ditinjau segera, Data belum cukup). Merah hanya untuk mendesak.
- **Warna:** token Astryx neutral saja. Aksen hanya untuk tombol utama dan menu aktif. Grafik memakai palet kategorikal `--color-icon-*` plus pola garis berbeda; sebaran nilai memakai warna berarti (merah ke hijau).
- **Mode gelap:** tombol di menu; menyimpan pilihan di `localStorage`; bawaan mengikuti sistem. Token Astryx sudah `light-dark()`.
- **Komponen:** makro Jinja di `templates/partials/ui.html` meniru pola Astryx (PageHeader, Badge, Banner, EmptyState, InfoTip, Tabs, Progress, Stepper, Toast, Dialog). Ikon: SVG inline buatan sendiri (gaya garis 1,75 px) tanpa dependensi.
- **Alamat:** `/findings`→`/review`, `/monitoring`→`/plans`, `/team-plan`→`/plans/team`, `/patterns`→`/reports/patterns` (alamat lama diarahkan 308).

## Catatan
Astryx dipakai sebagai lapisan desain (token + pola), bukan runtime React; lihat ADR 0001.
