# Riset Tech Stack — Prototipe KerjaKitaAI

**Tanggal:** 27 November 2026
**Pembaruan 2026-11-28:** model diputuskan `push` lewat router Bubunnn (OpenAI-compatible, SDK `openai`). Bagian harga Claude di bawah dipertahankan sebagai catatan riset historis, bukan konfigurasi aktif.
**Tujuan:** memilih stack untuk prototipe yang di-deploy di VPS Tencent via Dokploy, kode di GitHub, dan bisa ditunjukkan tanggal 1 Desember 2026.
**Prinsip riset:** tidak ada asumsi lama yang dianggap sudah diputuskan — termasuk diagram Neo4j/Postgres dari 24 November, yang di sini dinilai sebagai satu opsi di antara yang lain.

---

## Ringkasan eksekutif

| Lapisan | Pilihan |
|---|---|
| Bahasa & backend | **Python 3.12 + FastAPI** (satu proses, satu repo) |
| Frontend | **Jinja2 + HTMX + Tailwind** (server-rendered, tanpa build step) |
| Database + graph | **PostgreSQL 16-alpine** — graph dimodelkan sebagai tabel (adjacency list + JSONB), bukan graph DB |
| MCP server | **FastMCP (SDK resmi Python `mcp`)**, di-mount di aplikasi FastAPI yang sama pada `/mcp/v1` (Streamable HTTP) |
| AI | **Bubunnn router, model `push`** (OpenAI-compatible, SDK `openai`); `hermes-vps` di router yang sama sebagai cadangan |
| Import CSV/Excel | **openpyxl** (bukan pandas) + parser CSV stdlib; staging → persetujuan HR → masuk graph |
| Auth | Web: sesi email + password (satu akun HR untuk prototipe). MCP: Bearer token per customer, disimpan ter-hash |
| Deploy | **Satu aplikasi Dokploy Compose**: 2 service (`app` + `db`), Traefik sudah ada di VPS |
| Connector layer | **Ditunda keputusannya** — prototipe mulai dari upload manual + data contoh; Composio vs OpenConnector diputuskan setelah itu (lihat §6) |
| Hosting | **Tetap di VPS Tencent** — jangan beli Hostinger KVM 4 untuk prototipe (lihat §0) |

Satu kalimat: **satu monolit Python + Postgres, ringan (±350 MB RAM), tanpa build step, dengan MCP menumpang di proses yang sama** — karena VPS-nya hampir penuh, timnya satu orang, dan tenggatnya 4 hari.

---

## 0. Fakta lapangan: VPS Tencent hampir penuh

Diukur langsung 27 November 2026 (`free -m` via SSH):

| | |
|---|---|
| Total RAM | 3.659 MB |
| Terpakai | 2.376 MB |
| **Tersedia (available)** | **1.283 MB** |
| Swap terpakai | 1.245 MB dari 6.083 MB (sudah swapping — kotak ini sudah di bawah tekanan memori) |

Hermes saja sudah dibatasi 2,5 GB RAM / 2 CPU, dan Hindsight, 9Router, serta Traefik juga berjalan di kotak yang sama. **Anggaran realistis untuk KerjaKitaAI: ±400–600 MB.** Segala sesuatu yang butuh gigabyte tidak muat di sini — ini fakta yang menentukan hampir semua pilihan di bawah.

**Hostinger KVM 4: jangan dibeli untuk prototipe.** KVM 4 adalah 4 vCPU / 16 GB RAM / 200 GB NVMe (±$12,99/bln promo, perpanjang ±$28,99/bln) — di sana semua opsi muat, termasuk Neo4j. Tapi prototipe tidak membutuhkannya: stack yang direkomendasikan muat di VPS Tencent. Menunda pembelian juga membantu RAB: tanpa Rp641.700 Hostinger, Termin 1 turun dari Rp4.219.010 menjadi Rp3.577.310 — selisih terhadap dana Rp3.500.000 tinggal **Rp77.310**, dari sebelumnya Rp719.010. KVM 4 tetap menjadi jalur pertumbuhan (lihat §4): kalau nanti graph benar-benar butuh Neo4j atau beban multi-tenant naik, pindah ke sana.

