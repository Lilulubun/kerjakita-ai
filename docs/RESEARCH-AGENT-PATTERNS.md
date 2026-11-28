# Riset: pola agent multi-turn + tool calling untuk /assistant

Status: riset baca-saja. Tanggal akses: 2026-11-28. Basis kode kita: `main 4d3149a` (`app/services/assistant.py` single-shot, tanpa state, tanpa tool calling).

## Ringkasan (10 baris)

1. Semua framework besar memakai pola yang sama: daftar pesan append-only + id percakapan, lalu loop "model -> tool -> model" dengan batas iterasi eksplisit.
2. State percakapan tidak pernah disimpan di objek agent: LangGraph memakai `thread_id` + checkpointer, OpenAI Agents SDK memakai `Session` protocol, Agno memakai `AgentSession.session_id`, PydanticAI memakai `message_history` yang dioper ulang tiap run.
3. Registry tool selalu berupa skema (nama, deskripsi, parameter JSON) yang dikirim ke model; eksekusinya dispatch by name, bukan if-else di prompt.
4. Batas loop adalah angka konfigurasi, bukan harapan: OpenAI Agents SDK `DEFAULT_MAX_TURNS = 10`, CrewAI `max_iter = 25`, smolagents `max_steps = 20`, Vercel `isStepCount(20)`, PydanticAI `request_limit = 50`.
5. Error tool tidak dilempar ke user: hasilnya dikembalikan ke model sebagai teks error supaya model bisa memperbaiki panggilan (LangGraph `ToolMessage(status="error")`, OpenAI `failure_error_function`, CrewAI `ToolUsageError` sebagai observasi, PydanticAI `ModelRetry`).
6. Klarifikasi ke user dimodelkan sebagai tool khusus yang ditunda: PydanticAI `DeferredToolKind = 'question'`, LangGraph `interrupt()` + `Command(resume=...)`.
7. Human-in-the-loop adalah gerbang approval per tool call, bukan mode chat terpisah: PydanticAI `requires_approval`, Vercel `needsApproval`, Agno `requires_confirmation`, OpenAI Agents SDK `run_internal/approvals.py`.
8. Memory jangka panjang selalu storage terpisah dari transkrip: Agno `memory/manager.py`, CrewAI `memory/` + LanceDB/Qdrant, OpenAI `Session` + ekstensi SQLAlchemy/Redis, LangGraph checkpointer + store.
9. Streaming adalah event stream dari dalam loop (`stream_mode`, `stream_events`, `run_stream`, generator smolagents, `streamText`), bukan respons tunggal di akhir.
10. Untuk kita cukup opsi (a): loop kecil di app di atas repository + 13 tool MCP yang sudah ada, tanpa dependency baru; LangGraph/PydanticAI baru masuk kalau butuh branching graph atau durable resume.

## Metode dan versi yang dibaca

Setiap repo di-clone dangkal (`git clone --depth 1 --filter=blob:none --no-checkout`) lalu file dibaca dari commit itu (`git show HEAD:<path>`), bukan dari README atau blog. Nomor baris mengacu ke commit yang tercantum.

| Proyek | Repo | Commit dibaca | Bintang (GitHub API, 2026-11-28) | Lisensi |
| --- | --- | --- | --- | --- |
| LangGraph | langchain-ai/langgraph | `3e3dbd4` | 45.525 | MIT |
| OpenAI Agents SDK | openai/openai-agents-python | `6afdd47` | 30.905 | MIT |
| CrewAI | crewAIInc/crewAI | `77237ae` | 61.335 | MIT |
| PydanticAI | pydantic/pydantic-ai | `e0e2ff9` | 21.436 | MIT |
| smolagents | huggingface/smolagents | `474bb33` | 30.575 | Apache-2.0 |
| Agno | agno-agi/agno | `aee2876` | 43.328 | Apache-2.0 |
| Vercel AI SDK | vercel/ai | `71aa4dd` | 28.258 | lihat repo (API: NOASSERTION) |

## Tabel perbandingan

