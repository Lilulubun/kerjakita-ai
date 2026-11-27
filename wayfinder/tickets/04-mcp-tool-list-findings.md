# Temuan riset — Daftar tool MCP (tiket 04)

- Tiket: [Daftar tool MCP](./04-mcp-tool-list.md) — type `wayfinder:research` (AFK)
- Status: **USULAN, bukan keputusan.** Keputusan final menjadi tiket grilling susulan.
- Ditulis: 2026-11-27 (subagent riset)

## 1. Apa yang dilayani MCP ini

MCP KerjaKitaAI dipakai agent customer (bukan agent kita) dalam dua peran:

1. **Peran integrasi (saat mem-patch):** agent mempelajari interface MCP, lalu menulis adapter yang mendorong data dari HRIS custom mereka ke KerjaKitaAI. Peran ini butuh: penemuan skema (`describe_schema`), tool impor (`submit_360_results`, `submit_evidence`), dan verifikasi (`list_imports`, `get_person`).
2. **Peran baca (berkelanjutan):** agent customer membaca graph, profil, tema, alert, dan progres — untuk menjawab pertanyaan di sisi mereka atau memicu analisis. Peran ini butuh semua tool read.

Yang **tidak** dilayani MCP ini: menjalankan 360 (berjalan konvensional di luar aplikasi), logika analisis (BARS, ekstraksi tema, agent loop — tetap di sisi kita), dan penghapusan/pengubahan data (tidak ada tool update/delete — lihat §5).

Model data yang dilayani: orang → jabatan → target → indikator → bukti → penilai → keputusan (entity graph). Confidence score hanya untuk klaim kualitatif; data kuantitatif dihitung deterministik dan dibaca beserta sumber + rumusnya.

## 2. Konvensi yang dipakai (ditemukan vs diasumsikan)

**Ditemukan — obsei MCP** (docs.obsei.com/guides/mcp/ dan /guides/agents/, dibaca 2026-11-27):

- 5 tool: `feedback_stats`, `search_feedback`, `get_feedback`, `list_themes` (read-only) + `propose_issue` (satu-satunya write, dan hanya menulis ke antrean persetujuan milik obsei sendiri).
- Setiap tool mendeklarasikan `readOnlyHint`, `destructiveHint`, `openWorldHint`.
- Transport: stdio (`obsei mcp`, store dibuka read-only) dan Streamable HTTP (`obsei serve`, di `/mcp`), autentikasi `Authorization: Bearer <token>` (token analis).
- Aturan persetujuan: **label tetap boleh bertindak otomatis; teks bebas butuh persetujuan manusia.** `propose_issue` mengembalikan approval id; tidak ada yang dikirim sebelum manusia menyetujui (CLI atau HTTP admin); satu approval dieksekusi sekali; setiap proposal dan keputusan masuk audit log.
- Alasan aturan itu: agent yang membaca data privat + teks tak terpercaya tidak boleh sekaligus mengirim pesan keluar — kombinasi itulah yang dibutuhkan prompt injection.

**Ditemukan — Composio managed MCP** (composio.dev, dibaca 2026-11-27):

- Tool Router lewat Streamable HTTP MCP; satu URL MCP untuk banyak aplikasi.
- Kredensial per pengguna dan per environment (bukan hard-coded key); managed OAuth; fine-grained RBAC; execution log lengkap (apa yang jalan, kapan, atas nama siapa).
- Tool discovery: agent mencari tool yang cocok saat runtime; kebijakan approval mengikuti konfigurasi client.

**Diasumsikan (tidak diverifikasi dari sumber primer):** detail wire protocol MCP (JSON-RPC, handshake `initialize`, negosiasi versi) diambil sebagai konvensi umum dari dokumentasi obsei di atas, bukan dari membaca spesifikasi MCP itu sendiri. Nama-nama tool di bawah ini adalah usulan KerjaKitaAI, bukan nama dari produk lain.

**Yang dicuri dari keduanya:** pola obsei (sedikit tool, read-only + satu jalur propose) sebagai bentuk; pola Composio (token per customer/environment, RBAC, log eksekusi) sebagai pengamanan.

## 3. Daftar tool yang diusulkan (13 tool)