---

## 1. Stack yang direkomendasikan

### 1.1 Peta layanan di Dokploy

Satu aplikasi Dokploy bertipe **Compose**, dari repo GitHub. Dua service, satu network internal:

```
Traefik (sudah ada di VPS, Dokploy)
   └── kerjakita.<domain>  (HTTPS, via tab Domains Dokploy)
        ├── app  : FastAPI + uvicorn, 1 worker, limit memori ±512 MB
        │         ├── /            → halaman web (Jinja2 + HTMX)
        │         ├── /api/*       → endpoint internal (dipakai halaman)
        │         └── /mcp/v1      → server MCP (FastMCP, Streamable HTTP)
        └── db   : postgres:16-alpine, volume persisten, limit ±512 MB
                   shared_buffers=128MB, max_connections=20
```

Secrets (kunci API Bubunnn, password DB, dsb.) lewat **tab Environment Dokploy** — tidak pernah di-commit ke repo.

### 1.2 Anggaran RAM (estimasi, bukan janji)

| Komponen | Perkiraan |
|---|---|
| `app` — FastAPI + uvicorn, 1 worker | ±100–150 MB |
| `db` — Postgres 16-alpine, shared_buffers 128 MB | ±120–200 MB |
| **Total KerjaKitaAI** | **±250–350 MB** |
| Tersedia di VPS (terukur) | 1.283 MB |
| Sisa untuk Hermes dkk. + headroom | ±900 MB — cukup |

Perbandingan (mengapa yang lain tidak muat): Neo4j minimum resmi 2 GB (default Docker ±1,5 GB); `next build` memuncak 1,5–3 GB; pandas + numpy ±200 MB hanya untuk library-nya. Angka-angka itu ada di §3.

### 1.3 Model data: graph di dalam Postgres

Graph-nya kecil: 3 jabatan contoh, data contoh belasan orang, ratusan bukti. Query-nya juga sederhana: orang → target/indikator/bukti/rater/keputusan (pencarian tetangga), dan jejak audit (klaim → kutipan → sumber, urut kronologis). Tidak ada algoritma graph (tidak ada PageRank, tidak ada deteksi komunitas — "tema" dihasilkan Claude, bukan dihitung dari graph). Jadi graph tidak butuh database graph; ia butuh tabel yang benar.

Tabel-tabel inti (satu skema, satu database):

- `customers`, `people`, `roles`, `targets`, `indicators`
- `evidence` (tabel hub: `person_id`, `rater_role`, `source`, `verbatim_quote`, `period`, `indicator_id`)
- `ratings` (angka 360, deterministik — bukan hasil AI)
- `development_plans` + `plan_items` (status: belum tertutup / sebagian / tertutup)
- `themes`, `alerts`, `decisions` (decision log), `recipes` (resep agent terpandu)
- `imports` (staging: file yang di-upload menunggu persetujuan HR)
- `mcp_tokens` (token Bearer per customer, disimpan sebagai hash SHA-256 + scope + masa berlaku)
- `audit_log` (setiap panggilan MCP + setiap persetujuan staging tercatat)

Relasi ditulis sebagai foreign key eksplisit per relasi (bukan satu tabel `edges` generik) — lebih mudah dibaca dan Postgres yang menjaga integritasnya. JSONB dipakai untuk muatan fleksibel (misalnya kolom KPI perusahaan yang berbeda-beda). Traversal multi-hop yang jarang dibutuhkan dilayani `WITH RECURSIVE` (CTE rekursif) bawaan Postgres. Tampilan "Lihat sebagai graf" di-render dari data adjacency yang sama — server-side SVG sudah cukup untuk graph sekecil ini.

### 1.4 MCP server: menumpang di aplikasi yang sama

