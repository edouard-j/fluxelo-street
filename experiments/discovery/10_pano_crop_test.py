"""Discovery 10 - recadrage perspective d'une photo 360 Panoramax orientee le long du troncon (preuve de faisabilite)."""
import sys, pathlib, time, io
import numpy as np, pandas as pd, requests
from PIL import Image
from scipy.ndimage import map_coordinates
from shapely.geometry import Point
from pyproj import Transformer
sys.stdout.reconfigure(encoding="utf-8")

CACHE = pathlib.Path("cache")
UA = {"User-Agent": "tmja-poc-discovery/0.1 (internal research, local use)"}
B, MIN_DT = "https://api.panoramax.xyz/api", "2023-11-20T00:00:00Z"
T_to_ll, T_to_l93 = Transformer.from_crs(2154, 4326, always_xy=True), Transformer.from_crs(4326, 2154, always_xy=True)

def persp(img, yaw, pitch=0.0, hfov=90, W=1600, H=900):
    h, w = img.shape[:2]
    f = (W / 2) / np.tan(np.radians(hfov) / 2)
    X, Y = np.meshgrid(np.arange(W) - (W - 1) / 2, (H - 1) / 2 - np.arange(H)); Z = np.full_like(X, f)
    cp, sp = np.cos(np.radians(pitch)), np.sin(np.radians(pitch)); Y2, Z2 = Y * cp + Z * sp, -Y * sp + Z * cp
    cy, sy = np.cos(np.radians(yaw)), np.sin(np.radians(yaw)); X3, Z3 = X * cy + Z2 * sy, -X * sy + Z2 * cy
    lon, lat = np.arctan2(X3, Z3), np.arctan2(Y2, np.hypot(X3, Z3))
    sx, sy_ = (lon / (2 * np.pi) + 0.5) * (w - 1), (0.5 - lat / np.pi) * (h - 1)
    return np.stack([map_coordinates(img[..., c], [sy_, sx], order=1, mode="wrap") for c in range(3)], -1).astype(np.uint8)

s = pd.read_pickle(CACHE / "sections_villefranche.pkl")
name = sys.argv[1] if len(sys.argv) > 1 else "Boulevard Burdeau"
e = s[(s.routename == name) & (s.len_m >= 100)].sort_values("len_m", ascending=False)
row = e.iloc[0]; line = row.geometry
print("troncon:", row.routename, "tmja2", row.tmja2, "len", round(row.len_m), "bearing", round(row.bearing), "lon/lat", round(row.lon, 5), round(row.lat, 5))
x0, y0, x1, y1 = line.buffer(25).bounds; (lo0, la0), (lo1, la1) = T_to_ll.transform(x0, y0), T_to_ll.transform(x1, y1)
r = requests.get(B + "/search", params={"bbox": f"{lo0},{la0},{lo1},{la1}", "datetime": MIN_DT + "/..", "limit": 200}, headers=UA, timeout=30); r.raise_for_status()
cands = []
for f in r.json()["features"]:
    p = f["properties"]; x, y = T_to_l93.transform(*f["geometry"]["coordinates"]); d = line.distance(Point(x, y))
    fov = (p.get("pers:interior_orientation") or {}).get("field_of_view")
    cands.append(dict(f=f, d=d, fov=fov, dt=p["datetime"][:10], az=p.get("view:azimuth"), mid=Point(x, y).distance(Point(row.mx, row.my))))
c = pd.DataFrame(cands); c = c[(c.d <= 12) & (c.fov >= 359)].sort_values(["mid"]).head(5)
print(c[["d", "fov", "dt", "az", "mid"]])
best = c.iloc[0]; f = best.f
hd = f["assets"]["hd"]["href"]; t = time.time(); rr = requests.get(hd, headers=UA, timeout=60); rr.raise_for_status()
print("HD:", len(rr.content) / 1e6, "MB in", round(time.time() - t, 1), "s | producer:", f["properties"].get("geovisio:producer"), "| license:", f["properties"].get("license"))
img = np.array(Image.open(io.BytesIO(rr.content)).convert("RGB")); print("pano shape:", img.shape)
for tag, bearing in [("fwd", row.bearing), ("back", (row.bearing + 180) % 360)]:
    yaw = ((bearing - best.az + 180) % 360) - 180
    t = time.time(); out = persp(img, yaw, hfov=90)
    fn = CACHE / f"crop_test_{tag}.jpg"; Image.fromarray(out).save(fn, quality=85)
    print(tag, "yaw", round(yaw), "->", fn, f"{fn.stat().st_size/1e3:.0f} KB", f"{time.time()-t:.1f}s")
Image.fromarray(img).resize((1600, 800)).save(CACHE / "crop_test_pano_preview.jpg", quality=80)

