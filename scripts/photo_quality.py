"""Score de qualite automatique des photos (priorite PM n1 : validation sans humain).

Pour chaque photo de cache/photos_index.json, calcule des signaux image simples :
- lum      : luminosite moyenne (0-255)              -> rejet si < 55 (nuit/sombre)
- contrast : ecart-type des niveaux de gris          -> rejet si < 22 (image plate)
- sharp    : variance du laplacien                   -> rejet si < 60 (flou)
- sky_frac : part du tiers superieur en ciel         -> rejet si > 0.45
- veh_frac : bande basse occupee par un vehicule     -> rejet si > 0.28
             (releve IGN/geometre : zone basse large et quasi uniforme)
- unif_frac: part de blocs 32px quasi uniformes      -> rejet si > 0.60 (mur/haie/sol)
- green_frac: part de vegetation saturée             -> penalite douce (haie masquant la rue)
- road_low : score 'chaussee' dans le demi-cadre bas -> bonus (la rue est visible)

Filtres externes (meta deja presente) :
- d_junc < 10 m  -> rejet 'carrefour' (localisation ambigue)
- 10 <= d_junc < 15 -> penalite douce
- kind 'flat' et az devie > 35 deg de l'axe -> rejet 'orientation'
- cap (360 recadre) est toujours aligne sur l'axe par construction.

Ecrit dans chaque meta : q (score 0-1), qok (bool), qreasons (liste), et metriques.
Puis selectionne la meilleure photo eligible par section et ecrit
data/photo_review.json (meme format qu'avant : {seckey: {photo, ok, auto}}).
Rapport : lab/photo_quality_report.txt

Usage : .venv\\Scripts\\python.exe scripts\\photo_quality.py [--seuil 0.45]
"""
import sys, json, pathlib, argparse, collections
import numpy as np
from PIL import Image
from scipy.ndimage import laplace, uniform_filter

sys.stdout.reconfigure(encoding="utf-8")
CACHE, DATA, LAB = pathlib.Path("cache"), pathlib.Path("data"), pathlib.Path("lab")


def metrics(fn):
    """Signaux image sur un crop 1600x900 (analyse a 320x180 pour la vitesse)."""
    im = np.asarray(Image.open(fn).convert("RGB").resize((320, 180)), dtype=float)
    g = im.mean(2)
    lum = float(g.mean())
    contrast = float(g.std())
    sharp = float(laplace(g).var())

    top = g[:60]
    # ciel : pale/blanc (|R-B| faible ou tres lumineux) OU bleu sature (B >> R)
    # — un ciel d'ete franc-comtois/limousin ne doit pas echapper au detecteur
    sky = (top > 150) & ((np.abs(im[:60, :, 0] - im[:60, :, 2]) < 45) | (top > 200)
                         | ((im[:60, :, 2] - im[:60, :, 0]) > 30))
    sky_frac = float(sky.mean())

    # bande basse occupee par un vehicule de releve : lignes quasi uniformes
    bot = g[158:]
    row_std = bot.std(1)
    veh_frac = float((row_std < 9).mean())

    # blocs uniformes (mur, sol nu, haie dense, capot)
    u = uniform_filter(g, 16)
    sq = uniform_filter(g * g, 16) - u * u
    unif_frac = float((sq < 36).mean())

    # vegetation : G dominant, saturation moyenne -> haie/arbres envahissants
    r, gg, b = im[..., 0], im[..., 1], im[..., 2]
    green = (gg > r + 12) & (gg > b + 8) & (gg > 60)
    green_frac = float(green.mean())

    # chaussee : gris peu sature dans le demi-cadre bas (tolere les ombres et contre-jour)
    low_r, low_g, low_b = r[100:], gg[100:], b[100:]
    low_l = g[100:]
    grey = (np.abs(low_r - low_g) < 22) & (np.abs(low_g - low_b) < 22)
    road_low = float((grey & (low_l > 40) & (low_l < 220)).mean())

    # haut d'image sombre : canopee/facades a contre-jour ou camera vers le haut
    top_dark = float((g[:99] < 90).mean())

    return dict(lum=round(lum, 1), contrast=round(contrast, 1), sharp=round(sharp, 1),
                sky=round(sky_frac, 3), veh=round(veh_frac, 3), unif=round(unif_frac, 3),
                green=round(green_frac, 3), road=round(road_low, 3), tdark=round(top_dark, 3))


