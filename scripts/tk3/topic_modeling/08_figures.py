import json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from labels import GRIEVANCE, THEMES, ABROAD
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
COL = {"M1": "#0072B2", "M2": "#D55E00", "M3": "#009E73", "M4": "#CC79A7", "M5": "#E69F00", "Noise": "#9E9E9E", "Lainnya": "#C8C8C8"}
info = pd.read_csv("out/topic_info.csv"); dt = pd.read_csv("out/doc_topics.csv")
info["label"] = info.topic.map(lambda t: GRIEVANCE[t][0]); info["theme"] = info.topic.map(lambda t: GRIEVANCE[t][1])
info["theme_name"] = info.theme.map(THEMES); info.to_csv("out/topic_info_labeled.csv", index=False)
dt["theme"] = dt.topic.map(lambda t: GRIEVANCE[t][1])
# Fig 1: topic prevalence
d = info[info.topic != -1].sort_values("n")
fig, ax = plt.subplots(figsize=(7.2, 6.2))
ax.barh([f"T{t}  {l}" for t, l in zip(d.topic, d.label)], d.n, color=[COL[x] for x in d.theme])
for y, (n, s) in enumerate(zip(d.n, d.share_pct)): ax.text(n + 2, y, f"{n} ({s}%)", va="center", fontsize=8)
ax.set_xlabel("Jumlah unggahan (n = 985; 49 outlier tidak ditampilkan)"); ax.set_xlim(0, d.n.max() * 1.3)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=COL[k], label=THEMES[k]) for k in ["M1", "M2", "M3", "M4", "M5", "Noise"]], loc="lower right", frameon=False, fontsize=8)
plt.tight_layout(); plt.savefig("out/fig1_topic_prevalence.png", dpi=300); plt.close()
# Fig 2: theme share per month
ct = pd.crosstab(dt.month, dt.theme, normalize="index")[["M1", "M2", "M3", "M4", "M5"]] * 100
n_month = dt.month.value_counts().sort_index()
fig, ax = plt.subplots(figsize=(7.2, 3.0))
im = ax.imshow(ct.T.values, aspect="auto", cmap="Blues", vmin=0, vmax=ct.values.max())
ax.set_yticks(range(5)); ax.set_yticklabels([THEMES[k] for k in ct.columns])
ax.set_xticks(range(len(ct))); ax.set_xticklabels([f"{m[5:]}/26\nn={n_month[m]}" for m in ct.index], fontsize=7.5)
for i in range(ct.shape[1]):
    for j in range(ct.shape[0]):
        v = ct.values[j, i]; ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7.5, color="white" if v > ct.values.max()*0.6 else "#222")
ax.spines[:].set_visible(False); cb = plt.colorbar(im, ax=ax, fraction=0.03); cb.set_label("% unggahan bulan itu", fontsize=8)
plt.tight_layout(); plt.savefig("out/fig2_theme_by_month.png", dpi=300); plt.close()
ct.round(1).to_csv("out/theme_by_month_pct.csv")
# Fig 3: abroad topics x nearest grievance topic
ai = pd.read_csv("out/abroad_topic_info.csv"); ad = pd.read_csv("out/abroad_doc_topics.csv")
KEY = [5, 2, 1, 4]
def grp(t):
    t = int(t)
    if t in KEY: return f"T{t}"
    if t == 15: return "T15 iklan"
    if t == -1: return "Tidak mirip"
    return "Topik lain"
ad["g"] = ad.grievance_topic.map(grp)
cols = [f"T{k}" for k in KEY] + ["Topik lain", "T15 iklan", "Tidak mirip"]
x = pd.crosstab(ad.abroad_topic, ad.g).reindex(columns=cols, fill_value=0)
xp = x.div(x.sum(axis=1), axis=0) * 100
order = ai.sort_values("n", ascending=False).abroad_topic.tolist(); xp = xp.loc[order]
GC = {"T5": "#D55E00", "T2": "#E69F00", "T1": "#0072B2", "T4": "#56B4E9", "Topik lain": "#009E73", "T15 iklan": "#9E9E9E", "Tidak mirip": "#D9D9D9"}
GL = {"T5": "T5 Janji lapangan kerja & luar negeri", "T2": "T2 Frustrasi & sindiran politik", "T1": "T1 Tekanan ekonomi",
      "T4": "T4 Nasib pekerja Indonesia", "Topik lain": "15 topik keresahan lain", "T15 iklan": "T15 Iklan lowongan", "Tidak mirip": "Tidak mirip (sim < 0,5)"}
fig, ax = plt.subplots(figsize=(7.2, 3.6)); left = np.zeros(len(xp))
for c in cols:
    ax.barh(range(len(xp)), xp[c], left=left, color=GC[c], label=GL[c]); left += xp[c].values
ax.set_yticks(range(len(xp))); ax.set_yticklabels([f"A{t}  {ABROAD[t]} (n={int(ai.set_index('abroad_topic').n[t])})" for t in xp.index], fontsize=8)
ax.invert_yaxis(); ax.set_xlabel("% unggahan tentang luar negeri, menurut topik keresahan terdekat"); ax.set_xlim(0, 100)
ax.legend(ncol=3, fontsize=7, frameon=False, loc="upper center", bbox_to_anchor=(0.3, -0.18))
plt.tight_layout(); plt.savefig("out/fig3_abroad_x_grievance.png", dpi=300, bbox_inches="tight"); plt.close()
xp.round(1).to_csv("out/abroad_x_grievance_topic_pct.csv")
ai["label"] = ai.abroad_topic.map(ABROAD); ai.to_csv("out/abroad_topic_info_labeled.csv", index=False)
# theme totals
tt = info.groupby(["theme", "theme_name"]).n.sum().reset_index(); tt["pct"] = (100*tt.n/985).round(1); print(tt)
print(xp.round(0))
