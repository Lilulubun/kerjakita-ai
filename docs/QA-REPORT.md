# QA Report — Horizon 1 (K5)

Branch: `build/qa`. DB: `postgresql://bubunnn@127.0.0.1:5433/kerjakita` (Postgres 18 lokal).
Tes: `tests/test_smoke.py`, `tests/test_security.py`, `tests/test_mcp.py` (fixture bersama: `tests/conftest.py`).

## Status tes terhadap kontrak

Terakhir jalan: `2a6282a` (scaffold K0) — K1/K2/K3/K4 belum merge, `build/horizon-1` == `main`.

| File | Hasil | Menunggu |
|---|---|---|
| `tests/test_smoke.py` | 3 passed, 9 skipped | K2 (`app/services/seed.py`) untuk 200 + 404, K3 untuk template layar |
| `tests/test_security.py` | 11 passed, 8 skipped | K2 (seed), K4 (`app/mcp_server.py`) untuk `issue_token` |
| `tests/test_mcp.py` | 5 skipped | K4 (`app/mcp_server.py`, mount `/mcp/v1`) |

`14 passed, 22 skipped` — nol gagal di scaffold. Skip bukan lulus: semuanya menunggu tiket lain dan akan jalan otomatis setelah merge.

### Yang sudah hijau (kontrak K0 terbukti)

- `/` tanpa sesi → `303 /login`; `POST /login` kredensial benar → `303 /`; salah → `401`.
- 7 route terlindungi + 3 `POST` impor tanpa sesi → `303 /login`; `POST /logout` membersihkan sesi.

### Yang belum bisa diverifikasi (menunggu merge)

1. 6 route utama 200 dengan data seed; 404 untuk person/tema/impor yang tidak ada (K2+K3).
2. Upload non-xlsx ditolak 400 tanpa menulis baris `imports` (K2). **Catatan Spec:** `app/views/imports.py` memanggil `stage_upload` tanpa menangkap `ValueError`, jadi penolakan berisiko jadi 500, bukan 400. Tes menuntut 400; kalau nanti merah, perbaikan ada di `app/views/imports.py` (pemilik Cindy) bukan di tes.
3. Token MCP tersimpan sebagai hash sha256 hex, bukan plaintext (K4).
4. 13 tool MCP + mount `/mcp/v1` + token invalid → 401/403 (K4).
5. Halaman orang tidak memuat identitas penilai, hanya `assessor_role` (K2+K3).

## Review dua sumbu `build/horizon-1`

Belum bisa dijalankan: branch `build/horizon-1` masih menunjuk commit scaffold yang sama dengan `main`
(`git log main..build/horizon-1` kosong; `build/backend`, `build/cto`, `build/frontend`, `build/devops` juga kosong).
Bagian ini diisi setelah K1–K4 merge: temuan per severity (Blocker / Major / Minor / Nit) + perintah bukti.

## Keputusan yang perlu Cindy

1. `app/views/imports.py`: tangkap `ValueError` dari `stage_upload` dan balas 400 dengan pesan jelas (trust boundary, bukan kosmetik). Saya tidak mengubah `app/**`.
2. Konfirmasi target status untuk upload non-xlsx: `400` (dipakai tes) atau `422`.
