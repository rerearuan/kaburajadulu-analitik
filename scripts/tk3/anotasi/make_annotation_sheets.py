"""Buat lembar anotasi TK-3: audit relevansi (150) dan gold label sentimen (300).

Pakai:  python make_annotation_sheets.py path/ke/corpus.csv  [folder_output]
Hanya pustaka standar Python. Hasil CSV bisa diimpor ke Google Sheets.
"""
import csv, random, sys
from collections import defaultdict
from pathlib import Path

AUDIT_N, GOLD_N, DOUBLE_N = 150, 300, 40


def flag(r, k):
    return str(r.get(k, "")).strip() in ("1", "1.0", "True", "true")


def stratified(rows, key, n, seed):
    rng = random.Random(seed)
    groups = defaultdict(list)
    for r in rows:
        groups[key(r)].append(r)
    total = len(rows)
    out = []
    for k in sorted(groups):
        g = groups[k]
        take = min(len(g), max(1, round(len(g) / total * n)))
        out.extend(rng.sample(g, take))
    rng.shuffle(out)
    if len(out) > n:
        out = out[:n]
    elif len(out) < n:
        chosen = {r["post_id"] for r in out}
        rest = [r for r in rows if r["post_id"] not in chosen]
        out += rng.sample(rest, min(n - len(out), len(rest)))
    return out


def rq_stratum(r):
    issue = flag(r, "employment_issue")
    abroad = flag(r, "abroad_aspiration") or flag(r, "abroad_discourse")
    return {(1, 0): "isu_saja", (0, 1): "luar_negeri_saja", (1, 1): "keduanya", (0, 0): "tanpa_rq"}[(int(issue), int(abroad))]


def write(path, rows, cols):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def main():
    src = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(".")
    out.mkdir(parents=True, exist_ok=True)
    with open(src, encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r.get("post_id")]
    month = lambda r: (r.get("timestamp_wib") or "")[:7]

    # 1) Audit relevansi: hanya pilihan model (label manual TK-2 sudah terverifikasi)
    pool = [r for r in rows if r.get("selection_source", "model_include") == "model_include"]
    audit = stratified(pool, lambda r: (month(r), r.get("query_groups", "")), AUDIT_N, 42)
    audit_rows = [{
        "no": i + 1, "post_id": r["post_id"], "timestamp_wib": r.get("timestamp_wib", ""),
        "query_groups": r.get("query_groups", ""), "text_raw": r.get("text_raw", ""),
        "relevan": "", "kode_alasan": "", "isu_kerja": "", "aspirasi_pribadi": "",
        "wacana_luar_negeri": "", "catatan": "", "anotator": "Joshua" if i >= DOUBLE_N else "Joshua+Salomo",
    } for i, r in enumerate(audit)]
    cols = list(audit_rows[0])
    write(out / "audit_relevansi_joshua.csv", audit_rows, cols)
    write(out / "audit_relevansi_salomo_40.csv", audit_rows[:DOUBLE_N], cols)
    # kunci model untuk dibandingkan SETELAH anotasi (jangan dibuka sebelum selesai)
    write(out / "audit_kunci_model_JANGAN_DIBUKA.csv", [{
        "post_id": r["post_id"], "model_isu_kerja": r.get("employment_issue", ""),
        "model_aspirasi_pribadi": r.get("abroad_aspiration", ""),
        "model_wacana_luar_negeri": r.get("abroad_discourse", "")} for r in audit],
        ["post_id", "model_isu_kerja", "model_aspirasi_pribadi", "model_wacana_luar_negeri"])

    # 2) Gold label sentimen: terpisah dari sampel audit
    used = {r["post_id"] for r in audit}
    pool2 = [r for r in rows if r["post_id"] not in used]
    gold = stratified(pool2, lambda r: (rq_stratum(r), month(r)), GOLD_N, 43)
    gcols = ["no", "post_id", "strata_rq", "text_raw", "sentimen", "catatan"]
    base = [{"no": i + 1, "post_id": r["post_id"], "strata_rq": rq_stratum(r),
             "text_raw": r.get("text_raw", ""), "sentimen": "", "catatan": ""} for i, r in enumerate(gold)]
    write(out / "gold_sentimen_joshua.csv", base, gcols)
    write(out / "gold_sentimen_salomo.csv", base, gcols)

    print(f"Korpus {len(rows)} baris; audit {len(audit)} (dobel {DOUBLE_N}); gold {len(gold)}")
    print("Sebaran strata gold:", {k: sum(1 for r in base if r['strata_rq'] == k) for k in sorted({r['strata_rq'] for r in base})})


if __name__ == "__main__":
    main()
