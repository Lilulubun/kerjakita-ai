# Alur asisten percakapan

- Type: wayfinder:grilling (HITL)
- Status: **closed (resolved 2026-11-27)**
- Blocked by: none

## Resolution

Asisten percakapan menjawab atas seluruh graph (semua data) — graph tetap di belakang layar (tiket 10), asisten menerjemahkannya ke bahasa sehari-hari berkutipan. Pertanyaan recall: asisten hanya menyiapkan drafnya; HR yang mengirim sendiri setelah menyetujui. Jawaban penilai atas pertanyaan recall langsung masuk ke graph sebagai bukti (dengan sumber).

## Question

Alur apa saja yang dilayani asisten percakapan, dan output mana yang ia sentuh: tanya-jawab atas laporan sendiri, satu pertanyaan recall yang terbatas per indikator saat review, dan query bahasa alami atas apa?

## Context

Asisten percakapan sudah diputuskan sebagai antarmuka saja (sub-track 3 sebagai prioritas 2), bukan mekanisme pengumpulan data. Yang belum diputuskan adalah alurnya: apa yang bisa ditanyakan, ke data mana ia menjawab (laporan sendiri? seluruh graph? hanya yang sudah diputuskan?), dan bagaimana ia terhubung ke output lain — misalnya apakah ia yang menyampaikan pertanyaan recall yang disusun agent (agent loop c), dan apakah jawabannya masuk kembali ke graph sebagai bukti. Keputusan ini menentukan isi layar asisten dan batasannya.

## Decisions so far

- Asisten menjawab atas **seluruh graph (semua data)** (2026-11-27). Catatan: graph tetap di belakang layar (tiket 10) — asisten yang menerjemahkannya ke bahasa sehari-hari berkutipan, bukan menampilkan graph ke pengguna.
- Pertanyaan recall: asisten **hanya menyiapkan drafnya** (2026-11-27) — asisten tidak menyampaikan pertanyaan recall ke penilai; HR yang mengirim sendiri setelah menyetujui.
