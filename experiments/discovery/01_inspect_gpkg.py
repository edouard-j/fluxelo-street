"""Discovery 01 - structure des GeoPackages (lecture seule, immutable)."""
import sqlite3, sys, pathlib
import pyogrio, pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250, "display.max_columns", 60, "display.max_colwidth", 60)
DATA = pathlib.Path("tmja_rhone")

for name in ["emprises.gpkg", "reseau.gpkg", "reseau_mnt.gpkg"]:
    p = DATA / name
    print("=" * 100, f"\n{name}  ({p.stat().st_size/1e6:.1f} MB)")
    uri = f"file:{p.resolve().as_posix()}?mode=ro&immutable=1"
    con = sqlite3.connect(uri, uri=True)
    print("-- gpkg_contents:")
    for r in con.execute("select table_name,data_type,identifier,srs_id,min_x,min_y,max_x,max_y from gpkg_contents"):
        print("  ", r)
    print("-- gpkg_geometry_columns:")
    for r in con.execute("select * from gpkg_geometry_columns"):
        print("  ", r)
    print("-- tables:", [r[0] for r in con.execute("select name from sqlite_master where type='table' and name not like 'rtree_%'")])
    print("-- journal_mode:", con.execute("pragma journal_mode").fetchone())
    con.close()
    for lname, gtype in pyogrio.list_layers(p):
        info = pyogrio.read_info(p, layer=lname)
        print(f"-- layer {lname!r} geom={gtype} crs={info['crs']} n={info['features']}")
        print("   fields:", list(zip(info["fields"], info["dtypes"])))
        print("   total_bounds:", info["total_bounds"])
        df = pyogrio.read_dataframe(p, layer=lname, max_features=6, read_geometry=False)
        print(df.to_string())
