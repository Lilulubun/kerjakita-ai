-- Skala per indikator mengikuti Excel HR (mis. 1-10, 0-100). Baris lama: skala 1-5 (nilai bawaan).
alter table indicators add column if not exists scale_min numeric not null default 1;
alter table indicators add column if not exists scale_max numeric not null default 5;
