# Keputusan daftar tool MCP final

- Type: wayfinder:grilling (HITL)
- Status: **closed (resolved 2026-11-27)**
- Blocked by: none
- Research basis: [temuan riset tiket 04](./04-mcp-tool-list-findings.md) — usulan 13 tool (10 read + 3 write), auth Bearer per customer, 3 scope (read/ingest/propose)

## Resolution

13 tool diterima apa adanya (10 read + 3 write). Impor staging dulu, HR menyetujui baru masuk graph. Identitas penilai disembunyikan lewat MCP (hanya peran). MCP hanya untuk agent customer; connector layer punya jalur impor sendiri (aturan staging/validasi dijaga konsisten di dua jalur). Satu token Bearer per customer, diterbitkan HR dari dashboard, bisa dicabut kapan saja, masa berlaku + rotasi berkala. Autentikasi Bearer saja, tanpa OAuth penuh. Resources skema + BARS masuk; prompt `review_brief` tidak. `submit_evidence` batch saja. Versioning `/mcp/v1`. Limit longgar: 500 item/batch, 60 panggilan/menit per token. Kunci idempotensi wajib di tool tulis + format error standar. Keputusan ini membuka tiket 05 (isi copy prompt).

## Question

Daftar tool MCP final untuk prototipe: 13 tool usulan dipakai semua, sebagian, atau ada yang diubah — dan bagaimana jawaban atas 10 pertanyaan terbuka dari riset (batch-only vs streaming, staging vs langsung, model token, transport/hosting, versioning, limit, kontrak error/idempotensi, resources + prompt review_brief, filter berbasis peran, satu atau dua permukaan integrasi)?

## Context

Tiket research 04 menghasilkan usulan yang didasarkan pada MCP obsei (5 tool: 4 read-only + 1 propose-then-approve) dan Composio managed MCP (token per customer/environment, RBAC, log eksekusi). Keputusan ini membuka tiket 05 (isi copy prompt): endpoint, auth, describe_schema, jalur impor + idempotency key, dan langkah verifikasi baru bisa ditulis final setelah tiket ini diputuskan. Yang sengaja tidak ada di usulan dan perlu disadari saat memutuskan: tidak ada tool update/delete (graph append-only dari sisi MCP, koreksi lewat dashboard) dan tidak ada tool yang menjalankan 360/menilai/merekomendasikan (logika tetap di sisi kita).

## Decisions so far

- Daftar 13 tool usulan diterima **apa adanya** (2026-11-27): 10 read (`describe_schema`, `list_imports`, `list_people`, `get_person`, `search_evidence`, `get_evidence`, `list_themes`, `list_alerts`, `list_development_plans`, `get_progress`) + 3 write (`submit_360_results` dan `submit_evidence` masuk staging menunggu HR, `propose_decision` propose-then-approve). 10 pertanyaan terbuka dari riset masih dijawab satu-satu.
- Impor lewat MCP: **staging dulu, HR menyetujui** (2026-11-27) — data dari agent customer ditahan di staging sampai HR menyetujui, baru masuk ke graph.
- Identitas penilai lewat MCP: **disembunyikan** (2026-11-27) — MCP hanya menunjukkan peran penilai ("atasan", "rekan sejawat"), bukan identitasnya. Anonimitas 360 berlaku juga untuk agent yang membaca lewat MCP.
- Permukaan integrasi: **MCP hanya untuk agent customer** (2026-11-27) — connector layer (Composio/OpenConnector) punya jalur impornya sendiri, tidak memakai MCP. Catatan: aturan staging/validasi harus dijaga konsisten di dua jalur.
- Model token: **satu token per customer (perusahaan)** (2026-11-27) — satu token untuk seluruh agent perusahaan itu, diterbitkan HR dari dashboard, bisa dicabut kapan saja, dengan masa berlaku dan rotasi berkala. Token per agent bisa ditambahkan nanti bila satu pelanggan menjalankan beberapa agent dengan peran berbeda.
- Transport/hosting prototipe: **Bearer saja** (2026-11-27) — autentikasi MCP cukup Bearer token, tanpa OAuth penuh dan tanpa biaya tambahan.
- Resources + prompt: **resources saja (skema + BARS), tanpa prompt `review_brief`** (2026-11-27) — agent customer bisa membaca skema data dan skala BARS per jabatan; template brief review tidak diekspos karena brief adalah hasil kerja agent kita (logika tetap di sisi kita).
- `submit_evidence`: **batch saja** (2026-11-27) — bukti dikirim sekaligus dalam satu batch, satu entri staging yang HR setujui; tanpa streaming.
- Versioning: **`/mcp/v1`** (2026-11-27) — satu versi untuk seluruh API; versi per tool bisa ditambah nanti bila tool mulai berubah sendiri-sendiri.
- Limit: **ada limit longgar** (2026-11-27) — maks 500 item per batch, 60 panggilan per menit per token (angka awal, bisa diubah).