Server MCP **bukan service terpisah**. Ia adalah objek FastMCP dari SDK resmi Python (`mcp`, kelas `FastMCP`) yang di-mount sebagai sub-aplikasi ASGI di FastAPI pada `/mcp/v1`, transport **Streamable HTTP** (standar produksi MCP saat ini; SSE sudah deprecated). Pola ini terdokumentasi dan dipakai luas: `streamable_http_app()` mengembalikan aplikasi Starlette yang tinggal di-mount.

Konsekuensinya besar: 13 tool MCP itu **thin wrapper di atas fungsi service yang sama** dengan yang dipakai halaman web. `get_person` memanggil fungsi yang sama dengan tampilan per orang; `submit_360_results` menulis ke tabel `imports` (staging) yang sama dengan upload Excel. Satu database, satu tabel auth, satu aturan staging, satu jejak audit — tidak ada duplikasi logika di dua tempat.

Auth MCP: middleware yang membaca header `Authorization: Bearer <token>` **per request**, mencocokkan hash-nya ke `mcp_tokens`, lalu menyimpan identitas customer di ContextVar untuk dipakai tool. Perangkap yang harus dihindari: kredensial yang hanya dibaca dari environment (satu identitas untuk semua pemanggil) — itu bug keamanan yang nyata pada pola mount ini, sudah didokumentasikan di beberapa hardening spec publik.

### 1.5 Model: Bubunnn `push` (diputuskan 2026-11-28)

Keputusan 2026-11-28 mengganti Claude Haiku 5.5 dengan model `push` dari router Bubunnn. Tabel harga Claude di bawah adalah catatan riset 27 November, bukan konfigurasi aktif.

| Model | Harga input / output per 1 juta token | Konteks | Status |
|---|---|---|---|
| **Haiku 5.5** (`claude-haiku-5-5`) | **$0,10 / $0,50** (prompt ≤100 ribu token); $0,50 / $2,50 di atas itu | 1 juta token | Current, rilis 7 Okt 2026 |
| Haiku 4.5 | $1 / $5 | 200 ribu | Jendela dukungannya ("tidak lebih cepat dari 15 Okt 2026") sudah lewat — **jangan dipakai** |
| Sonnet 5.5 | $2 / $10 | — | Cadangan kualitas |

Aturan praktis:

- **Nama model satu konstanta** (env var `AI_MODEL`, default `push`) — ganti model berarti ganti satu baris, bukan berburu string di kode.
- **Konteks 200 ribu token**, dengan overhead router sekitar 7,6 ribu token per panggilan. Jaga chunk bukti per orang tetap kecil.
- **Tanpa prompt caching berbayar** di prototipe; kirim system prompt ringkas dan definisi BARS secukupnya.
- **Tanpa Batch API**; analisis saat impor dijalankan sebagai job background di proses aplikasi.
- **Biaya:** model `push` tercatat nol di konfigurasi provider. Tetap catat pemakaian token agar bisa dihitung ulang bila harga berubah.
- **Ke mana model dipakai:** asisten percakapan (jawaban atas graph dengan kutipan wajib: kutipan + sumber + peran penilai) dan analisis impor (tema, alert digest, rekomendasi). SDK: paket Python `openai`, Chat Completions, `json_schema` untuk output terstruktur dan `tools` untuk agent.
- **Validasi output:** JSON dari model **selalu divalidasi terhadap skema Pydantic sebelum ditulis ke database**. Model tidak pernah menulis langsung ke graph — jalurnya selalu: Claude mengusulkan (teks/JSON) → kode memvalidasi → staging/persetujuan HR → baru masuk graph.

### 1.6 Import CSV/Excel

