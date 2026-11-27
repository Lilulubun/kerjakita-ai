# Klien tanpa HRIS (hanya Excel/dokumen)

- Type: wayfinder:grilling (HITL)
- Status: **closed (resolved 2026-11-27)**
- Blocked by: none

## Resolution

Klien tanpa HRIS masuk lewat upload manual sebagai jalur utama (bukan fallback): mereka mengisi template Excel — kolom inti tetap (identitas, peran penilai, ratings, feedback tertulis), kolom KPI boleh berbeda tiap perusahaan — lalu upload; kolom KPI perusahaan dipetakan HR saat upload menjadi indikator. Dokumen (Word/PDF) di luar cakupan prototipe: datanya dipindahkan dulu ke template Excel. Ekstraksi dokumen otomatis oleh AI menjadi fitur setelah prototipe.

## Question

Bagaimana data masuk untuk klien yang tidak memakai aplikasi HRIS apapun — hanya Excel atau dokumen (Word/PDF)?

## Context

Sejauh ini jalur masuk yang diputuskan mengasumsikan klien punya aplikasi: aplikasi terdaftar di Composio terhubung mulus, aplikasi custom terhubung lewat MCP + copy prompt, dan upload manual CSV/Excel sebagai fallback saat aplikasi tidak ada di daftar connector. Klien tanpa aplikasi sama sekali adalah kasus berbeda: tidak ada yang perlu dihubungkan — yang ada hanya file. Untuk Excel, jalur upload manual sudah ada; yang belum diputuskan adalah apakah upload manual menjadi jalur UTAMA (bukan fallback) untuk klien seperti ini, dan apakah kita menyediakan template Excel berisi kolom-kolom yang dibutuhkan (ratings + kolom feedback tertulis — prasyarat nilai AI). Untuk dokumen, belum ada jalur yang diputuskan sama sekali: datanya dipindahkan dulu ke template Excel, atau aplikasi menerima upload dokumen dan mengekstrak datanya otomatis.

## Decisions so far

- Dokumen (Word/PDF): **di luar cakupan prototipe** (2026-11-27) — data dipindahkan dulu ke template Excel, baru di-upload. Ekstraksi dokumen otomatis oleh AI menjadi fitur setelah prototipe (risiko jejak audit: kutipan salah ekstrak / salah atribusi).
- Template Excel: **disediakan, tapi TIDAK saklek** (2026-11-27; diperhalus dari keputusan awal) — template berisi kolom inti yang tetap, sedangkan kolom KPI boleh berbeda-beda tiap perusahaan.
- Upload manual: **jalur utama untuk klien tanpa HRIS** (2026-11-27) — bukan fallback; untuk klien ini tidak ada yang perlu dihubungkan, upload-nya sendiri adalah integrasinya.
- Kolom KPI fleksibel: **dipetakan HR saat upload** (2026-11-27) — kolom inti tetap, kolom KPI perusahaan dipetakan HR saat upload menjadi indikator (checkpoint manusia, konsisten dengan model staging).
