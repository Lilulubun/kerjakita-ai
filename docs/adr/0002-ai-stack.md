# ADR-0002 — Model AI: push via router Bubunnn

Status: diterima 2026-11-28.

- Provider OpenAI-compatible: `https://router.bubunnn.studio/v1`, SDK `openai` Python.
- Model konstanta `push` (200k context, 64k output, tanpa axis effort).
- Terverifikasi 2026-11-28: chat completions, `json_object`, `json_schema` strict, function
  calling, tool-result loop, dan agent loop penuh dengan SDK 3.60.0.
- Jangan kirim `reasoning_effort`; pakai role `system` (bukan `developer`); abaikan
  `reasoning_content` dan field `model` respons (`lucif-claude`).
- Kunci hanya dari env `OPENAI_API_KEY`; tidak pernah di kode/log/repo.
