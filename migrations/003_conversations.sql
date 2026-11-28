-- Horizon 3: percakapan asisten (multi-turn + audit tool)
create table conversations (
  id uuid primary key default gen_random_uuid(),
  user_email text not null,
  created_at timestamptz not null default now(),
  last_message_at timestamptz not null default now()
);

create table messages (
  id bigint generated always as identity primary key,
  conversation_id uuid not null references conversations(id) on delete cascade,
  role text not null check (role in ('user', 'assistant', 'tool')),
  content jsonb not null,
  source text,
  prompt_tokens int,
  completion_tokens int,
  created_at timestamptz not null default now()
);

create index messages_conversation_idx on messages (conversation_id, id);
create index conversations_user_idx on conversations (user_email, last_message_at);
