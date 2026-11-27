# QA Report FINAL — Horizon 1 (K5)

Review dua sumbu **baca-saja** atas `build/horizon-1` di `/home/bubunnn/projects/kerjakita-ai`
(HEAD `4f43890`), ditulis dari worktree `kk-qa` (branch `build/qa`). Tidak ada kode aplikasi yang diubah.
DB: `postgresql://bubunnn@127.0.0.1:5433/kerjakita` (Postgres 18 lokal, trust).

## 1. Bukti perintah

Di `/home/bubunnn/projects/kerjakita-ai` dengan `DATABASE_URL=postgresql://bubunnn@127.0.0.1:5433/kerjakita`:

```
$ .venv/bin/python -m pytest -q
64 passed in 5.39s

$ .venv/bin/python -m uvicorn app.main:app --port 8000 &   # server lokal
$ bash scripts/smoke.sh
ok   healthz          200
ok   login-form       200
ok   login-post       303
ok   /                200
ok   /employees       200
ok   /employees/1     200
ok   /themes/1        200
ok   /evidence        200
ok   /imports         200
ok   /assistant       200
smoke ok                      # exit 0

$ bash -n scripts/smoke.sh                 # exit 0
$ python -c "yaml.safe_load(open('docker-compose.yml'))"   # 2 service + 1 volume, healthcheck app+db ada
$ python -c "yaml.safe_load(open('.github/workflows/ci.yml'))"  # job: test
$ which docker  ->  tidak ada (docker build tidak bisa dijalankan di mesin ini)
```

Suite dengan tes QA terbaru (mirror `/tmp/qa-verify`: symlink `app/templates/static/migrations` dari
`build/horizon-1` + `tests/` dari `build/qa`) menjalankan kontrak yang sama:

```
$ cd /tmp/qa-verify && .venv/bin/python -m pytest -q
2 failed, 48 passed, 2 xfailed in 19.02s
```

Angka berbeda dari 64 karena `build/qa` belum memuat `tests/test_ai.py`, `test_imports.py`,
`test_analytics.py` milik Backend/CTO (baru ada di `build/horizon-1`). 2 failed = temuan M3, 2 xfailed = M1 dan M2.

## 2. Status acceptance

| Tiket | Acceptance | Status |
|---|---|---|
| K1 Infra | `docker build` sukses / bukti statis; `bash -n` smoke; CI valid | **Lulus dengan bukti statis**: compose 2 service + healthcheck app+db, smoke 10/10 exit 0, CI YAML valid. `docker build` tidak dijalankan (docker tidak terpasang), `.dockerignore` tidak ada (m8). |
| K2 Data | seed 2x tidak duplikat; upload→approve menambah graph; reject tidak menyentuh graph | **Lulus**: people 12, assessments 96, roles 3, cycles 2, idempoten; approve pindah baris ke graph, reject tidak menyentuh graph; file non-xlsx → 400 tanpa baris `imports` (HTTP seam diuji). Catatan: M5, n4. |
| K3 UI | 6 route utama 200; 320px tanpa horizontal scroll; graf lewat tombol; form upload bisa submit | **Lulus sebagian**: 6 route 200 + 404 benar, tombol "Lihat sebagai graf" + HTMX jalan, upload xlsx valid → 303 staging. Belum terverifikasi: 320px (butuh browser; statis hanya `@media (max-width: 640px)` + tabel scroll internal) dan M8 (kolom rating hanya menampilkan 1 indikator). |
| K4 CTO | `analyze` jalan (AI/fallback); `pytest tests/test_ai.py`; MCP list 13 tool | **Lulus dengan temuan**: 13 tool, token sha256, scope, rate limit 60/menit, resources skema+BARS, tanpa prompt `review_brief`. Temuan M1, M2, M3, M4, M5, M6. |
| K5 QA | `make check` hijau di integration branch; report memuat status K1–K4 | `make check` = 64 passed; report ini adalah status K1–K4. Setelah tes M3 digabung, gate jadi merah sampai M3 diperbaiki (lihat §5). |