Konvensi penamaan: `snake_case`, kata kerja dulu untuk write, kata benda dulu untuk read. Semua tool mendeklarasikan `readOnlyHint` / `destructiveHint` / `openWorldHint` mengikuti obsei.

| # | Tool | Read / Write | Tujuan (satu baris) | Melayani |
|---|------|--------------|---------------------|----------|
| 1 | `describe_schema` | Read | Mengembalikan model data machine-readable: entitas, field, wajib/opsional, enum (level BARS, peran penilai, sumber bukti), aturan validasi, versi skema | Alur learn/patch; copy prompt |
| 2 | `submit_360_results` | Write (staged) | Impor satu batch hasil 360 untuk satu periode (rating + kolom feedback tertulis) ke staging | Jalur data masuk; output 1–4 (bahan), 6 (pemicu digest saat disetujui) |
| 3 | `submit_evidence` | Write (staged) | Impor satu item bukti di luar batch (mis. feedback yang muncul belakangan) | Bukti berkelanjutan; output 1–4 — **diusulkan, konfirmasi cakupan di §6 Q1** |
| 4 | `list_imports` | Read | Riwayat batch impor: status (staged/disapproved/approved/ditolak), jumlah baris, error validasi | Verifikasi setelah patch; jalur data masuk |
| 5 | `list_people` | Read | Daftar orang + jabatan, periode berjalan, ringkasan rating terakhir | Output 1, 4, 7 |
| 6 | `get_person` | Read | Satu node orang lengkap: jabatan, target, indikator + rating terhitung (nilai + sumber + rumus), evidence id terkait, keputusan, status rencana | Output 1, 4, 5, 7 |
| 7 | `search_evidence` | Read | Cari feedback/bukti per orang/indikator/tema/periode; hasil berupa item yang bisa dikutip (record id, peran penilai, teks verbatim) | Output 1–4 (kutipan) |
| 8 | `get_evidence` | Read | Satu record bukti per id, untuk memverifikasi kutipan | Output 1–4 (verifikasi kutipan) |
| 9 | `list_themes` | Read | Tema + jumlah, tren vs periode sebelumnya, sumber | Output 6 (isi digest), output 1 |
| 10 | `list_alerts` | Read | Entri alert digest sejak impor terakhir: tema baru / lonjakan, jumlah, tautan ke bukti | Output 6 |
| 11 | `list_development_plans` | Read | Rencana pengembangan yang disepakati: pemilik, indikator target, deadline, status (on track / overdue / tanpa bukti / tertutup) | Output 4, 7 |
| 12 | `get_progress` | Read | Analisis progres pengembangan satu orang: item rencana sebelumnya, nilai indikator kini vs periode lalu, status gap per item (tertutup / belum tertutup / tanpa bukti), confidence (klaim kualitatif saja) | Output 7 |
| 13 | `propose_decision` | Write (propose-then-approve) | Antrekan satu entri keputusan (mis. keputusan promosi, penugasan pelatihan) beserta evidence id kutipannya, menunggu persetujuan manusia | Output 3, 4; jejak keputusan di graph (output 5) |

### Detail per tool (input → output kunci)

**1. `describe_schema`** — Input: (opsional) `version`. Output: dokumen skema (entitas + field + enum + aturan validasi) dan `schema_version`. Tidak ada efek samping.

**2. `submit_360_results`** — Input: `period`, `results[]` (`person_ref`, `rater_role`, `indicator`, `rating`, `feedback_text?`, `source_form?`), `idempotency_key` (wajib — lihat §6 Q7). Output: `import_id`, laporan validasi (`accepted`, `rejected[]` + alasan per baris), status staging. Data **tidak** langsung masuk graph sebelum disetujui (lihat §5).

**3. `submit_evidence`** — Input: `person_ref`, `indicator?`, `text`, `source`, `date`, `rater_role?`. Output: `evidence_id` (staged) + hasil validasi. Catatan: tool ini hanya masuk akal bila impor berkelanjutan (bukan batch-only) diputuskan masuk prototipe.

**4. `list_imports`** — Input: `status?`, `limit?`. Output: ringkasan batch (id, periode, status, jumlah baris diterima/ditolak, error).

