# Deploy — KerjaKitaAI di VPS (Dokploy, 1 aplikasi Compose / 2 service)

Target: VPS Tencent (1 GB RAM), Ubuntu, Dokploy terpasang. Satu aplikasi Compose:
`app` (FastAPI/uvicorn port 8000) + `db` (postgres:16-alpine, volume `dbdata`).

## 1. Prasyarat

- Dokploy jalan dan bisa diakses (biasanya `http://<IP-VPS>:3000`).
- Repo GitHub `Lilulubun/kerjakita-ai` (branch `main`) sudah terhubung ke Dokploy
  (Settings -> Git -> GitHub App / Deploy Key).
- Docker + compose v2 ada di VPS (Dokploy yang memasangnya).

## 2. Buat aplikasi

1. Dokploy -> **Create Application** -> **Compose**.
2. Nama: `kerjakita`. Provider: GitHub, repo `Lilulubun/kerjakita-ai`, branch `main`,
   Compose path: `docker-compose.yml`.
3. **Environment** — tempel isi `.env` (lihat tabel di bawah). Jangan taruh secret di repo.
4. **Domains** -> Add Domain: host `kerjakita.<domain>`, container port `8000`,
   HTTPS via Let's Encrypt.
5. Deploy.

## 3. Env wajib

| Variabel | Contoh / catatan |
|---|---|
| `DATABASE_URL` | `postgresql://kerjakita:<password>@db:5432/kerjakita` — host **`db`**, bukan localhost |
| `SESSION_SECRET` | string acak panjang, mis. `python -c "import secrets;print(secrets.token_urlsafe(48))"` |
| `HR_EMAIL` | email HR untuk login aplikasi |
| `HR_PASSWORD` | kata sandi HR (ganti dari default demo) |
| `OPENAI_BASE_URL` | `https://router.bubunnn.studio/v1` |
| `OPENAI_API_KEY` | kunci router Bubunnn (isi lewat UI Dokploy, bukan repo) |
| `AI_MODEL` | `push` |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | dipakai service `db`; samakan dengan `DATABASE_URL` |

Tanpa `OPENAI_API_KEY`, app tetap jalan dan analisis jatuh ke fallback deterministik.

## 4. Migrasi saat deploy

Skema tidak dijalankan otomatis oleh container. Setelah deploy pertama (dan setiap
deploy yang mengubah `migrations/`), jalankan satu kali dari tab **Terminal** Dokploy
di aplikasi, atau lewat SSH ke VPS:

```bash
docker compose -f docker-compose.yml run --rm app python -m migrations.migrate
docker compose -f docker-compose.yml run --rm app python -m app.services.seed   # opsional, data contoh
```

Dokploy juga bisa menyimpan ini sebagai **Command** di pengaturan aplikasi supaya
ikut jalan tiap deploy. Aman diulang: `migrations/migrate.py` mencatat versi di tabel
`schema_migrations`, `seed` idempoten.

## 5. Verifikasi setelah deploy

```bash
curl -fsS https://kerjakita.<domain>/healthz          # {"ok":true}
BASE_URL=https://kerjakita.<domain> make smoke        # healthz + login + 5 route
```

`scripts/smoke.sh` login memakai `HR_EMAIL`/`HR_PASSWORD` dari env shell; exit non-zero
kalau ada route yang gagal.

## 6. Backup

Backup harian dengan `pg_dump` (custom format, aman untuk restore selektif):

```bash
mkdir -p ~/backup/kerjakita
docker compose exec -T db pg_dump -U kerjakita -Fc kerjakita \
  > ~/backup/kerjakita/kerjakita-$(date +%F).dump
```

Cron harian 03:00, simpan 7 hari terakhir:

```bash
0 3 * * * docker compose exec -T db pg_dump -U kerjakita -Fc kerjakita \
  > ~/backup/kerjakita/kerjakita-$(date +\%F).dump && \
  find ~/backup/kerjakita -name '*.dump' -mtime +7 -delete
```

Salin keluar VPS minimal mingguan (`scp`/rclone). Volume `dbdata` saja bukan backup.

## 7. Restore drill (lakukan sebelum demo)

1. Ambil dump terakhir, restore ke database sementara di VPS:

   ```bash
   docker compose exec -T db createdb -U kerjakita kerjakita_restore
   docker compose exec -T db pg_restore -U kerjakita -d kerjakita_restore --clean --if-exists < dump.dump
   docker compose exec -T db psql -U kerjakita -d kerjakita_restore -c 'select count(*) from employees;'
   ```

2. Bandingkan jumlah baris tabel inti dengan produksi (`employees`, `assessments`, `evidence`).
3. Hapus database uji: `docker compose exec -T db dropdb -U kerjakita kerjakita_restore`.

Restore penuh (produksi rusak): stop `app`, `pg_restore --clean --if-exists` ke `kerjakita`,
start `app`, lalu jalankan `make smoke` terhadap domain.

## 8. Catatan lokal

- DB pengembangan lokal: `postgresql://bubunnn@127.0.0.1:5433/kerjakita` (Postgres 18, trust).
  Compose tetap Postgres 16 sesuai keputusan stack.
- Mesin dev tidak punya Docker: validasi Dockerfile/compose dilakukan statis
  (`python -c "import yaml;yaml.safe_load(open('docker-compose.yml'))"`, `bash -n scripts/smoke.sh`).
  Build image nyata pertama terjadi di VPS/Dokploy.
