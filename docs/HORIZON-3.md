# Horizon 3: asisten multi-turn read-only

Basis: `main 4d3149a`. Riset dan trade-off: [RESEARCH-AGENT-PATTERNS.md](RESEARCH-AGENT-PATTERNS.md).

## Keputusan yang sudah diambil (2026-11-28)

| Topik | Keputusan |
| --- | --- |
| Arsitektur | Opsi (a): loop tool calling sendiri di app. Tanpa LangGraph/PydanticAI. |
| Tool | Read-only, 8 tool baca di atas repository + MCP yang ada. Tool tulis tidak diekspos ke model di Horizon 3. |
| Batas per turn | Maks 5 tool call, 3 model request, timeout 30 detik per request. |
| Plafon harian | Maks 60 turn per user per hari. |
| Env | `AGENT_MAX_REQUESTS_PER_TURN` (3), `AGENT_MAX_TOOL_CALLS_PER_TURN` (5), `AGENT_DAILY_TURNS` (60). |
| Retensi transkrip | 90 hari, server-side di Postgres. Logout hanya menghapus cookie `conversation_id`; transkrip tetap untuk audit. |
| Streaming | Satu respons final + indikator "sedang mencari". Tanpa streaming per tool; polling htmx masuk Horizon 4 bila perlu. |
| Sitasi | Validator subset yang sekarang dipertahankan: `citation_ids` wajib subset bukti hasil retrieval. |

## DAG tiket

```mermaid
flowchart TD
  T1["H3-1 skema conversations + messages"] --> T2["H3-2 tool registry read-only"]
  T2 --> T3["H3-3 loop tool + sitasi + plafon"]
  T3 --> T4["H3-4 UI multi-turn + follow-up"]
  T4 --> T5["H3-5 klarifikasi (ask_user)"]
  T3 --> T6["H3-6 penjaga read-only + audit tool"]
  T3 --> T7["H3-7 penanda sumber + biaya + retensi 90 hari"]
  T5 --> T8["H3-8 tes anti-bocor + plafon"]
  T6 --> T8
  T7 --> T8
```

Urutan tracer bullet: H3-1 -> H3-2 -> H3-3 -> H3-4. H3-5..H3-7 paralel setelah H3-3. H3-8 menutup semuanya.

## Rincian tiket

### H3-1 Skema percakapan dan identitas sesi

- Tujuan: percakapan punya tempat tinggal permanen sebelum ada loop.
- Deliverable: migrasi `003_conversations.sql` (`conversations`, `messages`), repository baca/tulis pesan, cookie `conversation_id` yang ditandatangani dan terikat ke session HR.
- Blocked by: tidak ada.
- Pemilik: Backend.
- Selesai bila: `make migrate` menerapkan 003 dua kali tanpa error; tes menulis 2 pesan lalu membacanya berurutan; cookie tanpa `conversation_id` membuat percakapan baru, cookie valid melanjutkan yang lama.

### H3-2 Tool registry read-only

- Tujuan: model punya daftar kemampuan yang eksplisit dan kecil.
- Deliverable: `app/services/assistant_tools.py` berisi 8 tool baca (`list_people`, `get_person`, `search_evidence`, `get_evidence`, `list_themes`, `list_alerts`, `list_development_plans`, `get_progress`) dengan skema JSON dan bentuk hasil yang seragam.
- Blocked by: H3-1 (butuh pesan tool untuk audit, bukan untuk logika).
- Pemilik: Backend.
- Selesai bila: tiap tool punya tes bentuk keluaran; hasil kosong mengembalikan `{"result": [], "note": "tidak ada data"}`; tidak ada nama tool tulis di registry.

### H3-3 Loop tool calling + sitasi + plafon

- Tujuan: pertanyaan lanjutan dan tool calling jalan tanpa mengorbankan grounding.
- Deliverable: `answer(question, conversation_id)` dengan loop model-tool-model, batas dari env, translasi argumen ke registry, hasil tool/error masuk transkrip, validasi sitasi subset setelah loop.
- Blocked by: H3-2.
- Pemilik: Backend.
- Selesai bila: tes mock menutup 0, 1, dan 5 tool call; lewat 5 tool call berhenti dengan jawaban bertanda batas (bukan exception); `citation_ids` di luar hasil retrieval dibuang; tanpa `OPENAI_API_KEY` tetap jatuh ke fallback kata kunci.