- **openpyxl** untuk `.xlsx` (ringan, membaca langsung), **modul `csv` stdlib** untuk `.csv`. **Bukan pandas** — pandas + numpy menambah ±200 MB RAM dan import lambat, tanpa manfaat untuk file sebesar ini.
- Alur: upload (batas ±10 MB) → parse → validasi kolom inti (identitas, peran penilai, ratings, feedback tertulis) → kolom KPI perusahaan **dipetakan HR saat upload** (langkah pemetaan di UI, sesuai tiket 13) → tulis ke `imports` (staging) dengan idempotency key → HR menyetujui di dashboard → baris termaterialisasi ke tabel graph. Impor yang sama dikirim dua kali tidak menggandakan data (kunci idempotensi, sesuai tiket 08).
- Template Excel disediakan tapi tidak saklek: kolom inti tetap, kolom KPI bebas per perusahaan (tiket 13). Dokumen Word/PDF di luar cakupan prototipe (tiket 13).

### 1.7 Auth web

Satu akun HR untuk prototipe: email + password, hash bcrypt, sesi server-side (cookie bertanda tangan). Tanpa OAuth/SSO di prototipe — itu pekerjaan integrasi yang tidak dibutuhkan demo. Multi-tenant (banyak perusahaan) juga ditunda: satu customer dulu, `customers` sudah ada sebagai tabel agar tidak perlu migrasi besar nanti.

### 1.8 Struktur repo

```
kerjakita-ai/
├── docker-compose.dokploy.yml   # 2 service: app + db
├── Dockerfile                   # python:3.12-slim, uvicorn
├── pyproject.toml               # fastapi, uvicorn, sqlalchemy, openai, mcp, openpyxl
├── app/
│   ├── main.py                  # FastAPI app, mount /mcp/v1
│   ├── db.py                    # engine + session SQLAlchemy
│   ├── models.py                # tabel graph
│   ├── auth.py                  # sesi web + token Bearer MCP
│   ├── llm.py                   # klien OpenAI-compatible (Bubunnn), konstanta model push
│   ├── services/                # import, analisis, tema, alert, keputusan
│   ├── mcp_server.py            # 13 tool + 2 resource FastMCP
│   ├── templates/               # Jinja2 — 7 layar
│   └── static/
├── seed/                        # data contoh: 3 jabatan, 2 periode
└── tests/
```

Satu Dockerfile, satu file compose, dua service. Tidak ada monorepo, tidak ada workspace JS.

---

## 2. Kenapa stack ini cocok untuk prototipe INI

Setiap pilihan dikaitkan ke kebutuhan konkret, bukan pujian generik:

1. **VPS hampir penuh → monolit Python + Postgres.** Satu-satunya kombinasi yang muat di ±350 MB dari 1.283 MB yang tersedia, dengan headroom untuk Hermes. Semua alternatif yang "lebih benar secara arsitektur" (Neo4j, Next.js, microservice) gagal di angka ini dulu, sebelum soal lain.
2. **Satu orang membangun → satu bahasa, satu proses, satu repo.** Python di semua tempat: web, MCP, impor Excel, pemanggilan model. Tidak ada kontrak API antara frontend dan backend yang harus dijaga, tidak ada dua bahasa, tidak ada service kedua yang harus di-deploy dan di-debug. Nawal (koordinator teknis + desain) bisa memegang seluruhnya; desainer UI/UX (Fastwork) bekerja pada template Jinja/Tailwind yang sama, bukan pada repo frontend terpisah.
3. **Tenggat 1 Desember (4 hari) → tanpa build step.** FastAPI + Jinja + HTMX: yang di-deploy adalah kode Python apa adanya (`pip install` lalu jalan). Tidak ada `npm run build`, tidak ada bundler, tidak ada CI yang harus disiapkan dulu. Dokploy bisa build di server langsung.
4. **Graph kecil, query tetangga → Postgres cukup.** Kebutuhan graph-nya adalah lookup tetangga dan daftar kronologis ("jejak bukti"), bukan algoritma graph. Database graph tidak memberi apa-apa pada skala ini kecuali tagihan RAM 2 GB.
5. **MCP 13 tool + staging + token Bearer → FastMCP di dalam FastAPI.** Tool MCP dan halaman web berbagi fungsi service dan tabel staging yang sama — aturan "impor menunggu persetujuan HR" dan "identitas penilai disembunyikan (hanya peran)" diterapkan sekali, bukan dua kali di dua service. Keputusan tiket 08 (Bearer saja, `/mcp/v1`, batch-only, limit longgar, kunci idempotensi) semuanya adalah konfigurasi di lapisan ini, bukan service baru.
6. **Asisten menjawab atas seluruh graph dengan kutipan → retrieval di Postgres + model `push`.** Bukti diambil dari database sebagai konteks, jawaban wajib mengutip (kutipan + sumber + peran). Ini aturan aplikasi, dan paling mudah diterapkan ketika asisten dan database tinggal di proses yang sama.
7. **Klien tanpa HRIS adalah jalur utama → upload Excel adalah fitur kelas satu, bukan pinggiran.** openpyxl + staging + pemetaan kolom HR adalah alur yang sama dengan impor MCP — keduanya bermuara di tabel `imports` yang sama.
8. **Model `push` lewat router Bubunnn.** Konteks 200 ribu token, output maksimum 64 ribu, dan biaya tercatat nol. Jalur cadangan `hermes-vps` ada di router yang sama.

