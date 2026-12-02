#!/usr/bin/env python3
"""
generate_descriptive_charts.py
Menghasilkan grafik descriptive analytics (300 DPI) dan tabel statistik keterlibatan
dari korpus pra-pemrosesan tk2_v1 (preprocessed.csv).
"""

import argparse
import os
import re
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def main():
    parser = argparse.ArgumentParser(description="Generator grafik descriptive analytics TK-3")
    parser.add_argument(
        "--input",
        default="data/releases/tk2_v1/preprocessed.csv",
        help="Path ke preprocessed.csv (rilis tk2_v1)",
    )
    parser.add_argument(
        "--outdir",
        default="outputs/tk3_descriptive",
        help="Direktori keluaran untuk gambar dan tabel CSV",
    )
    args = parser.parse_args()

    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
    plt.rcParams["font.sans-serif"] = "Helvetica, Arial, DejaVu Sans"
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["figure.dpi"] = 300

    os.makedirs(args.outdir, exist_ok=True)
    df = pd.read_csv(args.input, dtype={"post_id": str})

    # -------------------------------------------------------------
    # 1. TEMPORAL DISTRIBUTION
    # -------------------------------------------------------------
    df["dt"] = pd.to_datetime(df["timestamp_wib"])
    month_counts = df["dt"].dt.to_period("M").value_counts().sort_index()
    months = [p.strftime("%b") for p in month_counts.index]
    counts = month_counts.values

    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.bar(months, counts, color="#2b5c8f", width=0.6, edgecolor="none", zorder=3)
    ax.plot(months, counts, color="#d95f02", marker="o", linewidth=2, markersize=6, zorder=4)

    for bar in bars:
        yval = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            yval + 3,
            int(yval),
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
            color="#1f2d3d",
        )

    ax.set_title("Distribusi Volume Unggahan Bulanan (Januari–Oktober 2026)", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Bulan (2026)", fontsize=10, labelpad=8)
    ax.set_ylabel("Jumlah Unggahan", fontsize=10, labelpad=8)
    ax.set_ylim(0, max(counts) + 25)
    ax.grid(axis="y", linestyle="--", alpha=0.5, zorder=0)
    plt.tight_layout()
    plt.savefig(os.path.join(args.outdir, "fig_descriptive_temporal.png"), dpi=300)
    plt.close()

    # -------------------------------------------------------------
    # 2. CONTENT CHARACTERISTICS (WORDS & HASHTAGS)
    # -------------------------------------------------------------
    hashtags = []
    for t in df["text_raw"]:
        tags = re.findall(r"#\w+", str(t))
        for tag in tags:
            clean_tag = re.sub(r"[^#a-zA-Z0-9_]", "", tag.lower())
            if len(clean_tag) > 1:
                hashtags.append(clean_tag)

    stopwords = {
        "yang", "di", "dan", "ini", "itu", "untuk", "dari", "ke", "ada", "bisa",
        "karena", "kalau", "aja", "ya", "ga", "gak", "tidak", "dengan", "tapi",
        "aku", "gue", "dia", "mereka", "kita", "mau", "udah", "buat", "sama",
        "juga", "lagi", "jadi", "pada", "apa", "dalam", "akan", "lebih", "masih",
        "banyak", "orang", "terus", "kalo", "atau", "banget", "saya", "kok", "kan",
    }

    words = []
    for t in df["text_clean"]:
        for tok in str(t).split():
            tok_clean = re.sub(r"[^a-zA-Z0-9_]", "", tok)
            if len(tok_clean) > 2 and tok_clean not in stopwords:
                words.append(tok_clean)

    top_words = Counter(words).most_common(10)
    top_tags = Counter(hashtags).most_common(6)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.5))

    w_names = [w[0] for w in reversed(top_words)]
    w_counts = [w[1] for w in reversed(top_words)]
    ax1.barh(w_names, w_counts, color="#1f77b4", height=0.65)
    ax1.set_title("(a) 10 Kata Dominan (Korpus Bersih)", fontsize=11, fontweight="bold")
    ax1.set_xlabel("Frekuensi", fontsize=9)
    for i, v in enumerate(w_counts):
        ax1.text(v + 15, i, str(v), va="center", fontsize=8, fontweight="bold", color="#1f2d3d")
    ax1.set_xlim(0, max(w_counts) * 1.15)
    ax1.grid(axis="x", linestyle="--", alpha=0.5)

    t_names = [t[0] for t in reversed(top_tags)]
    t_counts = [t[1] for t in reversed(top_tags)]
    ax2.barh(t_names, t_counts, color="#e66101", height=0.65)
    ax2.set_title("(b) Tagar Terpopuler", fontsize=11, fontweight="bold")
    ax2.set_xlabel("Frekuensi", fontsize=9)
    for i, v in enumerate(t_counts):
        ax2.text(v + 3, i, str(v), va="center", fontsize=8, fontweight="bold", color="#1f2d3d")
    ax2.set_xlim(0, max(t_counts) * 1.18)
    ax2.grid(axis="x", linestyle="--", alpha=0.5)

    plt.tight_layout()
    plt.savefig(os.path.join(args.outdir, "fig_descriptive_content.png"), dpi=300)
    plt.close()

    # -------------------------------------------------------------
    # 3. ENGAGEMENT METRICS
    # -------------------------------------------------------------
    metrics = ["like_count", "retweet_count", "reply_count", "quote_count", "view_count"]
    labels = ["Likes", "Reposts", "Replies", "Quotes", "Views"]

    stats = []
    for m, l in zip(metrics, labels):
        s = df[m].dropna()
        zeros = (df[m] == 0).sum()
        stats.append({
            "Metrik": l,
            "Mean": s.mean(),
            "Std": s.std(),
            "Median": s.median(),
            "IQR": s.quantile(0.75) - s.quantile(0.25),
            "Max": s.max(),
            "Zero_Count": zeros,
            "Zero_Pct": (zeros / len(df)) * 100,
        })
    df_stats = pd.DataFrame(stats)
    df_stats.to_csv(os.path.join(args.outdir, "tabel_engagement_stats.csv"), index=False)

    fig, ax = plt.subplots(figsize=(8, 4))
    x = np.arange(len(labels))
    width = 0.35

    means = [s["Mean"] for s in stats]
    medians = [s["Median"] for s in stats]

    ax.bar(x - width / 2, means, width, label="Rata-rata (Mean)", color="#4575b4")
    ax.bar(x + width / 2, [max(m, 0.5) if m > 0 else 0 for m in medians], width, label="Nilai Tengah (Median)", color="#d73027")

    ax.set_yscale("log")
    ax.set_ylim(0.5, max(means) * 3.5)
    ax.set_ylabel("Nilai Metrik (Skala Logaritmik)", fontsize=10)
    ax.set_title("Perbandingan Rata-rata dan Median Metrik Keterlibatan (Engagement)", fontsize=12, fontweight="bold", pad=12)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=10)
    ax.legend(frameon=True)
    ax.grid(axis="y", linestyle="--", alpha=0.5)

    for i in range(len(labels)):
        ax.text(x[i] - width / 2, means[i] * 1.25, f"{means[i]:.1f}", ha="center", va="bottom", fontsize=8)
        if medians[i] == 0:
            ax.text(x[i] + width / 2, 0.65, "0", ha="center", va="bottom", fontsize=8, fontweight="bold", color="#d73027")
        else:
            ax.text(x[i] + width / 2, medians[i] * 1.25, f"{medians[i]:.0f}", ha="center", va="bottom", fontsize=8)

    plt.tight_layout()
    plt.savefig(os.path.join(args.outdir, "fig_descriptive_engagement.png"), dpi=300)
    plt.close()

    # -------------------------------------------------------------
    # 4. QUERY GROUPS COMPARISON
    # -------------------------------------------------------------
    qg_counts = {
        "Grup C\n(Aspirasi LN & #KaburAjaDulu)": (df["query_groups"].str.contains("C")).sum(),
        "Grup B\n(Kesulitan & Isu Kerja)": (df["query_groups"].str.contains("B")).sum(),
        "Grup A\n(Pencarian Kerja Umum)": (df["query_groups"].str.contains("A")).sum(),
        "Grup D\n(Istilah Bahasa Inggris)": (df["query_groups"].str.contains("D")).sum(),
    }

    fig, ax = plt.subplots(figsize=(7, 4))
    q_names = list(qg_counts.keys())
    q_vals = list(qg_counts.values())
    bars = ax.bar(q_names, q_vals, color=["#1b9e77", "#d95f02", "#7570b3", "#e7298a"], width=0.55)

    for bar in bars:
        yval = bar.get_height()
        pct = (yval / len(df)) * 100
        ax.text(bar.get_x() + bar.get_width() / 2.0, yval + 10, f"{yval} ({pct:.1f}%)", ha="center", va="bottom", fontsize=9, fontweight="bold")

    ax.set_title("Distribusi Volume Unggahan Berdasarkan Grup Kueri Pencarian", fontsize=12, fontweight="bold", pad=12)
    ax.set_ylabel("Jumlah Unggahan", fontsize=10)
    ax.set_ylim(0, max(q_vals) + 70)
    ax.grid(axis="y", linestyle="--", alpha=0.5)

    plt.tight_layout()
    plt.savefig(os.path.join(args.outdir, "fig_descriptive_query_groups.png"), dpi=300)
    plt.close()

    print(f"Selesai! Seluruh 4 grafik dan tabel disimpan di: {args.outdir}")


if __name__ == "__main__":
    main()
