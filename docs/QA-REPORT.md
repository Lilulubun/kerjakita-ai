# QA Report — Horizon 1 (K5)

Branch: `build/qa` · DB: `postgresql://bubunnn@127.0.0.1:5433/kerjakita` (Postgres 18 lokal)
Jalankan: `.venv/bin/python -m pytest -q` (`.venv` = symlink ke `../kerjakita-ai/.venv`)

Status terakhir: `17 passed, 32 skipped, 0 failed` di atas scaffold K0 (+ K1 belum merge ke branch ini).
Skip selalu berarti "menunggu tiket lain" dan hilang sendiri setelah merge; tidak ada tes yang dipaksa hijau.

## Cakupan tes

| File | Isi | Menunggu |
|---|---|---|
| `tests/conftest.py` | fixture client, sesi HR, seed K2, id nyata dari DB | K2 |
| `tests/test_smoke.py` | login (303/401), 4 route 200, 404 data tidak ada | K2, K3 |
| `tests/test_pages.py` | 6 route utama 200, 404 `/employees/999999` + `/themes/999999`, halaman orang tidak memuat nama penilai | K2, K3 |
| `tests/test_security.py` | 7 route + 3 POST tanpa sesi, upload non-xlsx 400 tanpa jejak, token MCP sha256, anonimitas penilai | K2, K4 |
| `tests/test_mcp.py` | 13 tool terdaftar, mount `/mcp/v1`, token invalid 401/403 | K4 |
| `tests/test_seed_counts.py` | seed idempoten: roles 3, people 12, cycles 2, assessments 96 | K2 |

## Status acceptance per tiket

Bukti dijalankan ulang oleh QA setelah merge; kolom "bukti" adalah perintah yang dipakai.

| Tiket | Acceptance | Status |
|---|---|---|
| K1 Infra | `bash -n scripts/smoke.sh`, compose valid, CI file valid | pending (branch `build/devops` belum merge ke `build/qa`) |
| K2 Data | seed 2x tidak duplikat, upload→approve menambah graph, reject tidak menyentuh graph | pending: `app/services/seed.py` + `imports.py` belum ada |
| K3 UI | 6 route utama 200, tanpa horizontal scroll 320px, graf lewat tombol, form upload bisa submit | pending: 8 template layar belum ada |
| K4 CTO | `analyze` jalan dengan/tanpa key, `pytest tests/test_ai.py`, MCP list 13 tool | pending: `app/ai.py`, `app/services/analyze.py`, `app/mcp_server.py` belum ada |
| K5 QA | `make check` hijau di `build/horizon-1`, report memuat status K1–K4 | tes siap, report kerangka siap |

## Review dua sumbu `build/horizon-1`

Belum dijalankan: `build/horizon-1` baru berisi scaffold + K1 + K5 (`git log main..build/horizon-1`).
Diisi setelah K1–K4 merge: **Standards** (konvensi repo, `GLOSSARY.md`, batas modul dalam, trust boundary keamanan, code smell Fowler) dan **Spec** (kecocokan acceptance tiket + perilaku eksternal di seam tes), dengan severity Blocker/Major/Minor/Nit dan perintah bukti.

## Temuan untuk pemilik file

1. **Backend (`app/services/imports.py`, K2)**: `stage_upload` wajib melempar `ValueError` dengan pesan jelas untuk file non-xlsx dan baris tanpa kolom inti, dan tidak boleh menulis baris `imports` sebelum validasi lolos. Tes `test_non_xlsx_upload_rejected` menuntut `400` dan jumlah `imports` tidak berubah.
2. **Cindy (`app/views/imports.py`)**: view memanggil `stage_upload` tanpa menangkap `ValueError`, sehingga penolakan validasi jadi `500`. Perlu `try/except ValueError` → `400` (atau `422`, lihat keputusan di bawah). QA tidak mengubah `app/**`.
3. **CTO (K4)**: `app/mcp_server.py` harus mengekspos instance FastMCP (nama modul: `mcp`, `server`, atau `mcp_server`) dan `issue_token(customer)` yang mengembalikan plaintext sekali pakai. Tes menyimpan plaintext itu dan memastikan tidak ada di tabel `mcp_tokens`.
4. **Frontend (K3)**: 8 template layar + `partials/` belum ada, semua tes 200/page skip. Halaman orang tidak boleh menampilkan nama penilai, cukup `assessor_role`.

## Keputusan yang perlu Cindy

1. Status HTTP upload non-xlsx: `400` (dipakai tes) atau `422`.
2. Perbaikan `app/views/imports.py` (tangkap `ValueError`) dikerjakan Cindy atau didelegasikan ke Backend.