---

## 3. Alternatif yang dipertimbangkan dan kenapa tidak

| Alternatif | Kenapa menarik | Kenapa tidak untuk prototipe ini |
|---|---|---|
| **Neo4j** (diagram 24 Nov) | Semantik graph asli, Cypher, visualisasi bawaan | Minimum resmi 2 GB RAM; default Docker ±1,5 GB; konfigurasi terjepit ±400–800 MB rapuh. Di VPS dengan 1.283 MB tersedia, Neo4j saja memakan hampir semuanya. **Jalur pertumbuhan yang benar:** pindah ke Hostinger KVM 4 (16 GB) bila query graph sudah melampaui Postgres — bukan sekarang. |
| **Next.js + TypeScript** (frontend + API) | Ekosistem besar, SDK MCP TypeScript sangat bagus, SPA modern | `next build` memuncak 1,5–3 GB — build di server akan dibunuh OOM killer (workaround: build di GitHub Actions, kirim image ke GHCR — satu langkah CI lagi untuk tim satu orang). Runtime-nya ringan (100–300 MB), jadi ini alternatif yang kredibel **bila tim lebih kuat di JS** atau menginginkan SPA nanti — tapi bukan jalan tercepat ke 1 Desember. |
| **Django** (ganti FastAPI) | Admin bawaan gratis (berguna untuk persetujuan staging) | FastAPI menang di dua hal yang lebih penting di sini: mounting FastMCP yang bersih, dan bobot lebih ringan. Admin staging bisa dibuat sebagai 1–2 halaman Jinja. |
| **Microservice terpisah** (web + MCP + worker) | Pemisahan bersih | Menggandakan deployment, auth, dan permukaan database untuk tim satu orang. Monolit dengan modul yang rapi memberi 90% manfaatnya dengan sepertiga pekerjaan. |
| **SQLite** (ganti Postgres) | Lebih ringan lagi (nol container, file saja) | Postgres lebih aman untuk tulis bersamaan (HR menyetujui staging sementara MCP menulis impor) dan jalur upgrade ke multi-tenant sudah jelas. SQLite adalah **cadangan yang sah** bila Postgres bermasalah — bukan pilihan utama. (Catatan: OpenConnector sendiri memakai SQLite, jadi pola ini bukan hal aneh.) |
| **LangChain / LlamaIndex** untuk agent | Abstraksi agent siap pakai | Logika agent di sini bersifat custom (staging, kutipan, BARS, persetujuan manusia). Framework menambah abstraksi tanpa nilai pada skala ini — panggilan langsung ke SDK OpenAI-compatible lebih sederhana dan lebih mudah di-debug. |
| **Self-host LLM (Ollama)** di VPS | Tanpa biaya API | Mustahil: 2 vCPU, tanpa GPU, RAM 3,6 GB — dan pitch produk ini adalah process intelligence, bukan model tertentu. |
| **React/Vue SPA terpisah** | Interaktivitas penuh | 7 layar ini mayoritas daftar, detail, dan form — tepat untuk server-rendered + HTMX. SPA menambah repo kedua, build kedua, dan kontrak API — tanpa kebutuhan yang menuntutnya. |

