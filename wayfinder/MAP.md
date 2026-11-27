# Peta Wayfinder: Fitur, alur, dan layar untuk 7 output KerjaKitaAI

> Tracker: markdown lokal (tidak ada issue tracker untuk proyek ini). Peta ini adalah indeks, bukan penyimpan: keputusan tinggal di tiketnya masing-masing.

## Destination

Peta fitur, alur, dan layar (ditambah tool MCP dan copy prompt di sisi agent) yang mewujudkan kesembilan output KerjaKitaAI dalam prototipe, sehingga tidak ada lagi yang perlu diputuskan sebelum prototipe dibangun.

## Notes

- Domain: KerjaKitaAI, ANGEL Innovation Hackathon 2026, problem owner PT Javan Cipta Solusi (aplikasi HRIS custom, bukan HRIS standar).
- Positioning: dashboard pusat untuk aksi post-assessment. AI bekerja downstream dari 360 (360 berjalan konvensional di luar aplikasi).
- Skill yang dipakai sesi ini: wayfinder, grill-me, domain-modeling. Istilah mengacu ke [GLOSSARY.md](./GLOSSARY.md).
- Cara kerja peta ini: charting tidak menyelesaikan tiket apa pun dengan tangan. Satu tiket per sesi, kecuali tiket research yang dikerjakan subagent paralel.
- Preferensi: jawaban ringkas, tunjukkan hasil dulu sebelum mengunggah apa pun, jangan ubah angka.

## Decisions so far

