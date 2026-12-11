"""Genere des planches-montages pour la revue visuelle des photos.

cache/review/grid_XX.jpg : grille 2x2, chaque cellule = photo + bandeau
(seckey, nom, tmja, score, pitch/roll, distance, date, producteur, licence).
lab/contact_sheet.html : version HTML complete (toutes les cellules, cliquable).

Usage : .venv\\Scripts\\python.exe scripts\\review_sheet.py [--cols 2] [--per 8]
"""
import sys, json, pathlib, argparse, html
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8")
CACHE, LAB = pathlib.Path("cache"), pathlib.Path("lab")
CELL_W, CELL_H, BAND = 800, 450, 34

def cell(seckey, meta, sec):
    im = Image.open(CACHE / "photos" / meta["file"]).resize((CELL_W, CELL_H), Image.LANCZOS)
    c = Image.new("RGB", (CELL_W, CELL_H + BAND), (10, 14, 28))
    c.paste(im, (0, BAND))
    d = ImageDraw.Draw(c)
    try:
        font = ImageFont.truetype("segoeui.ttf", 15)
    except Exception:
        font = ImageFont.load_default()
    dj = meta.get("d_junc")
    label = (f"{seckey[-6:]}_{meta['n']}  {sec['name'][:34]}  |  {sec['tmja2']:.0f} v/j  |  "
             f"sc {meta.get('score')}  p{meta.get('pitch')} r{meta.get('roll')}  d{meta.get('d')}m  "
             f"j{'' if dj is None else round(dj)}m  {meta.get('producer')} {meta.get('date')}")
    d.text((8, BAND // 2 - 8), label, fill=(235, 240, 250), font=font)
    return c

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per", type=int, default=8, help="cellules par planche (2 colonnes)")
    ap.add_argument("--new", action="store_true", help="seulement les sections absentes de photo_review.json")
    a = ap.parse_args()
    idx = json.loads((CACHE / "photos_index.json").read_text(encoding="utf-8"))
    seen = set()
    if a.new:
        seen = set(json.loads(pathlib.Path("data/photo_review.json").read_text(encoding="utf-8")))
    cells = []
    for seckey, sec in sorted(idx.items(), key=lambda kv: kv[1]["name"]):
        if seckey in seen:
            continue
        for m in sec["photos"]:
            cells.append((seckey, m, sec))
    per = a.per
    cols = 2
    rows = per // cols
    out = CACHE / "review"; out.mkdir(exist_ok=True)
    ngrid = 0
    for i in range(0, len(cells), per):
        chunk = cells[i:i + per]
        g = Image.new("RGB", (cols * CELL_W, rows * (CELL_H + BAND)), (5, 7, 15))
        for k, (seckey, m, sec) in enumerate(chunk):
            g.paste(cell(seckey, m, sec), ((k % cols) * CELL_W, (k // cols) * (CELL_H + BAND)))
        g.save(out / f"grid_{ngrid:02d}.jpg", quality=80)
        ngrid += 1

    # version HTML pour revue humaine dans le labo
    h = ["<!doctype html><meta charset=utf-8><title>Revue photos</title>",
         "<style>body{background:#0a0f1e;color:#eee;font:14px sans-serif}",
         ".c{display:inline-block;margin:8px;border:1px solid #334;vertical-align:top;width:480px}",
         ".c img{width:480px;display:block}.c div{padding:4px;font-size:12px}</style>"]
    for seckey, m, sec in cells:
        rel = "../cache/photos/" + m["file"]
        h.append(f'<div class=c><img src="{rel}"><div><b>{seckey}_{m["n"]}</b> {html.escape(sec["name"])}'
                 f' · {sec["tmja2"]:.0f} v/j · score {m.get("score")} · p{m.get("pitch")} r{m.get("roll")}'
                 f' · d{m.get("d")}m · {m.get("producer")} {m.get("date")} {m.get("license")}</div></div>')
    (LAB / "contact_sheet.html").write_text("\n".join(h), encoding="utf-8")
    print(f"{len(cells)} photos -> {ngrid} planches dans cache/review/ + lab/contact_sheet.html")

if __name__ == "__main__":
    main()