## 3. Sumbu Standards

### Major

**M6. Scope MCP gagal-terbuka (fail-open).** `app/mcp_server.py:65`
```python
def _scopes() -> list[str]:
    ctx = _current.get()
    return ctx["scopes"] if ctx else ["read", "ingest", "propose"]  # no ctx = in-process call
```
Tanpa `ContextVar`, semua scope dianggap dimiliki. Setiap pemanggilan in-process (skrip, tes, refactor yang memindahkan middleware) otomatis punya hak tulis. Perbaikan: default `["read"]`, atau naikkan `RuntimeError` bila tidak ada konteks token.

**M7. `SESSION_SECRET` punya default yang bisa ditebak.** `app/main.py:16` memakai `os.environ.get("SESSION_SECRET", "dev-only-secret")`, sementara `app/config.py:12` menyediakan `SESSION_SECRET()` yang tidak dipakai. Deploy tanpa env = cookie sesi HR bisa dipalsukan. Perbaikan: pakai `config.SESSION_SECRET()` dan gagalkan start bila kosong di luar mode dev.

**M9. HTMX dari CDN tanpa integritas.** `templates/base.html:10` memuat `https://unpkg.com/htmx.org@2.0.4` tanpa atribut `integrity`. Rantai pasok pihak ketiga di setiap halaman HR, dan UI tanpa HTMX bila unpkg tidak terjangkau. Perbaikan: simpan `static/htmx.min.js` (tanpa build step, tetap satu file) atau minimal `integrity` + `crossorigin`.

### Minor

- **m4. Koneksi DB ganda.** `app/services/imports.py:13` dan `app/services/seed.py:11` membaca `DATABASE_URL` saat import lalu `psycopg.connect` sendiri, tidak memakai `app/db.py`. Env yang diubah setelah import diabaikan; pola koneksi terduplikasi 3 tempat.
- **m5. Login tanpa throttle.** 5 percobaan salah beruntun → 5×`401`, tanpa jeda/limit.
- **m6. POST tanpa token CSRF.** Semua POST (`/imports`, `/imports/{id}/approve|reject`, `/logout`, `/assistant/ask`) hanya mengandalkan `SameSite=Lax`.
- **m7. `bars_resource` tidak menjaga input.** `int(role_id)` tanpa `try` → 500 pada path `kerjakita://bars/abc`.
- **m8. CI tidak menjalankan smoke / lint**, dan tidak ada `.dockerignore` sehingga konteks build memuat `.venv`, `.git`, `docs` (`.dockerignore` satu file 10 baris menyelesaikannya).
- **m9b. Tidak ada linter** (`ruff`/`flake8`) di repo maupun CI; baseline gaya hanya implisit.
- **m10. Dua lookup token per request.** `_early_401` lalu `_Auth` sama-sama `_token_row` → 2 query DB per panggilan MCP. `_hits` tumbuh per token tanpa pembersihan; `except (asyncio.CancelledError, Exception)` mubazir (`CancelledError` turunan `Exception` di 3.12+).

### Nit

- Baris >120 karakter di `app/mcp_server.py` (`SCHEMA_DOC`) dan `app/services/analyze.py` (`SCHEMA`).
- `analyze._fallback`: `for w, n in words.most_common(3)` — `n` tidak dipakai; `_rows` menduplikasi string query yang sama dua kali.
- `app/config.py` menyediakan `HR_EMAIL`/`HR_PASSWORD` dan `app/ai.py` menyediakan `AIMissingKey`, tetapi `app/views/auth.py` masih membaca `os.environ` langsung dan tak ada yang menangkap `AIMissingKey`.
- `seed.py:285` `_person_id()` tidak dipakai.

## 4. Sumbu Spec

### Major

