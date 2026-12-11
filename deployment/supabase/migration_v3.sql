-- STREET · Supabase v3 — demandes de villes (« Et votre ville ? »).
-- Rejouable : executer en entier dans le SQL Editor.
--
-- Modele : UNE action = un soutien. Proposer une ville nouvelle = en etre le
-- premier soutien. Identite = code INSEE (jamais de texte libre) : le client
-- choisit dans l'autocomplete officiel geo.api.gouv.fr.

-- ============ street_city_requests = une ligne par (session, commune) ======
create table if not exists street_city_requests (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  session_id uuid not null,
  insee text not null check (insee ~ '^[0-9AB][0-9AB]?[0-9]{3}$'),
  name text not null check (char_length(name) between 1 and 80),
  dept text not null default '',
  is_test boolean not null default false,
  unique (session_id, insee)
);
alter table street_city_requests enable row level security;
drop policy if exists insert_public on street_city_requests;
create policy insert_public on street_city_requests for insert to anon with check (true);
-- pas de select : le brut n'est jamais lisible par la cle publique
grant insert on street_city_requests to anon;

-- ============ RPC : soutien atomique -> compteur metier fiable =============
-- Idempotente (unique session+insee) + plafond anti-remplissage par session ;
-- SECURITY DEFINER car la table brute n'est pas lisible par anon.
create or replace function street_support_city(
  p_insee text, p_name text, p_dept text, p_session_id uuid, p_is_test boolean
) returns int
language plpgsql security definer set search_path = public as $$
begin
  if p_session_id is not null
     and (select count(*) from street_city_requests
          where session_id = p_session_id) < 30 then
    insert into street_city_requests (session_id, insee, name, dept, is_test)
    values (p_session_id, left(coalesce(p_insee, ''), 5),
            left(coalesce(p_name, ''), 80), left(coalesce(p_dept, ''), 3),
            coalesce(p_is_test, false))
    on conflict (session_id, insee) do nothing;
  end if;
  return (select count(*)::int from street_city_requests
          where insee = p_insee and not is_test);
end $$;
revoke all on function street_support_city(text,text,text,uuid,boolean) from public;
grant execute on function street_support_city(text,text,text,uuid,boolean) to anon;

-- ============ vue publique : classement agrege uniquement ==================
create or replace view street_city_ranking as
  select insee, max(name) as name, max(dept) as dept,
         count(*)::int as supporters, min(created_at) as first_at
  from street_city_requests where not is_test
  group by insee
  order by supporters desc, first_at asc;
grant select on street_city_ranking to anon;
