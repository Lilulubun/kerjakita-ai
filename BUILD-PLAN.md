# Build Plan — Horizon 1 (KerjaKitaAI)

Status: aktif 2026-11-28. Sumber kebenaran: PRD v2 + `wayfinder/ship-priority.md`.
Aturan: PRD menang bila dokumen bertentangan. Kalau ragu dan tidak bisa diverifikasi
dari repo, pilih opsi paling kecil yang jalan (ponytail) lalu catat di laporan.

## Prinsip kerja

- Ponytail: stdlib dulu, tanpa abstraksi yang tidak dipakai, tanpa dependency baru di luar `requirements.txt`.
- Tanpa build step frontend. Astryx dipakai lewat token CSS resmi (lihat `docs/adr/0001`).
- Satu proses FastAPI. Graph = tabel Postgres.
- Model tidak menulis langsung ke graph: staging -> persetujuan HR -> graph.
- Setiap perubahan harus punya satu cek yang bisa dijalankan (`pytest` atau perintah di laporan).

## Kontrak yang sudah dibekukan (jangan diubah tanpa Cindy)

| Path | Isi | Pemilik |
|---|---|---|
| `migrations/001_schema.sql` | 15 tabel + index | CTO review, Backend pakai |
| `app/main.py`, `app/config.py`, `app/db.py`, `app/templating.py` | app factory, env, query helper | Cindy |
| `app/views/*.py` | route + nama template | Cindy (Backend boleh ubah query call) |
| `app/services/repository.py` | query baca (dashboard, employees, person, theme, evidence, imports, search) | Backend |
| `app/services/imports.py` | `stage_upload`, `review`, template Excel | Backend |
| `app/services/seed.py` | data contoh idempoten | Backend |
| `app/services/assistant.py`, `app/ai.py`, `app/services/analyze.py` | AI + job analisis | CTO |
| `app/mcp_server.py` | FastMCP 13 tool | CTO |
| `templates/*`, `static/app.css`, `static/app.js` | UI | Frontend |
| `Dockerfile`, `docker-compose*.yml`, `.env*`, `Makefile` target infra, CI | infra | DevOps |
| `tests/*` | tes | QA |

DB lokal sudah jalan: `postgresql://bubunnn@127.0.0.1:5433/kerjakita` (Postgres 18 lokal, compose tetap 16).

## Tiket

### K0 — Fondasi (selesai, Cindy)
Scaffold app, schema, route contract, aset Astryx, migrasi terapan, `/healthz` + `/login` 200.

### K1 — Infra & deploy (DevOps) — SELESAI (86f35c9, pass 2 1e2e191)
Branch `build/devops`. Deliverable:
1. `Dockerfile` python:3.12-slim, non-root, `uvicorn app.main:app`.
2. `docker-compose.yml` Dokploy: service `app` + `db` (postgres:16-alpine), healthcheck, volume, env dari `.env`.
3. `Makefile` target: `migrate`, `seed`, `analyze`, `check`, `db-local` (petunjuk), `smoke`.
4. `scripts/smoke.sh`: healthz + login + 5 route utama, exit non-zero bila gagal.
5. `.github/workflows/ci.yml`: python 3.12, service postgres 16, `pip install -r requirements.txt`, `pytest`.
6. `docs/DEPLOY.md`: langkah Dokploy, env wajib, migrasi saat deploy, backup/restore `pg_dump`.
Acceptance: `docker build` sukses (kalau docker tidak ada di mesin, tulis bukti statis + validasi compose via `python -c yaml`), `bash -n scripts/smoke.sh`, CI file valid.

### K2 — Data, seed, import (Backend) — SELESAI (f433c47, 23b8a4b)
Branch `build/backend`. Deliverable:
1. `app/services/seed.py`: 3 jabatan (Backend Engineer, People Ops, Sales Lead), 12 orang (4 per jabatan), 2 periode (2026-H1, 2026-H2), assessments 4 peran penilai dengan `feedback_text` Bahasa Indonesia realistis, 6 tema, bukti terkait, 6 alert (new/spike), 10 plan (closed/open/no_evidence dengan value_prev/value_now), 3 decision, 3 agent recipe. Idempoten (`on conflict do nothing`/truncate+insert).
2. `app/services/imports.py`: `build_template()` -> xlsx (openpyxl), `stage_upload(filename, bytes, uploaded_by)` -> parse fleksibel (kolom inti tetap: nama, jabatan, periode, peran penilai, rating per indikator, feedback; kolom KPI lain masuk `mapping`), simpan `imports` + `import_rows` (status pending), `review(import_id, approve, reviewer)` -> approved memindahkan baris ke `assessments`/`evidence` dalam satu transaksi, rejected tidak menyentuh graph. Wajib menolak file non-xlsx dan baris tanpa kolom inti dengan pesan jelas.
3. Perbaiki/tambah `repository.py` bila query untuk layar kurang (jangan ubah signature).
4. Tes: `tests/test_imports.py` (parse + approve idempoten + reject), `tests/test_analytics.py` (avg rating, status plan).
Acceptance: `python -m app.services.seed` dua kali tidak duplikat; upload xlsx contoh -> approve -> graph bertambah; `pytest tests/test_imports.py tests/test_analytics.py` hijau.

