# Isi copy prompt

- Type: wayfinder:grilling (HITL)
- Status: **closed (resolved 2026-11-27)**
- Blocked by: none (was: Keputusan daftar tool MCP final — resolved 2026-11-27)

## Resolution

Copy prompt adalah panduan langkah-demi-langkah untuk agent customer, berisi: endpoint MCP (`/mcp/v1`), autentikasi (placeholder token `<PASTE_TOKEN_HERE>`, token diberikan HR terpisah di luar prompt), skema data (resource `kerjakita://schema` + tool `describe_schema`), template pemetaan field (kolom aplikasi mereka → kolom skema kita), langkah verifikasi (impor uji beberapa record, lalu tunjukkan node graph yang terbentuk), dan daftar "jangan" eksplisit (jangan membangun fitur analisis/penilaian/rekomendasi di aplikasi customer — tugasnya hanya menyambungkan DATA). Teks promptnya sendiri ditulis saat membangun, bukan di peta.

## Question

Bagian apa saja yang masuk ke copy prompt — endpoint MCP, autentikasi, skema data, pemetaan field, langkah verifikasi — dan bagaimana prompt itu ditulis agar agent customer bisa menyambungkan data tanpa memindahkan fitur kita ke aplikasi mereka?

## Context

Copy prompt diputuskan 2026-11-27 sebagai guide bagi agent customer (bukan agent kita) untuk membangun koneksi ke aplikasi custom mereka. Prompt ini menyambungkan DATA saja: logika kita (BARS, tema, agent loop, jejak audit) tetap di sisi kita. Prompt tidak bisa ditulis sebelum daftar tool MCP ada — karena itu tiket ini terblokir oleh tiket 04. Pertanyaan ini juga mencakup bagaimana kredensial ditangani (tidak ditempel di prompt yang disebar) dan bagaimana agent memverifikasi sambungan (mis. impor uji beberapa record lalu menunjukkan node graph yang terbentuk).

## Decisions so far

- Kredensial: **placeholder saja** (2026-11-27) — prompt berisi tempat kosong (`<PASTE_TOKEN_HERE>`); token diberikan HR terpisah, di luar prompt.
- Verifikasi: **impor uji beberapa record, lalu tunjukkan node graph yang terbentuk** (2026-11-27) — membuktikan seluruh jalur ujung-ke-ujung (autentikasi, kirim, staging, persetujuan, terbentuknya node), dengan risiko kecil karena hanya beberapa record.
- Pemetaan field: **sertakan template-nya** (2026-11-27; dikoreksi dari jawaban awal "agent memetakan sendiri" — pesan susulan "sertakan template-nya" yang berlaku) — prompt berisi tabel template (kolom aplikasi mereka → kolom skema kita) yang diisi agent.
- Batasan: **daftar "jangan" eksplisit di prompt** (2026-11-27) — prompt secara eksplisit melarang agent membangun fitur analisis/penilaian/rekomendasi di aplikasi customer; tugasnya hanya menyambungkan DATA.
- Format: **panduan langkah-demi-langkah** (2026-11-27).