**5. `list_people`** — Input: `role?`, `period?`, `limit?`. Output: ringkasan orang (id, nama, jabatan, periode, ringkasan rating).

**6. `get_person`** — Input: `person_id`, `period?`. Output: node orang lengkap (lihat baris 6 di tabel). Rating kuantitatif selalu disertai sumber + rumus, bukan confidence score.

**7. `search_evidence`** — Input: `person_id?`, `indicator?`, `theme?`, `period?`, `limit?`. Output: item bukti terbaru dulu, masing-masing dengan `evidence_id`, peran penilai, teks verbatim, tanggal, indikator, periode.

**8. `get_evidence`** — Input: `evidence_id`. Output: satu record bukti lengkap.

**9. `list_themes`** — Input: `period?`, `team?`. Output: tema + jumlah penyebut, tren vs periode sebelumnya, sumber.

**10. `list_alerts`** — Input: `since_import_id?`, `limit?`. Output: entri alert (tema baru / lonjakan + jumlah + tautan bukti). Ini adalah isi output 6 yang dibaca lewat MCP.

**11. `list_development_plans`** — Input: `person_id?`, `status?`. Output: item rencana (pemilik, indikator target, deadline, status).

**12. `get_progress`** — Input: `person_id`, `period?`. Output: laporan progres (item rencana sebelumnya, nilai indikator kini vs lalu, status gap per item, confidence hanya untuk klaim kualitatif).

**13. `propose_decision`** — Input: `person_id`, `decision_type`, `summary`, `evidence_ids[]`, `proposed_by`. Output: `approval_id` + status antrean. Tidak ada yang dieksekusi sebelum manusia menyetujui; dieksekusi sekali.

### Resources dan prompts (diusulkan, opsional — putuskan di tiket grilling)

- Resource `kerjakita://schema` — dokumen model data (isi sama dengan `describe_schema`, untuk client yang lebih suka resources).
- Resource `kerjakita://bars/{role_id}` — jangkar BARS per jabatan.
- Prompt `review_brief` — draf brief review berkutipan untuk satu orang + periode (input: `person_id`, `period`). Catatan: brief ini juga disiapkan agent built-in di dalam aplikasi; prompt MCP hanya memberi jalur yang sama untuk agent customer. Bila diputuskan tidak perlu, MCP tetap tools-only.

## 4. Cakupan yang sengaja tidak ada

- **Tidak ada tool update/delete.** Koreksi data dilakukan HR di dashboard. Graph bersifat append-only dari sisi MCP — ini melindungi jejak audit (output 5). (Forget memang tidak diadopsi.)
- **Tidak ada tool yang menjalankan 360, menilai, atau merekomendasikan.** Tool MCP memindahkan dan membaca data; BARS, tema, dan rekomendasi tetap di sisi kita. Copy prompt menyambungkan DATA saja, bukan fitur.
- **Tidak ada tool manajemen pengguna/tenant.** Penerbitan dan pencabutan token dilakukan HR di dashboard (lihat §5).

## 5. Autentikasi dan scoping

**Transport (usulan):** Streamable HTTP di `/mcp`, di-host bersama aplikasi (agent customer berjalan di lingkungan mereka, jadi stdio tidak berlaku untuk prototipe ini). Dampak hosting/RAB masih pertanyaan terbuka (sudah dicatat di MAP sebagai "Not yet specified").

**Autentikasi (usulan, mengikuti obsei + Composio):**

- Token Bearer per customer, diterbitkan HR di dashboard, terikat ke satu workspace customer (isolasi tenant): `Authorization: Bearer <token>`. Token bisa dicabut; ada kebijakan rotasi/kedaluwarsa (lihat §6 Q3).
- Tiga scope, token membawa set minimal yang dibutuhkan:
  - `read` — semua tool read.
  - `ingest` — `submit_360_results`, `submit_evidence` (ke staging).
  - `propose` — `propose_decision` (ke antrean persetujuan).
- Copy prompt harus menyebut scope yang dibutuhkan token itu — dan menegaskan kredensial tidak ditempel di prompt yang disebar (detail ini milik tiket 05).

**Mana yang langsung dieksekusi vs menunggu manusia:**

