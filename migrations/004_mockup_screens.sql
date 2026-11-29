-- Mockup 9 layar baru (tiket 14-24, PRD V4 §7-§9, panduan §10/§12).
-- Isi migrasi diputuskan di tiket 17; skema 001 tidak disentuh.
-- Idempotent: semua perubahan memakai if not exists / guard.

-- (1) Tim/divisi pada people. Backfill data lama dari nama jabatan.
alter table people add column if not exists team text;
update people set team = r.name from roles r where r.id = people.role_id and people.team is null;

-- (2) Entitas program bersama level tim (tiket 17 butir 2; status pengembangan tiket 23).
create table if not exists programs (
  id serial primary key,
  title text not null,
  goal text,
  method text check (method in ('Pelatihan', 'Project', 'Coaching')),
  starts_on date,
  ends_on date,
  status text not null default 'Draf' check (status in ('Draf', 'disetujui', 'berjalan', 'selesai', 'dibatalkan')),
  success_indicator text,
  cycle_id int references cycles(id),
  created_by text not null default 'hr',
  created_at timestamptz not null default now()
);
create table if not exists program_participants (
  program_id int not null references programs(id) on delete cascade,
  person_id int not null references people(id) on delete cascade,
  primary key (program_id, person_id)
);
alter table plans add column if not exists program_id int references programs(id);

-- (3) Dampak + Prioritas + Kesiapan pada alerts (tiket 17 butir 3; matriks tiket 24).
-- Nilai diisi HR dengan alasan tercatat; sistem tidak menghitung skor prioritas (V4 §7).
alter table alerts add column if not exists impact text check (impact in ('rendah', 'sedang', 'tinggi'));
alter table alerts add column if not exists readiness text check (readiness in ('rendah', 'sedang', 'tinggi'));
alter table alerts add column if not exists priority text check (priority in ('rendah', 'sedang', 'tinggi'));
alter table alerts add column if not exists priority_reason text;
alter table alerts add column if not exists assessed_by text;

-- (4) Sentimen feedback per assessment (tiket 17 butir 4).
-- Diisi analyze.py dari klasifikasi aturan (sentiment_source='aturan'); AI/manual menyusul.
alter table assessments add column if not exists sentiment text check (sentiment in ('positif', 'netral', 'perlu perhatian'));
alter table assessments add column if not exists sentiment_source text check (sentiment_source in ('aturan', 'ai', 'manual'));

-- (5) Log aktivitas audit (tiket 17 butir 5; jejak audit mockup hlm 14).
create table if not exists audit_log (
  id serial primary key,
  actor text not null default 'hr',
  action text not null,
  entity_type text not null,
  entity_id int,
  detail jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create index if not exists audit_log_entity_idx on audit_log (entity_type, entity_id);

-- (6) Status + bukti + verifikasi per aktivitas (tiket 17 butir 6; rumus progres tiket 15).
-- plans adalah aktivitas: 4 baris IDP Ana = 4 aktivitas. status lama (closed/open/no_evidence)
-- tidak diubah; activity_status yang dipakai rumus progres.
alter table plans add column if not exists activity_status text not null default 'belum dimulai'
  check (activity_status in ('belum dimulai', 'berjalan', 'selesai menunggu verifikasi', 'selesai terverifikasi', 'dibatalkan'));
alter table plans add column if not exists verified_by text;
alter table plans add column if not exists verified_at timestamptz;
update plans set activity_status = 'selesai terverifikasi' where status = 'closed' and activity_status = 'belum dimulai';
create table if not exists plan_activity_evidence (
  id serial primary key,
  plan_id int not null references plans(id) on delete cascade,
  note text not null,
  evidence_id int references evidence(id),
  created_by text not null default 'hr',
  created_at timestamptz not null default now()
);

create index if not exists plans_program_idx on plans (program_id);
create index if not exists plans_activity_status_idx on plans (activity_status);
