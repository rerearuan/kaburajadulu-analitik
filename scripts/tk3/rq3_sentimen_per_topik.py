"""RQ-3 TK-3: evaluasi model sentimen + sebaran sentimen per topik dan per tema.

Kamu cukup menyiapkan SATU file prediksi dari model sentimenmu:
    prediksi.csv  ->  kolom post_id dan sentimen_pred (boleh nama lain, atur dengan --kolom-pred)
Label boleh positif/negatif/netral atau positive/negative/neutral (otomatis diseragamkan).

Contoh:
    python rq3_sentimen_per_topik.py --prediksi prediksi.csv --gold gold_sentimen_gabungan.csv --out hasil_rq3

Tanpa --gold, bagian evaluasi dilewati dan hanya sentimen per topik yang dihitung
(berguna untuk dicoba sebelum label final dari Joshua dan Salomo masuk).

Masukan lain (default sudah ada di folder ini):
    doc_topics.csv          topik keresahan T0-T19 untuk 985 unggahan
    abroad_doc_topics.csv   topik luar negeri A0-A6 untuk 447 unggahan
    label_topik.csv         nama topik dan tema

Keluaran di folder --out:
    evaluasi_per_kelas.csv, evaluasi_ringkas.txt, confusion_matrix.csv, gambar_confusion_matrix.png
    sentimen_per_topik_keresahan.csv, sentimen_per_tema.csv, sentimen_per_topik_luar_negeri.csv
    gambar_heatmap_sentimen_topik.png, gambar_heatmap_sentimen_luar_negeri.png
    salah_prediksi_untuk_dibaca.csv  (post_id saja; buka teksnya di corpus.csv untuk analisis kesalahan)

Butuh: pandas, scikit-learn, matplotlib.
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix, f1_score, accuracy_score

KELAS = ["negatif", "netral", "positif"]
PETA = {
    "negatif": "negatif", "negative": "negatif", "neg": "negatif",
    "netral": "netral", "neutral": "netral", "neu": "netral",
    "positif": "positif", "positive": "positif", "pos": "positif",
    "ragu": "ragu",
}


def seragamkan(s):
    s = s.fillna("").astype(str).str.strip().str.lower()
    hasil = s.map(PETA)
    tak_dikenal = sorted(set(s[hasil.isna() & (s != "") & (s != "nan")]))
    if tak_dikenal:
        raise SystemExit(f"Label tidak dikenal: {tak_dikenal}. Tambahkan ke PETA di bagian atas skrip "
                         f"(misalnya 'label_0': 'negatif').")
    return hasil


def pendek(t, n=48):
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def baca(path):
    return pd.read_csv(path, encoding="utf-8-sig", dtype={"post_id": str})


def heatmap(tabel_pct, judul, path):
    fig, ax = plt.subplots(figsize=(7, 0.42 * len(tabel_pct) + 1.6))
    im = ax.imshow(tabel_pct[KELAS].values, cmap="Blues", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(len(KELAS)), KELAS)
    ax.set_yticks(range(len(tabel_pct)), tabel_pct.index)
    for i in range(len(tabel_pct)):
        for j, k in enumerate(KELAS):
            v = tabel_pct.iloc[i][k]
            ax.text(j, i, f"{v:.0f}%", ha="center", va="center", fontsize=8,
                    color="white" if v > 60 else "black")
    ax.set_title(judul, fontsize=10)
    fig.colorbar(im, ax=ax, fraction=0.04, label="% unggahan dalam topik")
    plt.tight_layout()
    plt.savefig(path, dpi=300, bbox_inches="tight")
    plt.close()


def per_grup(df, kolom, label_map, urutan=None):
    t = pd.crosstab(df[kolom], df["sentimen_pred"]).reindex(columns=KELAS, fill_value=0)
    if urutan is not None:
        t = t.reindex([u for u in urutan if u in t.index])
    n = t.sum(axis=1)
    pct = t.div(n, axis=0) * 100
    out = pd.DataFrame({"nama": [label_map.get(i, str(i)) for i in t.index], "n": n})
    for k in KELAS:
        out[f"{k}_n"] = t[k]
        out[f"{k}_pct"] = pct[k].round(1)
    out["dominan"] = pct.idxmax(axis=1)
    return out, pct


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prediksi", required=True)
    ap.add_argument("--kolom-pred", default="sentimen_pred")
    ap.add_argument("--gold", default=None, help="gold_sentimen_gabungan.csv (kolom post_id dan final)")
    ap.add_argument("--kolom-gold", default="final")
    ap.add_argument("--doc-topics", default="doc_topics.csv")
    ap.add_argument("--abroad", default="abroad_doc_topics.csv")
    ap.add_argument("--label", default="label_topik.csv")
    ap.add_argument("--out", default="hasil_rq3")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    pred = baca(a.prediksi)[["post_id", a.kolom_pred]].rename(columns={a.kolom_pred: "sentimen_pred"})
    pred["sentimen_pred"] = seragamkan(pred["sentimen_pred"])
    print(f"Prediksi: {len(pred)} unggahan, sebaran {pred.sentimen_pred.value_counts().to_dict()}")

    # ---------- 1. Evaluasi terhadap gold label ----------
    if a.gold:
        gold = baca(a.gold)[["post_id", a.kolom_gold]].rename(columns={a.kolom_gold: "gold"})
        gold["gold"] = seragamkan(gold["gold"])
        kosong = gold.gold.isna().sum()
        ragu = (gold.gold == "ragu").sum()
        g = gold[gold.gold.isin(KELAS)].merge(pred, on="post_id", how="left")
        hilang = g.sentimen_pred.isna().sum()
        if hilang:
            print(f"PERINGATAN: {hilang} unggahan gold tidak punya prediksi, dilewati.")
        g = g.dropna(subset=["sentimen_pred"])
        rep = classification_report(g.gold, g.sentimen_pred, labels=KELAS, output_dict=True, zero_division=0)
        pd.DataFrame(rep).T.round(3).to_csv(f"{a.out}/evaluasi_per_kelas.csv")
        cm = confusion_matrix(g.gold, g.sentimen_pred, labels=KELAS)
        pd.DataFrame(cm, index=[f"gold_{k}" for k in KELAS], columns=[f"pred_{k}" for k in KELAS]) \
            .to_csv(f"{a.out}/confusion_matrix.csv")
        macro = f1_score(g.gold, g.sentimen_pred, labels=KELAS, average="macro", zero_division=0)
        ringkas = (f"n dievaluasi = {len(g)} (label 'ragu' dikeluarkan: {ragu}; final kosong: {kosong})\n"
                   f"Akurasi = {accuracy_score(g.gold, g.sentimen_pred):.3f}\n"
                   f"Macro-F1 = {macro:.3f}\n\n"
                   + classification_report(g.gold, g.sentimen_pred, labels=KELAS, digits=3, zero_division=0)
                   + "\nConfusion matrix (baris = gold, kolom = prediksi, urutan negatif/netral/positif):\n"
                   + str(cm) + "\n")
        open(f"{a.out}/evaluasi_ringkas.txt", "w", encoding="utf-8").write(ringkas)
        print(ringkas)
        fig, ax = plt.subplots(figsize=(4.2, 3.6))
        ax.imshow(cm, cmap="Blues")
        ax.set_xticks(range(3), KELAS); ax.set_yticks(range(3), KELAS)
        ax.set_xlabel("Prediksi model"); ax.set_ylabel("Label manual (gold)")
        for i in range(3):
            for j in range(3):
                ax.text(j, i, cm[i, j], ha="center", va="center",
                        color="white" if cm[i, j] > cm.max() / 2 else "black")
        plt.tight_layout(); plt.savefig(f"{a.out}/gambar_confusion_matrix.png", dpi=300); plt.close()
        salah = g[g.gold != g.sentimen_pred][["post_id", "gold", "sentimen_pred"]]
        salah.to_csv(f"{a.out}/salah_prediksi_untuk_dibaca.csv", index=False)
        print(f"{len(salah)} prediksi salah disimpan untuk analisis kesalahan (mis. sarkasme terbaca netral).")

    # ---------- 2. Sentimen per topik keresahan dan per tema ----------
    lab = pd.read_csv(a.label)
    lk = lab[lab.model == "keresahan"]
    nama_t = {int(r.topic): ("Outlier" if r.topic == -1 else f"{r.kode} {r.label}") for r in lk.itertuples()}
    tema_nama = dict(zip(lk.theme, lk.theme_name))
    tema_topik = dict(zip(lk.topic.astype(int), lk.theme))

    dt = baca(a.doc_topics)[["post_id", "topic"]]
    d = dt.merge(pred, on="post_id", how="left")
    if d.sentimen_pred.isna().any():
        print(f"PERINGATAN: {d.sentimen_pred.isna().sum()} unggahan topik tanpa prediksi, dilewati.")
    d = d.dropna(subset=["sentimen_pred"])
    d = d[d.sentimen_pred.isin(KELAS)]
    d["tema"] = d.topic.map(tema_topik)

    urutan_t = lk.sort_values("n", ascending=False).topic.astype(int).tolist()
    tab_t, pct_t = per_grup(d, "topic", nama_t, urutan_t)
    tab_t.to_csv(f"{a.out}/sentimen_per_topik_keresahan.csv", index_label="topic")
    pct_t.index = [f"{pendek(nama_t[i])} (n={n})" for i, n in zip(pct_t.index, tab_t.n)]
    heatmap(pct_t, "Sebaran sentimen per topik keresahan", f"{a.out}/gambar_heatmap_sentimen_topik.png")

    urutan_m = ["M1", "M2", "M3", "M4", "M5", "Campuran", "Noise", "Lainnya"]
    tab_m, _ = per_grup(d, "tema", tema_nama, urutan_m)
    tab_m.to_csv(f"{a.out}/sentimen_per_tema.csv", index_label="tema")
    print("\nSentimen per tema (%):")
    print(tab_m[["nama", "n"] + [f"{k}_pct" for k in KELAS] + ["dominan"]].to_string())

    # ---------- 3. Sentimen per topik luar negeri ----------
    la = lab[lab.model == "luar_negeri"]
    nama_a = {int(r.topic): f"{r.kode} {r.label}" for r in la.itertuples()}
    ab = baca(a.abroad)[["post_id", "abroad_topic"]].merge(pred, on="post_id", how="left")
    ab = ab.dropna(subset=["sentimen_pred"])
    ab = ab[ab.sentimen_pred.isin(KELAS)]
    tab_a, pct_a = per_grup(ab, "abroad_topic", nama_a, sorted(nama_a))
    tab_a.to_csv(f"{a.out}/sentimen_per_topik_luar_negeri.csv", index_label="abroad_topic")
    pct_a.index = [f"{pendek(nama_a[i])} (n={n})" for i, n in zip(pct_a.index, tab_a.n)]
    heatmap(pct_a, "Sebaran sentimen per topik luar negeri", f"{a.out}/gambar_heatmap_sentimen_luar_negeri.png")
    print("\nSentimen per topik luar negeri (%):")
    print(tab_a[["nama", "n"] + [f"{k}_pct" for k in KELAS] + ["dominan"]].to_string())
    print(f"\nSelesai. Semua keluaran ada di folder {a.out}/")


if __name__ == "__main__":
    main()
