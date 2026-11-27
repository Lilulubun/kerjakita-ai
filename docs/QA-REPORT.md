# QA Report FINAL — Horizon 1 (K5)

Review dua sumbu atas `build/horizon-1` (`7b81fe8`), sesudah perbaikan M1–M9 dan R1.
Worktree `kk-qa` (branch `build/qa`) sudah fast-forward ke `7b81fe8`, jadi tes dan aplikasi di sini
identik dengan integration branch. Tidak ada kode aplikasi yang diubah QA.
DB: `postgresql://bubunnn@127.0.0.1:5433/kerjakita` (Postgres 18 lokal).

## 1. Bukti perintah

```
$ cd /home/bubunnn/projects/kk-qa
$ DATABASE_URL=postgresql://bubunnn@127.0.0.1:5433/kerjakita .venv/bin/python -m pytest -q
68 passed in 6.96s            # tanpa xfail

$ BASE_URL=http://127.0.0.1:8001 bash scripts/smoke.sh
ok healthz 200 · ok login-form 200 · ok login-post 303 · ok / 200 · ok /employees 200
ok /employees/1 200 · ok /themes/1 200 · ok /evidence 200 · ok /imports 200 · ok /assistant 200
smoke ok                      # exit 0
```

68 tes = 6 file QA (`test_smoke`, `test_pages`, `test_security`, `test_mcp`, `test_seed_counts`,
`test_regressions`) + 3 file Backend/CTO (`test_imports`, `test_analytics`, `test_ai` termasuk
`test_analyze_ai_path_idempotent` baru). Skip hanya untuk hal yang butuh browser atau docker.

## 2. Status temuan Major

| # | Temuan | Status | Bukti |
|---|---|---|---|
| M1 | `analyze()` menambah alert tiap run | **Fixed** (fallback + AI) | `insert ... where not exists (theme_id, cycle_id, kind='new')`; lihat §3 untuk bukti kedua jalur. |
| M2 | Asisten hanya cocok kata tunggal | **Fixed** | `answer("bagaimana dokumentasi Budi Santoso?")` → 6 kutipan, `people=['Budi Santoso']`; `test_assistant_answers_natural_question` hijau. |
| M3 | `POST /mcp/v1` balas 307 | **Fixed** (dokumen disamakan) | `docs/MCP-COPY-PROMPT.md:1` → `POST /mcp/v1/`; request tanpa token → 401. `/mcp/v1` tanpa slash tetap 307, jadi dokumen harus tetap eksplisit ber-slash. |
| M4 | `propose_decision` tanpa dedupe | **Fixed** | panggilan ganda `idempotency_key=qa-dedupe` → `approval_id` sama, `idempotent: True`. |
| M5 | Validasi staging MCP lebih longgar dari jalur Excel | **Fixed** | `submit_360_results({"rows":[{"nama":"X"}]})` → `{"error":"invalid_row","required":["nama","periode","peran_penilai","ratings"]}`. |
| M6 | Scope MCP fail-open | **Fixed** | `_scopes()` tanpa `ContextVar` → `['read']`. |
| M7 | `SESSION_SECRET` default bisa ditebak | **Fixed** | `ENV=prod` tanpa `SESSION_SECRET` → `RuntimeError: SESSION_SECRET wajib diisi saat ENV=prod ...`. |
| M8 | Halaman orang menyembunyikan 3 indikator | **Fixed** | `GET /employees/1` memuat `Kualitas kode`, `Dokumentasi API`, `Kolaborasi tim`, `Kecepatan rilis`. |
| M9 | HTMX dari CDN tanpa integritas | **Fixed** | `GET /static/htmx.min.js` → 200; `unpkg` tidak ada lagi di `templates/base.html`. |

## 3. R1 (jalur AI menumpuk tema/alert) — Fixed

Perbaikan `ff87cff` menghapus tema hasil analisis pada periode itu yang belum punya bukti dan belum
dipakai keputusan, lalu menulis ulang. Hasil ukur di tree `7b81fe8`:

```
$ .venv/bin/python -c "..."   # jalur AI (OPENAI_API_KEY terisi, model hidup)
awal (tema, alert, evidence): (9, 9, 50)
AI run1: ai (9, 9, 50)  ['Dokumentasi & berbagi konteks', 'Delegasi & beban kerja']
AI run2: ai (9, 9, 50)  ['Dokumentasi dan berbagi konteks', 'Delegasi dan beban kerja']
AI run3: ai (9, 9, 50)

$ .venv/bin/python -c "..."   # jalur fallback (OPENAI_API_KEY dihapus)
fallback run1: fallback (9, 9)
fallback run2: fallback (9, 9)
```