| Aspek | LangGraph | OpenAI Agents SDK | CrewAI | PydanticAI | smolagents | Agno | Vercel AI SDK |
| --- | --- | --- | --- | --- | --- | --- | --- |
| State percakapan | `thread_id` + checkpointer | `Session` protocol (get/add items) | konteks task + memory storage | `message_history` dioper tiap run | `AgentMemory.steps` per run | `AgentSession.session_id` + `runs` | state di client (`UIMessage[]`) |
| Registry tool | node `ToolNode([...])` | `@function_tool` / `Agent(tools=[...])` | `BaseTool` + `tool_usage` | `@agent.tool` / toolsets | list tool + `final_answer` otomatis | list tool + flag konfirmasi | `ToolSet` (zod schema) |
| Loop + batas | `recursion_limit` di config | `max_turns`, default 10 | `max_iter`, default 25 | `UsageLimits.request_limit`, default 50 | `max_steps`, default 20 | `tool_call_limit` opsional | `stopWhen`, default 20 step |
| Tool error | `ToolMessage(status="error")` | `failure_error_function` | `ToolUsageError` jadi observasi | `ModelRetry` | error dilog lalu lanjut | error jadi hasil tool | hasil tool error dikirim balik |
| Klarifikasi | `interrupt()` + resume | approval + input request | tidak ada khusus | `DeferredToolKind='question'` | tidak ada | `requires_user_input` | `needsApproval` (approval, bukan tanya) |
| Memory panjang | checkpointer + store | `Session` + ekstensi DB | `memory/` (LanceDB, Qdrant) | `message_history` + store | `AgentMemory` (per run) | `memory/manager.py` | di app (Redis/Supermemory) |
| HITL | `interrupt` = jeda graph | `approvals.py` | tidak ada gerbang bawaan | `requires_approval` | tidak ada | `requires_confirmation` | `needsApproval` per tool |
| Streaming | `stream_mode` | `stream_events()` | callback/step event | `run_stream` | generator yield per step | `stream` event | `streamText` + `useChat` |

## Temuan per proyek

### 1. LangGraph (`3e3dbd4`)

- State: checkpointer menyimpan graph state per `thread_id`; docstring di `libs/checkpoint/langgraph/checkpoint/base/__init__.py:205-221` menyebut `config={"configurable": {"thread_id": "my-thread"}}` dan "reuse the same thread_id across invocations" untuk conversational memory. Backend siap pakai: `libs/checkpoint` (in-memory) dan `libs/checkpoint-postgres`.
- Tool registry: `ToolNode([...])` (`libs/prebuilt/langgraph/prebuilt/tool_node.py:696-797`); eksekusi per tool call, bukan prompt parsing.
- Loop: pregel loop dengan `recursion_limit` dari config; habis -> error jelas (`libs/langgraph/langgraph/pregel/main.py:2684`, `:3124-3126`), bukan diam.
- Hasil tool kosong/error: `handle_tool_errors` menangkap exception dan mengubahnya jadi `ToolMessage(status="error")` (`tool_node.py:771-797`, `:1033-1045`), sehingga model melihat kegagalan sebagai observasi dan bisa mencoba lain.
- Klarifikasi + HITL: `interrupt()` (`libs/langgraph/langgraph/types.py:983`) menjeda graph, resume lewat `Command(resume=...)` (`types.py:922-937`). Ini satu mekanisme untuk "tanya user" dan "minta approval".
- Memory: checkpointer (riwayat eksekusi) dipisah dari store (fakta jangka panjang).
- Streaming: `stream_mode` (`pregel/main.py:715`), termasuk `"messages"` dan `"tools"`.
- Pelajaran: thread_id = conversation id; interrupt = state machine yang bisa dilanjutkan, bukan timeout.

### 2. OpenAI Agents SDK (`6afdd47`)