def angdiff(a, b):
    return min((a - b) % 360, (b - a) % 360)


def judge(m, sec):
    """Retourne (q 0-1, ok, reasons). Rejets durs d'abord, score souple ensuite."""
    r = []
    dj = m.get("d_junc")
    if dj is not None and dj < 15:
        r.append("carrefour")
    if m["kind"] == "flat" and m.get("az") is not None and sec.get("bearing") is not None:
        if angdiff(m["az"] % 180, sec["bearing"] % 180) > 35:
            r.append("orientation")
    M = m.get("qm") or {}
    if M:
        if M["lum"] < 55:
            r.append("sombre")
        if M["contrast"] < 22:
            r.append("plat")
        if M["sharp"] < 60:
            r.append("flou")
        # ciel ne rejette que si la rue n'est plus lisible — un beau ciel d'ete
        # sur une vue de route bien degagee ne doit pas etre penalise
        if M["sky"] > 0.45 and M["road"] < 0.30:
            r.append("ciel")
        # vue plongee sans horizon : la camera regarde le sol, pas la rue
        if M["sky"] < 0.04:
            r.append("sans_ciel")
        # vegetation dominante : chemin pieton / parc, pas la chaussee
        if M["green"] > 0.25:
            r.append("vegetation")
        # chemin de terre dans la vegetation : vegetation notable + peu de chaussee
        if M["green"] > 0.15 and M["road"] < 0.25:
            r.append("chemin")
        if M["veh"] > 0.28:
            r.append("vehicule")
        if M["unif"] > 0.62 and M["road"] < 0.20:
            r.append("uniforme")
        # haut de cadre masque par canopee/materiel sombre (camera vers le haut ou obstacle)
        if M.get("tdark", 0) > 0.55:
            r.append("haut_sombre")
    if r:
        return 0.0, False, r

    q = 0.55
    if M:
        q += min(0.25, M["road"] * 0.6)              # rue visible en bas
        q += min(0.10, M["contrast"] / 400)          # texture
        q += min(0.08, M["sharp"] / 4000)            # nettete
        q -= min(0.22, M["sky"] * 0.35)              # ciel envahissant
        q -= min(0.15, M["green"] * 0.3)             # haie dominante
        q -= min(0.15, M["unif"] * 0.2)
        q -= min(0.15, M["veh"] * 0.5)
        q -= min(0.18, M.get("tdark", 0) * 0.3)      # canopee/envahissement du haut
        if M["lum"] < 80:
            q -= 0.08
    if m.get("pitch") is not None and abs(m["pitch"]) >= 14:
        q -= 0.10                                     # vue plafond/sol
    if m.get("score") is not None:                    # score rue du recadrage 360
        q += (m["score"] - 0.6) * 0.25
    if dj is not None:
        if dj < 25:
            q -= 0.15
        elif dj > 40:
            q += 0.05
    d = m.get("d") or 0
    if d > 10:
        q -= 0.08                                     # camera excentree du troncon
    return round(min(1, max(0, q)), 3), True, []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seuil", type=float, default=0.45, help="score minimal pour etre eligible")
    ap.add_argument("--rejudge", action="store_true",
                    help="rejuge aussi les sections deja approuvees (sinon le choix photo est epingle)")
    a = ap.parse_args()

    idx_path = CACHE / "photos_index.json"
    idx = json.loads(idx_path.read_text(encoding="utf-8"))
    rev_path = DATA / "photo_review.json"
    prev_rev = json.loads(rev_path.read_text(encoding="utf-8")) if rev_path.exists() else {}
    # epinglage : une section deja approuvee dont la photo choisie existe garde
    # sa selection — une amelioration du juge ne doit jamais changer une photo
    # deja publiee (regression silencieuse sur les artefacts en ligne)
    pinned = set()
    if not a.rejudge:
        for sk, r in prev_rev.items():
            if not r.get("ok"):
                continue
            sec = idx.get(sk)
            files = {m["file"] for m in sec["photos"]} if sec else set()
            if r.get("photo") in files:
                pinned.add(sk)

    n_img = 0
    for sk, sec in idx.items():
        if sk in pinned:
            continue
        for m in sec["photos"]:
            fn = CACHE / "photos" / m["file"]
            if not fn.exists():
                continue
            try:
                m["qm"] = metrics(fn)
            except Exception:
                m["qm"] = None
            n_img += 1
            m["q"], m["qok"], m["qreasons"] = judge(m, sec)

    idx_path.write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")

    # selection : meilleure photo eligible par section (+ corrections humaines explicites)
    rev_path = DATA / "photo_review.json"
    rev = json.loads(rev_path.read_text(encoding="utf-8")) if rev_path.exists() else {}
    ovr_path = DATA / "photo_overrides.json"
    ovr = json.loads(ovr_path.read_text(encoding="utf-8")) if ovr_path.exists() else {}
    n_ok = n_rej = 0
    reasons = collections.Counter()
    by_prod = collections.defaultdict(lambda: [0, 0])   # [eligibles, total]
    by_sel = collections.Counter()                     # photos retenues
    for seckey, sec in idx.items():
        if not sec["photos"]:
            continue
        for m in sec["photos"]:
            by_prod[m.get("producer") or "?"][1] += 1
            if m.get("qok") and m.get("q", 0) >= a.seuil:
                by_prod[m.get("producer") or "?"][0] += 1
        if seckey in pinned:
            n_ok += 1
            pm = next((m for m in sec["photos"]
                       if m["file"] == prev_rev.get(seckey, {}).get("photo")), None)
            if pm is not None:
                by_sel[pm.get("producer") or "?"] += 1
            continue
        elig = [m for m in sec["photos"] if m["qok"] and m["q"] >= a.seuil]
        prev = rev.get(seckey, {})
        if elig:
            best = max(elig, key=lambda m: m["q"])
            if seckey in ovr:
                cand = next((m for m in elig if m["file"] == ovr[seckey]), None)
                if cand is not None:
                    best = cand
            rev[seckey] = dict(photo=best["file"], ok=True, q=best["q"], auto=True)
            by_sel[best.get("producer") or "?"] += 1
            n_ok += 1
        else:
            why = collections.Counter(r for m in sec["photos"] for r in m.get("qreasons", []))
            reasons.update(why)
            rev[seckey] = dict(photo=prev.get("photo"), ok=False, auto=True,
                               reasons=sorted(why))
            n_rej += 1
    rev_path.write_text(json.dumps(rev, ensure_ascii=False, indent=1), encoding="utf-8")

    qs = sorted(m["q"] for v in idx.values() for m in v["photos"] if "q" in m)
    dist = collections.Counter(round(q, 1) for q in qs)
    lines = [
        f"photos analysees : {n_img}",
        f"sections avec >=1 photo : {sum(1 for v in idx.values() if v['photos'])}",
        f"sections retenues (auto) : {n_ok}  |  rejetees : {n_rej}  |  epinglees : {len(pinned)}",
        f"causes de rejet : {dict(reasons)}",
        f"distribution q : {dict(sorted(dist.items()))}",
        "contribution par producteur (retenues / eligibles / total) :",
        *[f"  {p:22} {by_sel.get(p, 0)}/{v[0]}/{v[1]}"
          for p, v in sorted(by_prod.items(),
                             key=lambda kv: -by_sel.get(kv[0], 0))],
    ]
    LAB.mkdir(exist_ok=True)
    (LAB / "photo_quality_report.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
