-- STREET · Supabase v4 — signalement photo simplifie (4 motifs), quarantaine
-- automatique, mesure « serious game » dans street_suggestions.
-- Rejouable : executer en entier dans le SQL Editor.

-- ============ signalement : 4 motifs + marqueur de test ===================
alter table street_photo_reports
  add column if not exists is_test boolean not null default false;
-- d'abord lever l'ancienne contrainte (sinon l'UPDATE ci-dessous est refuse
-- par l'ancien vocabulaire), puis replier les lignes existantes, puis poser
-- la nouvelle contrainte
alter table street_photo_reports drop constraint if exists street_photo_reports_reason_check;
update street_photo_reports set reason = case reason
    when 'cadrage' then 'mauvaise_photo'
    when 'lisibilite' then 'mauvaise_photo'
    when 'technique' then 'mauvaise_photo'
    when 'emplacement' then 'mauvais_endroit'
    when 'ambigue' then 'vue_trompeuse'
    when 'doublon' then 'autre'
    else 'autre' end
  where reason not in ('mauvaise_photo','mauvais_endroit','vue_trompeuse','autre');
alter table street_photo_reports add constraint street_photo_reports_reason_check
  check (reason in ('mauvaise_photo','mauvais_endroit','vue_trompeuse','autre'));

-- ============ quarantaine : vue agregee publique ==========================
-- Une photo signalee par >= 2 sessions distinctes (tests exclus) sort du
-- pool de jeu. Regles : chaque session ne compte qu'une fois ; aucune
-- suppression physique ; retirer le signalement en trop rehabilite la photo.
create or replace view street_photo_quarantine as
  select photo,
         count(distinct session_id)::int as sessions,
         count(*)::int as reports,
         max(created_at) as last_report
  from street_photo_reports
  where not is_test
  group by photo
  having count(distinct session_id) >= 2;
grant select on street_photo_quarantine to anon;

-- ============ question « serious game » dans street_suggestions ===========
-- sg = reponse a « STREET vous aide-t-il a mieux vous representer les niveaux
-- de trafic ? » ; le commentaire qualitatif reste dans text/source.
-- Une ligne = soit un texte libre, soit une reponse sg (pas les deux vides).
alter table street_suggestions
  add column if not exists sg text check (sg in ('yes','somewhat','not_really'));
alter table street_suggestions drop constraint if exists street_suggestions_text_check;
alter table street_suggestions add constraint street_suggestions_text_check
  check (char_length(text) <= 1200 and (char_length(text) >= 3 or sg is not null));
revoke insert on street_suggestions from anon;
grant insert (text, ctx, session_id, terr, mode, score, source, sg) on street_suggestions to anon;
