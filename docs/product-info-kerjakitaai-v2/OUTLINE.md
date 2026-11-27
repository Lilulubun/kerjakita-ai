Section: Sampul PRD + ringkasan
Claim: KerjaKitaAI adalah process intelligence untuk penilaian kinerja; AI membaca data 360 yang sudah terkumpul, bukan menjalankan 360. PRD v2 (27 November 2026) menggantikan v1: sembilan output final, layar final, spesifikasi MCP + copy prompt, stack hasil riset, rencana ship 1 Desember. Deploy VPS Tencent via Dokploy, kode di GitHub.
Source: keputusan 26-27 November 2026; riset tech stack 27 November 2026

Section: Masalah, pengguna, tujuan
Claim: Penilaian subjektif, recency bias, hasil tidak terpakai untuk keputusan; Excel menghitung tapi tidak membaca kualitatif. Pengguna: HRD, atasan, karyawan, penilai.
Source: pernyataan masalah dan tabel peran di percakapan

Section: Proposisi nilai dan diferensiasi
Claim: Beda dari AI biasa bukan modelnya, tapi ingatan terstruktur + proses + metodologi + audit trail + agen yang bekerja sebelum ditanya. Positioning: dashboard pusat untuk aksi post-assessment. Pitch: "GPT menunggu kamu bertanya. KerjaKitaAI bekerja sebelum kamu bertanya."
Source: jawaban diferensiasi di percakapan; positioning 27 November 2026; arah agentic 26 November 2026

Section: Solusi, alur, fitur prototipe
Claim: Alur 6 fase; 7 layar (dashboard varian B, daftar karyawan, tampilan per orang, detail tema, setup jabatan, target, asisten percakapan) — TIDAK ada layar formulir 360 dan TIDAK ada layar Analisis AI (dipensiunkan 27 November 2026) atau layar entity graph (jejak bukti daftar + toggle graf). Entity graph bukan layar sendiri. Data masuk: connector layer untuk klien ber-HRIS (Composio atau OpenConnector self-hosted, pilihan masih terbuka) + MCP + copy prompt untuk aplikasi HRIS custom + upload manual CSV/Excel sebagai jalur utama klien tanpa HRIS (template fleksibel, kolom KPI dipetakan HR saat upload) + data contoh; dokumen Word/PDF di luar cakupan prototipe. Input in-app hanya setup jabatan dan target.
Source: alur dan daftar layar prototipe di percakapan; keputusan tiket 03, 10, 11, 12, 13 (27 November 2026)

Section: Sembilan output + metodologi
Claim: Output adalah keputusan, bukan skor: profil, training, promosi/karier, strategi individu, entity graph / jejak bukti (daftar default, graf toggle sekunder), alert digest, analisis progres pengembangan, decision log (output 8), resep agent terpandu (output 9). Confidence score hanya untuk klaim kualitatif (tema, pola, ringkasan, rekomendasi); data kuantitatif dihitung deterministik sehingga memakai keterlacakan (sumber + rumus), bukan confidence score. 360 konvensional, bobot tidak sama rata, anonim (identitas disembunyikan, hanya peran — berlaku juga via MCP), BARS menggantikan STAR, agent bekerja pada data bukan pada orang. Kolom feedback tertulis adalah syarat nilai AI: 360 konvensional outputnya angka saja, angka mudah dihitung sehingga tidak ada yang dirangkum; tanpa kolom feedback, AI hanya membaca dan memvisualisasi angka; dengan kolom itu, AI merangkum feedback, mencari pola, menyusun rekomendasi. Dinyatakan konsisten di ringkasan, proposisi nilai, alur fase analisis, layar, cara data masuk, metodologi, scope/asumsi, arsitektur, risiko, definisi keberhasilan, dan tabel keputusan.
Source: keputusan tim 26-27 November 2026; tiket 06, 07, 08, 10, 11, 12, 13

Section: Keputusan calon output (diputuskan 27 November 2026)
Claim: Enam ide dari riset Threads sudah diputuskan: B (decision log) dan F (resep agent terpandu) diadopsi sebagai output 8 dan 9; A (evidence locker) tidak diadopsi sebagai output (kemampuan berbagi bukti ke karyawan tetap ada, bentuk belum diputuskan); C (detektor review), D ("You said, We did"), E (self-review optimizer) tidak diadopsi.
Source: riset Threads di percakapan; keputusan tiket 06, 27 November 2026

Section: Scope, non-goals, data, asumsi, arsitektur
Claim: Prototipe 3 jabatan, data contoh 12 orang dua periode, data masuk lewat connector layer (klien ber-HRIS) + MCP + copy prompt (aplikasi custom) + upload manual (jalur utama klien tanpa HRIS), sembilan output, server MCP 13 tool, jejak bukti, satu skenario asisten; non-goals: integrasi langsung di luar connector layer, perekaman chat, perekaman insiden harian, STAR, formulir 360 di dalam aplikasi, AI menjalankan 360, keputusan otomatis, ekstraksi dokumen, kalibrasi penuh, multi-tenant, OAuth/SSO, BPMN Topic 1; arsitektur dual-model dengan connector layer + MCP sebagai pintu masuk.
Source: pembahasan prototipe di percakapan; keputusan 26-27 November 2026

Section: Tech stack dan deployment (riset 27 November 2026)
Claim: Monolit Python 3.12 + FastAPI + Postgres 16, Jinja2 + HTMX + Tailwind, FastMCP di /mcp/v1, model `push` lewat router Bubunnn (SDK `openai`), openpyxl, Dokploy Compose 2 service di VPS Tencent (±250-350 MB RAM; VPS terukur tersedia 1.283 MB). Spesifikasi MCP final (13 tool, staging, Bearer per customer, /mcp/v1, batch-only, limit longgar, idempotency key). Isi copy prompt (endpoint, token placeholder, skema, template pemetaan field, verifikasi, daftar "jangan"). Rencana ship dua horizon (1 Desember read-only, Demo Day penuh). Hostinger KVM 4 tidak dibeli untuk prototipe (gap Termin 1 jadi Rp77.310) — keputusan mencoretnya masih menunggu tim.
Source: riset tech stack 27 November 2026 (files/riset-tech-stack-kerjakitaai.md); keputusan tiket 05, 08

Section: Risiko, keberhasilan, timeline, pertanyaan terbuka
Claim: Metrik angka belum ditetapkan tim sehingga tidak dikarang; kriteria demo dua horizon; risiko kepercayaan/anonimitas, scope, dan kehabisan memori VPS; open questions validasi Javan, pilihan connector (ditunda sampai setelah 1 Desember), urutan sub-track, Hostinger KVM 4 di RAB, keputusan gap Termin 1.
Source: percakapan, GOAL.md open items, riset tech stack 27 November 2026
