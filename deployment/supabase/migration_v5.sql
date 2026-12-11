-- STREET · Supabase v5 — modèle « défi → bloc de 4 → session ».
-- Le KPI public devient le nombre de défis réellement répondus
-- (événements round_completed), plus les « parties » de 6 manches.
-- Rejouable : executer en entier dans le SQL Editor.

-- ============ sémantique des événements (street_game_events) ==============
-- type          sens
-- game_started  ouverture d'une session (une fois par session, pas par bloc)
-- round_completed  UN DÉFI répondu ; payload = {cy: bloc n°, k: rang dans le
--               bloc, n: rang global dans la session, tier, good, pts, map…}
-- cycle_completed  un bloc de CYCLE défis terminé ; payload = {cy, pts, good,
--               defis, mode}
-- session_ended « Voir mon bilan » : clôture ; payload = {defis, blocs, pts,
--               good, stars, dur_ms, map_uses, modes, villes}
-- swap_used     joker « autre rue » consommé dans un défi
-- game_abandoned (historique) — plus émis par la V3
--
-- game_id : réutilisé comme identifiant de SESSION (uuid par session jouée,
-- partagé entre blocs même après changement de ville ou de mode).
-- session_id : identifiant persistant par appareil (cohorte d'appareils).
-- round   : rang global du défi dans la session (n) pour round_completed ;
--           n° de bloc pour cycle_completed ; total de défis pour session_ended.

comment on column street_game_events.game_id is
  'V3 : identifiant de la session jouée (blocs de 4 défis), pas une partie fixe.';
comment on column street_game_events.round is
  'V3 : rang global du défi dans la session ; n° de bloc pour cycle_completed.';

-- ============ vue publique : le compteur affiché aux joueurs ==============
-- challenges = défis réellement répondus (toutes sessions, tests exclus).
-- games/rounds/avg conservés pour compatibilité (anciens clients + historique
-- street_events des parties 6 manches).
drop view if exists street_stats;
create view street_stats as
  select
    (select count(*)::int from street_game_events
      where type = 'round_completed' and not is_test) +
    coalesce((select sum(rounds) from street_events where not is_test), 0)::int
      as challenges,
    (select count(*)::int from street_game_events
      where type = 'session_ended' and not is_test) +
    (select count(*)::int from street_events where not is_test)
      as games,
    coalesce((select sum(rounds) from street_events where not is_test), 0)::int
      as rounds,
    (select count(distinct session_id) from street_game_events
      where not is_test)::int as players
  ;
grant select on street_stats to anon;

-- ============ vues privées légères (dashboard, pas de grant anon) =========
-- Sessions V3 uniquement : cycles complétés et durée par session.
create or replace view street_private_sessions as
  select game_id, min(terr) as terr,
         max(payload->>'modes') as modes, max(payload->>'villes') as villes,
         max((payload->>'defis')::int) as defis,
         max((payload->>'blocs')::int) as blocs,
         max((payload->>'pts')::float) as pts,
         round((max((payload->>'dur_ms')::float)/1000.0)::numeric, 0)::int as dur_sec
  from street_game_events
  where type = 'session_ended' and not is_test
  group by game_id;

-- Défis par bloc et par territoire (suivi du rythme « encore 4 »).
create or replace view street_private_cycles as
  select terr, payload->>'mode' as mode, (payload->>'cy')::int as bloc_n,
         count(*)::int as cycles,
         round(avg((payload->>'good')::numeric), 2) as avg_good
  from street_game_events
  where type = 'cycle_completed' and not is_test
  group by terr, payload->>'mode', (payload->>'cy')::int
  order by terr, bloc_n;