### K3 — UI semua layar (Frontend) — SELESAI (d7a493b, 6061c55)
Branch `build/frontend`. Deliverable template: `dashboard.html`, `employees.html`, `person.html`, `theme.html`, `evidence.html`, `imports.html`, `import_detail.html`, `assistant.html`, `partials/answer.html`, `partials/graph.svg.html`; perluas `static/app.css` (komponen: card, table, badge, stat, tabs, empty state) memakai token Astryx; `partials/graph.svg.html` SVG sederhana dari `repository.evidence_graph`.
Aturan: tanpa framework, tanpa build; HTMX untuk toggle graf + form; mobile 320px; label Bahasa Indonesia; status pakai filter `status_label`; jangan tampilkan identitas penilai (hanya peran).
Acceptance: 6 route utama 200 dengan data seed; tanpa horizontal scroll 320px; graf muncul lewat tombol "Lihat sebagai graf"; form upload bisa submit.

### K4 — Arsitektur, AI, MCP (CTO) — SELESAI (eaa3837)
Branch `build/cto`. Deliverable:
1. `docs/adr/0001-astryx-design-tokens.md` (keputusan: token resmi + tanpa React/build; alasan; upgrade path) dan `0002-ai-stack.md` (push/openai, bukti 2026-11-28), `0003-graph-as-tables.md`.
2. Update `wayfinder/GLOSSARY.md` istilah baru: staging, alert digest, theme, evidence trail, Astryx tokens.
3. `app/ai.py`: `chat(messages, schema=None)` wrapper SDK openai (base_url/env, role system, tanpa reasoning_effort, abaikan `reasoning_content`), error jelas bila key kosong.
4. `app/services/analyze.py`: baca assessments+feedback 1 periode, minta ringkasan tema/alert (json_schema strict), fallback deterministik bila AI gagal; tulis `themes`/`alerts` idempoten per periode.
5. `app/services/assistant.py`: `answer(question)` -> cari konteks graph (pakai repository.search + detail), jawab dengan kutipan wajib (quote + peran), tolak pertanyaan di luar data.
6. `app/mcp_server.py`: FastMCP mount `/mcp/v1`, 13 tool sesuai tiket 08, Bearer token hash + scope + rate limit sederhana, resources skema + BARS, tanpa prompt review_brief.
Acceptance: `python -m app.services.analyze` jalan (dengan key -> AI, tanpa key -> fallback); `pytest tests/test_ai.py` (mock/offline) hijau; MCP list tools = 13.

### K5 — QA & keamanan (QA) — SELESAI: M1-M9 + R1 fixed, report final (docs/QA-REPORT.md), 68 passed tanpa xfail
Branch `build/qa`. Deliverable:
1. `tests/test_smoke.py`: login redirect, 6 route utama 200, 404 data tidak ada.
2. `tests/test_security.py`: route tanpa sesi -> redirect, upload non-xlsx ditolak, token MCP disimpan hash (bukan plaintext), kutipan tidak membocorkan identitas penilai.
3. `tests/test_mcp.py`: list 13 tool, token invalid ditolak.
4. Review dua sumbu (Standards + Spec) atas branch `build/horizon-1`, tulis `docs/QA-REPORT.md`: temuan per severity + bukti perintah.
Acceptance: `make check` hijau di integration branch; report memuat status tiap acceptance K1–K4.

## DAG & urutan merge

```
K0 (done) -> K1 DevOps
K0 (done) -> K2 Backend -> K3 Frontend -> K5 QA
K0 (done) -> K4 CTO ------> K5 QA
K1 + K2 + K3 + K4 -> integration build/horizon-1 -> K5 -> PR
```

Merge order: K2 (data) -> K4 (AI/ADR) -> K3 (UI) -> K1 (infra) -> K5 (tests). Cindy yang merge
dan menjalankan verifikasi akhir; konflik diselesaikan oleh pemilik file.

## Batasan yang tidak boleh dilanggar

- Jangan pakai Neo4j, Next.js, React, Tailwind build, atau dependency baru di luar requirements tanpa izin.
- Jangan commit API key, token, atau data pribadi nyata.
- Jangan mengubah `migrations/001_schema.sql` tanpa ADR + izin Cindy.
- Jangan menulis ke `main` langsung; commit di branch masing-masing.
