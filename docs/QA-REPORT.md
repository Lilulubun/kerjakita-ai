# QA Report FINAL PASCA-PERBAIKAN — Horizon 1 (K5)

Review dua sumbu atas `build/horizon-1` (`98b03f1`) setelah perbaikan Major M1–M9 merge.
Worktree `kk-qa` (branch `build/qa`) sudah fast-forward ke `98b03f1`, jadi tes, template, dan
aplikasi di sini identik dengan integration branch. Tidak ada kode aplikasi yang diubah QA.
DB: `postgresql://bubunnn@127.0.0.1:5433/kerjakita` (Postgres 18 lokal).

## 1. Bukti perintah

```
$ cd /home/bubunnn/projects/kk-qa
$ DATABASE_URL=postgresql://bubunnn@127.0.0.1:5433/kerjakita .venv/bin/python -m pytest -q
67 passed in 4.81s

$ DATABASE_URL=... .venv/bin/python -m uvicorn app.main:app --port 8000 &
$ bash scripts/smoke.sh
ok healthz 200 · ok login-form 200 · ok login-post 303 · ok / 200 · ok /employees 200
ok /employees/1 200 · ok /themes/1 200 · ok /evidence 200 · ok /imports 200 · ok /assistant 200
smoke ok            # exit 0
```

Suite 67 tes = 6 file QA (`test_smoke`, `test_pages`, `test_security`, `test_mcp`, `test_seed_counts`,
`test_regressions`) + 3 file Backend/CTO (`test_imports`, `test_analytics`, `test_ai`) + tes K1.
Tidak ada `xfail`, `skip` hanya untuk hal yang memang butuh browser/docker.

## 2. Status temuan Major

| # | Temuan | Status | Bukti |
|---|---|---|---|
| M1 | `analyze()` menambah alert tiap run | **Fixed (fallback)**; residual R1 untuk jalur AI | `insert ... select ... where not exists (theme_id, cycle_id, kind='new')`; `analyze()` ×2 tanpa AI → jumlah alert tetap; `tests/test_regressions.py::test_analyze_keeps_alerts_stable` hijau (dulu xfail). |
| M2 | Asisten hanya cocok kata tunggal | **Fixed** | `answer("bagaimana dokumentasi Budi Santoso?")` → 6 kutipan, `people=['Budi Santoso']`; `test_assistant_answers_natural_question` hijau (dulu xfail). |
| M3 | `POST /mcp/v1` balas 307 | **Fixed (dokumen disamakan)** | `docs/MCP-COPY-PROMPT.md:1` → `POST /mcp/v1/`; `POST /mcp/v1/` tanpa token → **401**; tes `test_mcp.py` memakai path ber-slash. Catatan: `/mcp/v1` tanpa slash tetap 307, jadi dokumen harus tetap eksplisit. |
| M4 | `propose_decision` tanpa dedupe | **Fixed** | panggilan ganda `idempotency_key=qa-dedupe` → `approval_id` sama, `idempotent: True`. |
| M5 | Validasi staging MCP lebih longgar dari jalur Excel | **Fixed** | `submit_360_results({"rows":[{"nama":"X"}]})` → `{"error":"invalid_row","index":0,"required":["nama","periode","peran_penilai","ratings"]}`. |
| M6 | Scope MCP fail-open | **Fixed** | `_scopes()` tanpa `ContextVar` → `['read']`; jalur tulis tanpa token/scope ditolak 401/PermissionError. |
| M7 | `SESSION_SECRET` default bisa ditebak | **Fixed** | `ENV=prod` tanpa `SESSION_SECRET` → `RuntimeError: SESSION_SECRET wajib diisi saat ENV=prod ...`; `app/main.py:16` memakai `config.SESSION_SECRET()`. |
| M8 | Halaman orang menyembunyikan 3 indikator | **Fixed** | `GET /employees/1` memuat `['Kualitas kode','Dokumentasi API','Kolaborasi tim','Kecepatan rilis']`. |
| M9 | HTMX dari CDN tanpa integritas | **Fixed** | `templates/base.html` tanpa `unpkg`; `GET /static/htmx.min.js` → 200 (file lokal). |

## 3. Temuan residual setelah perbaikan

