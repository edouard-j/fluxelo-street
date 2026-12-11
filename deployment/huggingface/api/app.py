"""Mini-API du jeu STREET — a heberger dans un Space Hugging Face `sdk: docker`.

Deux services :
- collecte des suggestions des joueurs (suggestions.jsonl dans le dataset) ;
- statistiques agregees de parties (stats.json : nombre de parties, moyenne).

Stockage durable : un Dataset Hugging Face (privé de préférence), via HF_TOKEN.
Sans HF_TOKEN ni DATASET_ID : mode développement, tout reste en mémoire.

Secrets à configurer dans les réglages du Space :
- HF_TOKEN    : token Hugging Face avec droit « write »
- DATASET_ID  : ex. « edouard-jourdan/fluxelo-street-data » (créé au 1er boot)
- CORS_ORIGIN : origine autorisée (« * » par défaut — la donnée n'est pas sensible)
"""
import json, os, re, threading, time
from collections import defaultdict
from datetime import datetime, timezone

from flask import Flask, jsonify, request

app = Flask(__name__)

HF_TOKEN = os.environ.get("HF_TOKEN", "")
DATASET_ID = os.environ.get("DATASET_ID", "")
CORS_ORIGIN = os.environ.get("CORS_ORIGIN", "*")

LOCK = threading.Lock()
_stats = {"games": 0, "sum_score": 0.0, "sum_rounds": 0,
          "modes": defaultdict(int), "terrs": defaultdict(int),
          "updated": None}
_suggestions = []          # contenu complet de suggestions.jsonl en mémoire
_dirty = {"stats": False, "suggest": False}
_rate = defaultdict(float)  # ip -> timestamp du dernier POST accepté


# ---------- stockage dataset ----------

def _hf():
    if not (HF_TOKEN and DATASET_ID):
        return None
    from huggingface_hub import HfApi
    return HfApi(token=HF_TOKEN)


def _load(fname):
    """Télécharge un fichier du dataset ; None s'il n'existe pas encore."""
    api = _hf()
    if api is None:
        return None
    try:
        from huggingface_hub import hf_hub_download
        p = hf_hub_download(DATASET_ID, fname, repo_type="dataset")
        with open(p, encoding="utf-8") as f:
            return f.read()
    except Exception:
        return None


def _save(fname, text):
    api = _hf()
    if api is None:
        return False
    try:
        api.upload_file(path_or_fileobj=text.encode("utf-8"), repo_id=DATASET_ID,
                        path_in_repo=fname, repo_type="dataset",
                        commit_message="street: " + fname)
        return True
    except Exception as e:
        app.logger.warning("upload %s impossible : %s", fname, e)
        return False


def _flusher():
    """Vide sur le dataset ce qui a changé, toutes les 20 s."""
    while True:
        time.sleep(20)
        with LOCK:
            if _dirty["stats"]:
                s = dict(_stats); s["modes"] = dict(s["modes"]); s["terrs"] = dict(s["terrs"])
                if _save("stats.json", json.dumps(s, ensure_ascii=False, indent=1)):
                    _dirty["stats"] = False
            if _dirty["suggest"]:
                if _save("suggestions.jsonl", "\n".join(_suggestions) + "\n"):
                    _dirty["suggest"] = False


def _boot():
    global _suggestions
    api = _hf()
    if api is not None:
        try:  # crée le dataset privé au premier démarrage s'il n'existe pas
            api.create_repo(DATASET_ID, repo_type="dataset", private=True, exist_ok=True)
        except Exception as e:
            app.logger.warning("dataset %s : %s", DATASET_ID, e)
    raw = _load("stats.json")
    if raw:
        try:
            s = json.loads(raw)
            with LOCK:
                _stats.update({k: v for k, v in s.items() if k in _stats})
                _stats["modes"] = defaultdict(int, s.get("modes", {}))
                _stats["terrs"] = defaultdict(int, s.get("terrs", {}))
        except Exception:
            pass
    raw = _load("suggestions.jsonl")
    if raw:
        _suggestions = [l for l in raw.splitlines() if l.strip()]
    threading.Thread(target=_flusher, daemon=True).start()


# ---------- helpers ----------

def _cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = CORS_ORIGIN
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return resp


@app.after_request
def cors_all(resp):
    return _cors(resp)


@app.route("/", defaults={"_": ""}, methods=["OPTIONS"])
@app.route("/<path:_>", methods=["OPTIONS"])
def preflight(_):
    return _cors(app.make_response(""))


def _throttle(min_gap):
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "?").split(",")[0].strip()
    key = ip + ":" + request.path  # un seau par client et par route
    now = time.time()
    if now - _rate[key] < min_gap:
        return False
    _rate[key] = now
    if len(_rate) > 5000:
        _rate.clear()
    return True


def _clean(text, n):
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", str(text))[:n]


# ---------- routes ----------

@app.get("/")
def home():
    return jsonify(service="street-api",
                   persist=bool(HF_TOKEN and DATASET_ID),
                   endpoints=["/api/stats", "/api/event", "/api/suggest"])


@app.get("/api/stats")
def stats():
    with LOCK:
        g = _stats["games"]
        avg6 = round(6 * _stats["sum_score"] / _stats["sum_rounds"], 1) if _stats["sum_rounds"] else None
        return jsonify(ok=True, games=g, avg=avg6,
                       modes=dict(_stats["modes"]), terrs=dict(_stats["terrs"]),
                       updated=_stats["updated"])


@app.post("/api/event")
def event():
    if not _throttle(1.0):
        return jsonify(ok=False, error="trop rapide"), 429
    b = request.get_json(silent=True) or {}
    mode = str(b.get("mode", ""))[:10]
    if mode not in ("duel", "estim"):
        return jsonify(ok=False, error="mode invalide"), 400
    try:
        score = min(24.0, max(0.0, float(b.get("score", 0))))
        rounds = min(20, max(1, int(b.get("rounds", 6))))
    except (TypeError, ValueError):
        return jsonify(ok=False, error="score invalide"), 400
    terr = _clean(b.get("terr", "?"), 40)
    with LOCK:
        _stats["games"] += 1
        _stats["sum_score"] += score
        _stats["sum_rounds"] += rounds
        _stats["modes"][mode] += 1
        _stats["terrs"][terr] += 1
        _stats["updated"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        _dirty["stats"] = True
        n = _stats["games"]
    return jsonify(ok=True, games=n)


@app.post("/api/suggest")
def suggest():
    if not _throttle(5.0):
        return jsonify(ok=False, error="trop rapide"), 429
    b = request.get_json(silent=True) or {}
    text = _clean(b.get("text", ""), 1000).strip()
    if len(text) < 3:
        return jsonify(ok=False, error="texte trop court"), 400
    entry = {"t": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "text": text, "ctx": _clean(b.get("ctx", ""), 200)}
    with LOCK:
        _suggestions.append(json.dumps(entry, ensure_ascii=False))
        _dirty["suggest"] = True
    return jsonify(ok=True)


_boot()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=7860)
