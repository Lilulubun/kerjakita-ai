# Daftar tool MCP

- Type: wayfinder:research (AFK)
- Status: **closed (resolved 2026-11-27)** — resolution: usulan 13 tool + auth/scoping, lihat [temuan riset](./04-mcp-tool-list-findings.md). Bukan keputusan; keputusan final menjadi tiket [Keputusan daftar tool MCP final](./08-mcp-tool-list-decision.md).
- Blocked by: none

## Question

Tool MCP apa saja yang perlu diekspos KerjaKitaAI agar agent customer bisa mempelajari dan mem-patch MCP ini ke aplikasi HRIS custom mereka — dengan nama, input, output, dan output/alur mana yang dilayani tiap tool?

## Context

Positioning diputuskan 2026-11-27: aplikasi HRIS custom disambung lewat MCP kita yang dipelajari dan di-patch agent customer, dipandu copy prompt. Daftar tool ini adalah prasyarat isi copy prompt (tiket 05 terblokir oleh tiket ini). Model data yang harus dilayani tool-tool ini: orang → jabatan → target → indikator → bukti → penilai → keputusan (entity graph). Tool harus mendukung jalur data masuk (impor hasil 360: rating + kolom feedback tertulis) dan pembacaan (graph, profil, rekomendasi). Hasil tiket ini adalah USULAN daftar tool; keputusan finalnya menjadi tiket grilling susulan.
