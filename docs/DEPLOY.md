# Deploy — KerjaKitaAI di VPS (Dokploy, 1 aplikasi Compose / 2 service)

Target: VPS Tencent (1 GB RAM), Ubuntu, Dokploy terpasang. Satu aplikasi Compose:
`app` (FastAPI/uvicorn port 8000) + `db` (postgres:16-alpine, volume `dbdata`).

## 0. Urutan deploy (pasti, jangan dibalik)

Setiap deploy, jalankan berurutan:

1. Deploy aplikasi di Dokploy (build image + `docker compose up -d`). Container `db` harus
   `healthy` dulu; `app` menunggu lewat `depends_on: condition: service_healthy`.
2. **Migrate**: `docker compose run --rm app python -m migrations.migrate`.
3. **Seed (opsional, sekali per DB baru)**: `docker compose run --rm app python -m app.services.seed`.
4. **Healthz**: `curl -fsS https://kerjakita.<domain>/healthz` harus `{"ok":true}`.
5. **Smoke**: `BASE_URL=https://kerjakita.<domain> make smoke` (healthz + login + 6 route utama + /assistant).

Langkah 4 gagal berarti migrasi/DB belum benar; jangan lanjut ke langkah 5.
Langkah 5 butuh data seed (route detail memakai id 1) dan kredensial HR di env shell.

> **Peringatan `DATABASE_URL`:** di compose, host DB adalah `db`, bukan `127.0.0.1` atau
> `localhost`. Nilai lokal (`127.0.0.1:5433`) hanya untuk mesin dev dan akan gagal di VPS.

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
   Set `ENV=prod` di VPS: tanpa `SESSION_SECRET` terisi, container `app` sengaja gagal start
   (fail-fast, bukan diam-diam memakai secret default).
4. **Domains** -> Add Domain: host `kerjakita.<domain>`, container port `8000`,
   HTTPS via Let's Encrypt.
5. Deploy.

## 3. Env wajib

| Variabel | Wajib | Contoh / catatan |
|---|---|---|
| `DATABASE_URL` | ya | `postgresql://kerjakita:<password>@db:5432/kerjakita` — host **`db`**, bukan localhost |
| `ENV` | ya | `prod` di VPS. Dengan `ENV=prod`, app menolak start (`RuntimeError`) kalau `SESSION_SECRET` kosong; `dev` memakai default lokal |
| `SESSION_SECRET` | ya | string acak panjang, mis. `python -c "import secrets;print(secrets.token_urlsafe(48))"` |
| `HR_EMAIL` | ya | email HR untuk login aplikasi |
| `HR_PASSWORD` | ya | kata sandi HR (ganti dari default demo) |
| `OPENAI_BASE_URL` | ya | `https://router.bubunnn.studio/v1` |
| `OPENAI_API_KEY` | tidak | kunci router Bubunnn (isi lewat UI Dokploy, bukan repo). Kosong -> app tetap jalan, analisis pakai fallback deterministik |
| `AI_MODEL` | ya | `push` |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | ya | dipakai service `db`; samakan dengan `DATABASE_URL` |

Tanpa `OPENAI_API_KEY`, app tetap jalan: `/assistant` dan analisis memakai fallback
non-AI. Isi key hanya kalau jawaban AI sungguhan dibutuhkan saat demo.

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
BASE_URL=https://kerjakita.<domain> make smoke        # healthz + login + 6 route utama + /assistant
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
   docker compose exec -T db psql -U kerjakita -d kerjakita_restore -c 'select count(*) from people;'
   ```

2. Bandingkan jumlah baris tabel inti dengan produksi (`people`, `assessments`, `evidence`).
3. Hapus database uji: `docker compose exec -T db dropdb -U kerjakita kerjakita_restore`.

Restore penuh (produksi rusak): stop `app`, `pg_restore --clean --if-exists` ke `kerjakita`,
start `app`, lalu jalankan `make smoke` terhadap domain.

## 8. Catatan lokal

- DB pengembangan lokal: `postgresql://bubunnn@127.0.0.1:5433/kerjakita` (Postgres 18, trust).
  Compose tetap Postgres 16 sesuai keputusan stack.