### R1 (Major, sisa M1) — jalur AI tetap menambah tema dan alert tiap run

Perbaikan M1 memakai `where not exists (theme_id, cycle_id, kind)`, tetapi jalur AI memberi label tema
bebas dari model, dan label itu sedikit berbeda tiap panggilan, sehingga `theme_id` baru dan alert ikut baru:

```
$ python -c "from app.services.analyze import analyze; from app.db import one
b=one('select count(*) n from alerts')['n']; r1=analyze(); m=one('select count(*) n from alerts')['n']
print(b,'->',m, r1['source'], [t['label'] for t in r1['themes']])
r2=analyze(); print(m,'->',one('select count(*) n from alerts')['n'], [t['label'] for t in r2['themes']])"
15 -> 18 ai ['Dokumentasi & berbagi konteks', 'Delegasi & beban kerja', 'Kepemimpinan & komunikasi']
18 -> 21    ['Dokumentasi dan berbagi konteks', 'Delegasi dan batas beban kerja', 'Komunikasi, kepercayaan, dan kepemimpinan']
```

Dampak: di deploy (key terisi) dashboard HR menumpuk 3 tema + 3 alert per job analisis. Kunci tes
regresi karena itu dipaku ke jalur fallback (`monkeypatch.delenv("OPENAI_API_KEY")`) agar tidak flaky.
Usulan perbaikan: kunci identitas tema per periode dengan kunci ternormalisasi (mis. slug kata kunci
urutan tetap: `cycle_id + kind + index`), atau cocokkan label AI ke tema yang sudah ada sebelum insert.

### Minor yang sudah beres

`m1` `docs/DEPLOY.md:111` sudah memakai `people` · `m4` `imports.py`/`seed.py` memakai `app.db.connect` ·
`m7` `bars_resource` menangkap `ValueError` → `{"error":"invalid_role_id"}` · `m8` `.dockerignore` ada,
CI menjalankan `bash -n scripts/smoke.sh` + smoke hidup. Tambahan dari K4: timeout panggilan AI.

### Minor yang masih terbuka (tidak memblokir demo)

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

## 4. Status acceptance final

| Tiket | Acceptance | Status |
|---|---|---|
| K1 Infra | `docker build`/bukti statis; smoke; CI valid | **Lulus**: `.dockerignore` ada, CI menjalankan migrasi+seed+pytest+syntax smoke+smoke hidup, compose 2 service + healthcheck. `docker build` tetap belum dijalankan (docker tidak terpasang di mesin ini). |
| K2 Data | seed idempoten 3 jabatan/12 orang/2 periode/96 assessment; upload→approve; reject aman | **Lulus**: `tests/test_seed_counts.py` + `test_imports.py` hijau; upload xlsx valid lewat HTTP → 303 staging tanpa menulis graph; non-xlsx → 400 tanpa baris `imports`. |
| K3 UI | 6 route 200; 320px tanpa scroll; graf lewat tombol; upload bisa submit | **Lulus** kecuali 320px yang belum terverifikasi browser (bukti statis: `@media (max-width: 640px)`, tabel scroll internal, `overflow-x:auto` di wrapper graf). 4 indikator rating tampil. |
| K4 CTO | `analyze` AI+fallback; `test_ai` hijau; MCP 13 tool + auth | **Lulus dengan residual R1**: 13 tool, token sha256, scope fail-closed, rate limit 60/menit, batch 500, idempotensi tulis, resources skema+BARS. |
| K5 QA | `make check` hijau; report memuat status K1–K4 | **Lulus**: 67 passed, smoke 10/10, report ini. |

## 5. Keputusan yang perlu Cindy

1. **R1**: kunci tema per periode supaya job analisis dengan key AI tidak menumpuk tema/alert (usulan di §3). Selama ini dibiarkan, dashboard akan terus bertambah tiap analisis.
2. **Dokumen MCP**: pertahankan `POST /mcp/v1/` ber-slash di `docs/MCP-COPY-PROMPT.md` (atau tambahkan dukungan path tanpa slash) supaya agent customer tidak kena 307.
3. **Minor**: pilih mana yang masuk Horizon 1 (usul: `m5` login throttle dan `n1` dedupe evidence, keduanya murah) dan sisanya dicatat untuk Horizon 2.
