-- KerjaKitaAI Horizon 1 schema (Postgres 16+)
-- Graph as tables: adjacency via FKs + JSONB payloads, no graph database.

create table cycles (
  id serial primary key,
  label text not null unique,
  starts_on date not null,
  ends_on date not null
);

create table roles (
  id serial primary key,
  name text not null unique,
  bars jsonb not null default '[]'::jsonb
);

create table people (
  id serial primary key,
  name text not null,
  email text unique,
  role_id int not null references roles(id),
  manager_id int references people(id),
  hired_on date
);

create table indicators (
  id serial primary key,
  role_id int not null references roles(id),
  name text not null,
  target numeric,
  unit text,
  direction text not null default 'up' check (direction in ('up', 'down')),
  unique (role_id, name)
);

create table imports (
  id serial primary key,
  filename text not null,
  status text not null default 'staging' check (status in ('staging', 'approved', 'rejected')),
  mapping jsonb not null default '{}'::jsonb,
  row_count int not null default 0,
  uploaded_by text not null default 'hr',
  created_at timestamptz not null default now(),
  reviewed_at timestamptz
);

create table import_rows (
  id serial primary key,
  import_id int not null references imports(id) on delete cascade,
  payload jsonb not null,
  status text not null default 'pending' check (status in ('pending', 'accepted', 'rejected')),
  error text
);

create table assessments (
  id serial primary key,
  person_id int not null references people(id),
  cycle_id int not null references cycles(id),
  assessor_role text not null check (assessor_role in ('self', 'peer', 'manager', 'report')),
  ratings jsonb not null default '{}'::jsonb,
  feedback_text text,
  import_id int references imports(id),
  created_at timestamptz not null default now(),
  unique (person_id, cycle_id, assessor_role)
);

create table themes (
  id serial primary key,
  label text not null,
  kind text not null default 'pattern' check (kind in ('strength', 'risk', 'pattern')),
  summary text,
  confidence numeric,
  first_cycle_id int references cycles(id),
  unique (label, first_cycle_id)
);

create table evidence (
  id serial primary key,
  person_id int references people(id),
  cycle_id int references cycles(id),
  theme_id int references themes(id),
  quote text not null,
  source text not null default '360',
  assessor_role text,
  decision_id int,
  created_at timestamptz not null default now()
);

create table theme_evidence (
  theme_id int not null references themes(id) on delete cascade,
  evidence_id int not null references evidence(id) on delete cascade,
  primary key (theme_id, evidence_id)
);

create table alerts (
  id serial primary key,
  theme_id int not null references themes(id),
  cycle_id int not null references cycles(id),
  kind text not null check (kind in ('new', 'spike')),
  severity text not null default 'medium' check (severity in ('high', 'medium', 'low')),
  action text not null,
  status text not null default 'open' check (status in ('open', 'ack', 'dismissed')),
  created_at timestamptz not null default now()
);

create table plans (
  id serial primary key,
  person_id int not null references people(id),
  cycle_id int not null references cycles(id),
  item text not null,
  indicator_id int references indicators(id),
  status text not null default 'open' check (status in ('closed', 'open', 'no_evidence')),
  value_prev numeric,
  value_now numeric,
  due_on date
);

create table decisions (
  id serial primary key,
  person_id int references people(id),
  theme_id int references themes(id),
  title text not null,
  rationale text,
  decided_by text not null default 'hr',
  decided_at timestamptz not null default now()
);

create table agent_recipes (
  id serial primary key,
  title text not null,
  body text not null,
  sort int not null default 0
);

create table mcp_tokens (
  id serial primary key,
  customer text not null,
  token_hash text not null unique,
  scopes text[] not null default '{read}',
  expires_at timestamptz,
  revoked_at timestamptz,
  created_at timestamptz not null default now()
);

alter table evidence
  add constraint evidence_decision_fk foreign key (decision_id) references decisions(id);

create index assessments_person_cycle_idx on assessments (person_id, cycle_id);
create index evidence_person_idx on evidence (person_id);
create index evidence_theme_idx on evidence (theme_id);
create index alerts_status_idx on alerts (status, severity);
create index plans_person_idx on plans (person_id);
create index import_rows_import_idx on import_rows (import_id);
