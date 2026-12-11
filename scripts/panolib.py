"""Briques reutilisables validees en decouverte : recherche Panoramax par bbox autour d'une ligne + recadrage perspective d'une photo 360 (equirectangulaire)."""
import numpy as np, requests
from scipy.ndimage import map_coordinates
from shapely.geometry import Point
from pyproj import Transformer

UA = {"User-Agent": "tmja-poc-street/0.2 (internal research, local use)"}
API = "https://api.panoramax.xyz/api"
to_ll, to_l93 = Transformer.from_crs(2154, 4326, always_xy=True), Transformer.from_crs(4326, 2154, always_xy=True)

def search_line(line, min_dt, margin=25, limit=200, timeout=30):
    x0, y0, x1, y1 = line.buffer(margin).bounds
    (lo0, la0), (lo1, la1) = to_ll.transform(x0, y0), to_ll.transform(x1, y1)
    r = requests.get(API + "/search", params={"bbox": f"{lo0},{la0},{lo1},{la1}", "datetime": f"{min_dt}T00:00:00Z/..", "limit": limit}, headers=UA, timeout=timeout)
    r.raise_for_status()
    return r.json()["features"]

def describe(feat, line):
    p = feat["properties"]; x, y = to_l93.transform(*feat["geometry"]["coordinates"])
    fov = (p.get("pers:interior_orientation") or {}).get("field_of_view")
    return dict(id=feat["id"], d=line.distance(Point(x, y)), pt=Point(x, y), is360=bool(fov and fov >= 359), az=p.get("view:azimuth"), date=p["datetime"][:10],
                producer=p.get("geovisio:producer"), license=p.get("license"), cam=(p.get("pers:interior_orientation") or {}).get("camera_model"), hd=feat["assets"]["hd"]["href"], sd=feat["assets"]["sd"]["href"])

def persp(img, yaw, pitch=0.0, hfov=90, W=1600, H=900, roll=0.0):
    """img: ndarray HxWx3 equirectangulaire. yaw (deg) relatif au centre de l'image : cap_voulu - view:azimuth.
    pitch>0 regarde vers le haut. roll corrige un horizon penche (rotation autour de l'axe de visée)."""
    h, w = img.shape[:2]
    f = (W / 2) / np.tan(np.radians(hfov) / 2)
    X, Y = np.meshgrid(np.arange(W) - (W - 1) / 2, (H - 1) / 2 - np.arange(H)); Z = np.full_like(X, f)
    cr, sr = np.cos(np.radians(roll)), np.sin(np.radians(roll)); X, Y = X * cr + Y * sr, -X * sr + Y * cr
    cp, sp = np.cos(np.radians(pitch)), np.sin(np.radians(pitch)); Y2, Z2 = Y * cp + Z * sp, -Y * sp + Z * cp
    cy, sy = np.cos(np.radians(yaw)), np.sin(np.radians(yaw)); X3, Z3 = X * cy + Z2 * sy, -X * sy + Z2 * cy
    lon, lat = np.arctan2(X3, Z3), np.arctan2(Y2, np.hypot(X3, Z3))
    sx, sy_ = (lon / (2 * np.pi) + 0.5) * (w - 1), (0.5 - lat / np.pi) * (h - 1)
    return np.stack([map_coordinates(img[..., c], [sy_, sx], order=1, mode="wrap") for c in range(3)], -1).astype(np.uint8)