---

## 4. Risiko dan yang harus dihindari

1. **OOM killer.** Risiko terbesar bukan bug, melainkan RAM. Pasang limit memori di kedua container (`deploy.resources.limits.memory`), jaga `shared_buffers` Postgres tetap 128 MB, dan jangan menjalankan build di VPS bersamaan dengan beban Hermes. Setelah deploy pertama, periksa `free -m`: bila `available` jatuh di bawah ±500 MB, ada yang bocor.
2. **Build Node di server.** Bila ada yang mengusulkan Next.js/React, ingat: build-nya tidak boleh jalan di VPS ini. Build di GitHub Actions atau jangan pakai JS framework.
3. **Axis effort yang tidak ada.** Model `push` tidak punya axis effort; jangan kirim `reasoning_effort`. Pakai role `system`, bukan `developer`.
4. **Model menulis langsung ke graph.** Jangan pernah. Selalu: validasi Pydantic → staging → persetujuan HR. Satu baris bukti yang salah atribut merusak janji auditabilitas produk ini.
5. **Auth MCP yang salah pasang.** Perangkap yang terdokumentasi: middleware yang membaca kredensial dari environment sehingga semua pemanggil menjadi satu identitas. Token harus diperiksa **per request** dari header, lalu disimpan di ContextVar.
6. **pandas untuk Excel.** Jangan. openpyxl saja.
7. **Secret di repo.** Kunci API Bubunnn, password DB, dan token MCP hanya lewat tab Environment Dokploy. `.env` masuk `.gitignore` sejak commit pertama.
8. **Image Docker gemuk.** Pakai `python:3.12-slim`, jangan install build tools di image final (multi-stage bila perlu kompilasi). Image kecil = deploy cepat + RAM kecil.
9. **Backup.** Volume Postgres harus di-backup — minimal `pg_dump` terjadwal (cron di host atau job Dokploy) sebelum Demo Day. Kehilangan database demo sehari sebelum pitch adalah kegagalan yang tidak perlu.
10. **Jangan membangun connector dulu.** Composio/OpenConnector adalah distraksi untuk irisan 1 Desember (lihat §6). Upload manual + data contoh dulu.

---

## 5. Yang dibangun dulu — irisan tertipis

### Horizon 1 — 1 Desember 2026 (pitch): kerangka yang hidup

Tujuan: sesuatu yang bisa dibuka di browser dan diklik di depan audiens. Read-only dulu; satu jalur tulis (upload Excel + persetujuan HR) ikut Horizon 1 karena tanpa data tidak ada yang didemo.

1. Repo + compose Dokploy + halaman "hello" live di VPS (buktikan jalur deploy).
2. Tabel graph + **data contoh** (3 jabatan, 12 orang, 2 periode — periode kedua inilah yang membuat analisis progres bisa didemo).
3. **Upload Excel manual** + template + pemetaan kolom HR + staging + persetujuan HR.
4. **Dashboard varian B** (daftar aksi + alert digest + seksi daftar tema) + **daftar karyawan** + **tampilan per orang** (output 1–4 + progres 7) + **jejak bukti** (daftar + toggle graf SVG).
5. Selesai. Itu saja yang harus hidup tanggal 1 Desember.

### Horizon 2 — Demo Day (demo penuh)

6. **Asisten percakapan** (model `push`, jawaban berkutipan atas graph).
7. **Server MCP `/mcp/v1`** — tool baca dulu, lalu tool tulis (staging).
8. Alert digest, decision log, resep agent terpandu; setup jabatan & target; detail tema.

**Sengaja TIDAK ada di irisan ini:** integrasi Composio/OpenConnector, ekstraksi dokumen, Neo4j, multi-tenant, OAuth/SSO, LangChain.

---

## 6. Keputusan yang masih terbuka