### H3-4 UI multi-turn dan follow-up

- Tujuan: user bisa bertanya "yang tadi" dan "bandingkan dengan Dewi".
- Deliverable: `/assistant` menampilkan riwayat percakapan, form mengirim `conversation_id`, tombol saran follow-up dari hasil tool (mis. nama orang/tema), indikator "sedang mencari" saat request berjalan.
- Blocked by: H3-3.
- Pemilik: Frontend.
- Selesai bila: dua POST berurutan dengan cookie yang sama menampilkan riwayat dua turn; tombol follow-up mengirim pertanyaan baru tanpa reload penuh; indikator muncul dan hilang; tidak ada token CSRF yang hilang di form baru.

### H3-5 Klarifikasi saat data kurang

- Tujuan: pertanyaan ambigu dijawab dengan pertanyaan balik, bukan tebakan.
- Deliverable: jalur `clarify` (tool `ask_user` atau output terstruktur) yang merender pertanyaan lanjutan dan menyimpan konteks sampai user menjawab.
- Blocked by: H3-4.
- Pemilik: Backend + Frontend.
- Selesai bila: pertanyaan tanpa entitas yang jelas menghasilkan klarifikasi, bukan jawaban kosong; jawaban user melanjutkan percakapan yang sama; klarifikasi tidak dihitung sebagai klaim data sehingga tidak butuh sitasi.

### H3-6 Penjaga read-only dan audit tool

- Tujuan: memastikan janji "read-only" ditegakkan mesin, bukan konvensi.
- Deliverable: allowlist nama tool di loop, penolakan keras untuk tool di luar allowlist, catatan `tool_name`/`tool_args`/`ok`/`ms` per pemanggilan.
- Blocked by: H3-3.
- Pemilik: Backend + QA.
- Selesai bila: memanggil `submit_evidence` atau `propose_decision` lewat loop menghasilkan penolakan dan tidak ada baris baru di `imports`/`import_rows`; audit mencatat setiap pemanggilan tool yang diizinkan.

### H3-7 Penanda sumber, biaya per turn, retensi 90 hari

- Tujuan: jawaban bisa diaudit dan biaya tidak liar.
- Deliverable: kolom `source` (`llm`/`fallback`/`tool`) tampil di UI, agregat token per turn, job harian yang menghapus percakapan lebih tua dari 90 hari.
- Blocked by: H3-3.
- Pemilik: Backend + DevOps.
- Selesai bila: tes memastikan `source` terisi untuk tiap jalur; total token tercatat per turn; percakapan bertanggal 91 hari terhapus oleh job, yang berumur 89 hari tetap ada; logout tidak menghapus transkrip.

### H3-8 Tes anti-bocor dan plafon (gate)

- Tujuan: menutup kebocoran dan biaya sebelum Horizon 3 dianggap selesai.
- Deliverable: tes yang mencakup (a) sitasi subset, (b) payload ke model tidak memuat email atau kolom privat, (c) injeksi di dalam bukti diabaikan, (d) turn ke-61 per user ditolak dengan pesan jelas, (e) lewat batas tool call tidak menghasilkan 500.
- Blocked by: H3-5, H3-6, H3-7.
- Pemilik: QA.
- Selesai bila: seluruh tes baru hijau, `pytest -q` tetap hijau, dan tidak ada jalur yang mengirim isi `people.email` ke model (dicek lewat mock payload).

## Invariant yang mengikat semua tiket

1. Klaim data tanpa `citation_ids` subset hasil retrieval tidak boleh tampil sebagai jawaban.
2. Tanpa bukti relevan, jawaban tetap "Tidak ada data pendukung...".
3. Batas per turn dan plafon harian dibaca dari env, bukan angka tertanam.
4. Error tool adalah data untuk model, bukan 500 ke user.
5. Transkrip append-only; hanya job retensi yang menghapus, dan hanya berdasarkan umur.
6. Tool tulis tidak pernah masuk allowlist Horizon 3.
