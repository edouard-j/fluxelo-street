"""Discovery 14 - `out meta` Overpass : version/timestamp par voie = proxy bon marche du risque de changement (sans requete [date:])."""
import sys, time, requests
sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "tmja-poc-discovery/0.1 (internal research, local use)", "Accept": "*/*"}
q = '[out:json][timeout:25];way["highway"]["name"="Boulevard Burdeau"](45.985,4.70,46.005,4.74);out meta;'
for ep in ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter"]:
    t = time.time()
    try:
        r = requests.post(ep, data={"data": q}, headers=UA, timeout=40); print(ep, r.status_code, round(time.time() - t, 1), "s")
        if r.status_code == 200:
            els = r.json()["elements"]; print("ways:", len(els))
            for e in els[:4]: print({k: e.get(k) for k in ("id", "version", "timestamp", "changeset")})
            break
    except Exception as ex: print(ep, "ERR", type(ex).__name__)
