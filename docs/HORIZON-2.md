# Horizon 2 — hardening pasca-demo

## Status

Selesai dan merge ke main (CI hijau):

| Tiket | Status | Bukti |
|---|---|---|
| H2-1 dedupe evidence | Selesai | tests/test_horizon2.py::test_approve_after_reject_keeps_single_evidence |
| H2-2 analyze atomik + source | Selesai | migrasi 002_themes_source.sql, tes tema manual bertahan |
| H2-3 MCP status + gap | Selesai | list_alerts('ngawur') -> invalid_status, get_progress punya gap + summary |
| H2-4 CSRF semua POST | Selesai | POST tanpa token 403, form memuat csrf_token, /mcp tidak terpengaruh |
| H2-5 login throttle | Selesai | 5 gagal -> 429, reset saat sukses, env LOGIN_THROTTLE_MAX |
| H2-6 seed netral 1-5 | Selesai | 12 orang fiktif, rating 1-5 |
| H2-7 lint | Selesai | ruff check . bersih, CI langkah Lint |
| H2-8 tes + review | Selesai | 80 tes hijau, smoke 10/10 |

Verifikasi akhir: pytest -q 80 passed, ruff check . bersih, scripts/smoke.sh 10/10, CI GitHub Actions hijau. Temuan major QA (M10 arah indikator) diperbaiki di a2b7787.

Basis: `bcfdac5`. Semua item berasal dari backlog QA (`docs/QA-REPORT.md` §5) plus residu R1.

## H2-1 Evidence tidak boleh ganda saat approve-setelah-reject (Backend)
- Approve ulang setelah reject tidak menambah baris `evidence` duplikat.
- Dedupe by (person_id, cycle_id, quote) di jalur impor.

## H2-2 Analyze aman untuk tema manual dan atomik (CTO)
- Migrasi `002_themes_source.sql`: kolom `themes.source` default `'manual'`.
- `analyze()` menandai tema hasilnya `source='analysis'`; hanya tema analysis tanpa bukti/keputusan yang diganti.
- Delete + insert dalam satu transaksi (`with connect()`).

## H2-3 MCP: validasi status alert dan gap progres (CTO)
- `list_alerts(status)` menolak status tak dikenal dengan `{"error":"invalid_status","allowed":[...]}`.
- `get_progress(person_id)` mengembalikan `gap` per rencana dan ringkasan jumlah item menggantung.
- Format error tool diseragamkan lewat satu helper.

## H2-4 CSRF untuk semua POST (CTO + Frontend)
- Middleware memastikan `request.session['csrf']` ada dan menolak POST tanpa token valid (403), kecuali `/mcp`.
- Semua form POST mengirim hidden `csrf_token` dari `request.session['csrf']`.

## H2-5 Login throttle (Backend)
- Maks 5 percobaan gagal per 60 detik per IP; percobaan ke-6 dibalas 429.
- Ambang dapat diatur lewat env (`LOGIN_THROTTLE_MAX`, `LOGIN_THROTTLE_WINDOW`).

## H2-6 Data contoh netral (Backend)
- Ganti nama tokoh publik dengan nama fiktif.
- Rating seed menyebar 1-5, bukan hanya 3-5.

## H2-7 Lint deterministik (DevOps)
- `pyproject.toml` berisi konfigurasi ruff; CI menjalankan `ruff check .` sebelum tes.
- Temuan lint yang ada diperbaiki tanpa mengubah perilaku.

## H2-8 Tes dan review (QA)
- `tests/test_horizon2.py` mengunci H2-1..H2-6.
- Review dua sumbu setelah semua merge, report diperbarui.

## Definition of done
- `pytest -q` hijau, `ruff check .` bersih, `scripts/smoke.sh` 10/10.
- `docs/QA-REPORT.md` memuat status Horizon 2.
- `main` dan CI hijau.