- **Composio vs OpenConnector.** Untuk stack, keduanya bisa menunggu — prototipe tidak butuh keduanya di Horizon 1. Bila harus memilih: **Composio** = nol beban VPS, OAuth terkelola, tapi Rp1.577.310 di RAB (dan justru itulah yang membuat Termin 1 defisit); **OpenConnector** = satu container Node ringan (±150–250 MB, SQLite), tanpa biaya lisensi untuk self-host, tapi tim yang mengoperasikan OAuth dan audit-nya sendiri. Catatan penting: untuk pelanggan pilot yang sebenarnya (Javan, aplikasi custom), **tidak satu pun katalog prebuilt keduanya membantu** — jalurnya tetap MCP + copy prompt + upload manual. Jadi pilihan ini lebih kecil dari kelihatannya. Satu peringatan lisensi: rilis OpenConnector setelah v1.9.4 memakai lisensi Apache 2.0 termodifikasi — menawarkan OpenConnector sebagai layanan hosting ke pihak ketiga butuh lisensi komersial dari OOMOL. Self-host prototipe sendiri tidak kena itu; pin versi (v1.9.4 atau sebelumnya) dan catat.
- **Apakah graph tetap di Postgres selamanya?** Keputusan ulang saat: (a) query traversal multi-hop menjadi kebutuhan nyata (bukan sekadar tampilan), atau (b) pindah ke Hostinger KVM 4. Sampai saat itu, Postgres.
- **Nama domain & akun HR pertama.** Sebutkan sebelum deploy: subdomain (mis. `kerjakita.bubunnn.studio`) dan siapa pemegang akun HR demo.

---

## Sumber

- Pengukuran VPS: `free -m` via SSH, 27 Nov 2026 (3.659 MB total, 1.283 MB available, swap 1.245 MB terpakai).
- MCP Python SDK (PyPI `mcp`, FastMCP, Streamable HTTP sebagai transport produksi): https://pypi.org/project/mcp/1.9.4/
- FastMCP di-mount di FastAPI (`streamable_http_app()`, auth per-request via middleware + ContextVar, perangkap kredensial env): https://medium.com/@danlopatenco/plug-claude-and-chatgpt-into-your-fastapi-app-one-endpoint-one-postgres-zero-leaks-9665e75c585c
- Neo4j system requirements (minimum 2 GB; Docker default ±1,5 GB): https://www.neo4j.com/docs/operations-manual/2025.04/installation/requirements/
- Claude Haiku 5.5 (rilis 7 Okt 2026, $0,10/$0,50 ≤100 ribu token, $0,50/$2,50 di atas itu, konteks 1 juta, ID `claude-haiku-5-5`): https://explainx.ai/blog/claude-haiku-5-5-launch-pricing-benchmarks-sonnet-cache-cut-2026
- Haiku 4.5 $1/$5 dan jendela pensiunnya; Haiku 5.5 90% lebih murah: https://www.spheron.network/blog/claude-haiku-4-5-api-pricing-vs-self-hosted-llms-cost-2026/
- Next.js build memuncak 1,5–3 GB, runtime 100–300 MB, build di CI sebagai solusi: https://dev1.inetcloud.org/blog/post/deploy-next-js-on-a-vps-without-vercel/
- Dokploy Compose dari GitHub, tab Domains & Environment: https://www.bitdoze.com/dokploy-docker-compose-app/
- OpenConnector self-hosting (satu container Node + SQLite, lisensi berubah setelah v1.9.4): https://oomol.com/docs/openconnector-self-hosting/
- Composio Tool Router / MCP server (hosted, managed OAuth): https://composio.dev/toolkits/composio/framework/claude-code
- Hostinger KVM 4 (4 vCPU, 16 GB RAM, 200 GB NVMe): https://serpmentor.com/hosting/blog/hostinger-vps-review

*Harga model Claude diverifikasi silang dari beberapa sumber sekunder Oktober–November 2026; sebelum build, cek ulang di halaman harga Anthropic, karena model dan harga berganti cepat. Angka RAM komponen adalah estimasi engineering — ukur ulang setelah deploy pertama.*