- Mesin dev tidak punya Docker: validasi Dockerfile/compose dilakukan statis
  (`python -c "import yaml;yaml.safe_load(open('docker-compose.yml'))"`, `bash -n scripts/smoke.sh`).
  Build image nyata pertama terjadi di VPS/Dokploy.

## 9. Catatan Horizon 2

Tidak ada langkah deploy baru. Ringkasan:

- **Migrasi `002_themes_source.sql`**: jalan otomatis lewat perintah migrate yang sudah ada
  (`docker compose run --rm app python -m migrations.migrate`), karena `migrations/migrate.py`
  menerapkan semua `*.sql` yang belum tercatat di `schema_migrations`. Tidak ada perintah manual tambahan.
- **CSRF**: middleware + hidden `csrf_token` di semua form POST, tanpa env baru. Tidak ada yang perlu diset.
- **Login throttle**: opsional, default sudah aman. `LOGIN_THROTTLE_MAX` default `5` percobaan gagal,
  `LOGIN_THROTTLE_WINDOW` default `60` detik. Counter disimpan **in-memory per proses**, jadi budget
  terhitung per worker uvicorn (deploy ini 1 worker: aman). Reset saat container restart.
- **Compose (`docker-compose.yml`) dan `Dockerfile`**: tidak berubah; env wajib sama seperti §3.
- CI sekarang menjalankan `ruff check .` sebelum tes, jadi lint bersih ikut jadi syarat deploy.

## 10. Catatan Horizon 3 (percakapan + agent tool)

- **Migrasi `003_conversations.sql`**: jalan otomatis lewat `python -m migrations.migrate`
  (`docker compose run --rm app python -m migrations.migrate`). Tabel `conversations` + `messages`.
- **Cookie `kk_conversation`**: nilai `conversation_id.HMAC-SHA256` memakai `SESSION_SECRET`.
  Rotasi `SESSION_SECRET` otomatis membatalkan cookie lama (percakapan baru), tanpa error.
- **Env baru** (opsional, default aman):

  ```bash
  AGENT_MAX_TOOL_CALLS_PER_TURN=5   # maksimum panggilan tool baca per pertanyaan
  AGENT_MAX_REQUESTS_PER_TURN=3    # maksimum balasan model tanpa tool yang tidak bisa dipakai
  AGENT_DAILY_TURNS=60             # plafon pertanyaan user per email per hari (UTC)
  ```

- **Retensi 90 hari**: job harian via systemd (bukan di dalam container loop). Unit contoh ada di
  `deploy/kerjakita-retention.service` + `.timer` (asumsi repo di `/srv/kerjakita`, venv `.venv`,
  env dibaca dari `/srv/kerjakita/.env`; sesuaikan path bila beda):

  ```bash
  sudo cp deploy/kerjakita-retention.{service,timer} /etc/systemd/system/
  sudo systemctl daemon-reload
  sudo systemctl enable --now kerjakita-retention.timer
  systemctl list-timers kerjakita-retention.timer   # cek jadwal berikutnya
  journalctl -u kerjakita-retention.service         # log hasil purge
  ```

  CLI menghapus percakapan `created_at` lebih lama dari 90 hari; pesan ikut terhapus (`on delete cascade`).
  Uji manual tanpa jadwal: `make retention` (di host, sama seperti `make migrate`).
- **Analisis tema harian**: `deploy/kerjakita-analyze.service` + `.timer` (02:30) menjalankan `python -m app.services.analyze`
  (periode terbaru yang punya bukti). Analisis juga jalan otomatis setelah HR menyetujui impor. Tanpa `OPENAI_API_KEY`
  analisis tidak membuat tema (hanya klasifikasi sentimen aturan). Aktifkan seperti retensi:
  `sudo cp deploy/kerjakita-analyze.{service,timer} /etc/systemd/system/ && sudo systemctl enable --now kerjakita-analyze.timer`.
- **Tanpa dependency baru.** Tool agent hanya baca; tidak ada tool tulis yang terekspos.

## 10. Auto-deploy VPS

Cron tiap 2 menit: fetch main, bila ada commit baru, compose build + up + migrate. Build gagal = container lama tetap jalan.
