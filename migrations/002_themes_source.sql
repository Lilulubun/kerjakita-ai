-- Horizon 2: bedakan tema manual dari tema hasil analisis.
alter table themes add column if not exists source text not null default 'manual';
update themes set source = 'analysis' where label like 'pola-%';