- [Sembilan output final](./tickets/00-outputs.md): (1) profil kekuatan/kelemahan per orang, (2) rekomendasi pelatihan, (3) rekomendasi promosi/jalur karier, (4) strategi pengembangan individu, (5) entity graph, (6) alert digest, (7) analisis progres pengembangan, (8) decision log, (9) resep agent terpandu.
- [Tujuh layar prototipe, tanpa layar formulir 360](./tickets/00-outputs.md): dashboard, daftar karyawan, tampilan per orang, detail tema, setup jabatan, target, asisten percakapan. Layar Analisis AI dipensiunkan (tiket 12); entity graph bukan layar sendiri (tiket 10). Formulir 360 adalah non-goal. Jumlah layar tidak saklek: bila UI/UX membutuhkan layar tambahan, boleh (Nawal, 2026-11-27).
- [Connector-first](./tickets/00-outputs.md): data masuk lewat connector layer (Composio atau OpenConnector self-hosted, pilihan masih terbuka); fallback manual upload CSV/Excel bila aplikasi tidak terdaftar.
- [Dashboard pusat post-assessment + MCP](./tickets/00-outputs.md): aplikasi terdaftar di Composio tersambung seamless; aplikasi HRIS custom disambung lewat MCP kita yang dipelajari dan di-patch agent customer, dipandu copy prompt. Copy prompt menyambungkan DATA saja, bukan fitur.
- [Confidence score hanya untuk klaim kualitatif](./tickets/00-outputs.md): tema, pola, ringkasan, rekomendasi. Data kuantitatif dihitung deterministik, jadi dapat keterlacakan (sumber + rumus), bukan skor.
- [Kolom feedback tertulis adalah syarat nilai AI](./tickets/00-outputs.md): tanpa kolom itu AI hanya membaca angka.
- [Agent loop (a)-(d) + batasan](./tickets/00-outputs.md): agent bertindak otonom pada DATA (mendeteksi, menyiapkan, menyusun draf, mengingatkan), tidak pernah pada ORANG; semua tindakan keluar dan keputusan lewat manusia.
- [360 untuk pengembangan, bukan hukuman](./tickets/00-outputs.md): BARS, penilai berbobot dengan eligibility per aspek, anonimitas 360 (penilai anonim bagi yang dinilai).
- [Daftar tool MCP (usulan riset)](./tickets/04-mcp-tool-list-findings.md): 13 tool diusulkan (10 read + 3 write staged/propose), auth Bearer per customer, 3 scope (read/ingest/propose) — usulan, bukan keputusan; keputusan final di tiket Keputusan daftar tool MCP final.
- [Penempatan alert digest (output 6)](./tickets/01-output-6-alert-digest.md): bagian dari dashboard; klik membuka tampilan detail tema (tema + kutipan bukti + jumlah).
- [Penempatan analisis progres (output 7)](./tickets/02-output-7-progress-analysis.md): di layar analisis AI, dibaca sebagai daftar per item rencana (tiap item + status + nilai kini vs lalu). **Direvisi 2026-11-27 (tiket 03): progres pindah ke tampilan per orang.**
- [Tampilan per orang (laporan per individu)](./tickets/03-person-detail-view.md): ada tampilan per orang yang membundel output 1–4 **ditambah analisis progres (output 7)**; daftar karyawan adalah **layar sendiri**; tampilan per orang dibuka dari layar daftar (jalur utama) dan dari flag di dashboard yang menyebut nama orang (klik cepat).
- [Alur asisten percakapan](./tickets/07-assistant-flows.md): asisten menjawab atas seluruh graph; pertanyaan recall hanya disiapkan drafnya oleh asisten (HR yang mengirim); jawaban recall langsung masuk ke graph sebagai bukti.
- [Klien tanpa HRIS (hanya Excel/dokumen)](./tickets/13-no-hris-client-input.md): upload manual adalah jalur utama; template Excel disediakan tapi tidak saklek (kolom inti tetap, kolom KPI beda tiap perusahaan dan dipetakan HR saat upload); dokumen di luar cakupan prototipe.
- [Prototipe varian UI](./tickets/11-ui-variant-prototype.md): dashboard varian B (daftar aksi + ringkasan tema); jejak bukti varian 3 — campuran (daftar bawaan, graf lewat tombol).
- [Nasib layar Analisis AI](./tickets/12-analisis-ai-screen-fate.md): layar dipensiunkan — brief review jadi seksi di tampilan per orang, flag dan tema pindah ke dashboard; analisis level organisasi sebagai seksi daftar tema di dashboard (kalibrasi penuh menyusul setelah prototipe); nav utama harian tinggal 3.
- [Isi copy prompt](./tickets/05-copy-prompt-contents.md): panduan langkah-demi-langkah berisi endpoint MCP, autentikasi placeholder (token dari HR terpisah), skema data, template pemetaan field, langkah verifikasi (impor uji + tunjukkan node graph), dan daftar "jangan" eksplisit — DATA saja, tanpa fitur kita.
- [Keputusan daftar tool MCP final](./tickets/08-mcp-tool-list-decision.md): 13 tool (10 read + 3 write); impor staging (HR menyetujui); identitas penilai disembunyikan (hanya peran); MCP hanya untuk agent customer; satu token Bearer per customer; Bearer saja (tanpa OAuth); resources skema + BARS, tanpa prompt `review_brief`; `submit_evidence` batch saja; versioning `/mcp/v1`; limit longgar 500 item/batch, 60/menit; kunci idempotensi wajib di tool tulis + format error standar.
- [Cakupan calon output](./tickets/06-candidate-scope.md): B (decision log) diadopsi sebagai output 8, F (resep agent terpandu) sebagai output 9; A, C, D, E tidak diadopsi sebagai output — A meninggalkan kemampuan membagikan bukti ke karyawan (bentuk belum diputuskan). Total output kini sembilan.
- [Keputusan jejak audit / graph (output 5)](./tickets/10-graph-audit-trail-decision.md): default daftar "jejak bukti" berbahasa sehari-hari; graph toggle sekunder "Lihat sebagai graf"; tidak di dashboard, bukan layar sendiri; dijangkau dari tiap klaim + seksi di tampilan per orang.
- [Riset UI/UX dashboard & graph untuk non-IT (usulan riset)](./tickets/09-ux-dashboard-graph-non-it-findings.md): graph TIDAK masuk dashboard dan sebaiknya bukan layar sendiri — jejak audit default berupa daftar "jejak bukti" berbahasa sehari-hari, graf hanya toggle sekunder; layar Analisis AI diusulkan dipensiunkan (brief → tampilan per orang, flag → dashboard, tema → dashboard); nav utama harian diusulkan tinggal Dashboard, Daftar Karyawan, Asisten — usulan, bukan keputusan.

