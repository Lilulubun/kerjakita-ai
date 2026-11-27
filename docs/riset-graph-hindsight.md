# Hindsight (Vectorize) — Riset Implementasi Graf

## Ringkasan

Hindsight adalah sistem memori agen open-source (repo `vectorize-io/hindsight`, **lisensi MIT — bukan Apache-2.0** seperti tertulis di misi; label Apache-2.0 hanya berlaku untuk model `hs-decide-1-flash` di tabel README). Repo diverifikasi live 27 Nov 2026: rilis v1.3.0 (24 Nov 2026), 63,8 ribu bintang, Python 68,2% / TypeScript 16,8%.

**Graf dibangun di ingest, bukan di UI.** LLM mengekstrak fakta + entitas + relasi kausal dari teks/percakapan; fakta disimpan sebagai baris `memory_units` di PostgreSQL (+ pgvector, atau Oracle AI Database 23ai; `pg0` embedded sebagai default), dan sisi graf ditulis ke `memory_links` (semantik, temporal, kausal) plus tabel junction `unit_entities` (entitas). Query graf utama adalah `LinkExpansion` — satu query CTE yang menggabungkan tiga sinyal tersebut.

**Visualisasi "Constellation" di control plane adalah canvas 2D buatan tangan, bukan library graf.** Satu elemen `<canvas>`, React, tanpa D3/vis.js/Cytoscape (tampilan Graph berbasis Cytoscape sudah dihapus; hanya tipe data + konverter yang tersisa di `graph-data.ts`). Layout-nya **deterministik berbasis hash ID, bukan force-directed**: posisi node dihitung dari hash ID pada cincin, tanpa simulasi fisika dan tanpa pengaruh sisi terhadap posisi. Teks hanya memakai `@chenglou/pretext` (pengukuran/wrapping label tanpa DOM reflow).

## Temuan

### 1. Bagaimana graf memori/entitas dibangun

#### 1.1 Ingest — ekstraksi (retain)

