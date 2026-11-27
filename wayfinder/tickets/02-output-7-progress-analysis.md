# Penempatan analisis progres pengembangan (output 7)

- Type: wayfinder:grilling (HITL)
- Status: **closed (resolved 2026-11-27)**
- Blocked by: none

## Resolution

Analisis progres pengembangan (output 7) tinggal di **tampilan per orang**, dibaca sebagai daftar per item rencana — tiap item disertai status (tertutup / belum tertutup / tanpa bukti) dan nilai indikator kini vs lalu. Dipilih karena progres dibaca pada momen yang sama dengan keputusan (saat HR menyiapkan review, bersama profil dan rekomendasi), dan sisi pemantauan sudah ditutup dashboard + alert digest + peringatan agent. **Direvisi 2026-11-27 dari "di layar analisis AI"** — karena daftar karyawan pindah ke layar sendiri (tiket 03), progres ikut ke tampilan per orang.

## Question

Di mana analisis progres pengembangan (output 7) tinggal: di dalam layar analisis AI, di tampilan per orang sebagai linimasa, atau di layar sendiri? Bagaimana HR membaca "gap tertutup / belum tertutup / tanpa bukti" untuk satu orang?

## Context

Output 7 diputuskan 2026-11-27: per orang, apakah gap-nya tertutup setelah pengembangan yang ia ikuti; membaca data baru terhadap rencana yang disepakati periode sebelumnya. Mekanismenya sudah ada di konsep (follow-up loop + agent loop b: agent mengawasi rencana dan memberi peringatan bila deadline lewat tanpa progres), tapi belum ada layar yang membawanya. Pertanyaan ini juga menyentuh apakah layar entity graph butuh perubahan temporal (menampilkan progres antar periode) — itu masih di kabut, bukan tiket ini.