- State: `Session` protocol dengan `get_items(limit)` / `add_items(items)` (`src/agents/memory/session.py:70-92`); implementasi SQLite/SQLAlchemy/Redis/Mongo ada di `src/agents/extensions/memory/`. Aplikasi memegang session, SDK hanya membaca/menulis.
- Tool registry: `@function_tool` menghasilkan `FunctionTool` dengan skema parameter; error function bisa diganti per tool (`src/agents/tool.py:749-799`).
- Loop: `max_turns` dengan default `DEFAULT_MAX_TURNS = 10` (`src/agents/run_config.py:45`), dipakai di `src/agents/run.py:288`; lewat batas -> `MaxTurnsExceeded`.
- Hasil tool kosong/error: `_failure_error_function` (`tool.py:550`) dan `maybe_invoke_function_tool_failure_error_function` (`tool.py:702`) mengubah exception jadi output tool, bukan 500.
- HITL: `src/agents/run_internal/approvals.py` plus contoh `examples/hosted_mcp/on_approval.py`; approval adalah bagian dari run state yang bisa di-resume.
- Lanjutan percakapan: `RunResult.to_input_list()` (`src/agents/result.py:496`) untuk menyambung turn berikutnya tanpa menyusun ulang riwayat manual.
- Streaming: `Runner.run_streamed` -> `stream_events()` (`result.py:661`, `:1005`).
- Pelajaran: transkrip adalah daftar item netral (message + tool call + tool output), bukan string.

### 3. CrewAI (`77237ae`)

- State: agent/crew menjalankan task dengan konteks; memori jangka panjang di modul `lib/crewai/src/crewai/memory/` dengan backend `storage/lancedb_storage.py` dan `storage/qdrant_edge_storage.py`, plus `analyze.py` / `recall_flow.py` untuk menulis dan mengambil memori.
- Tool registry: `tools/tool_usage.py` mem-parsing tool call dari model lalu mencocokkan ke tool yang terdaftar; hasil dipakai sebagai observasi.
- Loop + batas: `max_iter` default 25 (`lib/crewai/src/crewai/agents/agent_executor.py:227`), batas panggilan method `max_iter * 10` (`:278`), dan `handle_max_iterations_exceeded` (`:1628`).
- Hasil tool kosong/error: `ToolUsageError` (`tools/tool_usage.py:76`) dikembalikan sebagai hasil (`:139-167`), jadi model menerima teks error dan lanjut.
- Klarifikasi/HITL: tidak ada gerbang bawaan; desainnya mengandalkan task prompt dan observasi error.
- Streaming: event per step/tool (`events/types/tool_usage_events.py`), bukan token stream penuh.
- Pelajaran: batas iterasi ganda (step dan panggilan method) mencegah satu step membanjiri tool.

### 4. PydanticAI (`e0e2ff9`)

- State: `message_history` dioper ke run berikutnya (`pydantic_ai_slim/pydantic_ai/_agent_graph.py:380-431`); `conversation_id` bisa ikut di history (`:375-400`).
- Tool registry: deklaratif di agent/toolset; skema dari type hint.
- Loop + batas: `UsageLimits` dengan `request_limit = 50` (`.../usage.py:559`), `tool_calls_limit` (`:568`), `total_tokens_limit` (`:574`); melewati batas -> exception eksplisit (`:646-704`).
- Hasil tool kosong/error: `ModelRetry` mengirim pesan koreksi ke model dan menghitung retry (`_agent_graph.py:1072`, `:1420-1423`).
- Klarifikasi + HITL: `DeferredToolKind = Literal['approval', 'question', 'external']` (`_deferred.py:30-38`). `'question'` = model minta info ke user, `'approval'` = minta izin, `'external'` = dieksekusi di luar. Hasilnya dikirim balik lewat `DeferredToolResults`.
- Streaming: `run_stream` (`pydantic_ai_slim/pydantic_ai/agent/abstract.py:1061`).
- Pelajaran: satu tipe "deferred tool" menutup klarifikasi, approval, dan eksekusi eksternal tanpa menambah konsep baru.

### 5. smolagents (`474bb33`)

- State: `AgentMemory` berisi `TaskStep`/`ActionStep`/`PlanningStep` (`src/smolagents/memory.py:51-232`), di-reset per run.
- Tool registry: dict tool + `final_answer` otomatis (`src/smolagents/agents.py:402`), jadi model selalu punya jalan keluar.
- Loop + batas: `while not returned_final_answer and self.step_number <= max_steps` (`agents.py:546-547`), default `max_steps=20` (`:278-300`).
- Hasil tool kosong/error: error model dilog lalu iterasi lanjut; `final_answer_checks` memvalidasi jawaban final sebelum diterima (`:287-335`).
- Klarifikasi/HITL: tidak ada; interaksi hanya lewat observasi step.
- Streaming: generator yang yield step demi step (`agents.py:555-600`), UI bisa menampilkan progres berpikir.
- Pelajaran: `final_answer` sebagai tool wajib + validator jawaban final = penjaga anti-halusinasi murah.