- Alur `retain()`: konten (percakapan/dokumen) disimpan sebagai `documents` + `chunks` (teks asli dipertahankan di sini), lalu **LLM membaca tiap chunk dan mengekstrak fakta** terstruktur — apa/kapan/di mana/siapa/mengapa, termasuk alasan dan emosi — lalu mengklasifikasikan tiap fakta sebagai `world` (fakta dunia luar) atau `experience` (perspektif agen), berdasarkan siapa pembicara, bukan tata bahasa. Ada mode ekstraksi standard/verbose/verbatim dan `retain_mission` (instruksi bahasa alami per-bank) untuk mengarahkan apa yang diekstrak dan diabaikan. Fakta mentah tidak disimpan verbatim sebagai memori. *(Sumber: docs `hindsight-docs/docs/developer/retain.md`, indeks; dan laporan riset sekunder 2026-03-24 — jalur kode orkestrator ekstraksi saat ini belum dipetakan penuh, lihat "Tidak dapat diverifikasi".)*
- Entitas diekstrak LLM per fakta (teks + tipe, default `CONCEPT`), dinormalisasi (`_normalize_entity_name`), nama kosong dibuang, nama melebihi `_MAX_ENTITY_NAME_CHARS` **dibuang, bukan dipotong** (nama terpotong bisa salah bergabung lewat fuzzy-match). Entitas yang diberikan pemanggil (`resolve: false`) bersifat otoritatif dan tidak di-resolve ulang (#3479).
- **Resolusi entitas** (`hindsight-api-slim/hindsight_api/engine/memories/pg/entity_resolver.py`, 1.445 baris, dibaca 28 Nov 2026): pencocokan fuzzy berbasis trigram `pg_trgm`; ambang kemiripan kata `_MIN_TOKEN_SIMILARITY = 0.6` (SequenceMatcher); pemeriksaan kata-per-kata agar "John Smith" vs "Jane Smith" tidak bergabung; aturan angka lebih ketat ("Room 101" vs "Room 102" adalah dua ruangan). Bukti ko-okurensi diberi bobot `1/sqrt(degree)` — entitas hub seperti "user" yang muncul di mana-mana hampir tidak memberi suara (#3751). Dedup dalam-batch bersifat O(N²) atas nama baru dan dibatasi 250 nama (~0,8 ms @100 nama, ~5 ms @250, ~81 ms @1.000). Entitas label dari konfigurasi `entity_labels` (`key:value`) tidak pernah di-fuzzy-merge.
- **Pipeline retain 3 fase** (blog 0.5.0, indeks): (1) **Pre-resolve** — resolusi entitas + pencarian ANN semantik berjalan di luar transaksi, pada koneksi read-only, agar pembacaan lambat tidak memblokir penulisan; (2) **Insert** — fakta, link temporal, semantik, dan kausal ditulis atomis dalam satu transaksi; (3) **Post-link** — link ko-okurensi entitas (hanya untuk visualisasi UI) dibangun setelah commit, sebagai langkah background best-effort. Observasi (`fact_type='observation'`) bukan dibuat saat retain, melainkan disintesis belakangan oleh konsolidasi dari fakta dunia/pengalaman.

#### 1.2 Pembuatan sisi (links) — `pg/links.py` (1.358 baris, dibaca 28 Nov 2026)

Empat jenis sisi, semuanya disimpan di `memory_links(from_unit_id, to_unit_id, link_type, entity_id, weight)`:

| Jenis | Cara dibuat | Bobot / batas |
|---|---|---|
| **Temporal** | Fakta bertipe sama yang berdekatan waktunya; tetangga dicari lewat LATERAL pada indeks B-tree `(bank_id, fact_type, event_date)` — K terdekat di tiap arah, bukan scan seluruh jendela 24 jam (komentar kode: 120× lebih cepat pada 164 ribu unit, 0,6 ms vs 74 ms); dalam-batch dihitung dari daftar terurut berdasarkan tanggal | `weight = max(0.3, 1 − Δjam/24)`, dua arah, jendela default 24 jam, **maks. 20 link per unit** (`MAX_TEMPORAL_LINKS_PER_UNIT`) |
| **Semantik** | Fase 1 (di luar transaksi): ANN HNSW per `fact_type` lewat tabel temp `_ann_seeds` + satu query LATERAL per tipe (indeks parsial `idx_mu_emb_worl_*` / `idx_mu_emb_expr_*`); dalam-batch: matriks kosinus NumPy float32 (BLAS, blok 256 baris) | similaritas kosinus `1 − (embedding <=> seed)`, `top_k` default **50**, hanya `sim ≥ threshold` (nilai threshold yang dikonfigurasi tidak terverifikasi di pembacaan ini — jangan pakai angka lama "top-5 / ≥0,7" dari survei sekunder sebagai perilaku saat ini) |
| **Kausal** | Relasi kausal dari ekstraksi LLM; saat retain hanya bentuk `caused_by` yang ditulis; tipe kanonis `causes/caused_by/enables/prevents`; tipe historis hanya dipulihkan saat impor arsip transfer | bobot dari `DEFAULT_CAUSAL_LINK_WEIGHT` di `causal_links.py` |
| **Entitas** | **Tidak disimpan sebagai baris `memory_links`** — dihitung saat query lewat self-join `unit_entities` (lihat 1.4). Ko-okurensi entitas-entitas disimpan terpisah di `entity_cooccurrences` untuk visualisasi; setelah penghapusan, `graph_maintenance` melakukan top-up link (batas 20 temporal / 50 semantik) dan prune entitas yang sudah tidak terpakai | — |

- Penulisan link massal (`_bulk_insert_links`): diurutkan berdasarkan kunci lock kanonis `(LEAST(from,to), GREATEST(from,to), link_type, entity_id)` agar semua writer konkuren mengambil lock indeks dalam urutan sama (mencegah deadlock), `INSERT FROM unnest()` dalam chunk 5.000 baris.

#### 1.3 Penyimpanan dan skema

- **Database:** PostgreSQL + pgvector (atau Oracle AI Database 23ai; backend dipilih lewat `HINDSIGHT_API_DATABASE_BACKEND`, ekstensi vektor `pgvector`/`vchord`); embedded `pg0` sebagai default. Migrasi Alembic di `hindsight-api-slim/hindsight_api/alembic/`; migrasi awal `hindsight-api-slim/hindsight_api/alembic/versions/5a366d414dce_initial_schema.py`.
- **Tabel kunci:** `banks`, `documents`, `chunks`, `memory_units`, `entities`, `unit_entities`, `memory_links`, `entity_cooccurrences`, `observation_sources`.
- `memory_units`: satu tabel untuk semua fakta, dibedakan kolom `fact_type` (`world`, `experience`, `observation`); kolom antara lain `text`, `context`, `embedding` (vector), `search_vector` (BM25), `event_date`, `occurred_start`, `occurred_end`, `mentioned_at`, `confidence_score`, `tags`, `metadata`, `document_id`, `chunk_id`.
- `memory_links(from_unit_id UUID, to_unit_id UUID, link_type TEXT, entity_id UUID nullable, weight …)` dengan FK ke `entities.id` dan `memory_units.id` (`ON DELETE CASCADE`). `entities` punya `canonical_name` dengan indeks btree `(bank_id, canonical_name)`.
- **Indeks yang relevan:** `idx_unit_entities_entity_unit (entity_id, unit_id)`; `idx_memory_links_from_type_weight` / `_to_type_weight (from/to_unit_id, link_type, weight DESC)`; indeks HNSW per-bank per-`fact_type` untuk embedding.

#### 1.4 Query node dan edge

- **Satu-satunya retriever graf adalah `LinkExpansion`** (`hindsight-api-slim/hindsight_api/engine/memories/pg/link_expansion.py`, 444 baris, diverifikasi live 27 Nov 2026; BFS/MPFP dihapus di 0.5.0). Cara kerja: pilih seed semantik terbatas (top-20 berdasarkan kosinus embedding, ambang `DEFAULT_GRAPH_SEED_MIN_SIMILARITY`, `GRAPH_SEED_LIMIT`), lalu kembangkan lewat tiga sinyal paralel dalam **satu query CTE, satu round-trip**:
  1. **Entitas** — self-join `unit_entities`; skor = `COUNT(DISTINCT entity_id)` entitas bersama; cap LATERAL per entitas `graph_per_entity_limit` default **200**.
  2. **Semantik** — link kNN yang sudah dihitung saat insert (dibaca dua arah; graf tidak simetris); skor = weight.
  3. **Kausal** — rantai eksplisit `causes/caused_by/enables/prevents`; skor = weight + 1,0 (paling dipercaya).
  Skor gabungan di Python bersifat aditif: entitas `tanh(count*0.5)` ∈ [0,1] + semantik + kausal, total ∈ [0,3].
- **Timeout fallback:** `asyncio.wait_for` dengan `config.link_expansion_timeout` (blog 0.5.0 menyebut `graph_expansion_timeout`, default 10 dtk) → buang ekspansi entitas, hanya semantik + kausal; untuk observasi, timeout menghasilkan nothing.
- **Observasi** tidak punya link entitas langsung (dibuat konsolidasi, bukan retain): traversal `source_memory_ids` → fakta dunia → entitas → fakta dunia lain → observasinya, lewat tabel junction `observation_sources` / `ops.expand_observations`.
- **Recall** (dokumen, indeks): 4 strategi paralel — semantik (vektor), BM25 kata kunci, graf (LinkExpansion), temporal — digabung reciprocal rank fusion + rerank cross-encoder.
- **Endpoint graf** (indeks, belum diverifikasi live — lihat "Tidak dapat diverifikasi"): `GET /v1/default/banks/{bank_id}/graph`, "Retrieve graph data for visualization… Limited to 1000 most recent items"; catatan commit 24 Nov 2026: batas endpoint list 1.000, **5.000 untuk dua endpoint graf** (perbaikan #6852).

### 2. Visualisasi "constellation" di control plane

File utama: `hindsight-control-plane/src/components/constellation.tsx` — 1.847 baris, 68,3 KB, commit `0cd9476` (24 Nov 2026), diverifikasi live 27–28 Nov 2026.

- **Teknologi rendering:** satu elemen HTML `<canvas>`, Canvas 2D API, komponen React buatan tangan `Constellation` (`"use client"`). **Tidak ada D3, vis.js, Cytoscape, atau SVG untuk tampilan live** (SVG hanya untuk ekspor poster). Satu-satunya dependensi eksternal adalah `@chenglou/pretext` — hanya untuk teks: `prepare`, `layout`, `prepareWithSegments`, `layoutWithLines` mengukur/membungkus label tanpa reflow DOM; label digambar dengan `ctx.fillText` / `layoutWithLines` (mode kartu).
- **Layout — BUKAN force-directed, tanpa fisika/simulasi.** Posisi deterministik dari hash ID (stabil antar kunjungan):
  - `hashStr(s)`: `h = ((h << 5) - h + charCode) | 0`; `seed = hashStr(node.id)`.
  - Sudut `angle = (i/count) * 2π + (seed % 100)/100 * 0.5`; `baseRadius = sqrt(count) * 30`; `radius = baseRadius*0.3 + (|seed|%1000)/1000 * baseRadius*0.7`; `wx = cos(angle)*radius + ((seed%200)-100)*0.5`; `wy = sin(angle)*radius + (((seed>>8)%200)-100)*0.5`.
  - **Mode cluster** (`clusterKeyFn`, mis. scope observasi): centroid pada spiral Archimedean `r = b·θ`; `blobRadius = 22 + sqrt(n)*18`, `CLUSTER_GAP = 30`, `spiralB = (2*maxBlobR + GAP)/(2π)`; node tersebar dalam disk di sekitar centroid.
  - **Mode Venn/Euler** (`nodeGroupsFn`, mis. halaman): centroid grup pada cincin `ringR = max(300, nGroups*170)`; node di rata-rata centroid grupnya + jitter disk (`ja` dari `seed%997`, `jr = 40 + sqrt((seed>>7)%1000/1000)*190`).
  - Blob cluster: convex hull monotone-chain `convexHull()`; <3 node digambar sebagai lingkaran; mode Venn = satu lingkaran per grup. **Posisi node tidak dipengaruhi oleh sisi/link** — link hanya digambar di atas posisi yang sudah ditentukan hash.
- **Animasi / redraw:** loop `requestAnimationFrame` yang selalu berjalan; pan/zoom di-lerp 0,12; drift ambient `DRIFT_AMP = 16` (`sin(time*0.6+phase)`, `cos(time*0.5+phase*1.3)`), pulse `1 + 0.13*sin(time*1.05+phase)`, twinkle alpha, shimmer link `1 + 0.18*sin(time*0.6)`, dan "bead" cahaya yang bergerak di sepanjang link node yang di-hover. Toggle motion disimpan di `localStorage` kunci `"constellation-motion"`; jam animasi membeku saat dimatikan (tombol pause ditambahkan di v0.10.0, #4289).
- **Interaksi:** wheel zoom 0,03–8 dengan titik di bawah kursor dipertahankan; drag-to-pan; hover hit-test (ambang 30 px, 80 px bila zoom > 1,5); hover meredupkan non-tetangga ke alpha 0,08, hanya menampilkan link node yang di-hover + tooltip HTML (teks/entitas/tag/`occurred`/bukti/`proof_count`, maxWidth 360, nilai di-escape); klik (drag < 3 px) → `onNodeClick(node)` — di 0.5.0 klik menavigasi ke halaman detail entitas, sejak v0.8.5 (#2536) klik memori membuka dialog detail inline; toggle fullscreen + Esc; ekspor SVG poster 1600×1000 gelap (`buildSvgString`, logo di-inline base64); `ResizeObserver` + backing store `devicePixelRatio`; auto-fit zoom `min(W,H)/(maxR*2.5)` (5,5 untuk Venn).
- **Desain visual:** warna link `LINK_TYPE_COLORS`: semantik `#0074d9`, temporal `#009296`, entitas `#f59e0b`, kausal `#8b5cf6`. Heat `heatColor(t)`: `sqrt(linkCount/maxLinkCount)`, gradasi biru `[56,130,220]` → lavender `[170,130,200]` → oranye-merah `[240,100,60]`. Radius node `2.5 + min(linkCount*0.15, 2.5)` (atau override `nodeSizeFn`), halo bila `linkCount > 3`. Link digambar sebagai kurva kuadratik (`quadraticCurveTo`, offset tengah tegak lurus 0,08); bridge antar-cluster alpha 0,2 / lebar 0,8 vs normal alpha `0.06 + min(zoom*0.04, 0.1)` / lebar 0,4. Legenda digambar di dalam canvas (jenis link, gradasi heat, ukuran node), plus baris HUD `"{n} memories · {visible} visible · …"` dan instruksi.
- **Pemakaian ulang:** komponen yang sama dipakai di tampilan Memories Data (Constellation) dan tab Relations di tampilan Entities (mode `compactLabels`, ukuran node dari bobot ko-okurensi), serta `knowledge-constellation.tsx` untuk knowledge bank; ada demo terpisah di `hindsight-docs/src/components/constellation/`.

### 3. File sumber

| Area | File |
|---|---|
| Visualisasi utama | `hindsight-control-plane/src/components/constellation.tsx` (1.847 baris) |
| Model data graf + konversi respons API | `hindsight-control-plane/src/components/graph-data.ts` (85 baris; tipe `GraphNode`/`GraphLink`/`GraphData`, `convertHindsightGraphData()`) |
| Varian knowledge-bank | `hindsight-control-plane/src/components/knowledge-constellation.tsx` |
| Pemakai (memori & entitas) | `hindsight-control-plane/src/components/data-view.tsx`, `hindsight-control-plane/src/components/entities-view.tsx` (tab Relations) |
| Test tooltip | `hindsight-control-plane/tests/components/constellation-tooltip.test.ts` |
| Demo di docs | `hindsight-docs/src/components/constellation/Constellation.tsx`, `hindsight-docs/src/components/constellation/graph-data.ts`, `hindsight-docs/src/components/constellation/mock-bank.ts`, `hindsight-docs/blog/2026-04-16-constellation-view.md` |
| Retriever graf (query) | `hindsight-api-slim/hindsight_api/engine/memories/pg/link_expansion.py` (444 baris) |
| Pembuatan link (temporal/semantik/kausal/entitas) | `hindsight-api-slim/hindsight_api/engine/memories/pg/links.py` (1.358 baris) |
| Resolusi entitas | `hindsight-api-slim/hindsight_api/engine/memories/pg/entity_resolver.py` (1.445 baris) |
| Statement retain (documents/chunks/memory_units) | `hindsight-api-slim/hindsight_api/engine/memories/pg/retain.py` (777 baris) |
| Tipe kausal & bobot default | `hindsight-api-slim/hindsight_api/engine/causal_links.py` |
| Pemeliharaan graf pasca-hapus | `hindsight-api-slim/hindsight_api/engine/graph_maintenance.py` |
| Endpoint graf (belum terverifikasi) | `hindsight-api-slim/hindsight_api/engine/memories/pg/graph.py` |
| File terkait di `pg/` | `expand.py`, `graph.py`, `writes.py`, `reads.py`, `recall.py`, `banks.py`, `consolidation.py`, `counts.py`, `curation.py`, `documents.py`, `transfer.py`, `admin.py`, `engine_curation.py` |
| Skema/migrasi | `hindsight-api-slim/hindsight_api/alembic/versions/5a366d414dce_initial_schema.py` |
| Dokumen | `hindsight-docs/blog/2026-04-07-version-0-5-0.md`, `hindsight-docs/docs/developer/retain.md` |

Catatan penting: tampilan Graph berbasis Cytoscape yang dulu ada di `graph-data.ts` **sudah dihapus**; komentar header file itu menyatakan hanya tipe framework-agnostic dan konverter respons API yang tersisa. Pencarian kode GitHub memerlukan login (tidak dilakukan — batas riset), jadi penemuan file dilakukan lewat navigasi "Go to file" di browser.

### 4. Keputusan desain, batas, dan catatan performa

- **Tidak ada layout force-directed — keputusan sadar:** posisi deterministik dari hash ID membuat layout stabil antar kunjungan dan murah dihitung (sekali per data, di `useMemo`), tetapi posisi node tidak mencerminkan topologi link; pengelompokan visual hanya terjadi bila pemanggil menyediakan `clusterKeyFn` (spiral) atau `nodeGroupsFn` (Venn). Untuk produk kecil (orang → target → indikator → bukti → penilai → keputusan), ini berarti: bila keterbacaan klaster berdasarkan relasi penting, perlu mode cluster eksplisit seperti yang dilakukan Hindsight, bukan mengandalkan layout default.
- **Graf adalah turunan dari fakta, bukan graf entitas murni:** node di Constellation adalah memori/fakta (label = teks memori terpotong ~40 karakter, atau `id[:8]`), sisi adalah hubungan antar-fakta; entitas muncul sebagai atribut/metadata dan sebagai sinyal penghubung, bukan sebagai node utama — kecuali di tampilan Entities (tab Relations) yang memakai mesin yang sama dengan node entitas.
- **Batas gambar:** maks. **6.000 link digambar** (canvas dan ekspor SVG); culling viewport (margin 60 px, link di luar layar dilewati); label memakai grid dekonfliksi `GRID_CELL = 90` (28 untuk `compactLabels`), label tampil bila zoom > 0,5 / `compactLabels` / tetangga, label kartu bila zoom > 1,5; state interaksi disimpan di ref (tanpa re-render per frame); `innerHTML` tooltip hanya dibangun ulang saat hover berubah.
- **Batas tulis/baca:** temporal maks. 20/unit; semantik `top_k` 50/unit; ekspansi entitas maks. 200/unit; skor LinkExpansion dibatasi [0,3]; timeout ekspansi 10 dtk dengan fallback (buang sinyal entitas).
- **Skala yang terdokumentasi di kode/komentar:** tetangga temporal LATERAL 120× lebih cepat pada 164 ribu unit; `_bulk_insert_links` dirancang untuk tabel 100 juta+ baris (chunk 5.000); dedup entitas dalam-batch dibatasi 250 nama karena O(N²); blok matriks semantik 256 baris (~74 MB pada 36 ribu fakta dalam satu batch delta).
- **Masalah skala yang dilaporkan (indeks, issue GitHub):** #5703 — `GET /banks/{bank_id}/graph` dengan `limit` besar memblokir event loop API (bank dengan ribuan observasi; Constellation "Load more" sampai ~7.000 node); diperbaiki di v1.1.0 oleh PR #5782 ("stop a big graph read from freezing the event loop"). #5548 — endpoint `/api/graph` control plane mengembalikan JSON multi-MB tanpa kompresi (2,7 MB untuk constellation home) sementara API mendukung gzip (211 KB). v0.8.2 memperbaiki double-fetch data graf di tampilan bank (#2168); v0.8.2 juga menambah ekspor SVG (#2099).
- **Animasi:** loop selalu berjalan (bukan redraw hanya saat interaksi); satu-satunya kontrol adalah toggle pause/resume motion yang persisten per pengguna, bukan per bank.
- **Entitas bukan disimpan sebagai graf terpisah:** tidak ada database graf (Neo4j dkk.) — semuanya tabel relasional + vektor di Postgres; "graf" adalah hasil query atas `memory_links` + `unit_entities`, bukan struktur yang di-traverse di memori.

## Tidak dapat diverifikasi

- **`hindsight-api-slim/hindsight_api/engine/memories/pg/graph.py`** (implementasi endpoint `GET /graph`): percobaan fetch pada 27 Nov 2026 mengembalikan HTTP 503 setelah 3 kali percobaan; permintaan itu **tidak diulang**. Isi file ini (penanganan limit, pembentukan node/edge, `table_rows`) tetap menjadi celah; yang dipakai sebagai pengganti adalah `graph-data.ts` + deskripsi OpenAPI lama + issue #5703/#5548.
- **Jalur kode orkestrator ekstraksi saat ini:** `pg/retain.py` di main saat ini hanya berisi helper statement SQL (direfaktor dari orkestrator); modul `engine/retain/` (orkestrator, pemrosesan entitas, prompt LLM) belum dipetakan baris-per-baris. Detail ekstraksi LLM di §1.1 berasal dari docs resmi dan survei sekunder, bukan dari pembacaan prompt saat ini.
- **Nilai default threshold semantik** yang dikonfigurasi (berapa ambang kosinus di retain) dan versi pin `@chenglou/pretext` di `hindsight-control-plane/package.json` — tidak terbaca dalam riset ini.
- **Detail skema di luar migrasi awal** (kolom persis `memory_units`/`memory_links` saat ini, indeks HNSW) — hanya diringkas dari migrasi awal + komentar kode; migrasi-migrasi lanjutan tidak dibaca.
- Klaim skala "PostgreSQL cocok sampai ~50.000 memori per bank" (catatan pihak ketiga, indeks) tidak terverifikasi dari sumber primer dan tidak dipakai sebagai fakta di atas.
- Isi issue #5703 dan #5548 hanya dari ringkasan hasil pencarian/riwayat rilis, bukan dari pembacaan halaman issue itu sendiri.

## Sumber

- Repo (verifikasi live 27–28 Nov 2026): https://github.com/vectorize-io/hindsight — v1.3.0, MIT, commit terbaru `f0015db` (27 Nov 2026).
- Constellation (verifikasi live 27–28 Nov 2026): https://github.com/vectorize-io/hindsight/blob/main/hindsight-control-plane/src/components/constellation.tsx
- graph-data.ts (verifikasi live 27 Nov 2026): https://github.com/vectorize-io/hindsight/blob/main/hindsight-control-plane/src/components/graph-data.ts
- LinkExpansion (verifikasi live 27 Nov 2026): https://github.com/vectorize-io/hindsight/blob/main/hindsight-api-slim/hindsight_api/engine/memories/pg/link_expansion.py
- links.py (dibaca 28 Nov 2026, crawl 27 Nov 2026 17:02 UTC): https://github.com/vectorize-io/hindsight/blob/main/hindsight-api-slim/hindsight_api/engine/memories/pg/links.py
- entity_resolver.py (dibaca 28 Nov 2026, crawl 27 Nov 2026 17:02 UTC): https://github.com/vectorize-io/hindsight/blob/main/hindsight-api-slim/hindsight_api/engine/memories/pg/entity_resolver.py
- retain.py (dibaca 28 Nov 2026, crawl 27 Nov 2026 17:01 UTC): https://github.com/vectorize-io/hindsight/blob/main/hindsight-api-slim/hindsight_api/engine/memories/pg/retain.py
- Blog 0.5.0 (indeks): https://hindsight.vectorize.io/blog/2026/04/07/version-0-5-0 — Constellation, pipeline retain 3 fase, cap ekspansi entitas 200.
- Blog Cloud Mei 2026 (indeks): https://hindsight.vectorize.io/blog/2026/05/19/cloud-may-updates — Constellation di Memories Data + tab Relations di Entities, legenda overlay.
- Blog Cloud Jun–Agu 2026 (indeks): https://hindsight.vectorize.io/blog/2026/09/01/hindsight-cloud-june-august-updates — animasi + fullscreen + detail inline.
- Docs retain (indeks): https://github.com/ishitag-ai/hindsight/blob/HEAD/hindsight-docs/docs/developer/retain.md
- Docs Operations — graph_maintenance (indeks): https://hindsight.vectorize.io/1.1/developer/api/operations
- Rilis v1.1.0 (indeks): https://whatsnew.fyi/product/hindsight/releases/v1.1.0 — perbaikan #5703 via PR #5782.
- Rilis v0.10.0 (indeks): https://github.com/vectorize-io/hindsight/releases/tag/v0.10.0 — tombol pause motion Constellation (#4289).
- Rilis v0.8.5 (indeks): https://newreleases.io/project/github/vectorize-io/hindsight/release/v0.8.5 — animasi Constellation + buka memori di dialog (#2536); hapus tampilan Graph dari memories (#2517).
- Rilis v0.8.2 (indeks): https://newreleases.io/project/github/vectorize-io/hindsight/release/v0.8.2 — ekspor SVG (#2099); stop double-fetch graf (#2168).
- Survei sekunder (indeks, dipakai hanya untuk detail yang ditandai): https://github.com/lin-guanguo/llm-memory-research/blob/HEAD/hindsight.research.md (terakhir diperbarui 2026-03-24; sejumlah jalurnya — mis. `engine/search/`, top-5/≥0,7 — sudah kedaluwarsa terhadap kode saat ini).
