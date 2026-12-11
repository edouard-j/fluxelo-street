/* STREET — un jeu Fluxelo pour se familiariser avec les volumes de trafic routier.
   Un « défi » = une question (duel VIS-À-VIS ou estimation LE JUSTE FLUX).
   Session ouverte : blocs de CYCLE défis, bilan de respiration, le joueur
   enchaîne tant qu'il veut puis consulte son bilan global.
   Mobile d'abord : la photo est le recto, une carte commune s'ouvre à la demande
   (pile empilée ~360–430 px, deux colonnes à partir de 900 px). */
(function () {
  "use strict";
  var G = window.STREET_GAME;
  var q = new URLSearchParams(location.search);

  // fonds de plan : meme fond pour un defi, aleatoire entre defis
  var TILES = [
    { url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png", attr: "&copy; OpenStreetMap contributors" },
    { url: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}", attr: "Esri, TomTom, Garmin, FAO, NOAA, USGS, &copy; OpenStreetMap contributors, and the GIS User Community" },
  ];
  var MAP_MAXZOOM = 15.5;
  /* Un bloc = CYCLE défis (4 par défaut, ?cycle=N pour tester).
     La session, elle, n'a pas de longueur fixe : le joueur décide. */
  var CYCLE = Math.max(1, parseInt(q.get("cycle") || q.get("rounds"), 10) ||
    (G.rules && (G.rules.cycle || G.rules.rounds)) || 4);
  var ACCENT = "#E1832F";
  try {
    ACCENT = getComputedStyle(document.documentElement)
      .getPropertyValue("--accent").trim() || ACCENT;
  } catch (e0) {}

  var els = {
    home: document.getElementById("home"),
    duel: document.getElementById("duel"),
    estim: document.getElementById("estim"),
    end: document.getElementById("end"),
    cvMore: document.getElementById("cv-more"),
    homeStats: document.getElementById("home-stats"),
    btnPlay: document.getElementById("btn-play"),
    btnEstim: document.getElementById("btn-estim"),
    hudRound: document.getElementById("hud-round"),
    hudScore: document.getElementById("hud-score"),
    hudTerr: document.getElementById("hud-terr"),
    hudTerrE: document.getElementById("hud-terr-e"),
    stack: document.getElementById("stack"),
    phA: document.getElementById("ph-a"),
    phB: document.getElementById("ph-b"),
    mapEl: document.getElementById("map"),
    bar: document.getElementById("bar"),
    ansA: document.getElementById("ans-a"),
    ansB: document.getElementById("ans-b"),
    tgl: document.getElementById("tgl"),
    verdict: document.getElementById("verdict"),
    verdictBadge: document.getElementById("verdict-badge"),
    why: document.getElementById("why"),
    tglV: document.getElementById("tgl-v"),
    btnNext: document.getElementById("btn-next"),
    hudRoundE: document.getElementById("hud-round-e"),
    hudScoreE: document.getElementById("hud-score-e"),
    stackE: document.getElementById("stack-e"),
    phE: document.getElementById("ph-e"),
    mapElE: document.getElementById("map-e"),
    tglE: document.getElementById("tgl-e"),
    bandsE: document.getElementById("estim-bands"),
    verdictE: document.getElementById("verdict-e"),
    verdictBadgeE: document.getElementById("verdict-badge-e"),
    btnNextE: document.getElementById("btn-next-e"),
    endScore: document.getElementById("end-score"),
    endRank: document.getElementById("end-rank"),
    endStats: document.getElementById("end-stats"),
    disc: document.getElementById("disc"),
    endGames: document.getElementById("end-games"),
    btnAgain: document.getElementById("btn-again"),
    btnHome: document.getElementById("btn-home"),
    btnCityE: document.getElementById("btn-city-e"),
    btnModeE: document.getElementById("btn-mode-e"),
    hudPips: document.getElementById("hud-pips"),
    hudPipsE: document.getElementById("hud-pips-e"),
    recap: document.getElementById("recap"),
    recKicker: document.getElementById("rec-kicker"),
    recScore: document.getElementById("rec-score"),
    recPips: document.getElementById("rec-pips"),
    recNote: document.getElementById("rec-note"),
    recSum: document.getElementById("rec-sum"),
    recCard: document.getElementById("rec-card"),
    recGo: document.getElementById("rec-go"),
    recCity: document.getElementById("rec-city"),
    recMode: document.getElementById("rec-mode"),
    recEnd: document.getElementById("rec-end"),
    sheet: document.getElementById("sheet"),
    sheetList: document.getElementById("sheet-list"),
    sheetClose: document.getElementById("sheet-close"),
    brandHome: document.getElementById("brand-home"),
    brandHomeE: document.getElementById("brand-home-e"),
    launch: document.getElementById("launch"),
    paneMode: document.getElementById("pane-mode"),
    paneTerr: document.getElementById("pane-terr"),
    pmode: document.getElementById("pmode"),
    pback: document.getElementById("pback"),
    terrList: document.getElementById("terr-list"),
    toast: document.getElementById("toast"),
    fb: document.getElementById("fb"),
    fbTitle: document.getElementById("fb-title"),
    fbSub: document.getElementById("fb-sub"),
    fbText: document.getElementById("fb-text"),
    fbCopy: document.getElementById("fb-copy"),
    fbClose: document.getElementById("fb-close"),
    fbLink: document.getElementById("fb-link"),
    rp: document.getElementById("rp"),
    rpName: document.getElementById("rp-name"),
    rpOpts: document.getElementById("rp-opts"),
    rpComment: document.getElementById("rp-comment"),
    rpSend: document.getElementById("rp-send"),
    rpClose: document.getElementById("rp-close"),

    cv: document.getElementById("cv"),
    cvOpen: document.getElementById("cv-open"),
    cvOpenS: document.getElementById("cv-open-s"),
    cvQ: document.getElementById("cv-q"),
    cvResults: document.getElementById("cv-results"),
    cvList: document.getElementById("cv-list"),
    cvClose: document.getElementById("cv-close"),
  };

  var state = { partie: [], round: 0, score: 0, mode: "duel", seen: [], rounds: [],
                mapUses: 0, reported: {}, exclude: {}, prebuilt: null };

  /* ---------- mini-BDD (Supabase PostgREST) : optionnelle, jamais bloquante ----------
     La cle anon est PUBLIQUE par design : les regles RLS la limitent a l'insertion.
     ?api=autre-url / ?key=autre-cle pour pointer un autre projet (dev/prod). */
  var SB_URL = (q.get("api") || "https://qmhtbbnxpydovafiuvka.supabase.co").replace(/\/$/, "");
  var SB_KEY = q.get("key") || "sb_publishable_qXbA6pqTgMurO6-WjeRXng_b_kUNPLE";
  var apiDown = SB_URL.indexOf("VOTRE") >= 0 || SB_KEY.indexOf("VOTRE") >= 0;  // non configure -> repli direct
  // soft=true : un endpoint optionnel absent (404) ne doit pas marquer l'API
  // entiere down — utilise pour la mecanique « Et votre ville ? ».
  function apiCall(path, method, body, minimal, soft) {
    if (apiDown) return Promise.reject("down");
    var ctl = new AbortController();
    var to = setTimeout(function () { ctl.abort(); }, 4500);
    return fetch(SB_URL + "/rest/v1/" + path, {
      method: method, signal: ctl.signal,
      headers: {
        "Content-Type": "application/json",
        apikey: SB_KEY,
        Authorization: "Bearer " + SB_KEY,
        Prefer: minimal ? "return=minimal" : "return=representation",
      },
      body: body ? JSON.stringify(body) : undefined,
    }).then(function (r) {
      clearTimeout(to);
      if (r.ok) return r.text().then(function (t) { return t ? JSON.parse(t) : null; });
      if (!soft && (r.status === 401 || r.status === 403 || r.status === 404)) apiDown = true;
      return Promise.reject(r.status);  // 400/409 = refus metier, l'API reste vivante
    }).catch(function (e) {
      if (!soft && typeof e !== "number") apiDown = true;  // panne reseau seulement
      throw e;
    });
  }

  /* ---------- identite anonyme + journal d'evenements ----------
     session_id : uuid local persistant par appareil (pas de fingerprinting) ;
     game_id : uuid de la SESSION de jeu (une session = N blocs de défis,
     peut traverser un changement de ville) -> l'API dedouble si double envoi. */
  function uid() {
    if (window.crypto && crypto.randomUUID) return crypto.randomUUID();
    return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, function (c) {
      var r = Math.random() * 16 | 0;
      return (c === "x" ? r : (r & 3 | 8)).toString(16);
    });
  }
  var SID = (function () {
    try {
      var s = localStorage.getItem("street_sid");
      if (!s) { s = uid(); localStorage.setItem("street_sid", s); }
      return s;
    } catch (e) { return uid(); }
  })();
  var IS_TEST = q.has("selftest") || q.has("auto") || q.has("enddemo") ||
                q.has("test") || q.has("sgdemo") || q.has("recapdemo");

  /* ---------- toast ephemere ---------- */
  var toastTimer = null;
  function toast(msg) {
    els.toast.textContent = msg;
    els.toast.classList.remove("hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { els.toast.classList.add("hidden"); }, 2600);
  }
  /* ---------- Session de jeu ----------
     Une session = succession de blocs de CYCLE défis, dans une ou plusieurs
     villes, dans un ou plusieurs modes. Persistée en sessionStorage : changer
     de ville navigue vers un autre artefact statique (nouvelle page), la
     session doit donc traverser le rechargement. Un chargement ordinaire ne
     lance jamais de défi — seule une action explicite démarre un bloc. */
  var SESS_KEY = "street_session";
  var SESS_IDLE = 30 * 60 * 1000;  // session oubliée après 30 min d'inactivité
  var sess = null;
  function sessNew() {
    return { v: 1, id: uid(), t0: Date.now(), t: Date.now(), test: IS_TEST,
             phase: "play", ended: false, mode: "duel", terr: G.terr,
             cy: 0, n: 0, pts: 0, good: 0, stars: 0, mapUses: 0,
             log: [], seen: {}, terrs: {}, cards: [] };
  }
  function sessSave() {
    if (!sess) return;
    sess.t = Date.now();
    try { sessionStorage.setItem(SESS_KEY, JSON.stringify(sess)); } catch (e) {}
  }
  function sessLoad() {
    var s = null;
    try { s = JSON.parse(sessionStorage.getItem(SESS_KEY) || "null"); } catch (e) {}
    if (!s || s.v !== 1 || !s.id || s.ended) return null;
    if (!!s.test !== IS_TEST) return null;              // test ≠ vraie session
    if (Date.now() - (s.t || 0) > SESS_IDLE) return null;
    if (!s.log) s.log = [];
    if (!s.seen) s.seen = {};
    if (!s.terrs) s.terrs = {};
    if (!s.cards) s.cards = [];
    return s;
  }
  function sessSeenIds() {
    var out = {}, list = (sess && sess.seen[G.terr]) || [];
    for (var i = 0; i < list.length; i++) out[list[i]] = 1;
    return out;
  }
  /* Compteur local de défis répondus (seuils serious game / encarts).
     Amorce : les anciennes « parties » comptaient 6 défis chacune. */
  function defisN() {
    var n = null;
    try { n = localStorage.getItem("street_defis_n"); } catch (e) {}
    if (n === null) {
      var g = 0;
      try { g = parseInt(localStorage.getItem("street_games_n") || "0", 10) || 0; } catch (e2) {}
      n = String(g * 6);
      try { localStorage.setItem("street_defis_n", n); } catch (e3) {}
    }
    return parseInt(n, 10) || 0;
  }
  function bumpDefis(k) {
    try { localStorage.setItem("street_defis_n", String(defisN() + k)); } catch (e) {}
  }
  function logEvent(type, round, payload) {
    apiCall("street_game_events", "POST", {
      session_id: SID, game_id: sess ? sess.id : null, type: type, terr: G.terr,
      mode: state.mode, round: round, payload: payload || {}, is_test: IS_TEST,
    }, true).catch(function () {});
  }
  /* Un défi répondu : cumul de session + événement + persistance.
     rec = {mode, good, pts, star, ids[], names[], tmja[], evt{…}} */
  function defiDone(rec) {
    if (!sess) return;
    sess.n += 1;
    sess.pts += rec.pts;
    if (rec.good) sess.good += 1;
    if (rec.star) sess.stars += 1;
    rec.cy = sess.cy;
    rec.k = state.round + 1;
    rec.n = sess.n;
    var seen = sess.seen[G.terr] = sess.seen[G.terr] || [];
    for (var i = 0; i < rec.ids.length; i++)
      if (seen.indexOf(rec.ids[i]) < 0) seen.push(rec.ids[i]);
    sess.log.push({
      cy: rec.cy, k: rec.k, n: rec.n, terr: G.terr, mode: rec.mode,
      tier: rec.evt && rec.evt.tier, good: rec.good, pts: rec.pts,
      star: !!rec.star, names: rec.names, tmja: rec.tmja, ids: rec.ids,
    });
    sess.phase = "play";
    sessSave();
    var ev = { cy: rec.cy, k: rec.k, n: rec.n };
    for (var k2 in rec.evt) ev[k2] = rec.evt[k2];
    logEvent("round_completed", sess.n, ev);
    if (!IS_TEST) bumpDefis(1);
  }

  // paliers Estimation : identiques aux reperes de fin de partie
  var BANDS = [[0, 2000], [2000, 5000], [5000, 10000], [10000, Infinity]];

  function fmt(v) { return Math.round(v).toLocaleString("fr-FR").replace(/\s/g, " "); }
  function fmtN(x) { return x >= 10 ? String(Math.round(x)) : x.toFixed(1).replace(".", ","); }
  function fmtRatio(r) { return "×" + r.toFixed(1).replace(".", ","); }
  function fmtX(x) { return "× " + (x >= 10 ? Math.round(x) : x.toFixed(1).replace(".", ",")); }
  function bandLabel(i) {
    if (i === 0) return "Moins de " + fmt(BANDS[0][1]);
    if (i === BANDS.length - 1) return "Plus de " + fmt(BANDS[i][0]);
    return fmt(BANDS[i][0]) + " à " + fmt(BANDS[i][1]);
  }
  function bandSentence(i) {
    if (i === 0) return "moins de " + fmt(BANDS[0][1]) + " véhicules par jour";
    if (i === BANDS.length - 1) return "plus de " + fmt(BANDS[i][0]) + " véhicules par jour";
    return "entre " + fmt(BANDS[i][0]) + " et " + fmt(BANDS[i][1]) + " véhicules par jour";
  }
  // « il passe un vehicule toutes les N secondes » — phrase complete et accordee
  function meanGap(tmja) {
    var s = 86400 / Math.max(1, tmja);
    if (s < 1) return "Soit plus d'un véhicule par seconde, en moyenne sur la journée.";
    if (s < 60) return "Soit un véhicule toutes les " + Math.round(s) + " secondes, en moyenne sur la journée.";
    if (s < 3600) return "Soit environ un véhicule toutes les " + Math.round(s / 60) + " minutes, en moyenne sur la journée.";
    return "Soit moins d'un véhicule par heure, en moyenne sur la journée.";
  }
  // prepositions de lieu propres par territoire (« à » vs « dans la », « de » vs « de la »)
  // G.terrprep (publie depuis le registre) etend/remplace la table de repli
  var TERR = {
    villefranche: { of: "de Villefranche-sur-Saône", in: "à Villefranche-sur-Saône" },
    lyon_metropole: { of: "de la Métropole de Lyon", in: "dans la Métropole de Lyon" },
    besancon: { of: "du Grand Besançon", in: "dans le Grand Besançon" },
    "limoges-metropole": { of: "de Limoges Métropole", in: "dans Limoges Métropole" },
  };
  if (G.terrprep) for (var tp in G.terrprep) TERR[tp] = G.terrprep[tp];
  function terrOf(key) {
    var t = TERR[key];
    if (t) return t.of;
    var lbl = key === G.terr ? G.territory : (((G.stats_cmp || {})[key] || {}).label || key);
    return "de " + lbl;
  }
  function terrInAt(key) {
    var t = TERR[key];
    if (t) return t.in;
    return "à " + (key === G.terr ? G.territory : (((G.stats_cmp || {})[key] || {}).label || key));
  }
  function shuffle(a) {
    a = a.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1)); var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }

  /* Rues recentes (localStorage) : evite de rejouer les memes rues a la suite.
     Memoire separee par territoire ET par mode (les ids se recoupent). */
  function recKey() { return "street_recent:" + G.terr + ":" + state.mode; }
  function recentIds() {
    try { return JSON.parse(localStorage.getItem(recKey()) || "[]"); } catch (e) { return []; }
  }
  function rememberPartie(ids2) {
    var cap = Math.min(60, Math.max(10, Math.round(Object.keys(G.streets).length * 0.6)));
    var ids = recentIds().concat(ids2);
    try { localStorage.setItem(recKey(), JSON.stringify(ids.slice(-cap))); } catch (e) {}
  }

  /* ---------- Quarantaine photo ----------
     Une photo signalee par >= 2 sessions distinctes sort du pool : la vue
     agregee publique est chargee une fois au demarrage (jamais d'appel par
     image), puis le corpus est filtre localement. Reversible cote serveur
     (vue, pas de suppression) ; les signalements d'une meme session ne
     comptent qu'une fois cote SQL. */
  var quar = {};  // photos exclues, indexees par URL (photo et lien Panoramax)
  function quarAdd(photo, plink) {
    if (photo) quar[photo] = true;
    if (plink) quar[plink] = true;
  }
  function isQuar(sec) { return !!sec && (quar[sec.photo] || (sec.plink && quar[sec.plink])); }
  apiCall("street_photo_quarantine?select=photo", "GET", null, false, true)
    .then(function (rows) {
      (Array.isArray(rows) ? rows : []).forEach(function (r) { quarAdd(r.photo); });
    }).catch(function () {});

  /* ---------- Construction d'une partie ----------
     Progression en « tiers » : entree accessible -> coeur melange -> final affute.
     Le label corpus (confirme/serre/surprise) est un instrument de selection,
     jamais une promesse d'experience humaine. */
  var TIER = { confirme: "evident", modere: "modere", serre: "serre", surprise: "surprise" };
  function tierOf(p) { return TIER[p.tier || p.label] || "evident"; }

  function tierPlan(n) {
    var last = Math.random() < 0.5 ? "serre" : "surprise";
    var cyc = ["modere", "serre", "modere", "surprise"];
    var mid = [];
    while (mid.length < n - 2) mid = mid.concat(cyc);
    mid = mid.slice(0, Math.max(0, n - 2));
    for (var t = 0; t < 40; t++) {
      var plan = ["evident"].concat(shuffle(mid), [last]);
      var ok = true;
      for (var i = 0; i + 1 < plan.length; i++)
        if (plan[i] === "surprise" && plan[i + 1] === "surprise") ok = false;
      if (ok) return plan;
    }
    return ["evident"].concat(mid, [last]);
  }

  /* Tirage d'une paire. Passes anti-repetition pour les longues sessions :
     0 = ni rue recente (localStorage) ni rue vue dans la session,
     1 = ignore « recente » seulement, 2 = ignore « vue en session » sauf les
     deux derniers blocs, 3 = unicite dans le bloc seulement. */
  function pickPair(tier, used, recent) {
    var order = [tier];
    if (tier === "serre") order.push("surprise", "modere");
    else if (tier === "surprise") order.push("serre", "modere");
    else if (tier === "modere") order.push("evident", "serre");
    else order.push("modere", "serre");
    var sessSeen = sessSeenIds();
    var recentBlocks = {};
    if (sess) {
      var lo = Math.max(0, sess.log.length - 2 * CYCLE);
      for (var li = lo; li < sess.log.length; li++) {
        var lr = sess.log[li];
        if (lr.terr !== G.terr || !lr.ids) continue;
        for (var lj = 0; lj < lr.ids.length; lj++) recentBlocks[lr.ids[lj]] = 1;
      }
    }
    for (var t = 0; t < order.length; t++) {
      for (var pass = 0; pass < 4; pass++) {
        var cand = shuffle(G.pairs.filter(function (p) {
          if (tierOf(p) !== order[t] || used[p.a] || used[p.b] ||
              isQuar(G.streets[p.a]) || isQuar(G.streets[p.b])) return false;
          if (pass === 0)
            return !recent[p.a] && !recent[p.b] && !sessSeen[p.a] && !sessSeen[p.b];
          if (pass === 1) return !sessSeen[p.a] && !sessSeen[p.b];
          if (pass === 2) return !recentBlocks[p.a] && !recentBlocks[p.b];
          return true;
        }));
        if (cand.length) return cand[0];
      }
    }
    return null;
  }

  function buildPartie() {
    var used = {}, recent = {};
    recentIds().forEach(function (id) { recent[id] = true; });
    var plan = tierPlan(CYCLE);
    var partie = [];
    for (var i = 0; i < plan.length; i++) {
      var p = pickPair(plan[i], used, recent);
      if (!p) break;
      used[p.a] = used[p.b] = true;
      partie.push(p);
    }
    return partie;
  }

  /* ---------- Panneau photo ---------- */
  var FLAG_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" ' +
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<path d="M5 21V4"/><path d="M5 4h12l-2.5 4L17 12H5"/></svg>';
  function setPh(el, sec, side, onpick) {
    el.className = "ph" + (side ? "" : " single");
    var rep = state.reported && state.reported[sec.photo];
    el.innerHTML =
      '<img src="' + sec.photo + '" alt="Photo de ' + sec.name + '">' +
      '<div class="ov"><div class="n">–</div><div class="u">véhicules / jour</div></div>' +
      '<button class="ph-report' + (rep ? " done" : "") +
        '" type="button" data-side="' + (side || "a") + '"' +
        (rep ? " disabled" : "") +
        ' onclick="event.stopPropagation();window._rp(this.dataset.side)">' +
        FLAG_SVG + '<span>' + (rep ? "Photo signalée ✓" : "La photo a un problème ?") + "</span></button>" +
      (sec.plink
        ? '<a class="cr" href="' + sec.plink + '" target="_blank" rel="noopener noreferrer" onclick="event.stopPropagation()">' + sec.credit + ' · Panoramax ↗</a>'
        : '<span class="cr">' + sec.credit + '</span>') +
      '<div class="nm">' +
        (side ? '<i class="bd ' + side + '">' + side.toUpperCase() + '</i>' : "") +
        '<span class="nmt">' + sec.name + '</span>' +
        '<span class="nmf">' + (sec.facts || "") + '</span>' +
      '</div>';
    var img = el.querySelector("img");
    img.onerror = function () {
      this.style.display = "none";
      el.style.background = "linear-gradient(135deg,#17354a,#0a1f2c)";
    };
    el.onclick = onpick ? function () { onpick(side); } : null;
  }

  function preloadNext() {
    var n = state.partie[state.round + 1];
    if (!n) return;
    (state.mode === "estim" ? [n] : [n.a, n.b]).forEach(function (id) {
      var im = new Image(); im.src = G.streets[id].photo;
    });
  }

  /* ---------- Carte commune, a la demande ---------- */
  var curMap = null, curEntries = null, mapRound = -1;

  function entriesFor() {
    if (state.mode === "estim") {
      return [{ sec: G.streets[state.partie[state.round]], badge: null, color: ACCENT }];
    }
    var p = state.partie[state.round];
    return [
      { sec: G.streets[p.a], badge: "a", color: ACCENT },
      { sec: G.streets[p.b], badge: "b", color: "#e9edf5" },
    ];
  }
  function stackEl() { return state.mode === "estim" ? els.stackE : els.stack; }
  function mapEl() { return state.mode === "estim" ? els.mapElE : els.mapEl; }
  function tglEls() { return state.mode === "estim" ? [els.tglE] : [els.tgl, els.tglV]; }
  function roundLocked() {
    return state.mode === "estim" ? els.bandsE.classList.contains("locked")
                                  : els.phA.classList.contains("locked");
  }

  var TGL_MAP = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 4 3 6.5v13L9 17l6 2.5L21 17V4l-6 2.5z"/><path d="M9 4v13"/><path d="M15 6.5v13.5"/></svg><span>Carte</span>';
  var TGL_PHOTO = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="6" width="18" height="14" rx="2"/><circle cx="12" cy="13" r="3.4"/><path d="M9 6l1.2-2h3.6L15 6"/></svg><span>Photos</span>';

  function addMapValues(m, entries) {
    entries.forEach(function (e) {
      L.marker([e.sec.lat, e.sec.lon], {
        icon: L.divIcon({
          className: "", interactive: false,
          html: '<div class="tt">' + fmt(e.sec.tmja) + " véh/j</div>",
          iconAnchor: [0, 0],
        }),
        interactive: false,
      }).addTo(m);
    });
  }

  function buildMap() {
    var t = TILES[Math.floor(Math.random() * TILES.length)];
    mapEl().classList.toggle("invert", t.url.indexOf("openstreetmap.org") >= 0);
    var m = L.map(mapEl(), {
      zoomControl: true, attributionControl: true, zoomSnap: 0.5,
      dragging: true, scrollWheelZoom: false, doubleClickZoom: true,
      boxZoom: false, keyboard: false, touchZoom: true,
    });
    m.attributionControl.setPrefix(false);
    L.tileLayer(t.url, { attribution: t.attr, maxZoom: 19 }).addTo(m);
    curEntries = entriesFor();
    curEntries.forEach(function (e) {
      var sec = e.sec;
      L.polyline(sec.line, { color: "#0b1224", weight: 11, opacity: 0.9 }).addTo(m);
      L.polyline(sec.line, { color: e.color, weight: 7, opacity: 1 }).addTo(m);
      if (e.badge) {
        L.marker([sec.lat, sec.lon], {
          icon: L.divIcon({ className: "", html: '<div class="mk ' + e.badge + '">' + e.badge.toUpperCase() + "</div>", iconSize: [26, 26], iconAnchor: [13, 13] }),
          interactive: false,
        }).addTo(m);
      }
      // repere photo unique : le gros point colore est a la position reelle de
      // capture (le point milieu de troncon suggerait un faux point de mesure),
      // le petit trait cyan indique la direction de visee
      if (sec.pico) {
        if (typeof sec.pcap === "number") {
          var rad = sec.pcap * Math.PI / 180;
          var dlat = 35 * Math.cos(rad) / 111320;
          var dlon = 35 * Math.sin(rad) / (111320 * Math.cos(sec.pico[0] * Math.PI / 180));
          L.polyline([sec.pico, [sec.pico[0] + dlat, sec.pico[1] + dlon]], { color: "#8fd8ff", weight: 3, opacity: 0.95 }).addTo(m);
        }
        L.circleMarker(sec.pico, { radius: 7, color: e.color, weight: 3, fillColor: "#fff", fillOpacity: 0.95 }).addTo(m);
      }
    });
    if (roundLocked()) addMapValues(m, curEntries);
    return m;
  }

  function setMapOpen(open) {
    var st = stackEl();
    if (open === st.classList.contains("map-on")) return;
    tglEls().forEach(function (b) { b.classList.remove("pulse"); });
    if (open) {
      state.mapSeen = true;
      st.classList.add("map-on");
      if (!state.mapThisRound && sess) {  // 1re consultation de la carte sur le défi
        state.mapThisRound = true;
        sess.mapUses = (sess.mapUses || 0) + 1;
        logEvent("swap_used", sess.n + 1, { cy: sess.cy, k: state.round + 1 });
      }
      if (!curMap || mapRound !== state.round) {
        if (curMap) { try { curMap.remove(); } catch (e) {} }
        curMap = buildMap();
        mapRound = state.round;
      }
      var m = curMap;
      setTimeout(function () {
        m.invalidateSize();
        var pts = [];
        curEntries.forEach(function (e) {
          (e.sec.line || []).forEach(function (pt) { pts.push(pt); });
          if (e.sec.pico) pts.push(e.sec.pico);
        });
        if (pts.length) m.fitBounds(L.latLngBounds(pts).pad(0.25), { maxZoom: MAP_MAXZOOM });
      }, 60);
    } else {
      st.classList.remove("map-on");
    }
    refreshTgl();
  }

  function closeMap(destroy) {
    stackEl().classList.remove("map-on");
    if (destroy && curMap) { try { curMap.remove(); } catch (e) {} curMap = null; mapRound = -1; }
    refreshTgl();
  }

  function refreshTgl() {
    var on = stackEl().classList.contains("map-on");
    var label = state.mode === "estim" ? "Photo" : "Photos";
    tglEls().forEach(function (b) {
      b.innerHTML = on ? TGL_PHOTO.replace(">Photos<", ">" + label + "<") : TGL_MAP;
      b.classList.toggle("on", on);
      b.setAttribute("aria-label", on ? "Revenir aux photos" : "Voir la carte");
    });
  }

  /* ---------- Signalement photo : 4 motifs, quelques secondes ---------- */
  var RP_REASONS = [
    ["mauvaise_photo", "Mauvaise photo"],
    ["mauvais_endroit", "Mauvais endroit"],
    ["vue_trompeuse", "Vue trompeuse"],
    ["autre", "Autre"],
  ];
  var rpSide = "a";
  function rpSec(side) {
    var p = state.partie[state.round];
    var id = state.mode === "estim" ? p : (side === "b" ? p.b : p.a);
    return { id: id, sec: G.streets[id] };
  }
  function rpOpen(side) {
    rpSide = side;
    var r = rpSec(side);
    els.rpName.textContent = r.sec.name;
    els.rpOpts.innerHTML = RP_REASONS.map(function (x, i) {
      return '<label class="rp-opt"><input type="radio" name="rp-r" value="' + x[0] +
             '"' + (i === 0 ? " checked" : "") + ">" + x[1] + "</label>";
    }).join("");
    els.rpComment.value = "";
    els.rpSend.disabled = false;
    els.rpSend.textContent = "Envoyer le signalement";
    els.rp.classList.remove("hidden");
  }
  window._rp = rpOpen;
  // apres un signalement, le defi ne continue pas avec le contenu signale :
  // exclusion de la photo (session + futurs tirages locaux) puis remplacement
  // automatique du defi — sans penalite pour le joueur
  function rpDone(r, swapped) {
    if (state.reported) state.reported[r.sec.photo] = true;
    quarAdd(r.sec.photo, r.sec.plink);
    if (state.exclude) state.exclude[r.id] = true;
    // le defi reste affiche (deja repondu ou sans rechange) : marquer la
    // photo sur place ; si le defi a ete remplace, le bouton a deja disparu
    if (!swapped) {
      var btn = stackEl().querySelector('.ph-report[data-side="' + rpSide + '"]');
      if (btn) { btn.innerHTML = FLAG_SVG + "<span>Photo signalée ✓</span>"; btn.classList.add("done"); btn.disabled = true; }
    }
    rpClose();
    toast(swapped ? "Merci, on change de rue." : "Merci pour le signalement !");
  }
  // remplace le defi courant par un contenu frais du meme niveau ;
  // repli : le defi reste jouable tel quel si rien n'est disponible
  function replaceRound() {
    var used = sessSeenIds(), recent = {};
    (state.seen || []).forEach(function (id) { used[id] = true; });
    if (state.exclude) for (var id in state.exclude) used[id] = true;
    recentIds().forEach(function (i2) { recent[i2] = true; });
    if (state.mode === "estim") {
      var band = bandOf(G.streets[state.partie[state.round]].tmja);
      var b = BANDS[band];
      var cand = shuffle(Object.keys(G.streets).filter(function (i3) {
        var t = G.streets[i3].tmja;
        return t >= b[0] && t < b[1] && !used[i3] && !isQuar(G.streets[i3]);
      }));
      if (!cand.length) cand = shuffle(Object.keys(G.streets).filter(function (i4) {
        return !used[i4] && !isQuar(G.streets[i4]);
      }));
      if (!cand.length) return false;
      state.partie[state.round] = cand[0];
      showEstimRound();
      return true;
    }
    var np = pickPair(tierOf(state.partie[state.round]), used, recent);
    if (!np) np = pickPair("evident", used, recent);
    if (!np) return false;
    state.partie[state.round] = np;
    showRound();
    return true;
  }
  function rpClose() { els.rp.classList.add("hidden"); }
  if (els.rpClose) els.rpClose.onclick = rpClose;
  if (els.rp) els.rp.onclick = function (ev) { if (ev.target === els.rp) rpClose(); };
  if (els.rpSend) els.rpSend.onclick = function () {
    var r = rpSec(rpSide);
    var reason = (els.rpOpts.querySelector("input:checked") || {}).value || "autre";
    var wasLocked = roundLocked();
    els.rpSend.disabled = true;
    apiCall("street_photo_reports", "POST", {
      session_id: SID, game_id: sess ? sess.id : null, terr: G.terr, mode: state.mode,
      round: state.round + 1, side: rpSide, street_id: r.id, street_name: r.sec.name,
      photo: r.sec.plink || r.sec.photo, reason: reason,
      comment: els.rpComment.value.trim().slice(0, 500),
      is_test: IS_TEST,
    }, true).then(function () {
      rpDone(r, !wasLocked && replaceRound());
    })
    .catch(function (e) {
      if (e === 409) return rpDone(r, !wasLocked && replaceRound());  // doublon serveur = deja signale
      els.rpSend.disabled = false;
      els.rpSend.textContent = "Échec — réessayez";
    });
  };

  /* ---------- « Pourquoi » : contrastes factuels uniquement ---------- */
  function firstWord(sec) { return (sec.name || "").trim().split(/\s+/)[0].toLowerCase(); }
  function cap(s) { return s.charAt(0).toUpperCase() + s.slice(1); }
  function isOneway(sec) { return !!sec.sens || (sec.facts || "").indexOf("sens unique") >= 0; }

  /* « Pourquoi » : UN contraste factuel, sans repeter le ratio du badge.
     Pas de repli generique — la ligne reste masquee s'il n'y a rien
     de pertinent a dire (le badge suffit, le chiffre est sur la photo) */
  function why(p, winner, loser) {
    var r = winner.tmja / Math.max(1, loser.tmja);
    var a = G.streets[p.a], b = G.streets[p.b];
    if (r >= 2) {
      // meme morphologie affichee, trafic tres different : le contraste le plus fort
      if (!isOneway(a) && !isOneway(b) && a.lanes && b.lanes && a.lanes === b.lanes &&
          a.v && b.v && a.v === b.v)
        return "Deux rues à <b>" + a.lanes + " voies, " + a.v + " km/h</b> — même apparence, trafic très différent.";
      if (!isOneway(loser) && winner.lanes && loser.lanes && winner.lanes < loser.lanes)
        return "<b>" + winner.lanes + " voie" + (winner.lanes > 1 ? "s" : "") + "</b> contre <b>" +
               loser.lanes + "</b> — la plus étroite porte le plus.";
      if (winner.v && loser.v && winner.v < loser.v)
        return "<b>" + winner.v + " km/h</b> contre <b>" + loser.v + " km/h</b> — la plus lente porte le plus.";
      var wO = isOneway(winner), lO = isOneway(loser);
      if (lO && !wO)
        return "<b>" + loser.name + "</b> est à sens unique, <b>" + winner.name + "</b> à double sens.";
      if (wO && !lO)
        return "<b>" + winner.name + "</b> circule à sens unique — et porte le plus.";
      var QUIET = { rue: 1, chemin: 1, impasse: 1, passage: 1, ruelle: 1, allée: 1, allee: 1, montée: 1, montee: 1, clos: 1 };
      var GRAND = { boulevard: 1, avenue: 1, cours: 1, quai: 1 };
      var w1 = firstWord(winner), w2 = firstWord(loser);
      if (QUIET[w1] && GRAND[w2])
        return "<b>" + cap(w1) + "</b> contre <b>" + w2 + "</b> — l'étiquette ne dit pas le trafic.";
    }
    return "";
  }

  function countUp(el, target, dur) {
    var t0 = performance.now();
    function tick(t) {
      var k = Math.min(1, Math.max(0, (t - t0) / dur));
      var e = 1 - Math.pow(1 - k, 3);
      el.textContent = fmt(target * e);
      if (k < 1) requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }

  /* ---------- Duel ---------- */
  function showRound() {
    var p = state.partie[state.round];
    state.mapThisRound = false;
    closeMap(true);
    els.verdict.classList.add("hidden");
    els.bar.classList.remove("hidden");
    els.hudRound.textContent = "Défi " + (state.round + 1) + " / " + CYCLE;
    renderPips(els.hudPips, state.rounds, state.round);
    els.hudScore.textContent = "Score " + String(sess ? sess.pts : state.score).replace(".", ",");
    // randomiser côté d'affichage
    var ids = Math.random() < 0.5 ? [p.a, p.b] : [p.b, p.a];
    p = { a: ids[0], b: ids[1], label: p.label, tier: p.tier };
    state.partie[state.round] = p;
    var sa = G.streets[p.a], sb = G.streets[p.b];
    setPh(els.phA, sa, "a", pick);
    setPh(els.phB, sb, "b", pick);
    els.ansA.innerHTML = "<i>A</i><span>" + sa.name + "</span>";
    els.ansB.innerHTML = "<i>B</i><span>" + sb.name + "</span>";
    refreshTgl();
    if (!state.mapSeen) els.tgl.classList.add("pulse");
    state.seen.push(p.a, p.b);
    preloadNext();
    if (q.get("map")) setMapOpen(true);
  }

  function pick(side) {
    var p = state.partie[state.round];
    if (!p || els.phA.classList.contains("locked")) return;
    var a = G.streets[p.a], b = G.streets[p.b];
    var winA = a.tmja >= b.tmja;
    var winSide = winA ? "a" : "b";
    var good = side === winSide;
    var ratio = Math.max(a.tmja, b.tmja) / Math.min(a.tmja, b.tmja);
    var tier = tierOf(p);
    var star = good && (tier === "serre" || tier === "surprise");
    var rec = { mode: "duel", good: good, star: star, pts: good ? 1 : 0,
                ids: [p.a, p.b], names: [a.name, b.name], tmja: [a.tmja, b.tmja],
                evt: { tier: tier, good: good, map: !!state.mapThisRound,
                       pair: p.a + "|" + p.b, ratio: Math.round(ratio * 10) / 10 } };
    state.rounds.push(rec);
    defiDone(rec);
    renderPips(els.hudPips, state.rounds, -1);
    var phs = { a: els.phA, b: els.phB };
    var instant = document.body.classList.contains("instant");

    // 1. figer le choix, repli de la carte si ouverte
    els.phA.classList.add("locked"); els.phB.classList.add("locked");
    phs[side].classList.add("picked");
    closeMap(false);

    // 2. révélation : gros chiffres sur les photos puis verdict
    setTimeout(function () {
      els.phA.classList.add("revealed"); els.phB.classList.add("revealed");
      if (instant) {
        els.phA.querySelector(".n").textContent = fmt(a.tmja);
        els.phB.querySelector(".n").textContent = fmt(b.tmja);
      } else {
        countUp(els.phA.querySelector(".n"), a.tmja, 650);
        countUp(els.phB.querySelector(".n"), b.tmja, 650);
      }
    }, instant ? 0 : 200);
    setTimeout(function () {
      phs[winSide].classList.add("winner");
      phs[winSide === "a" ? "b" : "a"].classList.add("loser");
      if (!good) phs[side].classList.add("wrong");  // le rouge reste sur le choix
      var winner = winA ? a : b;
      var loser = winA ? b : a;
      els.verdictBadge.className = "verdict-badge " + (good ? "good" : "bad");
      els.verdictBadge.innerHTML =
        (good ? (star ? 'Coup de maître <span class="star">★</span>' : "Bonne réponse !")
              : "Pas cette fois.") +
        ' <span class="ratio">' + fmtRatio(ratio) + "</span>";
      var w = why(p, winner, loser);
      els.why.innerHTML = w;
      els.why.classList.toggle("hidden", !w);
      els.bar.classList.add("hidden");
      els.verdict.classList.remove("hidden");
      if (good) state.score++;
      els.hudScore.textContent = "Score " + String(sess ? sess.pts : state.score).replace(".", ",");
      els.btnNext.textContent = (state.round === state.partie.length - 1 ? "Voir le bilan" : "Défi suivant") + " ↵";
      if (curMap) addMapValues(curMap, curEntries);
    }, instant ? 60 : 900);
  }

  /* ---------- Estimation : une rue, 4 paliers ---------- */
  function bandOf(tmja) {
    for (var i = 0; i < BANDS.length; i++)
      if (tmja >= BANDS[i][0] && tmja < BANDS[i][1]) return i;
    return BANDS.length - 1;
  }

  // une rue par palier puis melange ; pas de rue repetee dans le bloc, et
  // rues deja vues en session evitees tant que le corpus le permet (passe 2)
  function buildEstim() {
    var used = {}, recent = {}, sessSeen = sessSeenIds();
    recentIds().forEach(function (id) { recent[id] = true; });
    var ids = Object.keys(G.streets);
    var out = [];
    // passe 0 : une rue inédite par palier ; passe 1 : n'importe quel palier,
    // toujours inédite ; passe 2 : re-vues autorisées (petits corpus)
    for (var pass = 0; pass < 3 && out.length < CYCLE; pass++) {
      var bands = shuffle(BANDS.map(function (_, i) { return i; }));
      for (var x = 0; x < bands.length && out.length < CYCLE; x++) {
        var b = BANDS[bands[x]];
        var cand = shuffle(ids.filter(function (i) {
          var t = G.streets[i].tmja;
          if (used[i] || isQuar(G.streets[i])) return false;
          if (pass === 0 && (t < b[0] || t >= b[1])) return false;
          if (pass < 2 && (recent[i] || sessSeen[i])) return false;
          return true;
        }));
        if (cand.length) { used[cand[0]] = true; out.push(cand[0]); }
      }
    }
    return shuffle(out);
  }

  function showEstimRound() {
    var id = state.partie[state.round];
    var sec = G.streets[id];
    state.mapThisRound = false;
    closeMap(true);
    els.verdictE.classList.add("hidden");
    els.bandsE.classList.remove("hidden");
    els.bandsE.classList.remove("locked");
    els.hudRoundE.textContent = "Défi " + (state.round + 1) + " / " + CYCLE;
    renderPips(els.hudPipsE, state.rounds, state.round);
    els.hudScoreE.textContent = "Score " + String(sess ? sess.pts : state.score).replace(".", ",");
    setPh(els.phE, sec, null, null);
    els.bandsE.innerHTML = "";
    BANDS.forEach(function (b, i) {
      var btn = document.createElement("button");
      btn.className = "band-btn";
      btn.innerHTML = '<span class="band-num">' + (i + 1) + '</span>' + bandLabel(i);
      btn.onclick = function () { estimPick(i); };
      els.bandsE.appendChild(btn);
    });
    refreshTgl();
    state.seen.push(id);
    preloadNext();
    if (q.get("map")) setMapOpen(true);
  }

  function estimPick(i) {
    if (els.bandsE.classList.contains("locked")) return;
    var sec = G.streets[state.partie[state.round]];
    var good = bandOf(sec.tmja);
    var delta = Math.abs(i - good);
    var pts = delta === 0 ? 1 : delta === 1 ? 0.25 : 0;
    var rec = { mode: "estim", good: pts === 1, star: false, pts: pts,
                ids: [state.partie[state.round]], names: [sec.name], tmja: [sec.tmja],
                evt: { tier: "estim", good: pts === 1, map: !!state.mapThisRound,
                       street: state.partie[state.round], street_name: sec.name,
                       guess: i, band: good, pts: pts } };
    state.rounds.push(rec);
    defiDone(rec);
    renderPips(els.hudPipsE, state.rounds, -1);
    els.bandsE.classList.add("locked");
    var btns = els.bandsE.querySelectorAll(".band-btn");
    btns[good].classList.add("good");
    if (i !== good) btns[i].classList.add("bad");
    else btns[i].classList.add("picked");
    closeMap(false);
    var instant = document.body.classList.contains("instant");

    setTimeout(function () {
      els.phE.classList.add("revealed");
      if (instant) els.phE.querySelector(".n").textContent = fmt(sec.tmja);
      else countUp(els.phE.querySelector(".n"), sec.tmja, 650);
    }, instant ? 0 : 200);
    setTimeout(function () {
      els.verdictBadgeE.className = "verdict-badge " + (pts === 1 ? "good" : pts > 0 ? "mid" : "bad");
      els.verdictBadgeE.innerHTML =
        pts === 1 ? "Bonne estimation !"
          : pts > 0 ? "≈ Presque !<span class='vb-sub'>la tranche d'à côté — un quart de point</span>"
          : "Raté.";
      els.verdictE.classList.remove("hidden");
      state.score += pts;
      els.hudScoreE.textContent = "Score " + String(sess ? sess.pts : state.score).replace(".", ",");
      els.btnNextE.textContent = (state.round === state.partie.length - 1 ? "Voir le bilan" : "Défi suivant") + " ↵";
      if (curMap) addMapValues(curMap, curEntries);
    }, instant ? 60 : 900);
  }

  /* ---------- Bloc de défis : démarrage ----------
     Ouvre ou poursuit la session, puis lance un bloc de CYCLE défis.
     Appelé depuis l'accueil (choix ville), le bilan (« encore 4 »,
     changement de mode) ou l'arrivée ?mode= d'un autre artefact. */
  function startCycle(mode) {
    if (!sess || sess.ended) sess = sessLoad();
    if (!sess || sess.ended) {
      sess = sessNew();
      sess.mode = mode || "duel";
      logEvent("game_started", 0, { cycle: CYCLE });
    }
    sess.mode = mode || sess.mode || "duel";
    state.mode = sess.mode;
    document.title = "STREET — " + G.territory;
    sess.terr = G.terr;
    sess.terrs[G.terr] = G.territory;
    sess.cy += 1;
    sess.phase = "play";
    state.partie = (state.prebuilt && state.prebuilt.mode === state.mode)
      ? state.prebuilt.partie
      : (state.mode === "estim" ? buildEstim() : buildPartie());
    state.prebuilt = null;
    rememberPartie(state.mode === "estim" ? state.partie
      : state.partie.reduce(function (a, p) { return a.concat([p.a, p.b]); }, []));
    state.round = 0; state.score = 0; state.seen = []; state.rounds = [];
    state.mapUses = 0; state.reported = {}; state.exclude = {};
    sessSave();
    els.home.classList.add("hidden");
    els.end.classList.add("hidden");
    els.recap.classList.add("hidden");
    els.duel.classList.toggle("hidden", state.mode === "estim");
    els.estim.classList.toggle("hidden", state.mode !== "estim");
    if (state.mode === "estim") showEstimRound(); else showRound();
  }

  /* Pastilles du bloc : résultat affiché après révélation, jamais avant.
     .cur = défi en cours ; les pastilles du bilan portent un glyphe. */
  function renderPips(box, rounds, cur) {
    if (!box) return;
    var h = "";
    for (var i = 0; i < CYCLE; i++) {
      var r = rounds[i], cls = "pip", g = "";
      if (r) {
        cls += r.good ? " ok" : (r.pts > 0 ? " mid" : " ko");
        g = r.good ? "✓" : (r.pts > 0 ? "≈" : "✕");
      } else if (i === cur) {
        cls += " cur";
      }
      h += '<i class="' + cls + '">' + g + "</i>";
    }
    box.innerHTML = h;
  }

  /* ---------- Bilan de bloc : la respiration toutes les 4 défis ----------
     Pas une fin de partie : un score de bloc, un mot de ton, un encart,
     puis le choix — encore 4 défis / ville / mode / bilan global. */
  var REC_NOTES = {
    perfect: ["Bloc sans faute.", "Impeccable, du premier au dernier défi."],
    high: ["Les rues trompeuses ne vous ont pas eu.", "Presque un sans-faute."],
    mid: ["Des certitudes, des surprises.", "L'œil s'affine, défi après défi."],
    low: ["Les compteurs ont joué les trouble-fête.",
          "Bloc difficile — c'est aussi comme ça que l'œil se calibre."],
  };
  function recapNote() {
    var g = 0;
    state.rounds.forEach(function (r) { if (r.good) g++; });
    var ratio = state.rounds.length ? g / state.rounds.length : 0;
    var kind = ratio >= 1 ? "perfect" : ratio >= 0.75 ? "high" : ratio >= 0.4 ? "mid" : "low";
    var memo = endMemo();
    var note = pickFresh(REC_NOTES[kind], "recnote", memo);
    saveEndMemo(memo);
    return note;
  }

  function showRecap() {
    if (!sess) return;
    sess.phase = "recap";
    logEvent("cycle_completed", sess.cy, {
      cy: sess.cy, pts: Math.round(state.score * 100) / 100,
      good: state.rounds.filter(function (r) { return r.good; }).length,
      defis: state.rounds.length, mode: state.mode,
    });
    closeMap(true);
    // préparer le bloc suivant (même mode) : « encore 4 » démarre sans attendre
    try {
      state.prebuilt = { mode: state.mode,
        partie: state.mode === "estim" ? buildEstim() : buildPartie() };
      var np = state.prebuilt.partie[0];
      if (np !== undefined) {
        var ids = state.mode === "estim" ? [np] : [np.a, np.b];
        ids.forEach(function (id) {
          if (G.streets[id]) { var im = new Image(); im.src = G.streets[id].photo; }
        });
      }
    } catch (e) { state.prebuilt = null; }
    els.duel.classList.add("hidden");
    els.estim.classList.add("hidden");
    els.end.classList.add("hidden");
    var n0 = sess.n - state.rounds.length + 1;
    els.recKicker.textContent = "Défis " + n0 + " à " + sess.n;
    els.recScore.innerHTML = String(state.score).replace(".", ",") +
      "<span class='rec-of'> / " + state.rounds.length + "</span>";
    renderPips(els.recPips, state.rounds, -1);
    els.recNote.textContent = recapNote();
    if (els.recGo) els.recGo.textContent = "Encore " + CYCLE + " défis";
    if (sess.n > state.rounds.length) {
      els.recSum.textContent = "Session : " + sess.n + " défis · " + sess.good +
        " bonne" + (sess.good > 1 ? "s" : "") + " réponse" + (sess.good > 1 ? "s" : "");
      els.recSum.classList.remove("hidden");
    } else {
      els.recSum.classList.add("hidden");
    }
    renderCards(els.recCard, pickCards(3, false));
    sessSave();
    els.recap.classList.remove("hidden");
  }

  /* ---------- Fin de partie : moteur éditorial ----------

     Raconte : performance -> une decouverte -> rejouer -> lien Fluxelo discret.
     Une seule decouverte a la fois ; variantes anti-repetition (localStorage). */

  var RANKS = [
    { min: 1,    titles: ["Maître de l'asphalte", "Sans-faute sur la chaussée", "Rien ne vous échappe"] },
    { min: 0.75, titles: ["Œil de lynx", "Flair d'enquêteur", "Instinct de terrain"] },
    { min: 0.5,  titles: ["Lecteur de rue", "Boussole urbaine", "Regard affûté"] },
    { min: 0.25, titles: ["Apprenti de l'asphalte", "Encore du kilométrage"] },
    { min: 0,    titles: ["En reconnaissance", "Premier kilomètre"] },
  ];
  var KICKERS = [
    "Pendant que vous jouiez", "Le chiffre à retenir", "Votre ville en un chiffre",
    "Ce que disent les rues", "À retenir",
  ];
  function endMemo() {
    try { return JSON.parse(localStorage.getItem("street_endmemo:" + G.terr) || "{}"); } catch (e) { return {}; }
  }
  function saveEndMemo(m) {
    try { localStorage.setItem("street_endmemo:" + G.terr, JSON.stringify(m)); } catch (e) {}
  }
  // tirage sans repeter la formulation de la fin precedente
  function pickFresh(list, key, memo, idOf) {
    idOf = idOf || function (x) { return x; };
    var pool = list.filter(function (x) { return idOf(x) !== memo[key]; });
    if (!pool.length) pool = list;
    var x = pool[Math.floor(Math.random() * pool.length)];
    memo[key] = idOf(x);
    return x;
  }

  // faits « intuition » : pas de statistique du corpus, mais des reperes qui
  // aident vraiment a regarder le prochain défi autrement
  var INTUITION_FACTS = [
    { id: "instant", figure: "",
      text: "Une photo montre <em>un instant</em>. Le chiffre du jeu compte une journée entière, en moyenne sur l'année.",
      comment: "Une rue calme sur le cliché peut être chargée à 18 h." },
    { id: "fonction", figure: "",
      text: "Deux rues qui se ressemblent peuvent porter des trafics <em>très différents</em>.",
      comment: "La fonction de la route compte souvent plus que sa largeur." },
    { id: "trompeur", figure: "",
      text: "L'apparence est parfois trompeuse : une petite rue de passage peut dépasser un boulevard résidentiel.",
      comment: "C'est précisément l'intuition que STREET entraîne." },
    { id: "journee", figure: "24 h",
      text: "de trafic ramenées à un seul chiffre — la pointe du matin comme le creux de la nuit.",
      comment: "Le TMJA lisse toute la journée, pas seulement ce qu'on voit." },
  ];

  // decouvertes : une seule est montree ; chacune est calculee sur les vraies stats
  function buildDiscoveries(ctx) {
    var out = INTUITION_FACTS.slice(), s = G.stats;
    if (s && s.bands) {
      var big = s.bands[s.bands.length - 1], calme = s.bands[0];
      out.push({ id: "conc", figure: big.km_pct + " %",
        text: "des kilomètres de route " + terrOf(G.terr) + " portent <em>" + big.traf_pct + " %</em> de tout le trafic.",
        comment: "L'essentiel du trafic tient sur quelques grandes routes." });
      out.push({ id: "calme", figure: calme.km_pct + " %",
        text: "des kilomètres de route " + terrOf(G.terr) + " voient passer moins de <em>" + fmt(2000) + " véhicules par jour</em>.",
        comment: "La plupart du réseau est calme — le gros trafic est l'exception." });
      if (s.km10 > 0) out.push({ id: "km10", figure: s.km10 + " km",
        text: "de routes " + terrOf(G.terr) + " dépassent <em>" + fmt(10000) + " véhicules par jour</em>, sur " + s.km + " km au total.",
        comment: meanGap(10000) });
      if (s.km3 > 0) out.push({ id: "km3", figure: s.km3 + " km",
        text: "de routes sur " + s.km + " km " + terrOf(G.terr) + " dépassent <em>" + fmt(3000) + " véhicules par jour</em>.",
        comment: "Un chiffre à garder en tête quand vous jouez." });
      if (s.med) out.push({ id: "med", figure: fmt(s.med),
        text: "véhicules par jour ou moins : c'est le cas de la moitié des kilomètres de route " + terrOf(G.terr) + ".",
        comment: "Un kilomètre de route sur deux passe sous ce seuil." });
      if (s.vmax) out.push({ id: "vmax", figure: fmt(s.vmax),
        text: "véhicules par jour sur la route la plus fréquentée " + terrOf(G.terr) + ".",
        comment: meanGap(s.vmax) });
    }
    if (ctx.ampl >= 6) out.push({ id: "ampl", figure: fmtN(ctx.ampl) + " fois",
      text: "plus de véhicules sur la rue la plus chargée de votre partie que sur la plus calme (" + fmt(ctx.tmax) + " contre " + fmt(ctx.tmin) + " par jour).",
      comment: "Même ville, deux mondes." });
    if (ctx.maxSec) out.push({ id: "record", figure: fmt(ctx.tmax),
      text: "véhicules par jour sur <em>" + ctx.maxSec.name + "</em>, la rue la plus chargée de votre partie.",
      comment: meanGap(ctx.tmax) });
    if (ctx.minSec && ctx.tmin <= 2000) out.push({ id: "silence", figure: fmt(ctx.tmin),
      text: "véhicules par jour seulement sur <em>" + ctx.minSec.name + "</em>, la plus calme de votre partie.",
      comment: meanGap(ctx.tmin) });
    var cmp = G.stats_cmp || {}, other = Object.keys(cmp)[0];
    if (other && cmp[other]) {
      var o = cmp[other];
      if (s && o.km10 > 0 && s.km10 > 0) {
        var x = o.km10 / s.km10;
        if (x >= 1.3) out.push({ id: "cmp", figure: fmtN(x) + " fois",
          text: "plus de kilomètres de routes à plus de " + fmt(10000) + " véhicules par jour " + terrInAt(other) + " qu'" + terrInAt(G.terr) + ".",
          comment: "Ici, le trafic reste à taille humaine." });
        else if (x <= 0.77) out.push({ id: "cmp", figure: fmtN(1 / x) + " fois",
          text: "moins de kilomètres de routes très fréquentées " + terrInAt(other) + " que " + terrInAt(G.terr) + ".",
          comment: "Même jeu, autre échelle." });
      }
    }
    if (ctx.mode === "duel" && ctx.surpTot > 0) out.push({ id: "surp",
      figure: ctx.surpWin + "/" + ctx.surpTot,
      text: "duel" + (ctx.surpTot > 1 ? "s" : "") + " piégeux gagné" + (ctx.surpTot > 1 ? "s" : "") +
            " — ceux où les apparences trompent.",
      comment: ctx.surpWin === ctx.surpTot ? "Elles n'ont pas réussi à vous tromper."
        : ctx.surpWin === 0 ? "Elles ont fait mouche — c'est pour ça qu'on joue."
        : "Une partie déjouée, une partie apprise." });
    if (ctx.mode === "duel" && ctx.serreTot > 0) out.push({ id: "serre",
      figure: ctx.serreWin + "/" + ctx.serreTot,
      text: "duel" + (ctx.serreTot > 1 ? "s" : "") + " serré" + (ctx.serreTot > 1 ? "s" : "") +
            " gagné" + (ctx.serreTot > 1 ? "s" : "") + " (moins de deux fois plus de trafic d'écart).",
      comment: ctx.serreWin === ctx.serreTot ? "Dans les marges fines, votre œil a parlé."
        : "À ce niveau d'écart, même les pros hésitent." });
    return out;
  }

  /* ---------- Question « serious game » ----------
     Mesure occasionnelle de l'hypothese produit : STREET developpe-t-il une
     intuition des niveaux de trafic ? Regles : jamais avant 8 défis cumulés,
     ~30 % des bilans globaux éligibles, une seule sollicitation par session,
     plus jamais apres une reponse ; tests exclus. */
  function sgDone() {
    try { return !!localStorage.getItem("street_sg_done"); } catch (e) { return false; }
  }
  function sgShow() {
    if (q.get("sgdemo")) return true;  // hook de demo (marque test, sans ecriture)
    return !IS_TEST && sess && !sess.sgAsked && !sgDone() &&
           defisN() >= 8 && Math.random() < 0.3;
  }
  function renderSg() {
    if (sess) { sess.sgAsked = true; sessSave(); }
    els.disc.innerHTML =
      '<div class="disc-kicker">Une question en passant</div>' +
      '<div class="sg-q">STREET vous aide-t-il à mieux vous représenter les niveaux de trafic&nbsp;?</div>' +
      '<div class="sg-opts">' +
        '<button class="sg-opt" type="button" data-sg="yes">Oui</button>' +
        '<button class="sg-opt" type="button" data-sg="somewhat">Un peu</button>' +
        '<button class="sg-opt" type="button" data-sg="not_really">Pas vraiment</button>' +
      '</div>';
    els.disc.classList.remove("hidden");
  }
  els.disc.addEventListener("click", function (ev) {
    var b = ev.target.closest ? ev.target.closest(".sg-opt") : null;
    if (!b) return;
    try { localStorage.setItem("street_sg_done", "1"); } catch (e) {}
    apiCall("street_suggestions", "POST", {
      text: "", sg: b.dataset.sg,
      ctx: "STREET · " + G.territory + " · " + (state.mode === "estim" ? "LE JUSTE FLUX" : "VIS-À-VIS"),
      session_id: SID, terr: G.terr, mode: state.mode,
      score: sess ? Math.round(sess.pts * 100) / 100 : null, source: "sg",
    }, true).catch(function () {});
    els.disc.innerHTML =
      '<div class="sg-thanks">Merci&nbsp;! ' +
      '<button class="fb-open" type="button" data-fb-sg>Comment pourrait-on faire mieux&nbsp;? →</button></div>';
  });

  /* ---------- Encarts pédagogiques ----------
     Affichés au bilan de bloc (toutes les 4 défis) et au bilan global.
     Contenus : TMJA / comptage / lecture / données / faits calculés sur la
     session / Fluxelo (utile, pas promo) / feedback rare.
     Règles de rotation : jamais deux fois le même encart dans la session ni
     la même famille d'affilée, pas de contenu Fluxelo au premier bilan ni
     plus d'un sur les 3 derniers, feedback seulement après 8 défis. */
  var CARDS = [
    { id: "tmja-def", kind: "tmja", kick: "Le TMJA, c'est quoi ?",
      fig: "Trafic moyen journalier annuel",
      text: "Le nombre moyen de véhicules qui passent chaque jour sur une rue, les deux sens confondus, lissé sur toute l'année.",
      comment: "C'est le chiffre que STREET vous fait deviner.",
      link: { href: "comprendre.html#tmja", label: "Comprendre le trafic routier" } },
    { id: "tmja-sec", kind: "tmja", kick: "Un repère d'échelle",
      fig: "10 000 ≈ 1 véhicule / 9 s",
      text: "10 000 véhicules par jour, c'est un passage toutes les 9 secondes en moyenne sur 24 h. À 2 000, un véhicule toutes les 43 secondes.",
      comment: "La moyenne lisse : aux heures de pointe, c'est bien plus dense." },
    { id: "tmja-paliers", kind: "tmja", kick: "Trois ordres de grandeur",
      fig: "2 000 · 10 000",
      text: "Sous 2 000 véh/j : rue plutôt calme. Entre 2 000 et 10 000 : rue de liaison. Au-delà de 10 000 : axe structurant.",
      comment: "Ce sont aussi les paliers du mode LE JUSTE FLUX." },
    { id: "tmja-lisse", kind: "tmja", kick: "Une moyenne qui lisse",
      text: "Le TMJA moyenne toute l'année, jour et nuit, semaine et week-end. Une rue vide un dimanche peut être chargée le mardi à 8 h.",
      comment: "Ne jugez jamais une rue sur une seule photo." },
    { id: "cmp-avatar", kind: "comptage", kick: "Comment on compte",
      fig: "Capteurs permanents",
      text: "Des boucles installées dans la chaussée comptent les véhicules en continu, toute l'année, sur les grands axes.",
      comment: "L'observatoire Avatar du Cerema publie ces mesures.",
      link: { href: "https://avatar.cerema.fr", label: "avatar.cerema.fr" } },
    { id: "cmp-ponctuel", kind: "comptage", kick: "Comment on compte",
      fig: "Quelques jours de comptage",
      text: "Sur les autres rues, on pose un radar ou un tube pneumatique quelques jours, puis on ramène le chiffre à une moyenne annuelle.",
      comment: "Poser un capteur sur chaque rue est impossible : il faut estimer." },
    { id: "cmp-fcd", kind: "comptage", kick: "Comment on compte",
      fig: "Traces GPS redressées",
      text: "Les traces des véhicules connectés couvrent tout le réseau mais ne voient qu'une partie du parc : on les redresse grâce aux comptages.",
      comment: "C'est le principe à l'œuvre dans les données de ce jeu.",
      link: { href: "comprendre.html", label: "En savoir plus" } },
    { id: "lec-palier", kind: "lecture", kick: "Lire les chiffres",
      text: "Un TMJA est une estimation, pas un compteur. C'est pour ça que STREET vous fait raisonner par paliers plutôt qu'au véhicule près.",
      comment: "L'ordre de grandeur compte plus que la valeur exacte." },
    { id: "lec-proche", kind: "lecture", kick: "Lire les chiffres",
      text: "Deux rues à 8 000 et 9 000 véh/j ne se départagent pas vraiment : l'incertitude de l'estimation dépasse l'écart.",
      comment: "Méfiez-vous des classements trop précis." },
    { id: "lec-deuxsens", kind: "lecture", kick: "Lire les chiffres",
      text: "Le TMJA additionne les deux sens de circulation : le chiffre décrit la rue entière, pas un seul flux.",
      comment: "Sur une rue à sens unique, tout passe dans la même direction." },
    { id: "dat-pano", kind: "donnees", kick: "D'où viennent les photos ?",
      fig: "Panoramax",
      text: "Les rues sont photographiées par des contributeurs de Panoramax, le street-view libre et collaboratif. Photos de moins de 3 ans.",
      comment: "Le crédit sur chaque photo renvoie à son auteur.",
      link: { href: "https://panoramax.fr", label: "panoramax.fr" } },
    { id: "dat-cadrage", kind: "donnees", kick: "D'où viennent les photos ?",
      text: "Les images sont des photos 360° recadrées dans le sens de la rue : ce que vous voyez est la rue, pas un montage.",
      comment: "La photo donne une perception — pas une mesure du trafic." },
    { id: "dat-corpus", kind: "donnees", kick: "Le terrain de jeu",
      fig: Object.keys(G.streets).length + " rues",
      text: "sélectionnées " + terrOf(G.terr) + ", chacune avec sa photo Panoramax et son estimation de trafic.",
      comment: "Choisies pour la diversité de leurs trafics." },
    { id: "fx-role", kind: "fluxelo", kick: "Fluxelo",
      fig: "Estimer là où personne ne compte",
      text: "Fluxelo estime les volumes de trafic sur tout un territoire, y compris sur les rues où aucun compteur n'a jamais été posé.",
      comment: "L'offre Data & Mobilité de setec international.",
      link: { href: "https://fluxelo.fr/?utm_source=street&utm_medium=referral&utm_campaign=street&utm_content=card", label: "fluxelo.fr" } },
    { id: "fx-usage", kind: "fluxelo", kick: "À quoi ça sert ?",
      text: "Ces données servent à dimensionner un aménagement, comparer des scénarios, mesurer l'effet d'un projet ou prioriser des comptages.",
      comment: "Les mêmes ordres de grandeur que vous apprenez à lire ici.",
      link: { href: "https://fluxelo.fr/?utm_source=street&utm_medium=referral&utm_campaign=street&utm_content=card", label: "fluxelo.fr" } },
    { id: "fb-cta", kind: "fb", kick: "Votre avis compte",
      text: "Une idée pour que STREET aide mieux à comprendre le trafic routier ?",
      comment: "Un message suffit — ça fait vraiment évoluer le jeu.",
      fb: true },
  ];
  var CARD_W = { corpus: 4, tmja: 4, comptage: 3, lecture: 3, donnees: 2, fluxelo: 1, fb: 1 };
  var INTUITION_KIND = { instant: 1, fonction: 1, trompeur: 1, journee: 1 };

  /* contexte « ce qui s'est vraiment passé » sur TOUTE la session */
  function endCtx() {
    var ctx = { r: 0, n: sess ? sess.n : 0, mode: "mix", surpTot: 0, surpWin: 0,
                serreTot: 0, serreWin: 0, minLose: null, estExact: 0, estHalf: 0,
                tmin: Infinity, tmax: 0, minSec: null, maxSec: null, ampl: 1 };
    var modes = {};
    (sess ? sess.log : []).forEach(function (l) {
      modes[l.mode] = (modes[l.mode] || 0) + 1;
      var tmin = Math.min(l.tmja[0], l.tmja[l.tmja.length - 1]);
      var tmax = Math.max(l.tmja[0], l.tmja[l.tmja.length - 1]);
      var iMin = l.tmja[0] <= l.tmja[l.tmja.length - 1] ? 0 : l.tmja.length - 1;
      if (tmin < ctx.tmin) { ctx.tmin = tmin; ctx.minSec = { name: l.names[iMin], tmja: tmin }; }
      if (tmax > ctx.tmax) { ctx.tmax = tmax; ctx.maxSec = { name: l.names[l.tmja.length - 1 - iMin], tmja: tmax }; }
      if (l.mode === "estim") {
        if (l.pts === 1) ctx.estExact++; else if (l.pts > 0) ctx.estHalf++;
      } else {
        var ratio = tmax / Math.max(1, tmin);
        if (l.tier === "surprise") { ctx.surpTot++; if (l.good) ctx.surpWin++; }
        if (ratio < 2) { ctx.serreTot++; if (l.good) ctx.serreWin++; }
        if (!l.good && (ctx.minLose === null || ratio < ctx.minLose)) ctx.minLose = ratio;
      }
    });
    var ks = Object.keys(modes);
    ctx.mode = ks.length === 1 ? ks[0]
      : (modes.duel || 0) >= (modes.estim || 0) ? "duel" : "estim";  // punch : mode dominant
    ctx.modes = ks;
    ctx.r = ctx.n ? (sess ? sess.good : 0) / ctx.n : 0;
    if (ctx.tmin === Infinity) ctx.tmin = 0;
    ctx.ampl = ctx.tmax / Math.max(1, ctx.tmin);
    return ctx;
  }

  function cardPool() {
    return CARDS.concat(buildDiscoveries(endCtx()).map(function (d) {
      return { id: "c-" + d.id, kind: INTUITION_KIND[d.id] ? "tmja" : "corpus",
               kick: null, fig: d.figure, text: d.text, comment: d.comment };
    }));
  }
  /* Jusqu'à n cartes distinctes pour un carrousel — mêmes règles de
     rotation, plus : au moins un fait « vraie donnée » (corpus/session)
     en tête quand le catalogue en offre un. Les cartes ne sont marquées
     « vues » qu'à l'affichage (renderCards) : un fait zappé n'est pas perdu. */
  function pickCards(n, forBilan) {
    var memo = endMemo();
    var pool = cardPool();
    var seen = {}, lastKind = null, fxRecent = false;
    var hist = sess ? sess.cards : [];
    hist.forEach(function (c) { seen[c.id] = 1; lastKind = c.kind; });
    hist.slice(-3).forEach(function (c) { if (c.kind === "fluxelo") fxRecent = true; });
    var lastId = memo.cardLast || "";
    function ok(c) {
      if (seen[c.id] || c.id === lastId || c.kind === lastKind) return false;
      if (c.kind === "fluxelo" && (!sess || sess.cy < 2 || fxRecent)) return false;
      if (c.kind === "fb") {
        if (!sess || sess.n < 8 || sess.fbShown || sgDone() || Math.random() > 0.3) return false;
      }
      return true;
    }
    var out = [];
    function draw(cands) {
      var bag = [];
      cands.forEach(function (c) {
        var w = CARD_W[c.kind] || 2;
        for (var i = 0; i < w; i++) bag.push(c);
      });
      if (!bag.length) return false;
      var c = bag[Math.floor(Math.random() * bag.length)];
      seen[c.id] = 1; lastKind = c.kind;
      if (c.kind === "fluxelo" || c.kind === "fb") fxRecent = true;
      out.push(c);
      return true;
    }
    var cand = pool.filter(ok);
    /* premier bilan de la session : pédagogie pure, pas de Fluxelo ni
       de feedback — le joueur n'a encore rien vécu */
    if (!forBilan && sess && sess.cy === 1)
      cand = cand.filter(function (c) { return c.kind !== "fluxelo" && c.kind !== "fb"; });
    // un fait « vraie donnée » ouvre le carrousel quand il est disponible
    var facts = cand.filter(function (c) { return c.kind === "corpus"; });
    if (facts.length) draw(facts);
    while (out.length < n && draw(cand.filter(ok))) { /* remplissage */ }
    if (!out.length) {  // repli : carte neutre quelconque non encore vue
      var alt = pool.filter(function (c) {
        return c.kind !== "fb" && c.kind !== "fluxelo" && !seen[c.id];
      });
      while (out.length < n && draw(alt.filter(function (c) { return !seen[c.id]; }))) {}
    }
    out.forEach(function (c, i) {
      if (!c.kick) c.kick = pickFresh(KICKERS, "kicker" + i, memo);
    });
    saveEndMemo(memo);
    return out;
  }
  function cardHtml(card) {
    var h = '<div class="disc-kicker">' + (card.kick || "À retenir") + "</div>";
    if (card.fig) h += '<div class="disc-figure">' + card.fig + "</div>";
    h += '<div class="disc-text">' + card.text + "</div>";
    if (card.comment) h += '<div class="disc-comment">' + card.comment + "</div>";
    if (card.link)
      h += '<div class="disc-link"><a href="' + card.link.href +
           '" target="_blank" rel="noopener noreferrer">' + card.link.label + " ↗</a></div>";
    if (card.fb)
      h += '<div class="disc-link"><button class="fb-open" type="button" data-fb>Donner mon avis →</button></div>';
    return h;
  }
  /* Carrousel : un fait à la fois, pastilles + « Fait suivant » en discret.
     La carte affichée est consommée dans la session (anti-répétition). */
  function renderCards(box, cards) {
    if (!box) return;
    if (!cards || !cards.length) { box.classList.add("hidden"); return; }
    var st = { idx: 0, cards: cards };
    st.show = function (i) {
      st.idx = (i + cards.length) % cards.length;
      var card = cards[st.idx];
      var h = cardHtml(card);
      if (cards.length > 1) {
        h += '<div class="disc-pager"><span class="disc-dots">';
        for (var j = 0; j < cards.length; j++)
          h += '<button class="disc-dot' + (j === st.idx ? " on" : "") +
               '" type="button" data-i="' + j + '" aria-label="Fait ' + (j + 1) + ' sur ' + cards.length + '"></button>';
        h += '</span><button class="disc-next" type="button">Fait suivant</button></div>';
      }
      box.innerHTML = h;
      if (sess && !card._seen) {
        card._seen = 1;
        sess.cards.push({ cy: sess.cy, id: card.id, kind: card.kind });
        if (card.kind === "fb") sess.fbShown = true;
        var memo = endMemo(); memo.cardLast = card.id; saveEndMemo(memo);
        sessSave();
      }
    };
    box._car = st;
    st.show(0);
    box.classList.remove("hidden");
  }
  [els.disc, els.recCard].forEach(function (box) {
    if (!box) return;
    box.addEventListener("click", function (ev) {
      if (!box._car) return;
      var nx = ev.target.closest ? ev.target.closest(".disc-next") : null;
      var d = ev.target.closest ? ev.target.closest(".disc-dot") : null;
      if (nx) box._car.show(box._car.idx + 1);
      else if (d) box._car.show(+d.dataset.i);
    });
  });

  /* ---------- Bilan global : « Voir mon bilan » clôt la session ---------- */
  function endSession() {
    if (!sess || sess.ended) return;
    sess.ended = true;
    sess.phase = "bilan";
    var modes = {}, villes = {};
    sess.log.forEach(function (l) { modes[l.mode] = 1; villes[l.terr] = 1; });
    logEvent("session_ended", sess.n, {
      defis: sess.n, blocs: sess.cy, pts: Math.round(sess.pts * 100) / 100,
      good: sess.good, stars: sess.stars, dur_ms: Date.now() - sess.t0,
      map_uses: sess.mapUses || 0,
      modes: Object.keys(modes).join("|"), villes: Object.keys(villes).join("|"),
    });
    sessSave();
    showEnd();
  }

  function showEnd() {
    closeMap(true);
    els.duel.classList.add("hidden");
    els.estim.classList.add("hidden");
    els.recap.classList.add("hidden");
    els.end.classList.remove("hidden");
    document.title = "STREET — bilan";
    var n = sess.n;
    els.endScore.innerHTML = String(Math.round(sess.pts * 100) / 100).replace(".", ",") +
      "<span class='end-score-max'> / " + n + "</span>";
    var ctx = endCtx();
    var memo = endMemo();
    // 1. performance (titre de rang + punchline, moteur éditorial existant)
    var band = RANKS.filter(function (b) { return ctx.r >= b.min; })[0];
    els.endRank.textContent = pickFresh(band.titles, "rank", memo);
    // 2. repères : défis relevés · réussite · coups de maître ou série
    var streak = 0, best = 0;
    sess.log.forEach(function (l) {
      streak = l.good ? streak + 1 : 0;
      if (streak > best) best = streak;
    });
    var stats = [n + " défi" + (n > 1 ? "s" : "") + " relevé" + (n > 1 ? "s" : ""),
                 Math.round(ctx.r * 100) + " % de réussite"];
    if (sess.stars > 0) stats.push(sess.stars + " coup" + (sess.stars > 1 ? "s" : "") + " de maître ★");
    else if (best >= 3) stats.push("série de " + best);
    els.endStats.innerHTML = stats.slice(0, 3).map(function (s) {
      return '<span class="end-stat">' + esc(s) + "</span>";
    }).join("");
    // 4. un encart — ou la question « serious game » quand elle est due
    if (sgShow()) renderSg();
    else renderCards(els.disc, pickCards(3, true));
    saveEndMemo(memo);
    // 5. compteur public : défis réellement répondus (vue street_stats)
    apiCall("street_stats?select=*", "GET").then(function (rows) {
      var s = (rows && rows[0]) || {};
      var d = s.challenges != null ? s.challenges : (s.rounds != null ? s.rounds : 0);
      if (!IS_TEST && els.endGames && d > 0) {
        els.endGames.textContent = fmt(d) + " défis relevés par la communauté.";
        els.endGames.classList.remove("hidden");
      }
    }).catch(function () {});
  }

  /* ---------- evenements ---------- */

  // la cascade d'entree de la home ne joue qu'une fois par session :
  // changer de territoire recharge la page, rejouer l'animation a chaque
  // fois la rendrait desagreable
  if (sessionStorage.getItem("street_home_seen")) document.body.classList.add("no-home-anim");
  else sessionStorage.setItem("street_home_seen", "1");
  // nom du territoire : toujours visible dans l'entete d'une partie (les 2 modes)
  els.hudTerr.textContent = els.hudTerrE.textContent = G.territory;
  // statistiques globales si l'API est la (silencieux sinon) — relues au
  // retour a l'accueil : le compteur reflete les défis réellement répondus
  // (vue street_stats.challenges ; repli sur rounds tant que la migration
  // v5 n'est pas passée)
  function showGames(n) {
    if (n > 0 && els.homeStats) {
      els.homeStats.textContent = fmt(n) + " défi" + (n > 1 ? "s" : "") +
        " déjà relevé" + (n > 1 ? "s" : "");
      els.homeStats.classList.remove("hidden");
    }
  }
  function refreshHomeStats() {
    apiCall("street_stats?select=*", "GET").then(function (rows) {
      var s = (rows && rows[0]) || {};
      showGames(s.challenges != null ? s.challenges : (s.rounds || s.games || 0));
    }).catch(function () {});
  }
  refreshHomeStats();
  /* ---------- Lancement en deux temps : le mode, puis le terrain ----------
     Ecran 1 = VIS-A-VIS / LE JUSTE FLUX ; ecran 2 = la liste des territoires.
     Taper le territoire de l'artefact courant demarre aussitot ; taper un
     autre territoire navigue vers son artefact avec ?mode= qui lance la
     partie a l'arrivee. Liste pilotee par G.terr_links (registre publie),
     repli TERRS/TDIR ; chaque cible n'est montree que si son artefact
     existe (HEAD sur data/game.js). */
  var MODE_LABEL = { duel: "VIS-À-VIS", estim: "LE JUSTE FLUX" };
  var pendingMode = "duel";
  var nav = [], live = {};
  if (els.terrList) {
    var TERRS = [
      { id: "villefranche", label: "Villefranche-sur-Saône" },
      { id: "lyon_metropole", label: "Métropole de Lyon" },
      { id: "besancon", label: "Grand Besançon" },
      { id: "limoges-metropole", label: "Limoges Métropole" },
    ];
    var TDIR = { villefranche: "", lyon_metropole: "lyon/", besancon: "besancon/", "limoges-metropole": "limoges-metropole/" };
    function terrHref(from, t) {
      var to = TDIR[t];
      return to === undefined ? null : ((TDIR[from] || "") ? "../" : "") + to;
    }
    var curT = G.terr;
    // nav ordonnee : G.terr_links (registre, flag current) ou repli TERRS/TDIR
    nav = (G.terr_links && G.terr_links.length)
      ? G.terr_links.map(function (t) { return { id: t.id, label: t.label, href: t.href, on: !!t.current }; })
      : TERRS.map(function (t) {
          return { id: t.id, label: t.label, href: terrHref(curT, t.id), on: t.id === curT };
        });
    if (!nav.some(function (t) { return t.on; }))
      nav.unshift({ id: curT, label: G.territory, href: null, on: true });
    renderTerr();
    nav.forEach(function (t) {
      if (t.on || !t.href) return;
      fetch(t.href + "data/game.js", { method: "HEAD" }).then(function (r) {
        if (r.ok) { live[t.id] = true; renderTerr(); }
      }).catch(function () {});
    });
    els.terrList.addEventListener("click", function (ev) {
      var b = ev.target.closest ? ev.target.closest(".terr-item") : null;
      if (b) launchTerr(navItem(b.dataset.terr));
    });
  }
  function renderTerr() {
    var h = "";
    nav.forEach(function (t) {
      if (t.on || live[t.id])
        h += '<button class="terr-item" type="button" data-terr="' + t.id + '">' + t.label + "</button>";
    });
    els.terrList.innerHTML = h;
  }
  function navItem(id) {
    for (var i = 0; i < nav.length; i++) if (nav[i].id === id) return nav[i];
    return null;
  }
  function launchTerr(t) {
    if (!t) return;
    if (t.on) { startCycle(pendingMode); return; }
    var base = t.href.slice(-1) === "/" ? t.href + "index.html" : t.href;
    location.href = base + "?mode=" + pendingMode;
  }
  function showStep(step) {
    var two = step === 2;
    if (els.launch) els.launch.classList.toggle("step2", two);
    if (els.paneTerr) els.paneTerr.inert = !two;
    if (els.paneMode) els.paneMode.inert = two;
  }
  function pickMode(m) {
    pendingMode = m;
    if (els.pmode) els.pmode.textContent = MODE_LABEL[m] || m.toUpperCase();
    showStep(2);
  }
  /* ---------- « Et votre ville ? » : classement + soutiens ----------
     UNE action = un soutien (proposer = premier soutien). Identite = code
     INSEE via l'autocomplete officiel geo.api.gouv.fr — jamais de texte libre.
     Etats locaux persistants (street_cities), doublon serveur = deja soutenu. */
  var GEO_URL = "https://geo.api.gouv.fr/communes";
  var cities = [];  // classement public [{insee,name,dept,supporters}]
  var citiesSupported = (function () {
    try { return JSON.parse(localStorage.getItem("street_cities") || "[]"); } catch (e) { return []; }
  })();
  function markSupported(insee) {
    if (citiesSupported.indexOf(insee) < 0) {
      citiesSupported.push(insee);
      try { localStorage.setItem("street_cities", JSON.stringify(citiesSupported)); } catch (e) {}
    }
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  // territoire couvrant deja la commune -> « Déjà jouable → » (lien artefact)
  function cityLink(insee) {
    var m = G.city_links || {};
    return Object.prototype.hasOwnProperty.call(m, insee) ? m[insee] : null;
  }
  function cityActionHtml(c) {
    var link = cityLink(c.insee);
    if (link !== null) return '<a class="city-live" href="' + link + '">Déjà jouable →</a>';
    if (citiesSupported.indexOf(c.insee) >= 0) return '<span class="city-done">✓ Soutenue</span>';
    return '<button class="city-sup" type="button" data-insee="' + esc(c.insee) +
           '" data-name="' + esc(c.name) + '" data-dept="' + esc(c.dept || "") + '">Soutenir +</button>';
  }
  function cityRowHtml(c) {
    return '<div class="city-row"><span class="city-name">' + esc(c.name) + "</span>" +
           '<span class="city-n">' + fmt(c.supporters) + "</span>" + cityActionHtml(c) + "</div>";
  }
  function renderCities() {
    if (els.cvList) {
      els.cvList.innerHTML = cities.length
        ? cities.slice(0, 20).map(cityRowHtml).join("")
        : '<div class="city-empty">Soyez le premier à demander une ville.</div>';
    }
  }
  function citySupport(insee, name, dept, btn) {
    if (btn) { btn.disabled = true; btn.textContent = "Envoi…"; }
    apiCall("rpc/street_support_city", "POST", {
      p_insee: insee, p_name: name, p_dept: dept || "",
      p_session_id: SID, p_is_test: IS_TEST,
    }, false, true).then(function (res) {
      var num = typeof res === "number" ? res : (res && res.street_support_city);
      markSupported(insee);
      var row = null;
      cities.forEach(function (x) { if (x.insee === insee) row = x; });
      if (!row) { row = { insee: insee, name: name, dept: dept || "", supporters: 0 }; cities.push(row); }
      row.supporters = num > 0 ? num : row.supporters + 1;
      cities.sort(function (a, b) { return b.supporters - a.supporters; });
      renderCities();
    }).catch(function () {
      if (btn) { btn.disabled = false; btn.textContent = "Échec — réessayez"; }
      setTimeout(renderCities, 1500);
    });
  }
  function onCityClick(ev) {
    var b = ev.target.closest ? ev.target.closest(".city-sup") : null;
    if (!b || b.disabled) return;
    citySupport(b.dataset.insee, b.dataset.name, b.dataset.dept, b);
  }
  // modale : classement top 20 + recherche de commune (geo.api.gouv.fr)
  function cvOpen() {
    els.cv.classList.remove("hidden");
    els.cvQ.value = "";
    els.cvResults.innerHTML = "";
    els.cvResults.classList.add("hidden");
    els.cvQ.focus();
  }
  function cvClose() { els.cv.classList.add("hidden"); }
  var geoTimer = null, geoSeq = 0;
  function renderGeo(rows) {
    var rs = els.cvResults;
    if (!rows || !rows.length) {
      rs.innerHTML = '<div class="cv-res-none">Aucune commune trouvée.</div>';
    } else {
      rs.innerHTML = rows.map(function (r) {
        var c = { insee: r.code, name: r.nom, dept: r.codeDepartement || "" };
        var link = cityLink(c.insee), act;
        if (link !== null) act = '<span class="cv-res-act">Déjà jouable →</span>';
        else if (citiesSupported.indexOf(c.insee) >= 0) act = '<span class="cv-res-act done">✓ Soutenue</span>';
        else act = '<span class="cv-res-act">Soutenir</span>';
        return '<button class="cv-res" type="button" data-insee="' + esc(c.insee) +
               '" data-name="' + esc(c.name) + '" data-dept="' + esc(c.dept) + '"' +
               (link !== null ? ' data-link="' + link + '"' : "") + ">" +
               '<span class="city-name">' + esc(c.name) + "</span>" +
               '<span class="city-dept">(' + esc(c.dept) + ")</span>" + act + "</button>";
      }).join("");
    }
    rs.classList.remove("hidden");
  }
  if (els.cv && els.cvMore) {
    // la mecanique est optionnelle : fetch en mode soft, entree masquee si absente
    apiCall("street_city_ranking?select=insee,name,dept,supporters&order=supporters.desc,first_at.asc&limit=20",
            "GET", null, false, true).then(function (rows) {
      cities = Array.isArray(rows) ? rows : [];
      renderCities();
      els.cvMore.classList.remove("hidden");
    }).catch(function () {});
    els.cvOpen.onclick = cvOpen;
    if (els.cvOpenS) els.cvOpenS.onclick = function () { closeSheet(); cvOpen(); };
    els.cvClose.onclick = cvClose;
    els.cv.onclick = function (ev) { if (ev.target === els.cv) cvClose(); };
    els.cvList.addEventListener("click", onCityClick);
    els.cvResults.addEventListener("click", function (ev) {
      var b = ev.target.closest ? ev.target.closest(".cv-res") : null;
      if (!b) return;
      if (b.dataset.link) { location.href = b.dataset.link; return; }
      citySupport(b.dataset.insee, b.dataset.name, b.dataset.dept, null);
      els.cvResults.classList.add("hidden");
      els.cvQ.value = "";
    });
    els.cvQ.addEventListener("input", function () {
      var q0 = els.cvQ.value.trim();
      clearTimeout(geoTimer);
      if (q0.length < 2) { els.cvResults.classList.add("hidden"); return; }
      geoTimer = setTimeout(function () {
        var seq = ++geoSeq;
        var ctl = new AbortController();
        var to = setTimeout(function () { ctl.abort(); }, 4500);
        fetch(GEO_URL + "?nom=" + encodeURIComponent(q0) +
              "&fields=nom,code,codeDepartement&boost=population&limit=8&type=commune-actuelle",
              { signal: ctl.signal })
          .then(function (r) { clearTimeout(to); return r.ok ? r.json() : Promise.reject(r.status); })
          .then(function (rows) { if (seq === geoSeq) renderGeo(rows); })
          .catch(function () {
            if (seq !== geoSeq) return;
            els.cvResults.innerHTML =
              '<div class="cv-res-none">Recherche indisponible — soutenez une ville de la liste.</div>';
            els.cvResults.classList.remove("hidden");
          });
      }, 250);
    });
  }

  function goHome() {
    closeMap(true);
    refreshHomeStats();
    document.title = "STREET — un jeu Fluxelo";
    els.duel.classList.add("hidden");
    els.estim.classList.add("hidden");
    els.end.classList.add("hidden");
    els.recap.classList.add("hidden");
    els.home.classList.remove("hidden");
    showStep(1);
    // la session reste en vie : repartir depuis l'accueil la poursuit
  }
  els.btnHome.onclick = function (ev) { ev.preventDefault(); goHome(); };
  els.brandHome.onclick = function (ev) { ev.preventDefault(); goHome(); };
  els.brandHomeE.onclick = function (ev) { ev.preventDefault(); goHome(); };
  /* ---------- footer partage : une definition, tous les ecrans ----------
     Une seule ligne d'actions (Comprendre · Proposer des ameliorations ·
     LinkedIn) — la filiation vit dans la signature, les attributions
     obligatoires aupres de la ressource (pastille sur chaque photo). */
  var FOOT_HTML =
    '<span class="foot-acts">' +
    '<a href="comprendre.html">Comprendre le trafic routier</a>' +
    '<button class="fb-open" type="button" data-fb>Proposer des améliorations</button>' +
    '<a class="foot-li" href="https://www.linkedin.com/in/edouard-jourdan/" target="_blank" rel="noopener noreferrer"' +
    ' aria-label="LinkedIn" title="LinkedIn">' +
    '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false">' +
    '<path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.225 0z"/>' +
    '</svg></a></span>';
  Array.prototype.forEach.call(document.querySelectorAll("[data-foot]"), function (f) {
    f.innerHTML = FOOT_HTML;
  });
  // delegation : le meme lien « Une idée ? » partout, la meme modale
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest ? ev.target.closest("[data-fb],[data-fb-sg]") : null;
    if (!b) return;
    var src = b.hasAttribute("data-fb-sg") ? "sg"
            : (!els.end.classList.contains("hidden") ? "end" : "home");
    fbOpen(src);
  });

  /* ---------- feedback : UNE modale pour toutes les portes ----------
     Ouverte depuis le footer (« Une idée ? »), l'ecran de fin ou le suivi
     de la question serious game — titre et placeholder se contextualisent. */
  var FB_TITLE = { sg: "Comment pourrait-on faire mieux&nbsp;?" };
  var FB_SUB = {
    def: "STREET existe pour rendre les niveaux de trafic intuitifs. Mécanique, jouabilité, contenus, territoires — toute idée pour faire mieux est la bienvenue.",
    sg: "STREET existe pour rendre les niveaux de trafic intuitifs — dites ce qui vous aiderait à mieux, en quelques mots.",
  };
  var FB_PH = { sg: "Qu'est-ce qui vous aiderait le plus ?" };
  var fbSrc = "home";
  function fbOpen(src) {
    fbSrc = src;
    els.fbTitle.innerHTML = FB_TITLE[src] || "Une idée, un bug, une rue à ajouter&nbsp;?";
    els.fbSub.textContent = FB_SUB[src] || FB_SUB.def;
    els.fbText.placeholder = FB_PH[src] || "Votre suggestion…";
    els.fbText.value = "";
    els.fbCopy.disabled = false;
    els.fbCopy.textContent = "Envoyer";
    els.fbLink.classList.add("hidden");
    els.fb.classList.remove("hidden");
    els.fbText.focus();
  }
  function fbClose() { els.fb.classList.add("hidden"); }
  els.fbClose.onclick = fbClose;
  els.fb.onclick = function (ev) { if (ev.target === els.fb) fbClose(); };
  els.fbCopy.onclick = function () {
    var t = els.fbText.value.trim();
    if (!t) { els.fbText.focus(); return; }
    var ctx = "STREET · " + G.territory + " · " + (state.mode === "estim" ? "LE JUSTE FLUX" : "VIS-À-VIS") +
              " · " + (sess ? sess.n : 0) + " défis" +
              " · " + new Date().toLocaleDateString("fr-FR");
    function done(msg) {
      els.fbCopy.textContent = msg;
      els.fbLink.classList.remove("hidden");  // « Vous préférez en discuter ? LinkedIn » — apres envoi seulement
      setTimeout(fbClose, 2400);
    }
    els.fbCopy.disabled = true;
    apiCall("street_suggestions", "POST", {
      text: t, ctx: ctx, session_id: SID, terr: G.terr,
      mode: state.mode, score: sess ? Math.round(sess.pts * 100) / 100 : null,
      source: fbSrc,
    }, true).then(function () {
      els.fbCopy.disabled = false;
      done("Merci — ça nous aide à faire évoluer STREET.");
    }).catch(function () {
      els.fbCopy.disabled = false;
      // repli : copier-coller dans le presse-papier
      var txt = t + "\n\n— " + ctx;
      function copyDone() { done("Copié !"); }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(txt).then(copyDone, function () {
          els.fbText.select();
          try { document.execCommand("copy"); copyDone(); }
          catch (e) { els.fbCopy.textContent = "Sélectionnez + Ctrl+C"; }
        });
      } else {
        els.fbText.select();
        try { document.execCommand("copy"); copyDone(); }
        catch (e) { els.fbCopy.textContent = "Sélectionnez + Ctrl+C"; }
      }
    });
  };
  // la session persiste à la fermeture d'onglet ou au changement de ville :
  // pas d'événement « abandonné », elle se poursuit au prochain lancement
  addEventListener("pagehide", function () { sessSave(); });
  els.tgl.onclick = function () { setMapOpen(!els.stack.classList.contains("map-on")); };
  els.tglV.onclick = function () { setMapOpen(!els.stack.classList.contains("map-on")); };
  els.tglE.onclick = function () { setMapOpen(!els.stackE.classList.contains("map-on")); };
  els.ansA.onclick = function () { pick("a"); };
  els.ansB.onclick = function () { pick("b"); };

  // clavier : duel = A/Q/gauche/haut et B/D/droite/bas ; carte = C ; estim = 1-4 ; Entree/Espace = suite
  document.addEventListener("keydown", function (ev) {
    if (ev.repeat || ev.metaKey || ev.ctrlKey || ev.altKey) return;
    var k = ev.key;
    if (!els.fb.classList.contains("hidden")) {
      if (k === "Escape") fbClose();
      return;
    }
    if (els.cv && !els.cv.classList.contains("hidden")) {
      if (k === "Escape") cvClose();
      return;
    }
    if (els.rp && !els.rp.classList.contains("hidden")) {
      if (k === "Escape") rpClose();
      return;
    }
    if (els.sheet && !els.sheet.classList.contains("hidden")) {
      if (k === "Escape") closeSheet();
      return;
    }
    if (!els.duel.classList.contains("hidden")) {
      if (k === "c" || k === "C" || k === "m" || k === "M") { setMapOpen(!els.stack.classList.contains("map-on")); return; }
      if (!els.phA.classList.contains("locked")) {
        if (k === "ArrowLeft" || k === "ArrowUp" || k === "a" || k === "A" || k === "q" || k === "Q") pick("a");
        else if (k === "ArrowRight" || k === "ArrowDown" || k === "d" || k === "D" || k === "b" || k === "B") pick("b");
      } else if (k === "Enter" || k === " ") {
        ev.preventDefault();
        els.btnNext.click();
      }
    } else if (!els.estim.classList.contains("hidden")) {
      if (k === "c" || k === "C" || k === "m" || k === "M") { setMapOpen(!els.stackE.classList.contains("map-on")); return; }
      if (!els.bandsE.classList.contains("locked")) {
        var n = parseInt(k, 10);
        if (n >= 1 && n <= 4) estimPick(n - 1);
      } else if (k === "Enter" || k === " ") {
        ev.preventDefault();
        els.btnNextE.click();
      }
    } else if (!els.recap.classList.contains("hidden")) {
      if (k === "Enter" || k === " ") { ev.preventDefault(); els.recGo.click(); }
    } else if (k === "Escape" && !els.home.classList.contains("hidden") &&
               els.launch && els.launch.classList.contains("step2")) {
      showStep(1);
    } else if (k === "Enter" || k === " ") {
      ev.preventDefault();
      if (els.home.classList.contains("hidden")) els.btnAgain.click();
      else if (els.launch && els.launch.classList.contains("step2")) {
        var cur = null;
        nav.forEach(function (t) { if (t.on) cur = t; });
        launchTerr(cur);
      } else pickMode("duel");
    }
  });
  window.addEventListener("resize", function () {
    if (curMap && (els.stack.classList.contains("map-on") || els.stackE.classList.contains("map-on")))
      setTimeout(function () { curMap.invalidateSize(); }, 80);
  });

  els.btnPlay.onclick = function () { pickMode("duel"); };
  els.btnEstim.onclick = function () { pickMode("estim"); };
  if (els.pback) els.pback.onclick = function () { showStep(1); };

  /* ---------- Bilan de bloc : les quatre choix ---------- */
  function otherMode() { return state.mode === "estim" ? "duel" : "estim"; }
  function switchMode(fresh) {
    if (fresh) sess = null;          // depuis le bilan global : nouvelle session
    startCycle(otherMode());
    toast("Mode " + MODE_LABEL[state.mode]);
  }
  // « Changer de ville » : feuille en bas d'écran — la session traverse
  // la navigation (même origine, sessionStorage partagé)
  function openSheet() {
    els.sheetList.innerHTML = "";
    var others = nav.filter(function (t) { return !t.on && live[t.id]; });
    if (!others.length)
      els.sheetList.innerHTML = '<p class="sheet-hint">Une seule ville pour l’instant — d’autres terrains arrivent.</p>';
    others.forEach(function (t) {
      var b = document.createElement("button");
      b.type = "button"; b.className = "sheet-item";
      b.innerHTML = '<b>' + esc(t.label) + "</b>" +
        (t.streets ? '<span>' + t.streets + " rues</span>" : "");
      b.onclick = function () {
        sessSave();
        var base = t.href.slice(-1) === "/" ? t.href + "index.html" : t.href;
        location.href = base + "?mode=" + (sess ? sess.mode : "duel");
      };
      els.sheetList.appendChild(b);
    });
    els.sheet.classList.remove("hidden");
  }
  function closeSheet() { els.sheet.classList.add("hidden"); }
  if (els.sheetClose) els.sheetClose.onclick = closeSheet;
  if (els.sheet) els.sheet.onclick = function (ev) { if (ev.target === els.sheet) closeSheet(); };
  if (els.recGo) els.recGo.onclick = function () { startCycle(sess.mode); };
  if (els.recCity) els.recCity.onclick = openSheet;
  if (els.recMode) els.recMode.onclick = function () { switchMode(false); };
  if (els.recEnd) els.recEnd.onclick = function () { endSession(); };

  els.btnAgain.onclick = function () { sess = null; startCycle(state.mode); };
  if (els.btnCityE) els.btnCityE.onclick = openSheet;
  if (els.btnModeE) els.btnModeE.onclick = function () { switchMode(true); };
  els.btnNext.onclick = function () {
    state.round++;
    if (state.round >= state.partie.length) showRecap(); else showRound();
  };
  els.btnNextE.onclick = function () {
    state.round++;
    if (state.round >= state.partie.length) showRecap(); else showEstimRound();
  };

  // hook de test : ?auto=1 lance une partie, &pick=a|b repond, &map=1 ouvre la carte
  if (q.get("instant")) document.body.classList.add("instant");
  // arrivee depuis la page « comprendre » : ?fb=1 ouvre la modale d'idee
  if (q.get("fb")) fbOpen("home");
  // arrivee depuis un autre artefact : ?mode=duel|estim lance la partie directement
  // (vrai parcours joueur — n'est PAS une partie de test)
  var wantMode = q.get("mode");
  if ((wantMode === "duel" || wantMode === "estim") &&
      !q.get("auto") && !q.get("selftest") && q.get("enddemo") === null) {
    pendingMode = wantMode;
    // consommer ?mode= : un rechargement doit revenir a l'accueil,
    // pas relancer silencieusement une partie
    try {
      var qq = new URLSearchParams(location.search);
      qq.delete("mode");
      var qs = qq.toString();
      history.replaceState(null, "", location.pathname + (qs ? "?" + qs : ""));
    } catch (e) {}
    startCycle(wantMode);
  }
  if (q.get("auto")) {
    if (q.get("auto") === "estim") {
      startCycle("estim");
      var bn = q.get("band");
      if (bn) setTimeout(function () { estimPick(+bn - 1); }, 300);
    } else {
      startCycle("duel");
      var s = q.get("pick");
      if (s === "a" || s === "b") setTimeout(function () { pick(s); }, 300);
    }
  }
  // ?debug=1 : ecrit les hauteurs de layout dans le titre de page
  if (q.get("debug")) {
    setTimeout(function () {
      var r = function (e) { var b = e.getBoundingClientRect(); return Math.round(b.top) + "-" + Math.round(b.bottom); };
      var d = document.createElement("div");
      d.style.cssText = "position:fixed;left:6px;top:6px;z-index:9999;background:#000;color:#0f0;font:12px monospace;padding:4px;white-space:pre";
      d.textContent = "duel=" + r(els.duel) + " stack=" + r(els.stack) +
        " phA=" + r(els.phA) + " verdict=" + r(els.verdict) +
        " vh=" + window.innerHeight;
      document.body.appendChild(d);
    }, 2200);
  }
  // ?enddemo[=score|estim|multi][&endn=N] : bilan global synthetique
  // (iteration editoriale ; endn>1 regenere N bilans, la memoire joue)
  function demoOnce(dv) {
    var multi = dv.indexOf("multi") >= 0;
    var want = parseInt(dv.replace(/\D+/g, ""), 10);
    sess = sessNew();
    sess.ended = true;
    sess.cy = 1;
    sess.terrs[G.terr] = G.territory;
    var partie = buildPartie();
    var goods = shuffle(partie.map(function (_, i) {
      return isNaN(want) ? Math.random() < 0.55 : i < want;
    }));
    partie.forEach(function (p, i) {
      var ta = G.streets[p.a].tmja, tb = G.streets[p.b].tmja;
      var g = goods[i], star = g && tierOf(p) === "surprise";
      sess.n++; sess.good += g ? 1 : 0; sess.pts += g ? 1 : 0; sess.stars += star ? 1 : 0;
      sess.log.push({ cy: 1, k: i + 1, n: sess.n, terr: G.terr, mode: "duel",
        tier: tierOf(p), good: g, pts: g ? 1 : 0, star: star,
        names: [G.streets[p.a].name, G.streets[p.b].name], tmja: [ta, tb],
        ids: [p.a, p.b] });
    });
    if (multi) {  // un bloc estimation sur une autre ville
      sess.terrs.lyon_metropole = "Métropole de Lyon";
      sess.cy = 2;
      var keys = Object.keys(G.streets);
      for (var j = 0; j < CYCLE; j++) {
        var s2 = G.streets[keys[j % keys.length]];
        var pts = Math.random() < 0.5 ? 1 : (Math.random() < 0.5 ? 0.25 : 0);
        sess.n++; sess.pts += pts; if (pts === 1) sess.good++;
        sess.log.push({ cy: 2, k: j + 1, n: sess.n, terr: "lyon_metropole",
          mode: "estim", tier: "estim", good: pts === 1, pts: pts, star: false,
          names: [s2.name], tmja: [s2.tmja], ids: [keys[j % keys.length]] });
      }
    }
    state.mode = "duel";
    els.home.classList.add("hidden");
    showEnd();
  }
  if (q.get("enddemo") !== null) {
    var en = parseInt(q.get("endn"), 10) || 1;
    for (var ei = 0; ei < en; ei++) demoOnce(q.get("enddemo") || "");
  }
  // ?recapdemo[=score] : bilan de bloc synthetique, pour itérer la composition
  if (q.has("recapdemo")) {
    sess = sessNew();
    sess.cy = 1;
    sess.terrs[G.terr] = G.territory;
    var rw = parseInt(q.get("recapdemo"), 10);
    var rpartie = buildPartie().slice(0, CYCLE);
    state.mode = "duel";
    state.rounds = rpartie.map(function (p, i) {
      var g = isNaN(rw) ? Math.random() < 0.6 : i < rw;
      var rec = { mode: "duel", good: g, star: g && tierOf(p) === "surprise", pts: g ? 1 : 0,
                  ids: [p.a, p.b], names: [G.streets[p.a].name, G.streets[p.b].name],
                  tmja: [G.streets[p.a].tmja, G.streets[p.b].tmja], evt: { tier: tierOf(p) } };
      sess.n++; sess.pts += rec.pts; if (g) sess.good++;
      sess.log.push({ cy: 1, k: i + 1, n: sess.n, terr: G.terr, mode: "duel",
        tier: tierOf(p), good: g, pts: rec.pts, star: rec.star,
        names: rec.names, tmja: rec.tmja, ids: rec.ids });
      return rec;
    });
    state.score = sess.pts;
    els.home.classList.add("hidden");
    showRecap();
  }
  // ?selftest=1|estim|mix&cycles=N : joue N blocs de réponses aléatoires puis
  // « Voir mon bilan » ; mix = change de mode au 1er bilan. Titre = résultat.
  if (q.get("selftest")) {
    var stMode = q.get("selftest");
    var stCycles = Math.max(1, parseInt(q.get("cycles"), 10) || 2);
    var stDone = 0, stTick = 0;
    startCycle(stMode === "estim" ? "estim" : "duel");
    var timer = setInterval(function () {
      if (++stTick > 500) { clearInterval(timer); document.title = "SELFTEST-FAIL"; return; }
      if (!els.duel.classList.contains("hidden")) {
        if (els.verdict.classList.contains("hidden")) {
          if (!els.phA.classList.contains("locked") && Math.random() < 0.3) setMapOpen(true);
          pick(Math.random() < 0.5 ? "a" : "b");
        } else {
          els.btnNext.click();
        }
      } else if (!els.estim.classList.contains("hidden")) {
        if (els.verdictE.classList.contains("hidden")) estimPick(Math.floor(Math.random() * 4));
        else els.btnNextE.click();
      } else if (!els.recap.classList.contains("hidden")) {
        stDone++;
        if (stMode === "mix" && stDone === 1) els.recMode.click();
        else if (stDone >= stCycles) els.recEnd.click();
        else els.recGo.click();
      } else if (!els.end.classList.contains("hidden")) {
        clearInterval(timer);
        var dup = 0, seen = {};
        sess.log.forEach(function (l) {
          if (l.terr !== G.terr) return;
          (l.ids || []).forEach(function (i) { if (seen[i]) dup++; seen[i] = 1; });
        });
        var tag = "SELFTEST-OK " + stMode + " defis=" + sess.n + " cycles=" + stDone +
                  " score=" + sess.pts + " good=" + sess.good + " dups=" + dup;
        document.title = tag;
        document.body.setAttribute("data-selftest", tag);
      }
    }, 90);
  }
})();
