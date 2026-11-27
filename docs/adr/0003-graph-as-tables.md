# ADR-0003 — Graph sebagai tabel Postgres

Status: diterima 2026-11-28.

- Neo4j butuh ±2 GB; VPS tersedia 1.283 MB. Graph dimodelkan sebagai tabel relasional
  (FK adjacency + JSONB) dengan query rekursif bila perlu.
- Layar default adalah daftar "jejak bukti"; graf hanya toggle sekunder (SVG dari query).
- Konsekuensi: join query lebih verbose, tetapi satu database, satu backup, tanpa service baru.