## Not yet specified

- Isi layar-per-layar ketujuh layar (konten dan wireframe tiap layar) — lulus setelah tiket penempatan output 6, 7, tampilan per orang, dan asisten selesai.
- Apakah layar entity graph butuh perubahan temporal untuk output 7 (progres antar periode).
- Naskah demo Demo Day (alur mana yang didemokan langsung).
- Dampak RAB dari jalur MCP (apakah mengubah biaya Composio; apakah MCP butuh hosting sendiri).
- Jawaban validasi Javan (apakah aplikasi custom punya API; apakah ada kolom feedback tertulis) — bisa mengubah jalur connector.

## Out of scope

- Membangun prototipe (implementasi). Peta ini perencanaan saja.
- Formulir 360 itu sendiri — berjalan konvensional di luar aplikasi.
- Pilihan akhir Composio vs OpenConnector — keputusan terpisah, bukan bagian dari peta layar ini.
- Keenam calon output sudah diputuskan (tiket 06, 2026-11-27): B (decision log) dan F (resep agent terpandu) diadopsi sebagai output 8 dan 9; A, C, D, E tidak diadopsi sebagai output.

## Tickets

Frontier (terbuka, tidak terblokir, belum diklaim): — kosong; semua tiket sudah diklaim atau ditutup.

- [Penempatan alert digest (output 6)](./tickets/01-output-6-alert-digest.md) — closed (resolved 2026-11-27)
- [Penempatan analisis progres pengembangan (output 7)](./tickets/02-output-7-progress-analysis.md) — closed (resolved 2026-11-27, direvisi 2026-11-27)
- [Tampilan per orang (laporan per individu)](./tickets/03-person-detail-view.md) — closed (resolved 2026-11-27)
- [Riset UI/UX: dashboard & entity graph untuk pengguna non-IT](./tickets/09-ux-dashboard-graph-non-it.md) — closed (resolved 2026-11-27, usulan di [temuan riset](./tickets/09-ux-dashboard-graph-non-it-findings.md))
- [Keputusan jejak audit / graph (output 5)](./tickets/10-graph-audit-trail-decision.md) — closed (resolved 2026-11-27)
- [Prototipe varian UI: dashboard + jejak bukti](./tickets/11-ui-variant-prototype.md) — closed (resolved 2026-11-27)
- [Tampilan per orang (laporan per individu)](./tickets/03-person-detail-view.md) — open, grilling
- [Daftar tool MCP](./tickets/04-mcp-tool-list.md) — closed (resolved 2026-11-27, usulan di [temuan riset](./tickets/04-mcp-tool-list-findings.md))
- [Isi copy prompt](./tickets/05-copy-prompt-contents.md) — closed (resolved 2026-11-27)
- [Nasib layar Analisis AI](./tickets/12-analisis-ai-screen-fate.md) — closed (resolved 2026-11-27)
- [Klien tanpa HRIS (hanya Excel/dokumen)](./tickets/13-no-hris-client-input.md) — closed (resolved 2026-11-27)
- [Cakupan calon output](./tickets/06-candidate-scope.md) — closed (resolved 2026-11-27)
- [Alur asisten percakapan](./tickets/07-assistant-flows.md) — closed (resolved 2026-11-27)
- [Keputusan daftar tool MCP final](./tickets/08-mcp-tool-list-decision.md) — closed (resolved 2026-11-27)