**M1. `analyze()` tidak idempoten untuk alerts.** Deliverable K4 minta "tulis `themes`/`alerts` idempoten per periode". `app/services/analyze.py:49` memakai `insert into alerts ... on conflict do nothing`, tetapi tabel `alerts` tidak punya unique index selain PK, jadi klausa itu tidak pernah menangkap apa pun.
```
$ python -c "from app.services.analyze import analyze; from app.db import one;
             print(one('select count(*) n from alerts')['n']); analyze(); print(one('select count(*) n from alerts')['n']); analyze(); print(one('select count(*) n from alerts')['n'])"
24
27
30
$ psql -c "select indexdef from pg_indexes where tablename='alerts'"
alerts_pkey; alerts_status_idx
```
Seed menulis 6 alert; setiap `analyze()` menambah 3. Dashboard HR akan menumpuk alert duplikat tiap job analisis. `tests/test_ai.py::test_analyze_idempotent` hanya memeriksa `themes` (m9c), jadi lolos. Perbaikan: unique index `(theme_id, cycle_id, kind)` di migrasi baru (bukan `001_schema.sql` tanpa izin) atau `where not exists` seperti pola `seed.py`.

**M2. Asisten tidak menjawab pertanyaan wajar.** `app/services/assistant.py:13` memakai seluruh kalimat sebagai satu pola `LIKE`, jadi hanya kata tunggal yang cocok.
```
$ python -c "from app.services.assistant import answer
for q in ['komunikasi','bagaimana dokumentasi Budi?','dokumentasi','Budi Santoso']:
    print(repr(q), len(answer(q)['citations']))"
'komunikasi' 6
'bagaimana dokumentasi Budi?' 0
'dokumentasi' 6
'Budi Santoso' 0
```
Kontrak K4: "cari konteks graph, jawab dengan kutipan wajib, tolak pertanyaan di luar data" — sekarang menolak 2 dari 4 pertanyaan yang datanya ada. Perbaikan: pecah kalimat jadi token (`re.findall(r"\w+")`, buang stopword), kumpulkan bukti unik, cari juga nama orang; penolakan hanya bila tak ada token yang kena.

**M3. Endpoint MCP terdokumentasi membalas 307.** `docs/MCP-COPY-PROMPT.md:8` menulis `POST /mcp/v1`; mount `app.mount("/mcp/v1", ...)` hanya menerima `/mcp/v1/`.
```
$ POST /mcp/v1   -> 307  Location: /mcp/v1/
$ POST /mcp/v1/  -> 401  (tanpa token)
```
Klien MCP umumnya tidak mengikuti redirect pada POST, jadi agent customer gagal konek walau panduan kita bilang `/mcp/v1`. Commit `87ca325` mengubah tes ke `prefix.rstrip("/") + "/"` sehingga tes hijau tetapi kontraknya tetap rusak. Perbaikan (pilih satu): mount menerima path tanpa slash, atau ubah dokumen + `docs/MCP-COPY-PROMPT.md` + tes menjadi `/mcp/v1/` secara eksplisit. Tes `tests/test_mcp.py::test_invalid_bearer_token_rejected` dan `test_missing_token_rejected` di `build/qa` sekarang menguji path terdokumentasi dan merah sampai diperbaiki.

**M4. `propose_decision` tanpa dedupe idempotensi.** `app/mcp_server.py:287` mewajibkan `idempotency_key` tetapi lansung insert `imports` tanpa memeriksa kunci yang sudah ada, berbeda dari `submit_360_results`/`submit_evidence`. Retry jaringan = proposal ganda di antrean HR, padahal keputusan tiket 08: "kunci idempotensi wajib di tool tulis".

**M5. Validasi staging MCP lebih longgar dari jalur Excel.** `submit_360_results` dan `submit_evidence` menerima `rows`/`items` apa pun (tanpa cek `nama`, `periode`, `peran_penilai`, rating) lalu menyimpannya di `import_rows.payload`. Jalur Excel menolak baris tanpa kolom inti (`imports._parse`). Keputusan tiket 08: "aturan staging/validasi dijaga konsisten di dua jalur". Akibatnya baris rusak dari agent baru ketahuan saat HR menekan Approve, dan `review()` menggagalkan seluruh import.

