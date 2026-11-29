# ADR 0005: Impor fleksibel + skala per indikator

Status: diusulkan (menunggu izin Cindy sebelum merge; migrasi `005_indicator_scale.sql`).

## Konteks
Klien tanpa HRIS (jalur utama, tiket 13) membawa Excel dengan nama kolom, skala (1-4, 1-10, 0-100) dan
standar (target) mereka sendiri. Impor lama menolak file bila kolom tidak persis `nama/jabatan/...`,
menolak orang yang belum ada, dan menganggap semua skala 1-5.

## Keputusan
- Kolom dideteksi lewat alias nama + isi (kolom numerik = indikator). HR bisa mengoreksi tiap kolom di pratinjau.
- Target dibaca dari sheet "Standar/Target", baris "Target", atau kolom "Target <indikator>"; bisa disunting di pratinjau.
  Tanpa target: "standar belum tersedia", tidak ada klaim gap.
- Skala dibaca dari header `(1-10)`, sheet standar, atau dari nilai tertinggi; disimpan di `indicators.scale_min/scale_max`.
- Peran, orang, indikator, dan periode yang belum ada dicantumkan di pratinjau ("akan dibuat") dan dibuat saat HR menyetujui,
  dalam satu transaksi + audit log. Baris bermasalah dilewati dan dicatat di baris itu, bukan menggagalkan seluruh impor.
- Mapping dan sel mentah disimpan di `imports.mapping` / `import_rows.payload.raw` agar pemetaan bisa diubah tanpa unggah ulang.

## Konsekuensi
- Skala satu indikator berlaku untuk semua periode; perubahan skala antarperiode ditandai sebagai peringatan, tidak dikonversi.
- `001_schema.sql` tidak disentuh.