### 6. Agno (`aee2876`)

- State: `AgentSession` menyimpan `session_id` dan daftar `runs` (`libs/agno/agno/session/agent.py:16-38`), dipersist lewat `libs/agno/agno/db/`.
- Riwayat yang diputar ulang dibatasi `num_history_runs` (default 3) dan `add_history_to_context` (`libs/agno/agno/agent/_messages.py:234-243`).
- Tool registry: tool + `tool_call_limit` opsional (`libs/agno/agno/agent/agent.py:199`).
- Hasil tool kosong/error: hasil tool masuk ke konteks run; eksekusi eksternal bisa ditandai `external_execution`.
- Klarifikasi + HITL: `requires_confirmation` dan `requires_user_input` per tool (`libs/agno/agno/agent/_tools.py:656-664`), dieksekusi sebagai run yang berhenti menunggu jawaban.
- Memory jangka panjang: `libs/agno/agno/memory/manager.py` (mis. `read_from_db`, `get_user_memories`), terpisah dari sesi.
- Streaming: event per run/tool di layer agent.
- Pelajaran: batasi jumlah run history yang diputar ulang supaya biaya per turn stabil.

### 7. Vercel AI SDK (`71aa4dd`)

- State: percakapan hidup di client (`UIMessage[]`), dikirim ulang tiap request; `packages/ai/src/ui/chat.ts` dan `ui/convert-to-model-messages.ts` mengubahnya jadi pesan model.
- Tool registry: `ToolSet` dengan skema zod; tool tanpa `execute` berarti dijalankan di client.
- Loop + batas: `ToolLoopAgent` berhenti saat tanpa tool call, saat tool tanpa `execute`, saat butuh approval, atau saat `stopWhen` terpenuhi; default `isStepCount(20)` (`packages/ai/src/agent/tool-loop-agent.ts:43-53`), dikonfigurasi lewat `stopWhen` (`agent/tool-loop-agent-settings.ts:101`).
- Hasil tool kosong/error: hasil tool (termasuk error) dikirim balik sebagai pesan tool lalu model memutuskan.
- HITL: `needsApproval` per tool atau `toolApproval`; `generate-text/resolve-tool-approval.ts:109-126` mengembalikan `{type:'user-approval'}` dan loop berhenti menunggu.
- Streaming: `streamText` (`packages/ai/src/generate-text/stream-text.ts`) + `useChat`/chat transport di `packages/ai/src/ui/`.
- Pelajaran: untuk UI chat, state di client + server stateless paling sederhana; tapi audit transkrip jadi tanggung jawab aplikasi.

## Pola yang berulang (yang relevan untuk kita)

1. Satu turn = daftar item: pesan user, pesan asisten (mungkin berisi tool call), hasil tool, pesan asisten final. Simpan apa adanya.
2. Batas iterasi adalah angka di config dan error-nya eksplisit ke user ("batas tercapai"), bukan jawaban palsu.
3. Error tool adalah data, bukan exception ke HTTP handler.
4. Klarifikasi = tool yang ditunda atau interrupt, bukan tebakan.
5. Approval = gerbang pada tool tertentu (biasanya yang menulis), bukan seluruh percakapan.
6. Validasi jawaban final (sitasi/checker) berjalan setelah loop, sebelum render.
7. Riwayat yang diputar ulang dibatasi jumlah turn, supaya biaya per turn tidak naik terus.

## Rekomendasi untuk KerjaKitaAI

### Pilihan: loop sendiri di app (opsi a)

Alasan singkat: 13 tool MCP sudah ada, datanya kecil (QA-REPORT F4: aman untuk ~50 baris bukti), deploy 1 worker, SDK `openai` sudah terpasang, dan kontrak sitasi kita sudah lebih ketat dari framework mana pun. Menambah LangGraph/PydanticAI berarti menambah dependency + konsep (graph, node, checkpoint) untuk masalah yang belum kita punya (branching multi-agent, durable resume lintas proses).

### Alur yang diusulkan

