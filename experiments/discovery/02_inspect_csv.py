"""Discovery 02 - le CSV de trafics."""
import sys
import pandas as pd, numpy as np

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250, "display.max_columns", 60)
df = pd.read_csv("tmja_rhone/trafics_fluxelo_fr_emt2307_v2_2s.csv", dtype={"emprise": str, "dep": str})
print(df.dtypes, "\nshape", df.shape)
print("\ncount_id unique:", df.count_id.nunique(), "dupes:", df.count_id.duplicated().sum())
print("\ndep value_counts:\n", df.dep.value_counts().head(20))
print("\nemprise value_counts:\n", df.emprise.value_counts().head(20))
print("\ndescribe:\n", df[["s1_tmja", "s2_tmja", "s12_tmja", "2s_tmja"]].describe(percentiles=[.1, .25, .5, .75, .9, .99, .999]).T)
print("\n2s_tmja != 0:", (df["2s_tmja"] != 0).sum(), " | s12==s1+s2:", (df.s12_tmja == df.s1_tmja + df.s2_tmja).mean(),
      " | |s12-(s1+s2)|<=1:", ((df.s12_tmja - df.s1_tmja - df.s2_tmja).abs() <= 1).mean())
print("\nquantiles s12:", df.s12_tmja.quantile([.5, .75, .9, .95, .99]).to_dict())
print("\nlignes avec s2==0:", (df.s2_tmja == 0).mean(), " s1==0:", (df.s1_tmja == 0).mean())
print("\nvaleurs s12 les plus frequentes:\n", df.s12_tmja.value_counts().head(12))
print("\nexemples 2s_tmja non nul:\n", df[df["2s_tmja"] != 0].head(10))