**M8. Halaman orang menyembunyikan 3 dari 4 indikator.** `templates/person.html:18`
```jinja
<td>{{ (a.ratings.values()|list|first)|rating if a.ratings else "-" }}</td>
```
Seed menyimpan 4 rating per peran (`Kualitas kode`, `Dokumentasi API`, `Kolaborasi tim`, `Kecepatan rilis`), tetapi hanya nilai pertama tampil. Layar "output 1–4" (K3) jadi tidak menyampaikan data yang dinilai. Perbaikan: satu kolom per indikator atau daftar `indicator: nilai`.

### Minor

- **m1. `docs/DEPLOY.md:108`** memverifikasi restore dengan `select count(*) from employees` — tabel `employees` tidak ada di skema (namanya `people`). Panduan restore akan gagal di langkah verifikasi.
- **m11. `get_progress` tanpa status gap.** Deskripsi tool: "nilai kini vs lalu, status gap"; implementasi hanya mengembalikan daftar plan tanpa hitung gap (`value_now - value_prev` vs `indicators.target`).
- **m12. `list_alerts(status)`** meneruskan string apa pun ke query; status tak dikenal = daftar kosong, bukan error format standar.
- **m13. Format error MCP belum seragam.** Sebagian tool mengembalikan `{"error": ...}` sebagai hasil normal, sebagian melempar `PermissionError`. Keputusan tiket 08 meminta "format error standar".
- **m9c. Celah tes `test_analyze_idempotent`** hanya memeriksa themes, tidak alerts → M1 lolos. `tests/test_ai.py:5` juga memasang `DATABASE_URL` saat import modul, bukan fixture.
- **n1. Approve setelah Reject menggandakan evidence.** `imports.review()` menolak/approve; setelah status `rejected`, approve berikutnya masuk jalur approve lagi dan menyisipkan `evidence` tanpa dedupe (`on conflict` hanya di `assessments`). Untuk prototipe aman, tapi tercatat.
- **n2. Seed memakai nama tokoh publik nyata** (`Joko Widodo`) di data contoh; ganti nama fiktif agar tidak ada salah kait dengan orang nyata.
- **n3. Rating seed hanya 3–5** (`min(5, 3 + ...)`), sehingga skala 1–5 tidak pernah terpakai penuh dan status `no_evidence` sulit dibedakan dari rating rendah.

## 5. Keputusan yang perlu Cindy

1. **M3**: perbaiki mount agar `POST /mcp/v1` (sesuai dokumen) diterima, atau ubah dokumen + tes ke `/mcp/v1/`. Pilih satu; tes di `build/qa` saat ini mengunci versi terdokumentasi.
2. **M1**: izin menambah migrasi baru `002_alerts_unique.sql` (unique `(theme_id, cycle_id, kind)`) — `001_schema.sql` tidak disentuh.
3. **M7**: wajibkan `SESSION_SECRET` di produksi (start gagal bila kosong) atau biarkan default dev dengan catatan deploy.
4. **Prioritas rilis**: M1, M2, M3 memblokir demo agent customer; M4–M8 bisa masuk perbaikan cepat sesudahnya.

## 6. Sisa pekerjaan QA

- Tes regresi pengunci sudah ada (xfail strict): `tests/test_regressions.py` — alerts idempoten (M1), pertanyaan wajar asisten (M2). Setelah diperbaiki, tes jadi XPASS dan penanda xfail harus dilepas.
- Belum bisa diverifikasi tanpa browser: 320px tanpa horizontal scroll, toggle graf di perangkat nyata.
- `docker build` belum pernah dijalankan (docker tidak ada di mesin ini).