```mermaid
flowchart TD
  A["POST /assistant/ask (question, conversation_id, csrf)"] --> B["muat transkrip dari messages"]
  B --> C{"intent deterministik? (daftar/hitung orang)"}
  C -->|ya| D["jawab tanpa LLM, sitasi kosong"]
  C -->|tidak| E["LLM call: pesan + skema tools"]
  E --> F{"ada tool_calls?"}
  F -->|tidak| G["validasi jawaban: citation_ids subset hasil retrieval"]
  F -->|ya| H{"iterasi < 5?"}
  H -->|ya| I["jalankan tool repository/MCP, append hasil atau pesan error"]
  I --> E
  H -->|tidak| J["jawab best-effort + tandai 'batas iterasi'"]
  G --> K["simpan pesan asisten + sitasi"]
  J --> K
  D --> K
  K --> L["render partial + tombol follow-up"]
```

### Skema minimal (Postgres, tanpa ORM baru)

| Tabel | Kolom inti | Catatan |
| --- | --- | --- |
| `conversations` | `id`, `session_key` (hash session HR), `created_at`, `last_at` | `session_key` = kunci cookie session yang sudah ada; jangan simpan email |
| `messages` | `id`, `conversation_id`, `role`, `content`, `citations jsonb`, `tool_name`, `tool_args jsonb`, `source` (`llm`/`fallback`/`tool`), `created_at` | append-only; `source` menutup F5 |
| `tool_audit` (opsional, H3-7) | `message_id`, `tool`, `ms`, `ok` | untuk biaya dan debugging |

### Tool registry kecil

Satu dict di `app/services/assistant_tools.py`: nama -> (schema, fungsi). Isinya 8 tool baca yang sudah ada di MCP: `list_people`, `get_person`, `search_evidence`, `get_evidence`, `list_themes`, `list_alerts`, `list_development_plans`, `get_progress`. Tool tulis (`submit_evidence`, `propose_decision`, `submit_360_results`) tidak dipakai asisten sampai ada gerbang approval (H3-6).

Kontrak tiap tool: selalu mengembalikan `dict`/list JSON-able, maksimum ~20 baris, dan hasil kosong dikembalikan sebagai `{"result": [], "note": "tidak ada data"}` supaya model tidak menebak.

### Invariant wajib

1. Setiap klaim data harus punya `citation_ids` yang subset dari bukti hasil tool/retrieval; kalau tidak, jatuh ke jawaban kata kunci.
2. Tanpa bukti relevan, jawaban tetap "Tidak ada data pendukung...", tidak boleh disimpulkan model (prompt sudah begitu, pertahankan).
3. Batas keras per turn: maksimum 5 tool call dan 3 request model, timeout 30 detik per request (SDK sudah `timeout=30, max_retries=1`).
4. Hasil tool error/kosong dikirim balik ke model sebagai data, bukan 500; 500 hanya untuk kegagalan sistem.
5. Transkrip disimpan append-only per `conversation_id`; tidak ada UPDATE isi pesan.
6. Teks di dalam bukti tetap diperlakukan sebagai data, bukan instruksi (prompt anti-injeksi sekarang dipertahankan).
7. Biaya per turn dicatat (token masuk/keluar) dan turn ditolak kalau melewati plafon harian.

### Opsi (a) vs (b)

| Kriteria | (a) Loop sendiri di app | (b) LangGraph / PydanticAI |
| --- | --- | --- |
| Dependency baru | 0 (openai, psycopg, FastAPI sudah ada) | LangGraph + checkpoint, atau PydanticAI + model adapter |
| Ukuran kode | ~200-300 baris: loop, registry, persistence | ~80-150 baris agent, plus konfigurasi graph/state |
| Audit sitasi | Langsung: validator kita yang jalan setelah loop | Perlu adapter output + validator sendiri juga |
| Deploy 1 worker | Natural, state di Postgres | Perlu perhatian checkpointer/store (in-memory tidak cukup) |
| Multi-turn | Cukup: muat N pesan terakhir | Kuat: resume, interrupt, time travel |
| Klarifikasi/HITL | Tool "ask_user" sederhana atau form | Bawaan (deferred tool / interrupt) |
| Biaya belajar tim | Rendah | Sedang |
| Cocok kapan | Sekarang: 1 alur, 8 tool baca, 1 worker | Nanti: multi-agent, job panjang, butuh resume setelah restart |