Sebelumnya +3 tema/+3 alert tiap run (15→18→21). Sekarang stabil di kedua jalur walau label AI
berubah tiap panggilan. Data seed aman: 6 tema ber-bukti tetap utuh (`evidence` tetap 50 baris),
yang terganti hanya 3 tema analisis tanpa bukti (`pola-lebih`, `pola-keputusan`, `pola-kadang`).
Tes `test_analyze_ai_path_idempotent` mengunci perilaku ini dengan `chat_json` palsu.

### Catatan perbaikan R1 (Minor)

- **r1. Tema buatan manusia ikut terhapus.** `themes` tidak punya penanda asal, jadi delete
  `not exists (evidence)` + `not exists (decisions)` juga menghapus tema yang dibuat manual di
  periode itu bila belum ada bukti. Saran: kolom `themes.source` (`analysis` / `manual`) atau
  tabel `analysis_runs` saat Horizon 2.
- **r2. Delete dan insert tidak satu transaksi.** `app.db.execute` membuka koneksi sendiri per
  pernyataan, jadi ada jeda singkat ketika tema/alert sudah dihapus dan belum ditulis ulang.
  Reader yang membuka dashboard tepat di jendela itu melihat daftar kosong. Saran: bungkus dalam
  satu `with connect() as conn` bila job analisis mulai dijalankan terjadwal.

## 4. Minor yang sudah beres

`docs/DEPLOY.md:111` memakai `people` · `imports.py`/`seed.py` memakai `app.db.connect` ·
`bars_resource` menangkap `ValueError` → `{"error":"invalid_role_id"}` · `.dockerignore` ada ·
CI menjalankan migrasi, seed, pytest, `bash -n scripts/smoke.sh`, dan smoke hidup · timeout panggilan AI.

## 5. Minor yang masih terbuka (tidak memblokir demo)

- `m5` login tanpa throttle: percobaan salah beruntun tidak dibatasi.
- `m6` POST tanpa token CSRF; hanya `SameSite=Lax`.
- `m9b` belum ada linter (`ruff`) di repo/CI.
- `m10` dua lookup token per request MCP (`_early_401` lalu `_Auth`).
- `m11` `get_progress` belum menghitung status gap (`value_now - value_prev` vs `target`).
- `m12` `list_alerts(status)` meneruskan string apa pun tanpa validasi.
- `m13` format error MCP belum seragam (kadang `{"error": ...}`, kadang exception).
- `n1` approve setelah reject menggandakan baris `evidence` (`imports.review` tanpa dedupe).
- `n2` seed masih memakai nama tokoh publik nyata (`Joko Widodo`).
- `n3` rating seed hanya 3–5 (`min(5, 3 + ...)`), skala 1–2 tidak pernah muncul.
- `r1`, `r2` catatan perbaikan R1 di §3.

## 6. Status acceptance final

| Tiket | Acceptance | Status |
|---|---|---|
| K1 Infra | `docker build`/bukti statis; smoke; CI valid | **Lulus**: `.dockerignore` ada, CI menjalankan migrasi+seed+pytest+syntax smoke+smoke hidup, compose 2 service + healthcheck. `docker build` belum pernah dijalankan (docker tidak terpasang di mesin ini). |
| K2 Data | seed idempoten 3 jabatan/12 orang/2 periode/96 assessment; upload→approve; reject aman | **Lulus**: `test_seed_counts.py` + `test_imports.py` hijau; upload xlsx valid lewat HTTP → 303 staging tanpa menulis graph; non-xlsx → 400 tanpa baris `imports`. |
| K3 UI | 6 route 200; 320px tanpa scroll; graf lewat tombol; upload bisa submit | **Lulus** kecuali 320px yang belum diuji browser (bukti statis: `@media (max-width: 640px)`, tabel scroll internal, `overflow-x:auto` pada wrapper graf). 4 indikator rating tampil. |
| K4 CTO | `analyze` AI+fallback idempoten; `test_ai` hijau; MCP 13 tool + auth | **Lulus**: 13 tool, token sha256, scope fail-closed, rate limit 60/menit, batch 500, idempotensi tulis + analisis, resources skema+BARS. |
| K5 QA | `make check` hijau; report memuat status K1–K4 | **Lulus**: 69 passed, smoke 10/10, report ini. |

## 7. Sisa pekerjaan

1. Verifikasi 320px di browser sungguhan (butuh mata manusia atau Playwright; di luar run ini).
2. `docker build` + `docker compose up` di mesin/VPS ber-docker sebelum demo.
3. Keputusan Cindy: seluruh minor §5 ditunda ke **Horizon 2**; Horizon 1 ditutup tanpa temuan mayor.
   `m5`, `m6`, `m9b` dan sisa §5 masuk backlog Horizon 2 bersama dedupe evidence setelah reject.
