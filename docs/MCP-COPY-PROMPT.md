# Copy Prompt — Sambungkan Aplikasi Custom Anda ke KerjaKitaAI via MCP

Salin teks di bawah ke agent Anda. Token diterbitkan HR dari dashboard; jangan tempel kredensial di prompt yang disebar.

```text
Sambungkan aplikasi HRIS custom kami ke KerjaKitaAI lewat MCP.

1. Endpoint: POST /mcp/v1/ (Streamable HTTP). Header: Authorization: Bearer <token>.
   Token satu per perusahaan, diterbitkan HR, bisa dicabut. Scope: read, ingest, propose.
2. Langkah pertama: panggil describe_schema (atau baca resource kerjakita://schema)
   untuk mempelajari model data. Baca juga kerjakita://bars/{role_id} untuk skala BARS.
3. Jalur impor: submit_360_results untuk batch rating+feedback per periode,
   submit_evidence untuk bukti susulan. Wajib idempotency_key.
   Data masuk staging; HR menyetujui sebelum masuk graph.
   Maks 500 item/batch; 60 panggilan/menit per token.
4. Verifikasi: list_imports untuk status batch, get_person untuk node graph yang terbentuk.
5. Aturan: identitas penilai tidak pernah tersedia — hanya peran (self/peer/manager/report).
   Tidak ada update/delete via MCP; koreksi lewat dashboard HR.
6. Untuk keputusan: propose_decision hanya mengantre (propose-then-approve).
```

## Daftar 13 tool

| # | Tool | Scope | Jenis |
|---|---|---|---|
| 1 | describe_schema | read | baca skema |
| 2 | list_imports | read | riwayat impor |
| 3 | list_people | read | daftar orang |
| 4 | get_person | read | detail orang |
| 5 | search_evidence | read | cari bukti |
| 6 | get_evidence | read | satu bukti |
| 7 | list_themes | read | tema |
| 8 | list_alerts | read | alert digest |
| 9 | list_development_plans | read | rencana pengembangan |
| 10 | get_progress | read | progres per orang |
| 11 | submit_360_results | ingest | impor 360 ke staging |
| 12 | submit_evidence | ingest | impor bukti ke staging |
| 13 | propose_decision | propose | usulan keputusan antre |

Resources: `kerjakita://schema`, `kerjakita://bars/{role_id}`. Tanpa prompt `review_brief`.
