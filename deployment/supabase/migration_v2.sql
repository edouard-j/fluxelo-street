-- STREET · Supabase v2 — compteur fiable, signalement photo, instrumentation,
-- statut interne des suggestions, verrouillage des lectures brutes.
-- Rejouable : executer en entier dans le SQL Editor.

-- ============ street_events = une ligne par PARTIE TERMINEE ============
alter table street_events
  add column if not exists game_id uuid,
  add column if not exists session_id uuid,
  add column if not exists is_test boolean not null default false,
  add column if not exists dur_ms int,
  add column if not exists map_uses smallint not null default 0;
alter table street_events drop constraint if exists street_events_game_id_key;
alter table street_events add constraint street_events_game_id_key unique (game_id);
-- la table brute ne doit plus etre lisible par la cle publique
drop policy if exists select_public on street_events;
revoke select on street_events from anon;

-- ============ street_game_events = journal fin (manches, carte, abandon) ====
create table if not exists street_game_events (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  session_id uuid,
  game_id uuid,
  type text not null check (type in ('game_started','round_completed','swap_used','game_abandoned')),
  terr text not null default '',
  mode text not null default '',
  round smallint,
  payload jsonb not null default '{}',
  is_test boolean not null default false
);
alter table street_game_events enable row level security;
drop policy if exists insert_public on street_game_events;
create policy insert_public on street_game_events for insert to anon with check (true);
grant insert on street_game_events to anon;

-- ============ street_photo_reports = signalements de photos ============
create table if not exists street_photo_reports (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  session_id uuid,
  game_id uuid,
  terr text not null default '',
  mode text not null default '',
  round smallint,
  side text not null check (side in ('a','b')),
  street_id text not null,
  street_name text not null default '',
  photo text not null,
  reason text not null check (reason in
    ('cadrage','lisibilite','emplacement','ambigue','doublon','technique','autre')),
  comment text not null default '' check (char_length(comment) <= 500),
  unique (session_id, game_id, photo)
);
alter table street_photo_reports enable row level security;
drop policy if exists insert_public on street_photo_reports;
create policy insert_public on street_photo_reports for insert to anon with check (true);
grant insert on street_photo_reports to anon;

-- ============ suggestions : champs structures + statut interne ============
alter table street_suggestions
  add column if not exists session_id uuid,
  add column if not exists terr text not null default '',
  add column if not exists mode text not null default '',
  add column if not exists score real,
  add column if not exists source text not null default '',
  add column if not exists status text not null default 'new'
    check (status in ('new','reviewed','planned','done','rejected'));
-- le statut reste interne : la cle publique n'insere que les colonnes clientes
revoke insert on street_suggestions from anon;
grant insert (text, ctx, session_id, terr, mode, score, source) on street_suggestions to anon;

-- ============ RPC : fin de partie atomique -> numero fiable ============
-- insertion idempotente (game_id unique) + compteur metier en un appel ;
-- SECURITY DEFINER car la table brute n'est plus lisible par anon.
create or replace function street_end_game(
  p_mode text, p_terr text, p_score real, p_rounds smallint, p_stars smallint,
  p_dur_ms int, p_map_uses smallint, p_game_id uuid, p_session_id uuid,
  p_is_test boolean
) returns int
language plpgsql security definer set search_path = public as $$
begin
  insert into street_events
    (mode, terr, score, rounds, stars, dur_ms, map_uses, game_id, session_id, is_test)
  values
    (left(coalesce(p_mode,'duel'),10), left(coalesce(p_terr,''),40),
     least(greatest(coalesce(p_score,0),0),24),
     least(greatest(coalesce(p_rounds,6),1),20),
     least(greatest(coalesce(p_stars,0),0),10),
     p_dur_ms, least(greatest(coalesce(p_map_uses,0),0),99),
     p_game_id, p_session_id, coalesce(p_is_test,false))
  on conflict (game_id) do nothing;
  return (select count(*)::int from street_events where not is_test);
end $$;
revoke all on function street_end_game(text,text,real,smallint,smallint,int,smallint,uuid,uuid,boolean) from public;
grant execute on function street_end_game(text,text,real,smallint,smallint,int,smallint,uuid,uuid,boolean) to anon;

-- ============ vue publique : agregats uniquement, tests exclus ============
drop view if exists street_stats;  -- les colonnes changent de place : drop, pas replace
create view street_stats as
  select count(*)::int as games,
         coalesce(sum(rounds),0)::int as rounds,
         count(distinct session_id)::int as players,
         round(avg(score::float / nullif(rounds,0) * 6)::numeric, 1) as avg
  from street_events where not is_test;
-- (grant select deja pose en v1 ; le poser ici rend le fichier autonome)
grant select on street_stats to anon;

-- ============ vues privees (dashboard uniquement : pas de grant anon) ======
create or replace view street_private_games as
  select terr, mode,
         count(*)::int as completed,
         round(avg(score / nullif(rounds,0) * 6)::numeric,2) as avg6,
         round(avg(dur_ms)/1000.0,0)::int as avg_sec,
         count(*) filter (where map_uses > 0)::int as map_games
  from street_events where not is_test
  group by terr, mode;

create or replace view street_private_completion as
  select mode, terr,
         count(*) filter (where type='game_started')::int as started,
         count(*) filter (where type='game_abandoned')::int as abandoned
  from street_game_events where not is_test
  group by mode, terr;

create or replace view street_private_rounds as
  select terr, mode, payload->>'tier' as tier,
         count(*)::int as n,
         round(avg((payload->>'good')::boolean::int)*100,0)::int as win_pct,
         round(avg((payload->>'map')::boolean::int)*100,0)::int as map_pct
  from street_game_events
  where type='round_completed' and not is_test
  group by terr, mode, payload->>'tier'
  order by mode, tier;

create or replace view street_private_duels as
  select payload->>'pair' as pair, payload->>'tier' as tier,
         count(*)::int as n,
         round(avg((payload->>'good')::boolean::int)*100,0)::int as win_pct
  from street_game_events
  where type='round_completed' and mode='duel' and not is_test
  group by 1,2 having count(*) >= 2 order by win_pct, n desc;

create or replace view street_private_estim as
  select payload->>'street' as street, payload->>'street_name' as street_name,
         count(*)::int as n,
         round(avg(abs((payload->>'guess')::int - (payload->>'band')::int))::numeric,2) as avg_band_err
  from street_game_events
  where type='round_completed' and mode='estim' and not is_test
  group by 1,2 order by avg_band_err desc;

create or replace view street_photo_report_summary as
  select r.photo, r.terr, max(r.street_name) as street_name,
         count(*)::int as reports,
         count(distinct r.session_id)::int as sessions,
         (select jsonb_object_agg(reason, c) from
            (select reason, count(*) c from street_photo_reports
             where photo = r.photo group by reason) z) as reasons,
         max(r.created_at) as last_report
  from street_photo_reports r
  group by r.photo, r.terr order by reports desc;

create or replace view street_suggestion_summary as
  select status, terr, count(*)::int as n, max(created_at) as last
  from street_suggestions group by status, terr;
