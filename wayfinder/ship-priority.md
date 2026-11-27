# Urutan Prioritas Ship — Demo Day 1 Desember 2026

**Tujuan:** produk bisa dibuka di browser dan diklik di depan audiens tanggal 1 Desember,
dengan cakupan seminimal mungkin. Stack: monolit Python 3.12 + FastAPI + Postgres 16,
Jinja2 + HTMX + Tailwind, FastMCP di `/mcp/v1`, model `push` via router Bubunnn (SDK `openai`)
(rekomendasi riset 27 Nov 2026 — lihat `files/riset-tech-stack-kerjakitaai.md`).
Deploy: satu aplikasi Dokploy Compose (app + db) di VPS Tencent, kode di GitHub.

## Horizon 1 — 1 Desember 2026 (pitch): kerangka yang hidup, read-only dulu

Sesuatu yang bisa dibuka di browser dan diklik di depan audiens. Tulis belakangan.

### P0 — Fondasi (harus ada sebelum apa pun)
1. Repo + Dokploy Compose + halaman "hello" live di VPS (buktikan jalur deploy).
2. Tabel graph + **data contoh**: 3 jabatan, 12 orang, **2 periode** — periode kedua
   inilah yang membuat analisis progres (output 7) bisa didemo.
3. Upload Excel manual — template fleksibel (kolom inti tetap, kolom KPI dipetakan HR
   saat upload) + staging + persetujuan HR. Tanpa data masuk, tidak ada yang didemo.

### P1 — Inti demo: satu analisis utuh
4. **Dashboard varian B** (daftar aksi + alert digest + seksi daftar tema).
5. **Daftar karyawan** (layar sendiri) → **tampilan per orang**
   (output 1–4 + progres output 7) → **detail tema** (drill-down dari alert).
6. **Jejak bukti** (daftar + toggle "Lihat sebagai graf" SVG) — audit trail.

Selesai. Itu saja yang harus hidup tanggal 1 Desember.

## Horizon 2 — Demo Day (demo penuh)

7. **Asisten percakapan** minimal (model `push`, tanya-jawab atas graph dengan kutipan
   wajib: kutipan + sumber + peran penilai).
8. **Server MCP `/mcp/v1`** — 13 tool (10 baca + 3 tulis staging), Bearer per customer.
   Tool baca dulu, lalu tool tulis.
9. Alert digest penuh, decision log (output 8), resep agent terpandu (output 9);
   setup jabatan & target (boleh data seed dulu, UI menyusul kalau sempat).

## Ditunda eksplisit (bukan bagian dari Demo Day)
- Integrasi connector layer (Composio vs OpenConnector — pilihan masih terbuka).
- Ekstraksi dokumen Word/PDF (di luar cakupan prototipe — pindahkan dulu ke template Excel).
- Kalibrasi penuh (org-level "Tema & kalibrasi" cukup sebagai seksi daftar tema di dashboard).
- Agent loop (c) pertanyaan recall terdraft + (d) belajar dari override HR — visi produk.
- Multi-tenant, OAuth/SSO, LangChain, Neo4j, usability testing formal (setelah prototipe).

## Aturan main selama build
- Satu analisis utuh dulu (data contoh masuk → profil + rekomendasi keluar), baru tambah fitur.
- Model tidak pernah menulis langsung ke graph: validasi Pydantic → staging →
  persetujuan HR → baru masuk graph.
- Angka (ratings, rata-rata) dihitung deterministik + traceability (sumber + rumus);
  confidence score hanya untuk klaim turunan kualitatif.
- Identitas penilai disembunyikan (hanya peran) di semua tampilan, termasuk via MCP.