| Kategori | Tool | Perilaku |
|----------|------|----------|
| Langsung (tanpa efek samping) | Semua tool read + `describe_schema` | Dieksekusi langsung |
| Staged (masuk staging, HR menyetujui sebelum masuk graph) | `submit_360_results`, `submit_evidence` | Data buruk tidak mencemari graph dan jejak audit; laporan validasi tinggal di staging |
| Propose-then-approve (antrean, manusia menyetujui, dieksekusi sekali) | `propose_decision` | Keputusan adalah tindakan manusia; agent hanya mengusulkan — mengikuti `propose_issue` obsei |
| Tidak ada | update/delete | Koreksi lewat dashboard |

**Batas injeksi (mengikuti aturan obsei):** label/field terstruktur yang lolos validasi boleh masuk staging otomatis; teks bebas (kolom feedback tertulis) diperiksa di antrean persetujuan — karena agent customer membaca teks tak terpercaya dari HRIS mereka, dan agent built-in kita nantinya membaca teks itu. Baris dengan `person_ref`/`indicator` yang tidak dikenal ditolak di validasi dengan alasan yang jelas.

**Log:** setiap pemanggilan tool dicatat (tool, waktu, token/customer, hasil) mengikuti pola Composio — agar HR bisa melihat apa yang dilakukan agent customer, kapan, atas nama siapa.

## 6. Pertanyaan terbuka untuk tiket keputusan (grilling)

1. **Batch-only atau streaming?** Apakah `submit_evidence` masuk prototipe, atau satu-satunya jalur impor adalah batch (`submit_360_results`)?
2. **Staging atau langsung?** Apakah batch yang lolos validasi langsung masuk graph (HR hanya diberitahu) atau selalu menunggu persetujuan eksplisit? (Trade-off: gesekan vs keamanan; demo menginginkan gesekan rendah.)
3. **Model token:** satu token per customer, atau per agent/per environment? Kedaluwarsa dan rotasi seperti apa? Siapa yang menerbitkan/mencabut (HR di dashboard)?
4. **Transport/hosting prototipe:** Streamable HTTP di VPS yang sama (dampak RAB?) atau ada kebutuhan stdio untuk demo lokal? Apakah OAuth (untuk client seperti ChatGPT yang menolak Bearer statis) masuk cakupan, atau Bearer saja cukup?
5. **Versioning:** versi di URL (`/mcp/v1`) atau per tool? Kebijakan deprecation agar adapter yang sudah ditulis agent customer tidak rusak saat tool berubah?
6. **Limit:** ukuran batch maksimum, baris maksimum per panggilan, rate limit per token?
7. **Kontrak error/idempotensi:** bentuk laporan validasi (baris mana ditolak dan kenapa); `idempotency_key` wajib untuk batch agar retry agent tidak mengimpor ganda; semantik `import_id`?
8. **Resources + prompt `review_brief`:** ikut dalam MCP prototipe, atau MCP tetap tools-only?
9. **Tampilan peran lewat MCP:** token bertindak sebagai "integrasi customer", bukan sebagai orang HR tertentu — apakah tool read butuh filter berbasis peran (mis. identitas penilai disembunyikan dari pemanggil tertentu)? Peran penilai perlu diekspos (untuk bobot), tapi nama penilai — diekspos atau tidak? (Anonimitas 360: penilai anonim bagi yang dinilai.)
10. **Satu atau dua permukaan integrasi?** Apakah connector layer (Composio/OpenConnector) juga mengonsumsi MCP kita, atau MCP hanya untuk agent customer?

## 7. Yang dibuka tiket ini untuk tiket 05 (copy prompt)

Dengan daftar ini, copy prompt kini bisa menyebut secara konkret: endpoint MCP + autentikasi Bearer (token diterbitkan di dashboard, tidak ditempel di prompt), `describe_schema` sebagai langkah "pelajari dulu", `submit_360_results` + `idempotency_key` sebagai jalur impor, `list_imports` + `get_person` sebagai langkah verifikasi ("impor uji beberapa record, lalu tunjukkan node graph yang terbentuk"), dan antrean persetujuan sebagai tempat data menunggu HR. Semua itu menunggu keputusan tiket grilling atas §6 sebelum ditulis final.
