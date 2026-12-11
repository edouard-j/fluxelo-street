-- STREET · Supabase — a executer dans SQL Editor du projet (une seule fois)
-- 2 tables d'ecriture seule + 1 vue agregee lisible publiquement.

-- Parties jouées (compteur + statistiques)
create table if not exists street_events (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  mode text not null check (mode in ('duel', 'estim')),
  terr text not null default '',
  score real not null default 0,
  rounds smallint not null default 6,
  stars smallint not null default 0
);
alter table street_events enable row level security;
drop policy if exists insert_public on street_events;
create policy insert_public on street_events for insert to anon with check (true);
drop policy if exists select_public on street_events;
create policy select_public on street_events for select to anon using (true);
-- INSERT pour compter les parties ; SELECT ok aussi : les lignes ne sont que
-- des stats de jeu (mode/territoire/score), rien de personnel
grant insert, select on street_events to anon;

-- Suggestions des joueurs (lisibles uniquement via le dashboard Supabase)
create table if not exists street_suggestions (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  text text not null check (char_length(text) between 3 and 1200),
  ctx text not null default ''
);
alter table street_suggestions enable row level security;
drop policy if exists insert_public on street_suggestions;
create policy insert_public on street_suggestions for insert to anon with check (true);
-- pas de select : les suggestions ne se lisent que dans le dashboard
grant insert on street_suggestions to anon;

-- Vue agregee publique : seuls les totaux sortent, jamais le detail
create or replace view street_stats as
  select count(*)::int as games,
         round(avg(score::float / nullif(rounds, 0) * 6)::numeric, 1) as avg
  from street_events;
grant select on street_stats to anon;