## Tiket Horizon 3 (pecahan, bukan implementasi)

DAG, pemilik, dan kriteria selesai: [HORIZON-3.md](HORIZON-3.md).

| Tiket | Isi | Selesai bila |
| --- | --- | --- |
| H3-1 | Migrasi `003_conversations.sql`: tabel `conversations` + `messages` + index `(conversation_id, created_at)` | migrate jalan, tes insert/baca pesan lulus |
| H3-2 | `app/services/assistant_tools.py`: registry 8 tool baca di atas repository | unit test: tiap tool mengembalikan bentuk JSON dan hasil kosong yang jelas |
| H3-3 | Loop tool calling di `assistant.answer(question, history)` dengan batas 5 tool call / 3 request | tes mock: 0, 1, dan 5 iterasi; lewat batas menghasilkan jawaban bertanda |
| H3-4 | `/assistant/ask` menerima `conversation_id`, menyimpan transkrip, render riwayat + tombol follow-up | tes htmx: dua turn berbeda memakai conversation yang sama |
| H3-5 | Klarifikasi: tool `ask_user` atau output `clarify` yang merender pertanyaan lanjutan | tes: pertanyaan ambigu menghasilkan klarifikasi, bukan tebakan |
| H3-6 | Penjaga read-only: allowlist tool + audit tiap pemanggilan (HITL ditunda, tool tulis tidak diekspos) | panggilan tool tulis ditolak dan tidak menulis baris |
| H3-7 | Penanda sumber (F5), audit biaya per turn, job retensi 90 hari | `source` terisi, token tercatat, transkrip 91 hari terhapus |
| H3-8 | Gate QA: tes anti-bocor, sitasi subset, injeksi, plafon harian, plus perbaikan retrieval (F4) | seluruh tes baru hijau, tanpa 500 saat batas kena |

## Sumber

Semua tautan memakai commit yang dibaca, bukan branch bergerak.

- LangGraph: https://github.com/langchain-ai/langgraph/tree/3e3dbd4 (checkpoint `libs/checkpoint/langgraph/checkpoint/base/__init__.py`, tool node `libs/prebuilt/langgraph/prebuilt/tool_node.py`, loop `libs/langgraph/langgraph/pregel/main.py`, interrupt `libs/langgraph/langgraph/types.py`)
- OpenAI Agents SDK: https://github.com/openai/openai-agents-python/tree/6afdd47 (`src/agents/memory/session.py`, `src/agents/run.py`, `src/agents/run_config.py`, `src/agents/tool.py`, `src/agents/run_internal/approvals.py`)
- CrewAI: https://github.com/crewAIInc/crewAI/tree/77237ae (`lib/crewai/src/crewai/agents/agent_executor.py`, `lib/crewai/src/crewai/tools/tool_usage.py`, `lib/crewai/src/crewai/memory/`)
- PydanticAI: https://github.com/pydantic/pydantic-ai/tree/e0e2ff9 (`pydantic_ai_slim/pydantic_ai/_agent_graph.py`, `.../usage.py`, `.../_deferred.py`, `.../agent/abstract.py`)
- smolagents: https://github.com/huggingface/smolagents/tree/474bb33 (`src/smolagents/agents.py`, `src/smolagents/memory.py`)
- Agno: https://github.com/agno-agi/agno/tree/aee2876 (`libs/agno/agno/session/agent.py`, `libs/agno/agno/agent/_tools.py`, `libs/agno/agno/agent/_messages.py`, `libs/agno/agno/memory/manager.py`)
- Vercel AI SDK: https://github.com/vercel/ai/tree/71aa4dd (`packages/ai/src/agent/tool-loop-agent.ts`, `packages/ai/src/agent/tool-loop-agent-settings.ts`, `packages/ai/src/generate-text/resolve-tool-approval.ts`, `packages/ai/src/generate-text/stream-text.ts`, `packages/ai/src/ui/`)
- Popularitas: GitHub REST `/repos/{owner}/{repo}` (stargazers_count), diambil 2026-11-28.
- Konteks internal: `docs/QA-REPORT.md` (F1, F4, F5), `app/services/assistant.py`, `app/mcp_server.py` (13 tool).
